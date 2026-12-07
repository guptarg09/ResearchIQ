
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import AuthenticatedUser, verify_access_token
from app.db.session import SessionLocal
from app.modules.users.models import User
from app.modules.users.service import get_or_create_user


security = HTTPBearer(auto_error=False)


def get_db():
    """
    Provides a database session for the request.
    """
    db = SessionLocal()

    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> AuthenticatedUser:
    """
    Extracts and verifies the Supabase access token using JWKS.
    """

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials are missing",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    return verify_access_token(token)


def get_current_db_user(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    """
    Resolves an authenticated Supabase identity into a local PostgreSQL user.
    Creates the local user if this is their first authenticated request.
    """

    if not current_user.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authenticated user must have an associated email address",
        )

    try:
        return get_or_create_user(
            db=db,
            supabase_user_id=str(current_user.id),
            email=current_user.email,
        )

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to resolve local user account",
        )

# get_db() manages the database session.
# get_current_user() authenticates the external identity.
# get_current_db_user() maps that identity to your local database user.
# Depends() connects these functions so FastAPI executes them in the correct dependency order.



# get_db() — provides a database session.
# get_current_user() — verifies the user's Supabase access token.
# get_current_db_user() — finds or creates the authenticated user in your local PostgreSQL database.





# What happens internally?

# 1. Client

# Sends GET /api/v1/users/me

# 2. FastAPI calls get_me()

# But first, it resolves the required dependencies.

# 3. get_current_db_user()

# Requires a verified user and a database session.

# get_current_user() ->Verifies the access token
# get_db() -> Provides a database session

# 4. get_or_create_user()

# Finds or creates the local user record.

# 5. get_me() executes

# Returns the authenticated user's profile.