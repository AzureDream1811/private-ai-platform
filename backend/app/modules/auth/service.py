import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.security import (
    REFRESH_TTL,
    create_token,
    hash_password,
    hash_token,
    verify_password,
)
from backend.app.modules.auth.repository import (
    get_refresh_token,
    revoke_family,
    save_refresh_token,
)
from backend.app.modules.auth.schemas import (
    LoginResponse,
    RefreshResponse,
    RegisterResponse,
)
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

        now = datetime.now(UTC)
        refresh_expired_at = now + REFRESH_TTL

        save_refresh_token(
            db,
            user_id=user.id,
            family_id=uuid.uuid4(),
            token_hash=hash_token(refresh_token),
            expired_at=refresh_expired_at,
        )

        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )


def refresh_user(db: Session, token: str) -> RefreshResponse:
    with db.begin():
        refresh_token = get_refresh_token(db, hash_token(token))
        now = datetime.now(UTC)

        if not refresh_token or refresh_token.is_expired(now):
            raise ValueError("Unauthorized")

        if refresh_token.is_revoked:
            revoke_family(db, refresh_token.family_id, now)
            raise ValueError("Unauthorized")

        new_access_token = create_token(
            user_id=refresh_token.user_id, token_type="access"
        )
        new_refresh_token = create_token(
            user_id=refresh_token.user_id, token_type="refresh"
        )

        return RefreshResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )
