from pydantic import BaseModel, Field
from typing import List, Optional
from app.models.pre_shsat_question import QuestionType

class ChoiceCreate(BaseModel):
    label: str
    text: str
    is_correct: bool
    explanation: Optional[str] = None

class MCQuestionCreate(BaseModel):
    question: str
    correct_answer: str
    choices: List[ChoiceCreate]
    question_category: Optional[str] = Field(default='standard')
    question_type: QuestionType = Field(default=QuestionType.MC)

class BlankQuestionCreate(BaseModel):
    question: str
    correct_answer: Optional[str] = None
    question_type: QuestionType = Field(default=QuestionType.BLANK)

class RCQuestionCreate(BaseModel):
    passage: str
    questions: List[MCQuestionCreate]
    question_type: QuestionType = Field(default=QuestionType.RC)

class UnifiedQuestionCreate(BaseModel):
    question_type: QuestionType
    mc_question: Optional[MCQuestionCreate] = None
    blank_question: Optional[BlankQuestionCreate] = None
    rc_question: Optional[RCQuestionCreate] = None 