from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.user import User


class EmailAlreadyRegisteredError(Exception):
    pass


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email.lower()))

    def create(self, email: str, password_hash: str) -> User:
        user = User(email=email.lower(), password_hash=password_hash)
        self.db.add(user)
        try:
            self.db.commit()
        except IntegrityError:  # unique constraint on email (also safe under concurrent signups)
            self.db.rollback()
            raise EmailAlreadyRegisteredError(email)
        self.db.refresh(user)
        return user
