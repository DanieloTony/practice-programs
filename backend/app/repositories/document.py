from sqlalchemy.orm import Session
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
import uuid
import os

class DocumentRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, user_id: uuid.UUID, title: str, source_type: str, file_path: str) -> Document:
        db_obj = Document(
            user_id=user_id,
            title=title,
            source_type=source_type,
            file_path=file_path,
            status="uploaded"
        )
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return db_obj

    def get_by_id(self, document_id: uuid.UUID, user_id: uuid.UUID) -> Document | None:
        return self.db.query(Document).filter(Document.id == document_id, Document.user_id == user_id).first()

    def get_all_by_user(self, user_id: uuid.UUID) -> list[Document]:
        return self.db.query(Document).filter(Document.user_id == user_id).order_by(Document.created_at.desc()).all()

    def delete(self, document_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        document = self.get_by_id(document_id, user_id)
        if not document:
            return False

        self.db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).delete()

        if document.file_path and os.path.exists(document.file_path):
            os.remove(document.file_path)

        self.db.delete(document)
        self.db.commit()
        return True
