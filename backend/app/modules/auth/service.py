from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.security import (
    create_token,
    hash_password,
    hash_token,
    verify_password,
)
from backend.app.modules.auth.repository import save_refresh_token
from backend.app.modules.auth.schemas import LoginResponse, RegisterResponse
from backend.app.modules.users.repository import (
    create_user,
    get_user_by_email,
    get_user_by_email_and_is_active,
)


def register_user(
    db: Session, email: str, password: str, full_name: str
) -> RegisterResponse:
    with db.begin():

        email = email.strip().lower()
        if get_user_by_email(db, email=email):
            raise ValueError("User with this email already exists")
        hashed_password = hash_password(password)
        create_user(
            db, email=email, hashed_password=hashed_password, full_name=full_name
        )

        return RegisterResponse(message="User registered successfully")


def login_user(db: Session, email: str, password: str) -> LoginResponse:
    with db.begin():
        user = get_user_by_email_and_is_active(db, email=email)

        if not user or not verify_password(password, user.hashed_password):
            raise ValueError("Invalid email or password")

        access_token = create_token(user_id=user.id, token_type="access")
        refresh_token = create_token(user_id=user.id, token_type="refresh")

        hashed_refresh_token = hash_token(refresh_token)

        save_refresh_token(db, user.id, hashed_refresh_token)

        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )
