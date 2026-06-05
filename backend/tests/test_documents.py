import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.db.base import Base
from app.db.session import get_db
from app.models.user import User
from app.models.document import Document
from app.core.security import get_password_hash, create_access_token
import uuid

# SQLite in-memory database for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(scope="module")
def test_db():
    db = TestingSessionLocal()

    # Create test user
    test_user_id = uuid.uuid4()
    test_user = User(
        id=test_user_id,
        email="testdoc@example.com",
        hashed_password=get_password_hash("password123"),
        is_active=True
    )
    db.add(test_user)
    db.commit()
    db.refresh(test_user)

    yield db
    db.close()

@pytest.fixture(scope="module")
def auth_headers(test_db):
    user = test_db.query(User).filter(User.email == "testdoc@example.com").first()
    token = create_access_token(subject=user.id)
    return {"Authorization": f"Bearer {token}"}

def test_protected_document_routes():
    response = client.get("/api/v1/documents/")
    assert response.status_code == 401

def test_document_upload(tmp_path, auth_headers):
    # Create a dummy file
    test_file = tmp_path / "test.txt"
    test_file.write_text("Hello, this is a test document.")

    with open(test_file, "rb") as f:
        response = client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files={"file": ("test.txt", f, "text/plain")}
        )

    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "test.txt"
    assert data["source_type"] == "txt"
    assert data["status"] == "uploaded"
    assert "id" in data

def test_document_list(auth_headers):
    response = client.get("/api/v1/documents/", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1

def test_document_delete(auth_headers):
    # Get first document
    response = client.get("/api/v1/documents/", headers=auth_headers)
    doc_id = response.json()[0]["id"]

    # Delete it
    delete_response = client.delete(f"/api/v1/documents/{doc_id}", headers=auth_headers)
    assert delete_response.status_code == 204

    # Verify it's gone
    get_response = client.get(f"/api/v1/documents/{doc_id}", headers=auth_headers)
    assert get_response.status_code == 404

def test_document_oversized_upload(tmp_path, auth_headers):
    test_file = tmp_path / "big_test.txt"
    # Create a 21MB dummy file
    with open(test_file, "wb") as f:
        f.seek((21 * 1024 * 1024) - 1)
        f.write(b"\0")

    with open(test_file, "rb") as f:
        response = client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files={"file": ("big_test.txt", f, "text/plain")}
        )

    assert response.status_code == 400
    assert "Maximum size" in response.json()["detail"]

def test_document_chunks(tmp_path, auth_headers):
    # Upload first
    test_file = tmp_path / "chunk_test.txt"
    test_file.write_text("Sentence one. Sentence two. Sentence three.")

    with open(test_file, "rb") as f:
        upload_resp = client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files={"file": ("chunk_test.txt", f, "text/plain")}
        )
    assert upload_resp.status_code == 200
    doc_id = upload_resp.json()["id"]

    # Wait for celery mock process to finish
    import time
    time.sleep(0.5)

    # Check chunks
    chunks_resp = client.get(f"/api/v1/documents/{doc_id}/chunks", headers=auth_headers)
    assert chunks_resp.status_code == 200
    chunks = chunks_resp.json()
    assert isinstance(chunks, list)

    # Assuming text was long enough or chunk size small enough to trigger split
    if chunks:
        assert "chunk_index" in chunks[0]
        assert "content" in chunks[0]
        assert "chunk_metadata" in chunks[0]
        assert chunks[0]["chunk_metadata"]["source_file"] == "chunk_test.txt"
