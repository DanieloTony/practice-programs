from typing import Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas.user import UserCreate, UserResponse
from app.schemas.auth import Login, Token
from app.services.auth import AuthService
from app.dependencies.auth import get_current_user
from app.models.user import User

router = APIRouter()

@router.post("/register", response_model=UserResponse)
def register(
    user_in: UserCreate,
    db: Session = Depends(get_db)
) -> Any:
    auth_service = AuthService(db)
    user = auth_service.register_user(user_in)
    return user

@router.post("/login", response_model=Token)
def login(
    login_data: Login,
    db: Session = Depends(get_db)
) -> Any:
    auth_service = AuthService(db)
    token = auth_service.authenticate_user(login_data)
    return token

@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user),
) -> Any:
    return current_user
