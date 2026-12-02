from sqlalchemy.orm import Session

from backend.app.db.models.refresh_token import RefreshToken


def save_refresh_token(db: Session, user_id: int, hashed_refresh_token: str):

    new_refresh_token = RefreshToken(user_id=user_id, hashed_token=hashed_refresh_token)
    db.add(new_refresh_token)
    db.refresh(new_refresh_token)
    return new_refresh_token
