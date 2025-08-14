from app.db.supabase import supabase
from app.models.user import UserCreate, UserResponse, UserInDB
from typing import Optional, Dict, Any
from uuid import UUID

class UserService:
    @staticmethod
    async def create_user(user: UserCreate) -> UserResponse:
        """Create a new user in Supabase"""
        result = supabase.table("user_info").insert({
            "name": user.name,
            "email": user.email,
            "phone_number": user.phone_number
        }).execute()
        
        # Extract the created user data
        created_user = result.data[0]
        return UserResponse(
            user_id=created_user["user_id"],
            name=created_user["name"],
            email=created_user["email"],
            phone_number=created_user.get("phone_number")
        )
    
    @staticmethod
    async def get_user_by_email(email: str) -> Optional[UserResponse]:
        """Get a user by email"""
        result = supabase.table("user_info").select("*").eq("email", email).execute()
        
        if not result.data:
            return None
            
        user_data = result.data[0]
        return UserResponse(
            user_id=user_data["user_id"],
            name=user_data["name"],
            email=user_data["email"],
            phone_number=user_data.get("phone_number")
        )
    
    @staticmethod
    async def get_user_by_id(user_id: UUID) -> Optional[UserResponse]:
        """Get a user by ID"""
        result = supabase.table("user_info").select("*").eq("user_id", str(user_id)).execute()
        
        if not result.data:
            return None
            
        user_data = result.data[0]
        return UserResponse(
            user_id=user_data["user_id"],
            name=user_data["name"],
            email=user_data["email"],
            phone_number=user_data.get("phone_number")
        ) 