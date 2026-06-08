import uuid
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
        document = db.query(Document).filter(Document.id == uuid.UUID(document_id)).first()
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

        # Queue embedding generation
        generate_embeddings_task.delay(document_id)

        return {"status": "success", "document_id": document_id, "chunks_created": len(chunks)}
    except Exception as e:
        db.rollback()
        logger.error(f"Error processing document {document_id}: {str(e)}")

        try:
            raise self.retry(exc=e)
        except self.MaxRetriesExceededError:
            document = db.query(Document).filter(Document.id == uuid.UUID(document_id)).first()
            if document:
                document.status = "failed"
                db.commit()
            return {"status": "error", "error": str(e), "message": "Max retries exceeded"}
    finally:
        db.close()


@celery_app.task(bind=True, name="generate_embeddings_task", max_retries=3, default_retry_delay=60)
def generate_embeddings_task(self, document_id: str):
    db: Session = SessionLocal()
    try:
        from app.services.embeddings import GeminiEmbeddingProvider

        document = db.query(Document).filter(Document.id == uuid.UUID(document_id)).first()
        if not document:
            logger.error(f"Document {document_id} not found for embeddings.")
            return

        chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == uuid.UUID(document_id)).order_by(DocumentChunk.chunk_index).all()
        if not chunks:
            return {"status": "success", "message": "No chunks found"}

        provider = GeminiEmbeddingProvider()

        texts = [chunk.content for chunk in chunks]
        embeddings = provider.embed_documents(texts)

        for chunk, embedding in zip(chunks, embeddings):
            chunk.embedding = embedding

        db.commit()
        return {"status": "success", "document_id": document_id, "embeddings_created": len(embeddings)}

    except Exception as e:
        db.rollback()
        logger.error(f"Error generating embeddings for document {document_id}: {str(e)}")
        try:
            raise self.retry(exc=e)
        except self.MaxRetriesExceededError:
            document = db.query(Document).filter(Document.id == uuid.UUID(document_id)).first()
            if document:
                document.status = "failed"
                db.commit()
            return {"status": "error", "error": str(e), "message": "Max retries exceeded"}
    finally:
        db.close()
