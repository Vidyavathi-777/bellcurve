from pydantic import BaseModel, UUID4
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from uuid import UUID
from pydantic import validator

# Category Schemas
class CategoryBase(BaseModel):
    test_type_id: Optional[int] = None
    parent_id: Optional[int] = None
    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    lft: Optional[int] = None
    rgt: Optional[int] = None
    display_order: Optional[int] = None
    status: Optional[int] = None
    level: Optional[int] = None
    root_id: Optional[int] = None

class CategoryResponse(CategoryBase):
    id: int
    # Assuming categories don't have updated_at in schema based on DDL

# Question Type Schemas
class QuestionTypeBase(BaseModel):
    test_type_id: Optional[int] = None
    acronym: Optional[str] = None
    name: Optional[str] = None
    type: Optional[str] = None
    test_section_id: Optional[int] = None

class QuestionTypeResponse(QuestionTypeBase):
    id: int

# Question Schemas
class QuestionBase(BaseModel):
    type_id: Optional[int] = None
    category_id: Optional[int] = None
    question_id: Optional[int] = None # Corresponds to bigint in DB, using int for schema
    test_type_id: Optional[int] = None # Corresponds to bigint in DB, using int for schema
    test_label: Optional[str] = None
    difficulty: Optional[int] = None # Corresponds to bigint in DB, using int for schema
    workbook: Optional[str] = None
    question: Optional[str] = None
    explanation: Optional[str] = None
    video_url: Optional[str] = None
    asset_filename: Optional[str] = None
    asset_description: Optional[str] = None
    custom_passage: Optional[str] = None
    has_multiple_correct: Optional[bool] = False

class QuestionResponse(QuestionBase):
    id: UUID4
    updated_at: Optional[datetime] = None

# Practice Pack Schemas
class PracticePackBase(BaseModel):
    question_id: UUID4
    pack_name: str
    pack_position: Optional[int] = None
    status: Optional[str] = None

class PracticePackResponse(PracticePackBase):
    id: UUID4
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

# Error Label Schemas
class ErrorLabelBase(BaseModel):
    question_id: int
    error_type_id: int
    display_order: int
    label_text: Optional[str] = None
    explanation: Optional[str] = None
    status: Optional[str] = None

class ErrorLabelResponse(ErrorLabelBase):
    id: UUID4
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

# Answer Choice Schemas
class AnswerChoiceBase(BaseModel):
    question_id: Optional[int] = None # Corresponds to bigint in DB, using int for schema
    display_order: Optional[int] = None # Corresponds to bigint in DB, using int for schema
    answer_text: Optional[str] = None
    answer_explanation: Optional[str] = None
    is_correct: Optional[str] = None # Based on DB type TEXT
    choice_label: Optional[str] = None

class AnswerChoiceResponse(AnswerChoiceBase):
    id: UUID4
    updated_at: Optional[datetime] = None

# Passage Schemas
class PassageBase(BaseModel):
    passage: str
    topic_id: Optional[int] = None
    sub_topic_id: Optional[int] = None
    image_url: Optional[str] = None
    start_page: Optional[int] = None
    end_page: Optional[int] = None

class PassageCreate(PassageBase):
    pass

class PassageUpdate(BaseModel):
    passage: Optional[str] = None
    topic_id: Optional[int] = None
    sub_topic_id: Optional[int] = None
    image_url: Optional[str] = None
    start_page: Optional[int] = None
    end_page: Optional[int] = None

