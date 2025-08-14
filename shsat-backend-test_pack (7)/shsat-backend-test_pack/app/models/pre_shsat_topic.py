from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class TopicBase(BaseModel):
    chapter_number: int
    title: str

class TopicCreate(TopicBase):
    pass

class TopicUpdate(BaseModel):
    chapter_number: Optional[int] = None
    title: Optional[str] = None

class TopicOut(TopicBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True 