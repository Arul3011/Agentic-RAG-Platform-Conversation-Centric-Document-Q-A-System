import hashlib
import secrets
from typing import Optional
from sqlalchemy.orm import Session
from app.models.access_session import AccessSession


def _hash(token: str) -> str:
    # Tokens are 256-bit random values, so a plain fast hash is sufficient.
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class SessionService:
    def create(self, db: Session) -> str:
        """Create a session and return its token (never retrievable again)."""
        token = secrets.token_urlsafe(32)
        db.add(AccessSession(token_hash=_hash(token)))
        db.commit()
        return token

    def resolve(self, db: Session, token: str) -> Optional[str]:
        """Return the owner id for a token, or None if it is unknown."""
        row = (
            db.query(AccessSession.id)
            .filter(AccessSession.token_hash == _hash(token))
            .first()
        )
        return row[0] if row else None


session_service = SessionService()
