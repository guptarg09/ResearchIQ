import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.users.models import User


class UserRepository:
    """
    Data access layer for users table.
    Handles persistence and retrieval of local User entities.
    """

    @staticmethod
    def get_all(db: Session) -> list[User]:
        statement = select(User)
        return list(db.scalars(statement).all())

    @staticmethod
    def get_by_id(db: Session, user_id: int) -> User | None:
        statement = select(User).where(User.id == user_id)
        return db.scalar(statement)

    @staticmethod
    def get_by_email(db: Session, email: str) -> User | None:
        statement = select(User).where(User.email == email)
        return db.scalar(statement)

    @staticmethod
    def get_by_supabase_id(db: Session, supabase_user_id: uuid.UUID) -> User | None:
        statement = select(User).where(User.supabase_user_id == supabase_user_id)
        return db.scalar(statement)

    @staticmethod
    def create(
        db: Session,
        *,
        supabase_user_id: uuid.UUID,
        email: str,
    ) -> User:
        user = User(
            supabase_user_id=supabase_user_id,
            email=email,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

