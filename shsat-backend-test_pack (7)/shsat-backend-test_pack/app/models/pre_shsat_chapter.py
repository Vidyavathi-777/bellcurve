from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class ChapterBase(BaseModel):
    chapter_number: int
    subject: Optional[str] = None
    title: str
    start_page: Optional[int] = None
    end_page: Optional[int] = None
    has_practice: Optional[bool] = False

class ChapterCreate(ChapterBase):
    pass

class ChapterUpdate(BaseModel):
    subject: Optional[str] = None
    title: Optional[str] = None
    start_page: Optional[int] = None
    end_page: Optional[int] = None
    has_practice: Optional[bool] = None

class ChapterOut(ChapterBase):
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None 