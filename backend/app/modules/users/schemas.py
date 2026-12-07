from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr


# Request body for creating a new user
class UserCreate(BaseModel):
    email: EmailStr


# Response body for a user
class UserResponse(BaseModel):
    id: int
    supabase_user_id: UUID
    email: EmailStr
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
