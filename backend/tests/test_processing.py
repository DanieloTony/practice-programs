import pytest
from app.services.chunker import RecursiveTextSplitter
from app.services.text_extractor import TextExtractor
from app.services.document_processing import process_document_task
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
import os
from tests.conftest import TestingSessionLocal
from app.models.user import User
import uuid

def test_recursive_text_splitter():
    splitter = RecursiveTextSplitter(chunk_size=15, chunk_overlap=2)
    text = "Hello world. This is a test. How are you?"
    chunks = splitter.split_text(text)

    assert len(chunks) > 1
    assert chunks[0] == "Hello world."

def test_text_extractor_txt(tmp_path):
    test_file = tmp_path / "test.txt"
    test_file.write_text("This is test text.")

    text = TextExtractor.extract_text(str(test_file), "txt")
    assert text == "This is test text."

def test_process_document_task_sync(test_db, tmp_path, monkeypatch):
    import app.services.document_processing
    monkeypatch.setattr(app.services.document_processing, "SessionLocal", lambda: test_db)

    user = test_db.query(User).filter(User.email == "testdoc@example.com").first()

    test_file = tmp_path / "test.txt"
    test_file.write_text("Hello, this is a test document.")

    doc_id = uuid.uuid4()
    doc_id_hex = doc_id.hex
    doc = Document(id=doc_id, user_id=user.id, title="test.txt", source_type="txt", file_path=str(test_file), status="uploaded")

    test_db.add(doc)
    test_db.commit()

    class MockGenerateEmbeddingsTask:
        def delay(self, doc_id):
            pass
    monkeypatch.setattr(app.services.document_processing, "generate_embeddings_task", MockGenerateEmbeddingsTask())

    app.services.document_processing.process_document_task(doc_id_hex)

    updated_doc = test_db.query(Document).filter(Document.id == doc_id).first()
    assert updated_doc.status == "processed"

    chunks = test_db.query(DocumentChunk).filter(DocumentChunk.document_id == doc_id).all()
    assert len(chunks) > 0
    assert chunks[0].content == "Hello, this is a test document."

def test_generate_embeddings_task(test_db, monkeypatch):
    import app.services.document_processing
    monkeypatch.setattr(app.services.document_processing, "SessionLocal", lambda: test_db)

    user = test_db.query(User).filter(User.email == "testdoc@example.com").first()
    doc_id = uuid.uuid4()
    doc_id_hex = doc_id.hex
    doc = Document(id=doc_id, user_id=user.id, title="embed.txt", source_type="txt", status="processed")

    test_db.add(doc)
    test_db.commit()

    chunk1 = DocumentChunk(document_id=doc_id, chunk_index=0, content="Machine learning test.", chunk_metadata={})
    chunk2 = DocumentChunk(document_id=doc_id, chunk_index=1, content="AI is cool.", chunk_metadata={})
    test_db.add(chunk1)
    test_db.add(chunk2)
    test_db.commit()

    class MockGeminiEmbeddingProvider:
        def embed_documents(self, texts):
            return [[0.5]*768 for _ in texts]

    # Mock where it's imported INSIDE the task
    import app.services.embeddings
    monkeypatch.setattr(app.services.embeddings, "GeminiEmbeddingProvider", MockGeminiEmbeddingProvider)

    app.services.document_processing.generate_embeddings_task(doc_id_hex)

    chunks = test_db.query(DocumentChunk).filter(DocumentChunk.document_id == doc_id).all()
    assert len(chunks) == 2
    assert chunks[0].embedding is not None
