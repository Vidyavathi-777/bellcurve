from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime

class TestPackEquationCalculatorAnswer(BaseModel):
    """Represents a correct answer for a test pack equation calculator question"""
    answer: str = Field(..., description="The mathematical expression as a string")
    is_primary: bool = Field(default=False, description="Whether this is the primary answer")
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

    @validator('answer')
    def validate_answer_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("Answer cannot be empty")
        return v.strip()

class TestPackEquationCalculatorQuestionCreate(BaseModel):
    """Model for creating a test pack equation calculator question"""
    question: str = Field(..., description="The question prompt")
    correct_answers: List[TestPackEquationCalculatorAnswer] = Field(..., description="List of correct answers")
    test_id: Optional[int] = None
    question_number: Optional[int] = None
    page_number: Optional[int] = None
    question_image_url: Optional[str] = None
    is_active: bool = Field(default=True, description="Whether the question is active")
    subject: Optional[str] = None
    difficulty: Optional[int] = Field(default=3, ge=1, le=5, description="Difficulty level 1-5")
    question_type: Optional[int] = None
    question_category_id: Optional[int] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

    @validator('correct_answers')
    def validate_correct_answers(cls, v):
        if not v:
            raise ValueError("At least one correct answer is required")
        
        # Check if at least one answer is marked as primary
        primary_answers = [answer for answer in v if answer.is_primary]
        if not primary_answers:
            raise ValueError("At least one answer must be marked as primary")
        
        # Check for duplicate answers
        answers = [answer.answer.strip().lower() for answer in v]
        if len(answers) != len(set(answers)):
            raise ValueError("Duplicate answers are not allowed")
        
        return v

    @validator('question')
    def validate_question_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("Question cannot be empty")
        return v.strip()

class TestPackEquationCalculatorQuestionUpdate(BaseModel):
    """Model for updating a test pack equation calculator question"""
    question: Optional[str] = None
    correct_answers: Optional[List[TestPackEquationCalculatorAnswer]] = None
    question_image_url: Optional[str] = None
    is_active: Optional[bool] = None
    subject: Optional[str] = None
    difficulty: Optional[int] = Field(None, ge=1, le=5)
    question_category_id: Optional[int] = None
    last_edited_by: Optional[str] = None

    @validator('correct_answers')
    def validate_correct_answers(cls, v):
        if v is not None:
            if not v:
                raise ValueError("At least one correct answer is required")
            
            # Check if at least one answer is marked as primary
            primary_answers = [answer for answer in v if answer.is_primary]
            if not primary_answers:
                raise ValueError("At least one answer must be marked as primary")
            
            # Check for duplicate answers
            answers = [answer.answer.strip().lower() for answer in v]
            if len(answers) != len(set(answers)):
                raise ValueError("Duplicate answers are not allowed")
        
        return v

    @validator('question')
    def validate_question_not_empty(cls, v):
        if v is not None and (not v or not v.strip()):
            raise ValueError("Question cannot be empty")
        return v.strip() if v else v

class TestPackEquationCalculatorAnswerOut(BaseModel):
    """Output model for test pack equation calculator answers"""
    id: int
    question_id: int
    answer: str
    is_primary: bool
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class TestPackEquationCalculatorQuestionOut(BaseModel):
    """Output model for test pack equation calculator questions"""
    id: int
    question_id: Optional[int] = None  # This is the bigint field from the database
    question: str
    correct_answers: List[TestPackEquationCalculatorAnswerOut]
    test_id: Optional[int] = None
    question_number: Optional[int] = None
    page_number: Optional[int] = None
    question_image_url: Optional[str] = None
    is_active: bool
    subject: Optional[str] = None
    difficulty: Optional[int] = None
    question_type: Optional[int] = None
    question_category_id: Optional[int] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True