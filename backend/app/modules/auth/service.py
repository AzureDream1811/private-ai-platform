import logging
import uuid
from datetime import UTC, datetime

import jwt
from redis import Redis, RedisError
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.security import (
    REFRESH_TTL,
    create_token,
    hash_password,
    hash_token,
    verify_password,
)
from backend.app.modules.auth.exceptions import (
    EmailAlreadyExistsException,
    InvalidCredentialsException,
)
from backend.app.modules.auth.repository import (
    get_refresh_token,
    revoke_family,
    save_refresh_token,
    update_replaced_by,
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

logger = logging.getLogger(__name__)


def register_user(
    db: Session, email: str, password: str, full_name: str
) -> RegisterResponse:
    with db.begin():
        email = email.strip().lower()
        if get_user_by_email(db, email=email):
            raise EmailAlreadyExistsException()
        hashed_password = hash_password(password)
        user = create_user(
            db, email=email, hashed_password=hashed_password, full_name=full_name
        )

        return RegisterResponse.model_validate(user)


def login_user(db: Session, email: str, password: str) -> LoginResponse:
    with db.begin():
        email = email.strip().lower()
        user = get_user_by_email_and_is_active(db, email=email)

        if not user or not verify_password(password, user.hashed_password):
            raise InvalidCredentialsException()

        access_token = create_token(user_id=user.id, token_type="access")
        refresh_token = create_token(user_id=user.id, token_type="refresh")

        now = datetime.now(UTC)
        refresh_expires_at = now + REFRESH_TTL

        save_refresh_token(
            db,
            user_id=user.id,
            family_id=uuid.uuid4(),
            token_hash=hash_token(refresh_token),
            expires_at=refresh_expires_at,
        )

        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )


def refresh_user(db: Session, token: str) -> RefreshResponse:
    with db.begin():
        old_token = get_refresh_token(db, hash_token(token))
        now = datetime.now(UTC)

        if not old_token or old_token.is_expired(now):
            raise InvalidCredentialsException()

        if old_token.is_revoked:
            revoke_family(db, old_token.family_id, now)
            raise InvalidCredentialsException()

        new_access_token = create_token(
            user_id=old_token.user_id, token_type="access"
        )
        new_refresh_token = create_token(
            user_id=old_token.user_id, token_type="refresh"
        )

        new_token = save_refresh_token(
            db, 
            user_id=old_token.user_id,
            family_id=uuid.uuid4(),
            token_hash=hash_token(new_refresh_token),
            expires_at= now + REFRESH_TTL,
        )

        revoke_family(db, old_token.family_id, now)
        update_replaced_by(db, old_token.id, replaced_by=new_token.id)

        return RefreshResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )


def logout_user(
    db: Session, redis: Redis, refresh_token: str, access_token: str | None
) -> None:
    now = datetime.now(UTC)

    with db.begin():
        row = get_refresh_token(db, hash_token(refresh_token))
        if row is not None:
            revoke_family(db, row.family_id, now)

    if not access_token:
        raise InvalidCredentialsException()
    try:
        payload = jwt.decode(
            access_token,
            settings.SECRET_KEY,
            algorithms=[settings.HASHING_ALGORITHM],
            options={"require": ["exp", "jti"]},
        )
    except jwt.PyJWTError:
        raise InvalidCredentialsException()

    exp = payload.get("exp")
    jti = payload.get("jti")

    if exp is None or jti is None:
        raise InvalidCredentialsException()

    if payload.get("type") != "access":
        raise InvalidCredentialsException()

    ttl = int(exp - now.timestamp())

    if ttl > 0:
        try:
            redis.set(f"bl:{payload.get('jti')}", 1, ex=ttl)
        except RedisError as exc:
            logger.warning("Failed to set blacklist in Redis: %s", exc)
