from dataclasses import dataclass
from hashlib import sha256
from hmac import compare_digest
from typing import Annotated

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings, get_settings

chat_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedAccount:
    user_id: str
    role: str


def authenticate_chat_account(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(chat_bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthenticatedAccount:
    if credentials is not None:
        digest = sha256(credentials.credentials.encode()).hexdigest()
        for user_id, account in settings.chat_accounts.items():
            if compare_digest(digest, account.token_sha256):
                return AuthenticatedAccount(user_id=user_id, role=account.role)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="A valid chat bearer token is required.",
        headers={"WWW-Authenticate": "Bearer"},
    )
