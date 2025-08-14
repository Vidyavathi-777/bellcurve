from fastapi import APIRouter, HTTPException, Query
from typing import List
from uuid import UUID
from app.services.question_service import QuestionService
from app.services.category_service import CategoryService
from app.models.schemas import QuestionResponse, QuestionBase

router = APIRouter()

@router.post("/", response_model=QuestionResponse)
async def create_question(data: QuestionBase):
    service = QuestionService()
    return await service.create_question(data)

@router.get("/{question_id}", response_model=QuestionResponse)
async def get_question(question_id: UUID):
    service = QuestionService()
    question = await service.get_question(question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    return question

@router.get("/category/{category_id}", response_model=List[QuestionResponse])
async def get_questions_by_category(
    category_id: int,
    limit: int = Query(default=15, ge=1, le=500),
    offset: int = Query(default=0, ge=0)
):
    # First check if the category exists
    category_service = CategoryService()
    categories = await category_service.get_all_categories()
    if not any(cat.id == category_id for cat in categories):
        raise HTTPException(status_code=422, detail=f"Category {category_id} does not exist")
    
    service = QuestionService()
    questions = await service.get_questions_by_category(category_id, limit, offset)
    return questions

@router.put("/{question_id}", response_model=QuestionResponse)
async def update_question(question_id: UUID, data: dict):
    service = QuestionService()
    question = await service.update_question(question_id, data)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    return question

@router.delete("/{question_id}")
async def delete_question(question_id: UUID):
    service = QuestionService()
    success = await service.delete_question(question_id)
    if not success:
        raise HTTPException(status_code=404, detail="Question not found")
    return {"status": "success", "message": "Question deleted successfully"}

@router.post("/{question_id}/revise", response_model=QuestionResponse)
async def revise_question(question_id: UUID, data: dict):
    service = QuestionService()
    question = await service.revise_question(question_id, data)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    return question

@router.get("/", response_model=List[QuestionResponse])
async def get_all_questions(
    limit: int = Query(default=20, ge=1, le=500),
    offset: int = Query(default=0, ge=0)
):
    service = QuestionService()
    return await service.get_all_questions(limit, offset) 