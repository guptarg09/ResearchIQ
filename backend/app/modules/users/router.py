from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_db_user
from app.modules.users.models import User
from app.modules.users.schemas import UserResponse


router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user profile",
) 
def get_me(
    current_user: User = Depends(get_current_db_user),
):
    """
    Returns the application user record corresponding to the authenticated Supabase identity.
    Automatically provisions the local user record on initial login.
    """
    return current_user
