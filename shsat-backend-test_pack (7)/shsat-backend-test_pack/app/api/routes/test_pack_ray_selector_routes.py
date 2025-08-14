from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, validator
from typing import Optional
from app.db.supabase import supabase
import datetime
from enum import Enum

router = APIRouter(tags=["Test Pack Ray Selector"])

# Enums and Models
class RaySelectorType(str, Enum):
    CLOSED_LEFT = "closed_left"
    OPEN_LEFT = "open_left"
    OPEN_RIGHT = "open_right"
    CLOSED_RIGHT = "closed_right"

class RaySelectorQuestionIn(BaseModel):
    question: str
    numberline_min: int
    numberline_max: int
    tick_interval: float
    ray_correct_type: RaySelectorType
    ray_correct_position: float
    test_id: int
    difficulty: int
    question_number: Optional[int] = None
    is_active: Optional[bool] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    subject: Optional[str] = None
    question_category_id: Optional[int] = None

    @validator('numberline_min')
    def min_less_than_max(cls, v, values):
        if 'numberline_max' in values and v >= values['numberline_max']:
            raise ValueError('numberline_min must be less than numberline_max')
        return v

    @validator('tick_interval')
    def tick_interval_positive(cls, v):
        if v <= 0:
            raise ValueError('tick_interval must be positive')
        return v

    @validator('ray_correct_position')
    def position_within_bounds(cls, v, values):
        if 'numberline_min' in values and 'numberline_max' in values:
            min_val = values['numberline_min']
            max_val = values['numberline_max']
            if v < min_val or v > max_val:
                raise ValueError(f'ray_correct_position must be between {min_val} and {max_val}')
        return v

    @validator('ray_correct_type')
    def valid_ray_type(cls, v):
        valid_types = ['closed_left', 'open_left', 'open_right', 'closed_right']
        if v not in valid_types:
            raise ValueError(f'ray_correct_type must be one of: {valid_types}')
        return v

class RaySelectorQuestionOut(BaseModel):
    question_id: int
    test_id: int
    question: str
    numberline_min: int
    numberline_max: int
    tick_interval: float
    ray_correct_type: str
    ray_correct_position: float
    difficulty: int
    question_number: Optional[int] = None
    is_active: Optional[bool] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

# Helper to get RAY_SELECTOR question_type id
def get_ray_selector_type_id():
    qt_resp = supabase.table('test_pack_question_type').select('id').eq('acronym', 'RAY_SELECTOR').single().execute()
    if not qt_resp.data or not qt_resp.data.get('id'):
        raise HTTPException(status_code=500, detail='RAY_SELECTOR question type not found')
    return qt_resp.data['id']

