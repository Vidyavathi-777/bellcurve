from pydantic import BaseModel, Field, UUID4
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime

class QuizQuestion(BaseModel):
    id: int
    question: str
    options: List[str]
    correct_answer: str
    explanation: Optional[str] = None

class QuizAnswer(BaseModel):
    question_id: int
    selected_answer: str

class QuizAttemptCreate(BaseModel):
    user_id: UUID4
    answers: List[QuizAnswer]
    email: str  # Add email field for sending results

class QuizAttemptResponse(BaseModel):
    id: UUID
    user_id: UUID
    score: int
    completed: bool
    created_at: datetime
    updated_at: datetime

class QuizState(BaseModel):
    user_id: UUID4
    current_question: int
    answers: List[QuizAnswer]
    completed: bool = False

class QuizSubmission(BaseModel):
    name: str
    email: str
    answers: List[QuizAnswer]

class QuizResult(BaseModel):
    score: int
    total_questions: int
    percentage: float
    answers: List[Dict[str, Any]] 