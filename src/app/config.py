from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.permissions.policies import allowed_permission_levels


class ChatAccount(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: str
    token_sha256: str = Field(pattern=r"^[0-9a-f]{64}$", repr=False)

    @field_validator("role")
    @classmethod
    def validate_role(cls, role: str) -> str:
        allowed_permission_levels(role)
        return role


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "agentic-knowledge-assistant"
    environment: str = "local"
    log_level: str = "INFO"
    chat_accounts: dict[str, ChatAccount] = Field(default_factory=dict)

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "agentic_knowledge"
    postgres_user: str = "agentic"
    postgres_password: str = Field(default="agentic")

    embedding_provider: Literal["auto", "fake", "openai"] = "auto"
    embedding_dimensions: int = 1536
    embedding_model: str = "text-embedding-3-small"
    embedding_include_dimensions: bool = True
    embedding_request_timeout_seconds: float = 30.0

    chunk_size_tokens: int = 900
    chunk_overlap_tokens: int = 120

    openai_api_key: str | None = None
    openai_base_url: str | None = None

    @field_validator("chat_accounts")
    @classmethod
    def validate_chat_accounts(cls, accounts: dict[str, ChatAccount]) -> dict[str, ChatAccount]:
        if any(not user_id.strip() for user_id in accounts):
            raise ValueError("Chat account IDs must not be blank.")
        if len({account.token_sha256 for account in accounts.values()}) != len(accounts):
            raise ValueError("Each chat account must have a distinct token.")
        return accounts

    @property
    def database_url(self) -> str:
        return (
            "postgresql+psycopg://"
            f"{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
