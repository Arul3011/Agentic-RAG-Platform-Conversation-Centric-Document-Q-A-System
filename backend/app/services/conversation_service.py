from typing import List, Optional
from sqlalchemy.orm import Session
from app.repositories.conversation_repository import conversation_repo
from app.repositories.document_repository import document_repo
from app.repositories.message_repository import message_repo
from app.services.document_service import document_service
from app.models.conversation import Conversation


class ConversationService:
    def create(self, db: Session, owner_id: str, title: str = "New Conversation") -> Conversation:
        return conversation_repo.create(db, owner_id, title)

    def list_all(self, db: Session, owner_id: str) -> List[Conversation]:
        return conversation_repo.list_by_owner(db, owner_id)

    def get(self, db: Session, conversation_id: str, owner_id: str) -> Optional[Conversation]:
        return conversation_repo.get_owned(db, conversation_id, owner_id)

    def get_messages(self, db: Session, conversation_id: str):
        return message_repo.list_by_conversation(db, conversation_id)

    def delete(self, db: Session, conversation_id: str) -> bool:
        paths = [d.storage_path for d in document_repo.list_by_conversation(db, conversation_id)]
        deleted = conversation_repo.delete(db, conversation_id)
        if deleted:
            for path in paths:
                document_service.remove_file(path)
        return deleted


conversation_service = ConversationService()
