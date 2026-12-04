import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import argon2
import jwt

from backend.app.core.config import settings

ACCESS_TTL = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
REFRESH_TTL = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)


def create_token(user_id: uuid.UUID, token_type: str) -> str:
    now = datetime.now(UTC)
    exp = now + ACCESS_TTL if token_type == "access" else now + REFRESH_TTL
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "jti": str(uuid4()),
        "iat": now,
        "exp": exp,
    }

    return jwt.encode(
        payload, settings.SECRET_KEY, algorithm=settings.HASHING_ALGORITHM
    )


def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.HASHING_ALGORITHM]
        )

        if payload.get("type") != "access":
            raise ValueError("Invalid token type")
        return payload
    except jwt.ExpiredSignatureError:
        raise ValueError("Token has expired")
    except jwt.InvalidTokenError:
        raise ValueError("Invalid token")


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def hash_password(password: str) -> str:
    ph = argon2.PasswordHasher(type=argon2.Type.ID)
    return ph.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    ph = argon2.PasswordHasher()
    try:
        return ph.verify(hashed_password, password)
    except argon2.exceptions.VerifyMismatchError:
        return False
