from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.routes.deps import limit_session_creation
from app.services.session_service import session_service

router = APIRouter(prefix="/sessions", tags=["sessions"])


class SessionResponse(BaseModel):
    token: str


@router.post(
    "",
    response_model=SessionResponse,
    status_code=201,
    dependencies=[Depends(limit_session_creation)],
)
def create_session(db: Session = Depends(get_db)):
    """Issue an anonymous bearer token. Data created with it is private to it."""
    return SessionResponse(token=session_service.create(db))