class PassageResponse(PassageBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    question_count: Optional[int] = None
    topic_title: Optional[str] = None
    sub_topic_title: Optional[str] = None

# Bulk Question Creation Schema
class BulkQuestionCreate(BaseModel):
    question_types: dict # {
                        #   "MC_STANDARD": 2,
                        #   "MC_DRAG_DROP": 1,
                        #   "MA": 1,
                        #   "BLANK_PLACEHOLDER": 1,
                        #   "BLANK_FILL_BOX": 1,
                        #   "DND_TWO_BUCKETS_SINGLE": 1,
                        #   "DND_TWO_BUCKETS_MULTI": 1,
                        #   "DND_ONE_BUCKET_MULTI": 1
                        # }
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

    @validator('question_types')
    def validate_question_types(cls, v):
        valid_types = {
            "MC_STANDARD": {"db_type": "MC", "category": "standard"},
            "MC_DRAG_DROP": {"db_type": "MC", "category": "drag_drop"},
            "MA": {"db_type": "MA", "category": None},
            "BLANK_PLACEHOLDER": {"db_type": "BLANK", "category": "placeholder"},
            "BLANK_FILL_BOX": {"db_type": "BLANK", "category": "fill_box"},
            "DND_TWO_BUCKETS_SINGLE": {"db_type": "DND", "category": "two_buckets_single"},
            "DND_TWO_BUCKETS_MULTI": {"db_type": "DND", "category": "two_buckets_multi"},
            "DND_ONE_BUCKET_MULTI": {"db_type": "DND", "category": "one_bucket_multi"}
        }
        for qtype in v.keys():
            if qtype not in valid_types:
                raise ValueError(f"Invalid question type: {qtype}")
            if not isinstance(v[qtype], int) or v[qtype] < 0:
                raise ValueError(f"Question count must be a non-negative integer for type: {qtype}")
        return v

# Image Management Schema
class PassageImageUpdate(BaseModel):
    image_url: str

# Choice Schemas
class ChoiceBase(BaseModel):
    question_id: int
    choice_label: str
    choice_text: str
    is_correct: bool
    explanation: Optional[str] = None
    choice_image_url: Optional[str] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

# DND Schemas
class DnDChoiceBase(BaseModel):
    question_id: int
    label: str
    choice_order: Optional[int] = 0
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class DnDBucketBase(BaseModel):
    question_id: int
    label: str
    bucket_order: Optional[int] = 0
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class DnDAssignmentBase(BaseModel):
    question_id: int
    choice_id: int
    bucket_id: int
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class ShsatTestBase(BaseModel):
    name: str
    test_description: Optional[str] = None
    default_test_text: Optional[str] = None
    root_test_id: Optional[int] = None

class ShsatTestResponse(ShsatTestBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class TestPackQuestionBase(BaseModel):
    question_id: int
    question: str
    passage_id: Optional[int] = None
    custom_passage: Optional[str] = None
    question_number: Optional[int] = None
    page_number: Optional[int] = None
    difficulty: Optional[int] = None
    question_category: Optional[str] = None
    choices: Optional[Dict[str, Any]] = None
    correct_answer: Optional[str] = None
    answer: Optional[str] = None
    selection_mode: str = "single"
    min_selections: Optional[int] = None
    max_selections: Optional[int] = None
    row_labels: Optional[List[Any]] = None
    column_labels: Optional[List[Any]] = None
    row_order: Optional[List[Any]] = None
    column_order: Optional[List[Any]] = None
    tick_interval: Optional[float] = None
    numberline_min: Optional[int] = None
    numberline_max: Optional[int] = None
    ray_correct_type: Optional[str] = None
    ray_correct_position: Optional[float] = None
    graph_type: Optional[str] = None
    x_min: Optional[int] = None
    x_max: Optional[int] = None
    y_min: Optional[int] = None
    y_max: Optional[int] = None
    max_selectable_points: Optional[int] = None
    graph_instruction: Optional[str] = None
    show_axes: Optional[bool] = True
    show_labels: Optional[bool] = True
    snap_to_grid: Optional[bool] = True
    media: Optional[Dict[str, Any]] = None
    video_url: Optional[str] = None
    asset_description: Optional[str] = None
    asset_filename: Optional[str] = None
    group_id: Optional[int] = None
    test_pack_id: Optional[UUID] = None
    review_comment: Optional[str] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    practice_paper_id: Optional[int] = None
    question_order: Optional[int] = None
    question_category_id: Optional[int] = None
    question_type: Optional[int] = None
    test_id: Optional[int] = None
    question_type_acronym: Optional[str] = None
    question_type_name: Optional[str] = None
    is_active: Optional[bool] = True

class TestPackQuestionResponse(TestPackQuestionBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

# Clone Test Request Schema
class CloneTestRequest(BaseModel):
    source_test_id: int

class CloneTestResponse(BaseModel):
    new_test_id: int
    test_name: str
    questions_copied: int
    message: str
    questions: Optional[List[Any]] = None

class TestPackAnswerChoiceResponse(BaseModel):
    id: UUID4
    question_id: Optional[int] = None
    display_order: Optional[int] = None
    answer_text: Optional[str] = None
    answer_explanation: Optional[str] = None
    is_correct: Optional[bool] = None
    choice_label: Optional[str] = None
    choice_image_url: Optional[str] = None
    choice_category_tags: Optional[Union[List[str], Dict[str, Any]]] = None
    choice_category_tag_rationale: Optional[str] = None
    skill_gap: Optional[str] = None
    teaching_action: Optional[str] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class ToggleQuestionActiveRequest(BaseModel):
    test_id: int
    is_active: bool 