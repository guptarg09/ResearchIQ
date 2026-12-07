import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserCreate


class UserService:
    """
    Business logic layer for user accounts and identity provisioning.
    Coordinates UUID parsing, idempotent mapping, concurrency handling,
    and delegates database persistence to UserRepository.
    """

    @classmethod
    def get_users(cls, db: Session) -> list[User]:
        return UserRepository.get_all(db)

    @classmethod
    def get_user_by_email(cls, db: Session, email: str) -> User | None:
        return UserRepository.get_by_email(db, email)

    @classmethod
    def create_user(cls, db: Session, user_data: UserCreate) -> User:
        return UserRepository.create(
            db=db,
            supabase_user_id=uuid.uuid4(),
            email=user_data.email,
        )

    @classmethod
    def get_or_create_user(
        cls,
        db: Session,
        supabase_user_id: str,
        email: str,
    ) -> User:
        user_uuid = uuid.UUID(supabase_user_id)

        # 1. Check if user already exists
        user = UserRepository.get_by_supabase_id(db, user_uuid)
        if user:
            return user

        # 2. Provision new user
        try:
            return UserRepository.create(
                db=db,
                supabase_user_id=user_uuid,
                email=email,
            )
        except IntegrityError:
            # Handle concurrent user provisioning race condition
            db.rollback()
            existing_user = UserRepository.get_by_supabase_id(db, user_uuid)
            if existing_user:
                return existing_user
            raise
        except Exception:
            db.rollback()
            raise


# Top-level functional aliases for complete backward compatibility with existing callers
get_users = UserService.get_users
get_user_by_email = UserService.get_user_by_email
create_user = UserService.create_user
get_or_create_user = UserService.get_or_create_user

__all__ = [
    "UserService",
    "get_users",
    "get_user_by_email",
    "create_user",
    "get_or_create_user",
]
