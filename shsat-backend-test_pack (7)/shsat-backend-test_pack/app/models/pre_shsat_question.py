from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum
from pydantic import validator, root_validator, model_validator

class QuestionType(str, Enum):
    PRACTICE = "practice"
    DRILL = "drill"
    EXAMPLE = "example"
    STRATEGY = "strategy"
    RESP = "RESP"
    MC = "MC"
    TF = "TF"
    BLANK = "BLANK"
    GI = "GI"
    RC = "RC"
    REA = "REA"
    REB = "REB"
    MA = "MA"
    DND = "DND"
    TABLE_GRID = "TABLE_GRID"
    GRAPH_SELECTOR = "GRAPH_SELECTOR"
    EQUATION_CALCULATOR = "EQUATION_CALCULATOR"

class QuestionBase(BaseModel):
    chapter_number: Optional[int] = None
    topic_id: Optional[int] = None
    sub_topic_id: Optional[int] = None
    question_type: Optional[QuestionType] = None
    question: Optional[str] = None
    answer: Optional[str] = None
    correct_answer: Optional[str] = None
    explanation: Optional[str] = None
    page_number: Optional[int] = None
    question_number: Optional[int] = None
    media: Optional[Dict[str, Any]] = None
    question_category: Optional[str] = None
    passage_id: Optional[int] = None
    choices: Optional[Dict[str, Any]] = None

class QuestionCreate(QuestionBase):
    question: str
    question_type: QuestionType
    correct_answer: str

class QuestionUpdate(BaseModel):
    chapter_number: Optional[int] = None
    topic_id: Optional[int] = None
    sub_topic_id: Optional[int] = None
    question_type: Optional[QuestionType] = None
    question: Optional[str] = None
    answer: Optional[str] = None
    correct_answer: Optional[str] = None
    explanation: Optional[str] = None
    page_number: Optional[int] = None
    question_number: Optional[int] = None
    media: Optional[Dict[str, Any]] = None
    question_category: Optional[str] = None
    passage_id: Optional[int] = None
    choices: Optional[Dict[str, Any]] = None
    question_image_url: Optional[str] = None
    last_edited_by: Optional[str] = None
    updated_at: Optional[str] = None

