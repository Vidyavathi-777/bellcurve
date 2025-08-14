from fastapi import APIRouter, HTTPException, Query, Depends
from typing import List, Optional
from app.services.equation_calculator_service import EquationCalculatorService
from app.models.pre_shsat_question import (
    EquationCalculatorQuestionCreate,
    EquationCalculatorQuestionUpdate,
    EquationCalculatorQuestionOut
)
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/questions/equation-calculator/create", response_model=EquationCalculatorQuestionOut)
async def create_equation_calculator_question(question: EquationCalculatorQuestionCreate):
    """Create a new equation calculator question"""
    try:
        service = EquationCalculatorService()
        return await service.create_question(question)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating equation calculator question: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal   server error")

@router.get("/questions/equation-calculator/get/{question_id}", response_model=EquationCalculatorQuestionOut)
async def get_equation_calculator_question(question_id: int):
    """Get an equation calculator question by ID"""
    try:
        service = EquationCalculatorService()
        question = await service.get_question(question_id)
        if not question:
            raise HTTPException(status_code=404, detail="Question not found")
        return question
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting equation calculator question {question_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.put("/questions/equation-calculator/update/{question_id}", response_model=EquationCalculatorQuestionOut)
async def update_equation_calculator_question(question_id: int, question: EquationCalculatorQuestionUpdate):
    """Update an equation calculator question"""
    try:
        service = EquationCalculatorService()
        updated_question = await service.update_question(question_id, question)
        if not updated_question:
            raise HTTPException(status_code=404, detail="Question not found")
        return updated_question
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating equation calculator question {question_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.delete("/questions/equation-calculator/delete/{question_id}")
async def delete_equation_calculator_question(question_id: int):
    """Delete an equation calculator question"""
    try:
        service = EquationCalculatorService()
        success = await service.delete_question(question_id)
        if not success:
            raise HTTPException(status_code=404, detail="Question not found")
        return {"message": "Question deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting equation calculator question {question_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/questions/equation-calculator/chapter/{chapter_number}", response_model=List[EquationCalculatorQuestionOut])
async def get_equation_calculator_questions_by_chapter(
    chapter_number: int,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0)
):
    """Get equation calculator questions by chapter number"""
    try:
        service = EquationCalculatorService()
        return await service.get_questions_by_chapter(chapter_number, limit, offset)
    except Exception as e:
        logger.error(f"Error getting equation calculator questions for chapter {chapter_number}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/questions/equation-calculator/topic/{topic_id}", response_model=List[EquationCalculatorQuestionOut])
async def get_equation_calculator_questions_by_topic(
    topic_id: int,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0)
):
    """Get equation calculator questions by topic ID"""
    try:
        service = EquationCalculatorService()
        return await service.get_questions_by_topic(topic_id, limit, offset)
    except Exception as e:
        logger.error(f"Error getting equation calculator questions for topic {topic_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/questions/equation-calculator/search", response_model=List[EquationCalculatorQuestionOut])
async def search_equation_calculator_questions(
    q: str = Query(..., description="Search term"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0)
):
    """Search equation calculator questions by question text"""
    try:
        service = EquationCalculatorService()
        return await service.search_questions(q, limit, offset)
    except Exception as e:
        logger.error(f"Error searching equation calculator questions: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/questions/equation-calculator", response_model=List[EquationCalculatorQuestionOut])
async def get_all_equation_calculator_questions(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    chapter_number: Optional[int] = Query(None),
    topic_id: Optional[int] = Query(None)
):
    """Get all equation calculator questions with optional filtering"""
    try:
        service = EquationCalculatorService()
        
        if chapter_number:
            return await service.get_questions_by_chapter(chapter_number, limit, offset)
        elif topic_id:
            return await service.get_questions_by_topic(topic_id, limit, offset)
        else:
            # For now, return empty list if no filters provided
            # In the future, we could add a method to get all questions
            return []
            
    except Exception as e:
        logger.error(f"Error getting equation calculator questions: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error") 