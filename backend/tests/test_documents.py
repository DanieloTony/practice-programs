import pytest
from fastapi.testclient import TestClient
from app.main import app

from app.db.session import get_db
from tests.conftest import TestingSessionLocal

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

def test_protected_document_routes():
    response = client.get("/api/v1/documents/")
    assert response.status_code == 401

def test_document_upload(test_db, tmp_path, auth_headers):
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

def test_document_list(test_db, auth_headers):
    response = client.get("/api/v1/documents/", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1

def test_document_delete(test_db, auth_headers):
    response = client.get("/api/v1/documents/", headers=auth_headers)
    doc_id = response.json()[0]["id"]

    delete_response = client.delete(f"/api/v1/documents/{doc_id}", headers=auth_headers)
    assert delete_response.status_code == 204

    get_response = client.get(f"/api/v1/documents/{doc_id}", headers=auth_headers)
    assert get_response.status_code == 404

def test_document_oversized_upload(test_db, tmp_path, auth_headers):
    test_file = tmp_path / "big_test.txt"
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

def test_document_chunks(test_db, tmp_path, auth_headers):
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

    import time
    time.sleep(0.5)

    chunks_resp = client.get(f"/api/v1/documents/{doc_id}/chunks", headers=auth_headers)
    assert chunks_resp.status_code == 200
    chunks = chunks_resp.json()
    assert isinstance(chunks, list)

    if chunks:
        assert "chunk_index" in chunks[0]
        assert "content" in chunks[0]
        assert "chunk_metadata" in chunks[0]
        assert chunks[0]["chunk_metadata"]["source_file"] == "chunk_test.txt"
