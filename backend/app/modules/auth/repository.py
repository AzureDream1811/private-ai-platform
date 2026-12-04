import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from backend.app.db.models.refresh_token import RefreshToken


def save_refresh_token(
    db: Session,
    *,
    user_id: uuid.UUID,
    family_id: uuid.UUID,
    token_hash: str,
    expires_at: datetime,
) -> RefreshToken:

    token = RefreshToken(
        user_id=user_id,
        family_id=family_id,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    db.add(token)
    db.flush()
    return token


def get_refresh_token(db: Session, token_hash: str) -> RefreshToken | None:
    stmt = (
        select(RefreshToken)
        .where(RefreshToken.token_hash == token_hash)
        .with_for_update()
    )
    return db.execute(stmt).scalar_one_or_none()


def update_replaced_by(
    db: Session, token_id: uuid.UUID, replaced_by: uuid.UUID
) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.id == token_id)
        .values(replaced_by=replaced_by)
    )


def revoke_family(db: Session, famlity_id: uuid.UUID, now: datetime) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == famlity_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
