from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime

class TestPackMCChoice(BaseModel):
    letter: str
    value: Dict[str, Any] = Field(
        ...,
        description="Choice value containing text, is_correct, and optional explanation"
    )
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

class TestPackMCQuestionCreate(BaseModel):
    question: str
    choices: List[TestPackMCChoice]
    question_category: Optional[str] = Field(default='standard')
    test_id: Optional[int] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    difficulty: Optional[int] = Field(default=3, ge=1, le=5)
    subject: Optional[str] = None  # now optional
    question_category_id: Optional[int] = None  # now optional

    @classmethod
    def validate_choices(cls, v):
        if not v or len(v) < 2:
            raise ValueError('At least 2 choices are required')
        letters = [choice.letter for choice in v]
        if len(set(letters)) != len(letters):
            raise ValueError('Choice letters must be unique')
        correct_choices = [choice for choice in v if choice.value.get('is_correct')]
        if len(correct_choices) != 1:
            raise ValueError('Exactly one choice must be marked as correct')
        for choice in v:
            if not choice.value.get('text'):
                raise ValueError(f'Choice {choice.letter} must have text')
        return v

class TestPackMCQuestionOut(BaseModel):
    question_id: int
    test_id: int
    question: str
    choices: List[TestPackMCChoice]
    question_category: Optional[str] = None
    question_type: Optional[int] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    difficulty: Optional[int] = None 