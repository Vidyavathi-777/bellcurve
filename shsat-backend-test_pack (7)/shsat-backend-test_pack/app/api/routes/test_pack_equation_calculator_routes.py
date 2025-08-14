from fastapi import APIRouter, HTTPException, Query
from typing import Optional, Dict, Any
from app.models.test_pack_equation_calculator import (
    TestPackEquationCalculatorQuestionCreate,
    TestPackEquationCalculatorQuestionUpdate,
    TestPackEquationCalculatorQuestionOut
)
from app.services.test_pack_equation_calculator_service import TestPackEquationCalculatorService

router = APIRouter()
service = TestPackEquationCalculatorService()

@router.post("/equation-calculator/create", response_model=TestPackEquationCalculatorQuestionOut)
def create_equation_calculator_question(question_data: TestPackEquationCalculatorQuestionCreate):
    """Create a new test pack equation calculator question"""
    try:
        return service.create_question(question_data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/equation-calculator/get/{question_id}", response_model=TestPackEquationCalculatorQuestionOut)
def get_equation_calculator_question(question_id: int):
    """Get a test pack equation calculator question by question_id"""
    try:
        return service.get_question(question_id)
    except Exception as e:
        if "not found" in str(e).lower():
            raise HTTPException(status_code=404, detail=f"Question with question_id {question_id} not found")
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/equation-calculator/update/{question_id}", response_model=TestPackEquationCalculatorQuestionOut)
def update_equation_calculator_question(question_id: int, question_data: TestPackEquationCalculatorQuestionUpdate):
    """Update a test pack equation calculator question"""
    try:
        return service.update_question(question_id, question_data)
    except Exception as e:
        if "not found" in str(e).lower():
            raise HTTPException(status_code=404, detail=f"Question with question_id {question_id} not found")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/equation-calculator/delete/{question_id}")
def delete_equation_calculator_question(question_id: int):
    """Delete a test pack equation calculator question"""
    try:
        success = service.delete_question(question_id)
        if success:
            return {"message": f"Question with question_id {question_id} deleted successfully"}
        else:
            raise HTTPException(status_code=404, detail=f"Question with question_id {question_id} not found")
    except Exception as e:
        if "not found" in str(e).lower():
            raise HTTPException(status_code=404, detail=f"Question with question_id {question_id} not found")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/equation-calculator/search")
def search_equation_calculator_questions(
    q: str = Query(..., description="Search query"),
    limit: int = Query(10, ge=1, le=100, description="Number of results to return"),
    offset: int = Query(0, ge=0, description="Number of results to skip")
):
    """Search test pack equation calculator questions"""
    try:
        return service.search_questions(q, limit, offset)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/equation-calculator/all")
def get_equation_calculator_questions(
    test_id: Optional[int] = Query(None, description="Filter by test ID"),
    limit: int = Query(10, ge=1, le=100, description="Number of results to return"),
    offset: int = Query(0, ge=0, description="Number of results to skip")
):
    """Get test pack equation calculator questions"""
    try:
        if test_id:
            return service.get_questions_by_test(test_id, limit, offset)
        else:
            return service.get_all_questions(limit, offset)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))