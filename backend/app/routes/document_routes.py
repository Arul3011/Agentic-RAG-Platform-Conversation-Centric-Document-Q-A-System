from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.db.database import get_db
from app.models.conversation import Conversation
from app.routes.deps import get_owned_conversation, get_owner_id, limit_uploads
from app.schemas.document_schema import DocumentResponse
from app.services.document_service import document_service
from app.repositories.document_repository import document_repo

router = APIRouter(prefix="/conversations", tags=["documents"])


def _build_response(doc) -> DocumentResponse:
    return DocumentResponse(
        id=doc.id,
        conversation_id=doc.conversation_id,
        file_name=doc.file_name,
        file_type=doc.file_type,
        file_size=doc.file_size,
        status=doc.status,
        metadata=doc.metadata_ or {},
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


@router.post(
    "/{conversation_id}/documents",
    response_model=DocumentResponse,
    status_code=201,
    dependencies=[Depends(limit_uploads)],
)
def upload_document(
    conv: Conversation = Depends(get_owned_conversation),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    doc = document_service.start_processing(db, conv.id, file)
    return _build_response(doc)


@router.get("/{conversation_id}/documents", response_model=List[DocumentResponse])
def list_documents(
    conv: Conversation = Depends(get_owned_conversation), db: Session = Depends(get_db)
):
    return [_build_response(d) for d in document_repo.list_by_conversation(db, conv.id)]


@router.get("/{conversation_id}/documents/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: str,
    conv: Conversation = Depends(get_owned_conversation),
    db: Session = Depends(get_db),
):
    doc = None if "\x00" in document_id else document_repo.get(db, document_id)
    if not doc or doc.conversation_id != conv.id:
        raise HTTPException(status_code=404, detail="Document not found")
    return _build_response(doc)


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(
    document_id: str,
    owner_id: str = Depends(get_owner_id),
    db: Session = Depends(get_db),
):
    doc = None if "\x00" in document_id else document_repo.get_owned(db, document_id, owner_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    document_service.delete(db, doc)
