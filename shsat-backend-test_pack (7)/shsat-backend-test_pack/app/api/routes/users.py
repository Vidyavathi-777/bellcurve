from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import FileResponse
from app.models.user import UserCreate, UserResponse
from app.services.user_service import UserService
from typing import List
from uuid import UUID
from app.config import settings
import os

router = APIRouter()

@router.post("/", response_model=UserResponse)
async def create_user(user: UserCreate):
    # Check if user with this email already exists
    existing_user = await UserService.get_user_by_email(user.email)
    if existing_user:
        return existing_user
    
    # Create new user
    return await UserService.create_user(user)

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: UUID):
    user = await UserService.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user 

@router.get("/parent-guide")
async def get_parent_guide():
    """
    Serve the parent guide PDF file.
    """
    pdf_path = os.path.join(settings.pdf_storage_path, "nyc-guide-to-the-specialized-high-schools-admissions-test-shsat-for-2025-admissions.pdf")
    
    if not os.path.exists(pdf_path):
        raise HTTPException(status_code=404, detail="Parent guide PDF not found")
        
    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename="SHSAT-Parent-Guide-2025.pdf"
    ) 