from typing import Annotated

from fastapi import APIRouter, Depends
from redis import Redis
from sqlalchemy.orm import Session

from backend.app.db.postgresql import get_db
from backend.app.db.redis import get_redis_client
from backend.app.modules.auth.schemas import (
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    RefreshRequest,
    RefreshResponse,
    RegisterRequest,
    RegisterResponse,
)
from backend.app.modules.auth.service import (
    login_user,
    logout_user,
    refresh_user,
    register_user,
)

router = APIRouter()


DBSession = Annotated[Session, Depends(get_db)]
RedisClient = Annotated[Redis, Depends(get_redis_client)]


@router.post("/register", status_code=201)
def register(request: RegisterRequest, db: DBSession) -> RegisterResponse:
    return register_user(db, request.email, request.password, request.full_name)


@router.post("/login")
def login(request: LoginRequest, db: DBSession) -> LoginResponse:
    return login_user(db, request.email, request.password)


@router.post("/refresh")
def refresh(request: RefreshRequest, db: DBSession) -> RefreshResponse:
    return refresh_user(db, request.refresh_token)


@router.post("/logout", status_code=204)
def logout(request: LogoutRequest, db: DBSession, redis: RedisClient) -> None:
    logout_user(db, redis, request.refresh_token, request.access_token)
