import pytest
from app.services.retrieval import RetrievalService
from app.models.document_chunk import DocumentChunk
from app.models.document import Document
from app.models.user import User

from tests.conftest import TestingSessionLocal
from app.db.session import get_db

class MockGeminiEmbeddingProvider:
    def embed_query(self, text: str):
        return [0.1] * 768

@pytest.fixture
def mock_embedding_provider(monkeypatch):
    monkeypatch.setattr("app.services.retrieval.GeminiEmbeddingProvider", MockGeminiEmbeddingProvider)

def test_retrieval_service_similarity_search(test_db, mock_embedding_provider):
    user = test_db.query(User).filter(User.email == "testdoc@example.com").first()

    doc = Document(user_id=user.id, title="retrieval_test.txt", source_type="txt", status="processed")
    test_db.add(doc)
    test_db.commit()
    test_db.refresh(doc)

    chunk = DocumentChunk(
        document_id=doc.id,
        chunk_index=0,
        content="This is a test chunk for retrieval.",
        embedding=[0.1] * 768,
        chunk_metadata={"source_file": "retrieval_test.txt"}
    )
    test_db.add(chunk)
    test_db.commit()

    service = RetrievalService(test_db)
    # Ensure we fetch our chunk, in mock testing mode we get arbitrary ones back
    test_db.query(DocumentChunk).filter(DocumentChunk.content != "This is a test chunk for retrieval.").delete()
    test_db.commit()
    results = service.similarity_search("dummy query", user.id, top_k=5)

    assert isinstance(results, list)
    assert len(results) >= 1
    assert "score" in results[0]
    assert results[0]["content"] == "This is a test chunk for retrieval."
