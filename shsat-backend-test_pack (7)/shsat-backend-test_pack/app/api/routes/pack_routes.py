from fastapi import APIRouter
from typing import List
from app.services.pack_service import PackService
from app.models.schemas import PracticePackResponse

router = APIRouter()

@router.post("/", response_model=PracticePackResponse)
async def add_or_update_pack_entry(data: dict):
    service = PackService()
    return await service.add_or_update_pack_entry(data)

@router.get("/{pack_name}", response_model=List[PracticePackResponse])
async def get_pack_questions(pack_name: str):
    service = PackService()
    return await service.get_pack_questions(pack_name) 