import logging
from app.core.celery_app import celery_app
from app.db.session import SessionLocal
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.text_extractor import TextExtractor
from app.services.chunker import RecursiveTextSplitter
from sqlalchemy.orm import Session
from app.core.config import settings

logger = logging.getLogger(__name__)

@celery_app.task(bind=True, name="process_document_task", max_retries=3, default_retry_delay=60)
def process_document_task(self, document_id: str):
    db: Session = SessionLocal()
    try:
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            logger.error(f"Document {document_id} not found.")
            return

        document.status = "processing"
        db.commit()

        # Extract text
        extracted_text = TextExtractor.extract_text(document.file_path, document.source_type)
        if not extracted_text:
            raise Exception("Failed to extract text from document")

        # Chunk text using configurable settings
        splitter = RecursiveTextSplitter(chunk_size=settings.CHUNK_SIZE, chunk_overlap=settings.CHUNK_OVERLAP)
        chunks = splitter.split_text(extracted_text)

        # Save chunks with metadata
        for i, chunk_content in enumerate(chunks):
            metadata = {
                "source_file": document.title,
                "chunk_size": len(chunk_content)
            }
            doc_chunk = DocumentChunk(
                document_id=document.id,
                chunk_index=i,
                content=chunk_content,
                chunk_metadata=metadata
            )
            db.add(doc_chunk)

        document.status = "processed"
        db.commit()

        return {"status": "success", "document_id": document_id, "chunks_created": len(chunks)}
    except Exception as e:
        db.rollback()
        logger.error(f"Error processing document {document_id}: {str(e)}")

        # Determine if we should retry or fail permanently
        try:
            # Retrying the task on exception
            raise self.retry(exc=e)
        except self.MaxRetriesExceededError:
            document = db.query(Document).filter(Document.id == document_id).first()
            if document:
                document.status = "failed"
                db.commit()
            return {"status": "error", "error": str(e), "message": "Max retries exceeded"}
    finally:
        db.close()
