from typing import Any, List
import uuid
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status, Response
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.dependencies.auth import get_current_user
from app.schemas.document import DocumentResponse
from app.repositories.document import DocumentRepository
from app.services.storage import LocalStorageProvider
from app.services.document_processing import process_document_task

router = APIRouter()
storage_provider = LocalStorageProvider()

ALLOWED_EXTENSIONS = {"pdf", "txt", "docx", "doc"}

@router.post("/upload", response_model=DocumentResponse)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    ext = file.filename.split('.')[-1].lower() if '.' in file.filename else ''
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported file type.")

    file_path = storage_provider.save_file(file.file, file.filename)

    doc_repo = DocumentRepository(db)
    document = doc_repo.create(
        user_id=current_user.id,
        title=file.filename,
        source_type=ext,
        file_path=file_path
    )

    process_document_task.delay(str(document.id))

    return document

@router.get("/", response_model=List[DocumentResponse])
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    doc_repo = DocumentRepository(db)
    return doc_repo.get_all_by_user(current_user.id)

@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    doc_repo = DocumentRepository(db)
    document = doc_repo.get_by_id(document_id, current_user.id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return document

@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc_repo = DocumentRepository(db)
    success = doc_repo.delete(document_id, current_user.id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
