from fastapi import APIRouter, HTTPException
from typing import List
from app.services.answer_service import AnswerService
from app.models.schemas import AnswerChoiceResponse, AnswerChoiceBase

router = APIRouter()

@router.post("/answers/{question_id}/{display_order}", response_model=AnswerChoiceResponse)
async def create_answer(question_id: int, display_order: int, data: AnswerChoiceBase):
    service = AnswerService()
    return await service.create_answer(question_id, data, display_order)

@router.get("/question/{question_id}", response_model=List[AnswerChoiceResponse])
async def get_answer_choices(question_id: int):
    service = AnswerService()
    return await service.get_answer_choices(question_id)

@router.put("/{question_id}/{display_order}", response_model=AnswerChoiceResponse)
async def update_choice(question_id: int, display_order: int, data: dict):
    service = AnswerService()
    choice = await service.update_choice(question_id, display_order, data)
    if not choice:
        raise HTTPException(status_code=404, detail="Answer choice not found")
    return choice

@router.delete("/{question_id}/{display_order}")
async def delete_answer(question_id: int, display_order: int):
    service = AnswerService()
    success = await service.delete_answer(question_id, display_order)
    if not success:
        raise HTTPException(status_code=404, detail="Answer choice not found")
    return {"status": "success", "message": "Answer choice deleted successfully"} 