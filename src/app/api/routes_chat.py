import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.graph import LangGraphAgent
from app.api.auth import AuthenticatedAccount, authenticate_chat_account
from app.api.schemas import ChatRequest, ChatResponse, SourceSchema
from app.config import Settings, get_settings
from app.db.session import get_db
from app.retrieval.embeddings import build_embedding_provider
from app.retrieval.retriever import KnowledgeRetriever
from app.retrieval.vector_store import PGVectorStore
from app.tools.sql_tool import ReadOnlySQLTool

router = APIRouter(tags=["chat"])
logger = logging.getLogger(__name__)


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    account: Annotated[AuthenticatedAccount, Depends(authenticate_chat_account)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ChatResponse:
    embedding_provider = build_embedding_provider(settings)
    vector_store = PGVectorStore(db)
    retriever = KnowledgeRetriever(vector_store, embedding_provider)
    agent = LangGraphAgent(retriever, sql_tool=ReadOnlySQLTool(db))

    response = agent.answer(
        query=request.message,
        role=account.role,
        top_k=request.top_k,
        filters=request.filters,
    )
    logger.info(
        "chat_answered",
        extra={"user_id": account.user_id, "role": account.role, "trace_id": response.trace_id},
    )

    return ChatResponse(
        answer=response.answer,
        sources=[
            SourceSchema(
                title=citation.title,
                url=citation.url,
                chunk_id=citation.chunk_id,
                source=citation.source,
            )
            for citation in response.citations
        ],
        tool_calls=response.tool_calls,
        trace_id=response.trace_id,
    )