class QuestionOut(QuestionBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    topic_title: Optional[str] = None
    sub_topic_title: Optional[str] = None

    class Config:
        from_attributes = True

# Equation Calculator Models
class EquationCalculatorAnswer(BaseModel):
    """Represents a correct answer for an equation calculator question"""
    answer: str = Field(..., description="The mathematical expression as a string")
    is_primary: bool = Field(default=False, description="Whether this is the primary answer")
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

    @validator('answer')
    def validate_answer_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("Answer cannot be empty")
        return v.strip()

class EquationCalculatorQuestionCreate(BaseModel):
    """Model for creating an equation calculator question"""
    question: str = Field(..., description="The question prompt")
    correct_answers: List[EquationCalculatorAnswer] = Field(..., description="List of correct answers")
    explanation: Optional[str] = None
    question_type: str = Field(default="EQUATION_CALCULATOR")
    question_category: str = Field(default="equation_calculator")
    chapter_number: Optional[int] = None
    topic_id: Optional[int] = None
    sub_topic_id: Optional[int] = None
    page_number: Optional[int] = None
    question_number: Optional[int] = None
    question_image_url: Optional[str] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

    @validator('correct_answers')
    def validate_correct_answers(cls, v):
        if not v:
            raise ValueError("At least one correct answer must be provided")
        if len(v) > 10:
            raise ValueError("Maximum 10 correct answers allowed")
        
        # Ensure at least one primary answer
        primary_answers = [ans for ans in v if ans.is_primary]
        if not primary_answers:
            # Set the first answer as primary if none is set
            v[0].is_primary = True
        
        return v

    @validator('question')
    def validate_question_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("Question cannot be empty")
        return v.strip()

class EquationCalculatorQuestionUpdate(BaseModel):
    """Model for updating an equation calculator question"""
    question: Optional[str] = None
    correct_answers: Optional[List[EquationCalculatorAnswer]] = None
    explanation: Optional[str] = None
    question_image_url: Optional[str] = None
    last_edited_by: Optional[str] = None

    @validator('correct_answers')
    def validate_correct_answers(cls, v):
        if v is not None:
            if not v:
                raise ValueError("At least one correct answer must be provided")
            if len(v) > 10:
                raise ValueError("Maximum 10 correct answers allowed")
            
            # Ensure at least one primary answer
            primary_answers = [ans for ans in v if ans.is_primary]
            if not primary_answers:
                # Set the first answer as primary if none is set
                v[0].is_primary = True
        
        return v

    @validator('question')
    def validate_question_not_empty(cls, v):
        if v is not None:
            if not v or not v.strip():
                raise ValueError("Question cannot be empty")
            return v.strip()
        return v

class EquationCalculatorAnswerOut(BaseModel):
    """Output model for equation calculator answers"""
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

class EquationCalculatorQuestionOut(BaseModel):
    """Output model for equation calculator questions"""
    id: int
    question: str
    correct_answers: List[EquationCalculatorAnswerOut]
    explanation: Optional[str] = None
    question_type: str
    question_category: str
    chapter_number: Optional[int] = None
    topic_id: Optional[int] = None
    sub_topic_id: Optional[int] = None
    page_number: Optional[int] = None
    question_number: Optional[int] = None
    question_image_url: Optional[str] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    topic_title: Optional[str] = None
    sub_topic_title: Optional[str] = None

    class Config:
        from_attributes = True

class ChoiceUpdate(BaseModel):
    choice_label: str
    choice_text: Optional[str] = None
    is_correct: Optional[bool] = None
    explanation: Optional[str] = None
    choice_image_url: Optional[str] = None
    last_edited_by: Optional[str] = None

class ChoiceUpdateRequest(BaseModel):
    choices: List[ChoiceUpdate]
    deleted_choice_labels: Optional[List[str]] = None
    question_category: Optional[str] = None
    last_edited_by: Optional[str] = None

class ChoiceOut(BaseModel):
    id: int
    question_id: int
    choice_label: str
    choice_text: str
    is_correct: bool
    explanation: Optional[str] = None
    choice_image_url: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class MCChoice(BaseModel):
    letter: str
    value: Dict[str, Any] = Field(
        ...,
        description="Choice value containing text, is_correct, and optional explanation"
    )
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

class MCQuestionCreate(BaseModel):
    question: str
    choices: List[MCChoice]
    explanation: Optional[str] = None
    question_category: Optional[str] = Field(default='standard')
    chapter_number: Optional[int] = None
    chapter_title: Optional[str] = None
    topic_id: Optional[int] = None
    topic_title: Optional[str] = None
    subtopic_id: Optional[int] = None
    subtopic_title: Optional[str] = None
    page_number: Optional[int] = None
    question_number: Optional[int] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

    @validator('choices')
    def validate_choices(cls, v):
        if not v or len(v) < 2:
            raise ValueError('At least 2 choices are required')
        
        # Check for unique letters
        letters = [choice.letter for choice in v]
        if len(set(letters)) != len(letters):
            raise ValueError('Choice letters must be unique')
        
        # Check for exactly one correct choice
        correct_choices = [choice for choice in v if choice.value.get('is_correct')]
        if len(correct_choices) != 1:
            raise ValueError('Exactly one choice must be marked as correct')
        
        # Validate each choice has required fields
        for choice in v:
            if not choice.value.get('text'):
                raise ValueError(f'Choice {choice.letter} must have text')
        
        return v 

# DnD Models
class DnDBucketCreate(BaseModel):
    label: str
    bucket_order: Optional[int] = 0
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

class DnDChoiceCreate(BaseModel):
    label: str
    choice_order: Optional[int] = 0
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

class DnDAssignmentCreate(BaseModel):
    choice_id: int
    bucket_id: int
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

class DnDQuestionCreate(BaseModel):
    question: str
    buckets: List[DnDBucketCreate]
    choices: List[DnDChoiceCreate]
    assignments: List[DnDAssignmentCreate]
    explanation: Optional[str] = None
    question_type: QuestionType = Field(default=QuestionType.DND)
    question_category: str = Field(default="two_buckets_single")
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

    @model_validator(mode='after')
    def validate_buckets_and_assignments(cls, values):
        buckets = values.buckets
        category = values.question_category
        if category == 'one_bucket_multi':
            if len(buckets) != 1:
                raise ValueError('Must have exactly 1 bucket for one_bucket_multi')
        elif category in ['two_buckets_single', 'two_buckets_multi']:
            if len(buckets) != 2:
                raise ValueError('Must have exactly 2 buckets for two bucket DnD')
        # Validate choices
        choices = values.choices
        if not choices or len(choices) < 2:
            raise ValueError('Must have at least 2 choices')
        # Validate assignments
        assignments = values.assignments
        if buckets is not None and assignments is not None:
            num_buckets = len(buckets)
            bucket_orders = {i for i in range(num_buckets)}
            assigned_bucket_ids = [a.bucket_id for a in assignments]
            for bucket_idx in bucket_orders:
                if assigned_bucket_ids.count(bucket_idx) < 1:
                    raise ValueError('Each bucket must have at least one assignment')
        return values

class BlankQuestionCreate(BaseModel):
    question: str
    correct_answer: str
    explanation: Optional[str] = None
    question_type: QuestionType = Field(default=QuestionType.BLANK)

class RCQuestionCreate(BaseModel):
    passage: str
    questions: List[MCQuestionCreate]
    question_type: QuestionType = Field(default=QuestionType.RC)

# Ray Selector Models
class RaySelectorType(str, Enum):
    CLOSED_LEFT = "closed_left"
    OPEN_LEFT = "open_left"
    OPEN_RIGHT = "open_right"
    CLOSED_RIGHT = "closed_right"

class RaySelectorQuestionCreate(BaseModel):
    question: str
    numberline_min: int
    numberline_max: int
    tick_interval: float
    ray_correct_type: RaySelectorType
    ray_correct_position: float
    explanation: Optional[str] = None
    question_type: str = Field(default="RAY_SELECTOR")
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

    @validator('numberline_min')
    def min_less_than_max(cls, v, values):
        max_val = values.get('numberline_max')
        if max_val is not None and v >= max_val:
            raise ValueError('numberline_min must be less than numberline_max')
        return v

    @validator('tick_interval')
    def tick_interval_positive(cls, v):
        if v <= 0:
            raise ValueError('tick_interval must be positive')
        return v

    @validator('ray_correct_position')
    def position_within_bounds(cls, v, values):
        min_val = values.get('numberline_min')
        max_val = values.get('numberline_max')
        if min_val is not None and max_val is not None:
            if not (min_val <= v <= max_val):
                raise ValueError('ray_correct_position must be within numberline bounds')
        return v

    @validator('ray_correct_type')
    def valid_ray_type(cls, v):
        valid_types = {t.value for t in RaySelectorType}
        if v not in valid_types:
            raise ValueError(f'ray_correct_type must be one of {valid_types}')
        return v

# Update UnifiedQuestionCreate to include Ray Selector
class UnifiedQuestionCreate(BaseModel):
    question_type: QuestionType
    mc_question: Optional[MCQuestionCreate] = None
    blank_question: Optional[BlankQuestionCreate] = None
    rc_question: Optional[RCQuestionCreate] = None
    dnd_question: Optional[DnDQuestionCreate] = None
    ray_selector_question: Optional[RaySelectorQuestionCreate] = None
    graph_selector_question: Optional["GraphSelectorQuestionCreate"] = None
    equation_calculator_question: Optional[EquationCalculatorQuestionCreate] = None

# Table Grid (Single-Select) Models
class TableGridAnswer(BaseModel):
    row_index: int
    column_index: int
    is_correct: bool
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    updated_at: Optional[datetime] = None

class TableGridQuestionCreate(BaseModel):
    question: str
    selection_mode: str = Field(default="single")
    row_labels: List[str]
    column_labels: List[str]
    row_order: Optional[List[int]] = None
    column_order: Optional[List[int]] = None
    first_column_header: Optional[str] = None
    answers: List[TableGridAnswer]
    created_by: str
    last_edited_by: str

    @validator('row_labels')
    def validate_row_labels(cls, v):
        if not v or len(v) < 1:
            raise ValueError('At least one row label is required')
        if len(set(v)) != len(v):
            raise ValueError('Row labels must be unique')
        if any(label.strip() == '' for label in v):
            raise ValueError('Row labels cannot be blank')
        return v

    @validator('column_labels')
    def validate_column_labels(cls, v):
        if not v or len(v) < 2:
            raise ValueError('At least two column labels are required')
        if len(set(v)) != len(v):
            raise ValueError('Column labels must be unique')
        if any(label.strip() == '' for label in v):
            raise ValueError('Column labels cannot be blank')
        return v

    @validator('answers')
    def validate_answers(cls, v, values):
        row_labels = values.get('row_labels', [])
        selection_mode = values.get('selection_mode', 'single')
        if not row_labels:
            return v
        correct_per_row = {i: 0 for i in range(len(row_labels))}
        for ans in v:
            if ans.is_correct:
                correct_per_row[ans.row_index] += 1
        if selection_mode == 'single':
            for row_idx, count in correct_per_row.items():
                if count != 1:
                    raise ValueError(f'Row {row_idx+1} must have exactly one correct answer (found {count})')
        else:  # multi-select mode
            for row_idx, count in correct_per_row.items():
                if count == 0:
                    raise ValueError(f'Row {row_idx+1} must have at least one correct answer')
        return v

    @validator('selection_mode')
    def validate_selection_mode(cls, v):
        # Try common database values that might be accepted
        allowed_values = ['single', 'multiple', 'radio', 'checkbox']
        if v not in allowed_values:
            raise ValueError(f'selection_mode must be one of {allowed_values}')
        return v

class TableGridQuestionUpdate(BaseModel):
    question: str
    selection_mode: str = Field(default="single")
    row_labels: List[str]
    column_labels: List[str]
    row_order: Optional[List[int]] = None
    column_order: Optional[List[int]] = None
    first_column_header: Optional[str] = None
    answers: List[TableGridAnswer]
    last_edited_by: str

    @validator('row_labels')
    def validate_row_labels(cls, v):
        if not v or len(v) < 1:
            raise ValueError('At least one row label is required')
        if len(set(v)) != len(v):
            raise ValueError('Row labels must be unique')
        if any(label.strip() == '' for label in v):
            raise ValueError('Row labels cannot be blank')
        return v

    @validator('column_labels')
    def validate_column_labels(cls, v):
        if not v or len(v) < 2:
            raise ValueError('At least two column labels are required')
        if len(set(v)) != len(v):
            raise ValueError('Column labels must be unique')
        if any(label.strip() == '' for label in v):
            raise ValueError('Column labels cannot be blank')
        return v

    @validator('answers')
    def validate_answers(cls, v, values):
        row_labels = values.get('row_labels', [])
        selection_mode = values.get('selection_mode', 'single')
        if not row_labels:
            return v
        correct_per_row = {i: 0 for i in range(len(row_labels))}
        for ans in v:
            if ans.is_correct:
                correct_per_row[ans.row_index] += 1
        if selection_mode == 'single':
            for row_idx, count in correct_per_row.items():
                if count != 1:
                    raise ValueError(f'Row {row_idx+1} must have exactly one correct answer (found {count})')
        else:  # multi-select mode
            for row_idx, count in correct_per_row.items():
                if count == 0:
                    raise ValueError(f'Row {row_idx+1} must have at least one correct answer')
        return v

    @validator('selection_mode')
    def validate_selection_mode(cls, v):
        # Try common database values that might be accepted
        allowed_values = ['single', 'multiple', 'radio', 'checkbox']
        if v not in allowed_values:
            raise ValueError(f'selection_mode must be one of {allowed_values}')
        return v

class TableGridQuestionOut(BaseModel):
    id: int
    question: str
    selection_mode: str
    row_labels: List[str]
    column_labels: List[str]
    row_order: Optional[List[int]]
    column_order: Optional[List[int]]
    first_column_header: Optional[str] = None
    answer_matrix: List[TableGridAnswer]
    created_by: str
    last_edited_by: str
    updated_at: Optional[datetime]
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    topic_title: Optional[str] = None
    sub_topic_title: Optional[str] = None

    class Config:
        from_attributes = True

# Graph Selector Models
class GraphSelectorPoint(BaseModel):
    x: float
    y: float
    is_correct: bool
    point_label: Optional[str] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

    @validator('x', 'y')
    def validate_coordinate(cls, v):
        if not isinstance(v, (int, float)):
            raise ValueError('Coordinates must be numeric')
        # Allow reasonable coordinate range
        if abs(v) > 1000:
            raise ValueError('Coordinates must be between -1000 and 1000')
        return v

class GraphSelectorQuestionCreate(BaseModel):
    question: str
    x_min: int
    x_max: int
    y_min: int
    y_max: int
    max_selectable_points: Optional[int] = None
    graph_instruction: Optional[str] = None
    graph_type: str = Field(default="cartesian")
    show_axes: bool = Field(default=True)
    show_labels: bool = Field(default=True)
    snap_to_grid: bool = Field(default=True)
    grid_interval: Optional[float] = Field(default=1.0)
    x_axis_label: Optional[str] = None
    y_axis_label: Optional[str] = None
    points: List[GraphSelectorPoint]
    explanation: Optional[str] = None
    question_type: str = Field(default="GRAPH_SELECTOR")
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

    @validator('x_min')
    def min_x_less_than_max_x(cls, v, values):
        x_max = values.get('x_max')
        if x_max is not None and v >= x_max:
            raise ValueError('x_min must be less than x_max')
        return v

    @validator('y_min')
    def min_y_less_than_max_y(cls, v, values):
        y_max = values.get('y_max')
        if y_max is not None and v >= y_max:
            raise ValueError('y_min must be less than y_max')
        return v

    @validator('grid_interval')
    def grid_interval_positive(cls, v):
        if v is not None and v <= 0:
            raise ValueError('grid_interval must be positive')
        return v

    @validator('max_selectable_points')
    def max_selectable_points_positive(cls, v):
        if v is not None and v < 1:
            raise ValueError('max_selectable_points must be at least 1')
        return v

    @validator('points')
    def validate_points(cls, v, values):
        if not v or len(v) < 1:
            raise ValueError('At least one point is required')
        
        # Check for correct answers
        correct_points = [p for p in v if p.is_correct]
        if len(correct_points) < 1:
            raise ValueError('At least one point must be marked as correct')
        
        # Check for duplicate coordinates
        coords = [(p.x, p.y) for p in v]
        if len(coords) != len(set(coords)):
            raise ValueError('Points cannot have duplicate coordinates')
        
        # Validate points are within bounds
        x_min = values.get('x_min')
        x_max = values.get('x_max')
        y_min = values.get('y_min')
        y_max = values.get('y_max')
        
        if all(val is not None for val in [x_min, x_max, y_min, y_max]):
            for point in v:
                if not (x_min <= point.x <= x_max):
                    raise ValueError(f'Point ({point.x}, {point.y}) x-coordinate is outside bounds [{x_min}, {x_max}]')
                if not (y_min <= point.y <= y_max):
                    raise ValueError(f'Point ({point.x}, {point.y}) y-coordinate is outside bounds [{y_min}, {y_max}]')
        
        return v

    @validator('graph_type')
    def validate_graph_type(cls, v):
        allowed_types = ['cartesian']  # Can extend later if needed
        if v not in allowed_types:
            raise ValueError(f'graph_type must be one of {allowed_types}')
        return v

class GraphSelectorQuestionUpdate(BaseModel):
    question: str
    x_min: int
    x_max: int
    y_min: int
    y_max: int
    max_selectable_points: Optional[int] = None
    graph_instruction: Optional[str] = None
    graph_type: str = Field(default="cartesian")
    show_axes: bool = Field(default=True)
    show_labels: bool = Field(default=True)
    snap_to_grid: bool = Field(default=True)
    grid_interval: Optional[float] = Field(default=1.0)
    x_axis_label: Optional[str] = None
    y_axis_label: Optional[str] = None
    points: List[GraphSelectorPoint]
    explanation: Optional[str] = None
    last_edited_by: Optional[str] = None

    @validator('x_min')
    def min_x_less_than_max_x(cls, v, values):
        x_max = values.get('x_max')
        if x_max is not None and v >= x_max:
            raise ValueError('x_min must be less than x_max')
        return v

    @validator('y_min')
    def min_y_less_than_max_y(cls, v, values):
        y_max = values.get('y_max')
        if y_max is not None and v >= y_max:
            raise ValueError('y_min must be less than y_max')
        return v

    @validator('grid_interval')
    def grid_interval_positive(cls, v):
        if v is not None and v <= 0:
            raise ValueError('grid_interval must be positive')
        return v

    @validator('max_selectable_points')
    def max_selectable_points_positive(cls, v):
        if v is not None and v < 1:
            raise ValueError('max_selectable_points must be at least 1')
        return v

    @validator('points')
    def validate_points(cls, v, values):
        if not v or len(v) < 1:
            raise ValueError('At least one point is required')
        
        # Check for correct answers
        correct_points = [p for p in v if p.is_correct]
        if len(correct_points) < 1:
            raise ValueError('At least one point must be marked as correct')
        
        # Check for duplicate coordinates
        coords = [(p.x, p.y) for p in v]
        if len(coords) != len(set(coords)):
            raise ValueError('Points cannot have duplicate coordinates')
        
        # Validate points are within bounds
        x_min = values.get('x_min')
        x_max = values.get('x_max')
        y_min = values.get('y_min')
        y_max = values.get('y_max')
        
        if all(val is not None for val in [x_min, x_max, y_min, y_max]):
            for point in v:
                if not (x_min <= point.x <= x_max):
                    raise ValueError(f'Point ({point.x}, {point.y}) x-coordinate is outside bounds [{x_min}, {x_max}]')
                if not (y_min <= point.y <= y_max):
                    raise ValueError(f'Point ({point.x}, {point.y}) y-coordinate is outside bounds [{y_min}, {y_max}]')
        
        return v

    @validator('graph_type')
    def validate_graph_type(cls, v):
        allowed_types = ['cartesian']  # Can extend later if needed
        if v not in allowed_types:
            raise ValueError(f'graph_type must be one of {allowed_types}')
        return v

class GraphSelectorPointOut(BaseModel):
    id: int
    question_id: int
    x: float
    y: float
    is_correct: bool
    point_label: Optional[str] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class GraphSelectorQuestionOut(BaseModel):
    id: int
    question: str
    x_min: int
    x_max: int
    y_min: int
    y_max: int
    max_selectable_points: Optional[int] = None
    graph_instruction: Optional[str] = None
    graph_type: str
    show_axes: bool
    show_labels: bool
    snap_to_grid: bool
    grid_interval: Optional[float] = None
    x_axis_label: Optional[str] = None
    y_axis_label: Optional[str] = None
    points: List[GraphSelectorPointOut]
    explanation: Optional[str] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    topic_title: Optional[str] = None
    sub_topic_title: Optional[str] = None

    class Config:
        from_attributes = True 