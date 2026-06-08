from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.base import Base
import uuid
import os
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.types import JSON
from pgvector.sqlalchemy import Vector

class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_metadata: Mapped[dict] = mapped_column(JSON().with_variant(JSONB, 'postgresql'), nullable=True)

    if os.environ.get("TESTING") == "1":
        embedding = mapped_column(JSON, nullable=True)
    else:
        embedding = mapped_column(Vector(768), nullable=True)
        __table_args__ = (
            Index('ix_document_chunks_embedding', 'embedding', postgresql_using='hnsw', postgresql_with={'m': 16, 'ef_construction': 64}, postgresql_ops={'embedding': 'vector_cosine_ops'}),
        )

    created_at = Column(DateTime(timezone=True), server_default=func.now())
