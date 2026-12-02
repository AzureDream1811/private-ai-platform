from sqlalchemy.orm import Session

from backend.app.db.models.user import User


def get_user_by_email_and_is_active(db: Session, email: str, is_active: bool):
    return (
        db.query(User).filter(User.email == email, User.is_active == is_active).first()
    )


def create_user(db: Session, email: str, hashed_password: str, full_name: str):
    new_user = User(email=email, hashed_password=hashed_password, full_name=full_name)
    db.add(new_user)
    db.refresh(new_user)
    return new_user
