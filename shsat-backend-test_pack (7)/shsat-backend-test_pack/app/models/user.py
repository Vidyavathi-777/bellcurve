from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from uuid import UUID, uuid4

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    phone_number: Optional[str] = None

class UserResponse(BaseModel):
    user_id: UUID
    name: str
    email: EmailStr
    phone_number: Optional[str] = None

class UserInDB(UserResponse):
    created_at: str 