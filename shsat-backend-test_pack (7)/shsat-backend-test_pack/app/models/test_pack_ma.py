from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime

class TestPackMAChoice(BaseModel):
    choice_label: str
    choice_text: str
    is_correct: bool
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    choice_image_url: Optional[str] = None

class TestPackMAQuestionCreate(BaseModel):
    question: str
    choices: List[TestPackMAChoice]
    question_category: Optional[str] = Field(default='standard')
    test_id: Optional[int] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    difficulty: Optional[int] = Field(default=3, ge=1, le=5)
    subject: Optional[str] = None
    question_category_id: Optional[int] = None

    @classmethod
    def validate_choices(cls, v):
        if not v or len(v) < 3:
            raise ValueError('At least 3 choices are required')
        correct_choices = [choice for choice in v if choice.is_correct]
        if len(correct_choices) < 2:
            raise ValueError('At least 2 choices must be marked as correct')
        return v

class TestPackMAQuestionOut(BaseModel):
    question_id: int
    test_id: int
    question: str
    choices: List[TestPackMAChoice]
    question_category: Optional[str] = None
    question_type: Optional[int] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    difficulty: Optional[int] = None 