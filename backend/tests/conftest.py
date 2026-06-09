import pytest
import os
import uuid
import json

os.environ["TESTING"] = "1"

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy import TypeDecorator, String
from app.db.base import Base

from app.models.user import User
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.conversation import Conversation
from app.core.security import get_password_hash, create_access_token

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function", autouse=True)
def test_db():
    db = TestingSessionLocal()

    user = db.query(User).filter(User.email == "testdoc@example.com").first()
    if not user:
        test_user_id = uuid.uuid4()
        user = User(
            id=test_user_id,
            email="testdoc@example.com",
            hashed_password=get_password_hash("password123"),
            is_active=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    yield db
    db.close()

@pytest.fixture(scope="function")
def auth_headers(test_db):
    user = test_db.query(User).filter(User.email == "testdoc@example.com").first()
    token = create_access_token(subject=user.id)
    return {"Authorization": f"Bearer {token}"}