@router.post("/create", response_model=RaySelectorQuestionOut, status_code=201)
def create_ray_selector_question(data: RaySelectorQuestionIn):
    try:
        # Get RAY_SELECTOR type id
        ray_selector_type_id = get_ray_selector_type_id()
        # Get new question_id
        max_id_resp = supabase.table('test_pack_questions').select('question_id').order('question_id', desc=True).limit(1).execute()
        if max_id_resp.data and len(max_id_resp.data) > 0:
            new_id = max_id_resp.data[0]['question_id'] + 1
        else:
            new_id = 1
        # Find max question_number for this test_id
        max_qn_resp = supabase.table('test_pack_questions').select('question_number').eq('test_id', data.test_id).order('question_number', desc=True).limit(1).execute()
        if max_qn_resp.data and len(max_qn_resp.data) > 0 and max_qn_resp.data[0]['question_number'] is not None:
            new_question_number = max_qn_resp.data[0]['question_number'] + 1
        else:
            new_question_number = 1
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        # Insert question
        q_insert = supabase.table('test_pack_questions').insert({
            'question_id': new_id,
            'question_type': ray_selector_type_id,
            'question': data.question,
            'numberline_min': data.numberline_min,
            'numberline_max': data.numberline_max,
            'tick_interval': data.tick_interval,
            'ray_correct_type': data.ray_correct_type,
            'ray_correct_position': data.ray_correct_position,
            'test_id': data.test_id,
            'difficulty': data.difficulty,
            'question_number': new_question_number,
            'is_active': data.is_active if data.is_active is not None else False,
            'created_by': data.created_by,
            'last_edited_by': data.last_edited_by,
            'created_at': now_utc,
            'updated_at': now_utc,
            'subject': data.subject,
            'question_category_id': data.question_category_id,
        }).execute()
        if not q_insert.data or not q_insert.data[0].get('question_id'):
            raise Exception(f'Failed to insert question: {q_insert}')
        question_id = q_insert.data[0]['question_id']
        # Fetch and return
        return get_ray_selector_question(question_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error creating RAY_SELECTOR question: {e}')

@router.get("/get/{question_id}", response_model=RaySelectorQuestionOut)
def get_ray_selector_question(question_id: int):
    try:
        # Get RAY_SELECTOR type id
        ray_selector_type_id = get_ray_selector_type_id()
        # Fetch question
        q_resp = supabase.table('test_pack_questions').select('*').eq('question_id', question_id).eq('question_type', ray_selector_type_id).single().execute()
        if not q_resp.data:
            raise HTTPException(status_code=404, detail="RAY_SELECTOR question not found")
        q = q_resp.data
        return RaySelectorQuestionOut(
            question_id=q['question_id'],
            test_id=q['test_id'],
            question=q['question'],
            numberline_min=q['numberline_min'],
            numberline_max=q['numberline_max'],
            tick_interval=q['tick_interval'],
            ray_correct_type=q['ray_correct_type'],
            ray_correct_position=q['ray_correct_position'],
            difficulty=q['difficulty'],
            question_number=q.get('question_number'),
            is_active=q.get('is_active'),
            created_by=q.get('created_by'),
            last_edited_by=q.get('last_edited_by'),
            created_at=q.get('created_at'),
            updated_at=q.get('updated_at'),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error fetching RAY_SELECTOR question: {e}')

@router.patch("/update/{question_id}", response_model=RaySelectorQuestionOut)
def update_ray_selector_question(question_id: int, data: RaySelectorQuestionIn):
    try:
        # Get RAY_SELECTOR type id
        ray_selector_type_id = get_ray_selector_type_id()
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        # Prepare update data
        update_data = {
            'question': data.question,
            'question_type': ray_selector_type_id,
            'numberline_min': data.numberline_min,
            'numberline_max': data.numberline_max,
            'tick_interval': data.tick_interval,
            'ray_correct_type': data.ray_correct_type,
            'ray_correct_position': data.ray_correct_position,
            'test_id': data.test_id,
            'difficulty': data.difficulty,
            'last_edited_by': data.last_edited_by,
            'updated_at': now_utc
        }
        if data.question_number is not None:
            update_data['question_number'] = data.question_number
        if data.is_active is not None:
            update_data['is_active'] = data.is_active
        # Update question
        q_update = supabase.table('test_pack_questions').update(update_data).eq('question_id', question_id).execute()
        if not q_update.data:
            raise Exception('Failed to update question')
        # Fetch and return
        return get_ray_selector_question(question_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error updating RAY_SELECTOR question: {e}')

@router.delete("/delete/{question_id}")
def delete_ray_selector_question(question_id: int):
    try:
        # Get RAY_SELECTOR type id
        ray_selector_type_id = get_ray_selector_type_id()
        # Verify question exists and is RAY_SELECTOR type
        q_resp = supabase.table('test_pack_questions').select('*').eq('question_id', question_id).eq('question_type', ray_selector_type_id).execute()
        if not q_resp.data:
            raise HTTPException(status_code=404, detail="RAY_SELECTOR question not found")
        # Delete question
        del_resp = supabase.table('test_pack_questions').delete().eq('question_id', question_id).execute()
        if not del_resp.data:
            raise HTTPException(status_code=404, detail="Question not found or already deleted")
        return { 'question_id': question_id, 'message': 'RAY_SELECTOR question deleted successfully' }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error deleting RAY_SELECTOR question: {e}')

@router.get("/test/{test_id}", response_model=list[RaySelectorQuestionOut])
def list_ray_selector_questions(test_id: int):
    try:
        # Get RAY_SELECTOR type id
        ray_selector_type_id = get_ray_selector_type_id()
        # Fetch all RAY_SELECTOR questions for this test
        q_resp = supabase.table('test_pack_questions').select('*').eq('test_id', test_id).eq('question_type', ray_selector_type_id).order('question_number').execute()
        questions = []
        for q in q_resp.data:
            questions.append(RaySelectorQuestionOut(
                question_id=q['question_id'],
                test_id=q['test_id'],
                question=q['question'],
                numberline_min=q['numberline_min'],
                numberline_max=q['numberline_max'],
                tick_interval=q['tick_interval'],
                ray_correct_type=q['ray_correct_type'],
                ray_correct_position=q['ray_correct_position'],
                difficulty=q['difficulty'],
                question_number=q.get('question_number'),
                is_active=q.get('is_active'),
                created_by=q.get('created_by'),
                last_edited_by=q.get('last_edited_by'),
                created_at=q.get('created_at'),
                updated_at=q.get('updated_at'),
            ))
        return questions
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error listing RAY_SELECTOR questions: {e}') 