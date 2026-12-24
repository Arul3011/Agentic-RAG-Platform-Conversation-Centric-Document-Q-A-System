from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.db.database import get_db
from app.models.conversation import Conversation
from app.routes.deps import get_owned_conversation, limit_messages
from app.schemas.chat_schema import MessageCreate, MessageResponse, ChatResponse
from app.services.chat_service import chat_service
from app.services.conversation_service import conversation_service

router = APIRouter(prefix="/conversations", tags=["chat"])


@router.post(
    "/{conversation_id}/messages",
    response_model=ChatResponse,
    status_code=201,
    dependencies=[Depends(limit_messages)],
)
def send_message(
    body: MessageCreate,
    conv: Conversation = Depends(get_owned_conversation),
    db: Session = Depends(get_db),
):
    return chat_service.ask(db, conv.id, body.content)


@router.get("/{conversation_id}/messages", response_model=List[MessageResponse])
def list_messages(
    conv: Conversation = Depends(get_owned_conversation), db: Session = Depends(get_db)
):
    msgs = conversation_service.get_messages(db, conv.id)
    return [
        MessageResponse(
            id=m.id,
            conversation_id=m.conversation_id,
            role=m.role,
            content=m.content,
            created_at=m.created_at,
            metadata=m.metadata_ or {},
        )
        for m in msgs
    ]
