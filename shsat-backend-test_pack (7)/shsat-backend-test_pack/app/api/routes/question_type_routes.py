from fastapi import APIRouter
from typing import List
from app.services.question_type_service import QuestionTypeService
from app.models.schemas import QuestionTypeResponse

router = APIRouter()

@router.get("/", response_model=List[QuestionTypeResponse])
async def get_question_types():
    service = QuestionTypeService()
    return await service.get_all() 