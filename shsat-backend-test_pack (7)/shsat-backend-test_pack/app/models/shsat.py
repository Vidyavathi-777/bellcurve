from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from uuid import UUID

# Chapter Schemas
class ChapterBase(BaseModel):
    chapter_number: int
    title: str
    subject: Optional[str] = None
    start_page: Optional[int] = None
    end_page: Optional[int] = None
    has_practice: Optional[bool] = False
    chapter_slug: Optional[str] = None

class ChapterCreate(ChapterBase):
    pass

class ChapterUpdate(ChapterBase):
    chapter_number: Optional[int] = None
    title: Optional[str] = None
    subject: Optional[str] = None
    start_page: Optional[int] = None
    end_page: Optional[int] = None
    has_practice: Optional[bool] = None
    chapter_slug: Optional[str] = None

class ChapterResponse(ChapterBase):
    id: int

    class Config:
        from_attributes = True

# Section Schemas
class SectionBase(BaseModel):
    chapter_id: UUID
    title: str
    description: Optional[str] = None
    order: int
    status: Optional[str] = "active"

class SectionCreate(SectionBase):
    pass

class SectionUpdate(SectionBase):
    title: Optional[str] = None
    order: Optional[int] = None
    chapter_id: Optional[UUID] = None

class SectionResponse(SectionBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Lesson Schemas
class LessonBase(BaseModel):
    section_id: UUID
    title: str
    content: str
    order: int
    status: Optional[str] = "active"

class LessonCreate(LessonBase):
    pass

class LessonUpdate(LessonBase):
    title: Optional[str] = None
    content: Optional[str] = None
    order: Optional[int] = None
    section_id: Optional[UUID] = None

class LessonResponse(LessonBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Example Schemas
class ExampleBase(BaseModel):
    section_id: UUID
    title: str
    problem: str
    solution: str
    explanation: str
    order: int
    status: Optional[str] = "active"

class ExampleCreate(ExampleBase):
    pass

class ExampleUpdate(ExampleBase):
    title: Optional[str] = None
    problem: Optional[str] = None
    solution: Optional[str] = None
    explanation: Optional[str] = None
    order: Optional[int] = None
    section_id: Optional[UUID] = None

class ExampleResponse(ExampleBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Practice Item Schemas
class PracticeItemBase(BaseModel):
    section_id: UUID
    problem: str
    solution: str
    explanation: str
    difficulty: str
    order: int
    status: Optional[str] = "active"

class PracticeItemCreate(PracticeItemBase):
    pass

class PracticeItemUpdate(PracticeItemBase):
    problem: Optional[str] = None
    solution: Optional[str] = None
    explanation: Optional[str] = None
    difficulty: Optional[str] = None
    order: Optional[int] = None
    section_id: Optional[UUID] = None

class PracticeItemResponse(PracticeItemBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Drill Item Schemas
class DrillItemBase(BaseModel):
    section_id: UUID
    problem: str
    solution: str
    explanation: str
    difficulty: str
    order: int
    status: Optional[str] = "active"

class DrillItemCreate(DrillItemBase):
    pass

class DrillItemUpdate(DrillItemBase):
    problem: Optional[str] = None
    solution: Optional[str] = None
    explanation: Optional[str] = None
    difficulty: Optional[str] = None
    order: Optional[int] = None
    section_id: Optional[UUID] = None

class DrillItemResponse(DrillItemBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True 