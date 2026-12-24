from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.db.database import get_db
from app.models.conversation import Conversation
from app.routes.deps import get_owned_conversation, get_owner_id, limit_conversations
from app.schemas.conversation_schema import ConversationCreate, ConversationResponse
from app.services.conversation_service import conversation_service

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=201,
    dependencies=[Depends(limit_conversations)],
)
def create_conversation(
    body: ConversationCreate,
    owner_id: str = Depends(get_owner_id),
    db: Session = Depends(get_db),
):
    return conversation_service.create(db, owner_id, body.title or "New Conversation")


@router.get("", response_model=List[ConversationResponse])
def list_conversations(owner_id: str = Depends(get_owner_id), db: Session = Depends(get_db)):
    return conversation_service.list_all(db, owner_id)


@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(conv: Conversation = Depends(get_owned_conversation)):
    return conv


@router.delete("/{conversation_id}", status_code=204)
def delete_conversation(
    conv: Conversation = Depends(get_owned_conversation), db: Session = Depends(get_db)
):
    conversation_service.delete(db, conv.id)
