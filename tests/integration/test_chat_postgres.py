import os
import secrets
from datetime import UTC, datetime
from hashlib import sha256
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.config import ChatAccount, Settings, get_settings
from app.db.models import Base, Chunk, Document
from app.db.session import get_db
from app.main import app
from app.retrieval.embeddings import build_embedding_provider


@pytest.fixture
def chat_client():
    database_url = os.getenv("CHAT_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set CHAT_TEST_DATABASE_URL to run the pgvector test.")

    tokens = {role: secrets.token_urlsafe(32) for role in ("guest", "developer")}
    settings = Settings(
        embedding_provider="fake",
        embedding_dimensions=Chunk.__table__.c.embedding.type.dim,
        chat_accounts={
            f"test-{role}": ChatAccount(role=role, token_sha256=sha256(token.encode()).hexdigest())
            for role, token in tokens.items()
        },
    )
    embedding_provider = build_embedding_provider(settings)
    engine = create_engine(database_url)
    schema = f"chat_test_{uuid4().hex}"

    with engine.connect() as connection, connection.begin():
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        connection.execute(text(f"CREATE SCHEMA {schema}"))
        connection.execute(text(f"SET LOCAL search_path TO {schema}, public"))
        Base.metadata.create_all(connection)

        with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
            for permission in ("public", "developer"):
                content = f"To configure Kafka ingestion, follow the {permission} runbook."
                document = Document(
                    source=f"test-{permission}", title=f"Kafka ingestion ({permission})",
                    category="runbook", permission_level=permission,
                    content_hash=sha256(content.encode()).hexdigest(), updated_at=datetime.now(UTC),
                    chunks=[Chunk(
                        chunk_index=0, content=content,
                        embedding=embedding_provider.embed_query(content), token_count=12,
                    )],
                )
                db.add(document)
            db.commit()

        def test_db():
            with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
                yield db

        app.dependency_overrides.update({get_db: test_db, get_settings: lambda: settings})
        try:
            with TestClient(app) as client:
                yield client, {role: {"Authorization": f"Bearer {token}"}
                               for role, token in tokens.items()}
        finally:
            app.dependency_overrides.pop(get_db)
            app.dependency_overrides.pop(get_settings)
            connection.rollback()
            engine.dispose()


def test_chat_uses_the_authenticated_accounts_role(chat_client):
    client, headers = chat_client
    payload = {"message": "How do I configure Kafka ingestion?"}

    unauthenticated = client.post("/chat", json=payload)
    assert unauthenticated.status_code == 401
    assert unauthenticated.headers["WWW-Authenticate"] == "Bearer"
    invalid = client.post("/chat", json=payload, headers={"Authorization": "Bearer invalid"})
    assert invalid.status_code == 401

    guest = client.post("/chat", json=payload, headers=headers["guest"])
    assert guest.status_code == 200
    assert [source["source"] for source in guest.json()["sources"]] == ["test-public"]

    restricted = {**payload, "filters": {"permission_level": "developer"}}
    guest_filtered = client.post("/chat", json=restricted, headers=headers["guest"])
    assert guest_filtered.status_code == 200
    assert guest_filtered.json()["sources"] == []

    developer = client.post("/chat", json=restricted, headers=headers["developer"])
    assert developer.status_code == 200
    assert [source["source"] for source in developer.json()["sources"]] == ["test-developer"]

    legacy = {**payload, "role": "developer", "user_id": "test-developer"}
    assert client.post("/chat", json=legacy, headers=headers["guest"]).status_code == 422
