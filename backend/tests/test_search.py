import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.models.document_chunk import DocumentChunk
from app.models.document import Document
from app.models.user import User

from tests.conftest import TestingSessionLocal
from app.db.session import get_db

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

class MockGeminiEmbeddingProvider:
    def embed_query(self, text: str):
        return [0.1] * 768

@pytest.fixture
def mock_embedding_provider(monkeypatch):
    monkeypatch.setattr("app.services.retrieval.GeminiEmbeddingProvider", MockGeminiEmbeddingProvider)

def test_semantic_search_endpoint(test_db, auth_headers, mock_embedding_provider):
    user = test_db.query(User).filter(User.email == "testdoc@example.com").first()

    # ensure db is clean before running test
    test_db.query(DocumentChunk).delete()
    test_db.query(Document).delete()
    test_db.commit()

    doc = Document(user_id=user.id, title="search_test.txt", source_type="txt", status="processed")
    test_db.add(doc)
    test_db.commit()
    test_db.refresh(doc)

    chunk = DocumentChunk(
        document_id=doc.id,
        chunk_index=0,
        content="Machine learning is fascinating.",
        embedding=[0.1] * 768,
        chunk_metadata={"source_file": "search_test.txt"}
    )
    test_db.add(chunk)
    test_db.commit()

    response = client.post(
        "/api/v1/search/",
        headers=auth_headers,
        json={"query": "What is machine learning?", "top_k": 2}
    )

    assert response.status_code == 200
    data = response.json()
    assert "results" in data
    assert isinstance(data["results"], list)
    assert len(data["results"]) >= 1

    first_result = data["results"][0]
    assert first_result["document_id"] == str(doc.id)
    assert first_result["content"] == "Machine learning is fascinating."
    assert "score" in first_result
    assert first_result["metadata"]["source_file"] == "search_test.txt"
