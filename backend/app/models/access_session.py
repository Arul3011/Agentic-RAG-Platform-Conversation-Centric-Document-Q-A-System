from sqlalchemy import Column, String, DateTime, func
from app.db.database import Base
import uuid


class AccessSession(Base):
    """An anonymous client. Only a hash of its bearer token is stored."""

    __tablename__ = "access_sessions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    token_hash = Column(String(64), nullable=False, unique=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
