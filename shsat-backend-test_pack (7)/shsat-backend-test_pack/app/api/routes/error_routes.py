from fastapi import APIRouter, HTTPException
from typing import List
from uuid import UUID
from app.services.error_label_service import ErrorLabelService
from app.models.schemas import ErrorLabelResponse

router = APIRouter()

@router.get("/{question_id}", response_model=List[ErrorLabelResponse])
async def get_error_labels(question_id: int):
    service = ErrorLabelService()
    return await service.get_error_labels(question_id)

@router.post("/", response_model=ErrorLabelResponse)
async def add_or_update_error_label(data: dict):
    service = ErrorLabelService()
    return await service.add_or_update_error_label(data)

@router.delete("/{error_id}")
async def delete_error_label(error_id: UUID):
    service = ErrorLabelService()
    success = await service.delete_error_label(error_id)
    if not success:
        raise HTTPException(status_code=404, detail="Error label not found")
    return {"status": "success"} 