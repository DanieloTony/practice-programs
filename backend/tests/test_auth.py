import pytest
from fastapi.testclient import TestClient
from app.main import app

def test_register_login(test_db):
    client = TestClient(app)

    reg_response = client.post("/api/v1/auth/register", json={
        "email": "newuser@example.com",
        "password": "password123",
        "full_name": "New User"
    })

    assert reg_response.status_code == 200
    assert reg_response.json()["email"] == "newuser@example.com"

    login_resp = client.post("/api/v1/auth/login", json={
        "email": "newuser@example.com",
        "password": "password123"
    })

    assert login_resp.status_code == 200
    assert "access_token" in login_resp.json()
