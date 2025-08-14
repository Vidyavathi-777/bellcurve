from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class SubTopicBase(BaseModel):
    topic_id: int
    title: str

class SubTopicCreate(SubTopicBase):
    pass

class SubTopicUpdate(BaseModel):
    topic_id: Optional[int] = None
    title: Optional[str] = None

class SubTopicOut(SubTopicBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True 