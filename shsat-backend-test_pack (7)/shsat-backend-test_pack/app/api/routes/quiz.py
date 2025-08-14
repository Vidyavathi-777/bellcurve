from fastapi import APIRouter, HTTPException
from typing import List, Optional
from uuid import UUID
from app.models.quiz import (
    QuizQuestion,
    QuizAnswer,
    QuizAttemptCreate,
    QuizResult,
    QuizState,
    QuizSubmission
)
from app.services.quiz_service import QuizService, calculate_score
from app.services.email_service import send_quiz_results_email

router = APIRouter()

@router.get("/questions", response_model=List[QuizQuestion])
async def get_questions():
    """Get all quiz questions"""
    return await QuizService.get_questions()

@router.post("/save-state")
async def save_quiz_state(state: QuizState):
    """Save the current state of a quiz attempt"""
    await QuizService.save_quiz_state(state.user_id, state.dict())
    return {"message": "Quiz state saved successfully"}

@router.get("/resume/{user_id}", response_model=Optional[QuizState])
async def get_quiz_state(user_id: UUID):
    """Get the saved state of a quiz attempt"""
    state = await QuizService.get_quiz_state(user_id)
    return state

@router.post("/submit", response_model=QuizResult)
async def submit_quiz(submission: QuizSubmission):
    try:
        # Calculate quiz results
        result = await calculate_score(submission)
        
        # Send email with results
        await send_quiz_results_email(
            email=submission.email,
            name=submission.name,
            result=result.dict()
        )
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 