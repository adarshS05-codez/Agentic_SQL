from sqlalchemy.orm import Session
from src.schemas.auth_schema import UserRegister, UserLogin, UserResponse, Token
from src.services.auth_service import register_user as svc_register, authenticate_user as svc_auth
from src.models.user import User


def register_user(db: Session, data: UserRegister) -> UserResponse:
    user = svc_register(db, data)
    return UserResponse.model_validate(user)


def login_user(db: Session, data: UserLogin) -> Token:
    token = svc_auth(db, data)
    return Token(access_token=token)


def get_current_user(current_user: User) -> UserResponse:
    return UserResponse.model_validate(current_user)

