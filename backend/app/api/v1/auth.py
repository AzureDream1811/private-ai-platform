from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.modules.auth.schemas import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    RegisterResponse,
)
from backend.app.modules.auth.service import login_user, register_user

router = APIRouter()


DBSession = Annotated[Session, Depends(get_db)]

@router.post("/register")
def register(request: RegisterRequest, db: DBSession) -> RegisterResponse:
    return register_user(db, request.email, request.password, request.full_name)


@router.post("/login")
def login(request: LoginRequest, db: DBSession) -> LoginResponse:
    return login_user(db, request.email, request.password)
