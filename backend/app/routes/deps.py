"""Shared route dependencies: authentication, ownership and rate limits."""
from typing import Optional
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import client_ip, rate_limiter
from app.db.database import get_db
from app.models.conversation import Conversation
from app.services.conversation_service import conversation_service
from app.services.session_service import session_service

_bearer = HTTPBearer(auto_error=False)


def get_owner_id(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    db: Session = Depends(get_db),
) -> str:
    owner_id = session_service.resolve(db, credentials.credentials) if credentials else None
    if not owner_id:
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid session token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return owner_id


def get_owned_conversation(
    conversation_id: str,
    owner_id: str = Depends(get_owner_id),
    db: Session = Depends(get_db),
) -> Conversation:
    # Someone else's conversation is reported as 404, not 403, so that ids
    # cannot be probed. PostgreSQL rejects NUL bytes in text parameters.
    conv = None
    if "\x00" not in conversation_id:
        conv = conversation_service.get(db, conversation_id, owner_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv


def limit_session_creation(request: Request) -> None:
    rate_limiter.check(
        "session", client_ip(request), settings.RATE_LIMIT_SESSIONS_PER_HOUR, 3600
    )


def limit_conversations(owner_id: str = Depends(get_owner_id)) -> None:
    rate_limiter.check(
        "conversation", owner_id, settings.RATE_LIMIT_CONVERSATIONS_PER_MINUTE, 60
    )


def limit_messages(owner_id: str = Depends(get_owner_id)) -> None:
    rate_limiter.check("message", owner_id, settings.RATE_LIMIT_MESSAGES_PER_MINUTE, 60)


def limit_uploads(owner_id: str = Depends(get_owner_id)) -> None:
    rate_limiter.check("upload", owner_id, settings.RATE_LIMIT_UPLOADS_PER_MINUTE, 60)
