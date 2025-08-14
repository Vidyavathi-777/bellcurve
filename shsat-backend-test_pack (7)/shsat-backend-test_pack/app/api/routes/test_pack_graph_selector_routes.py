from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, validator
from typing import List, Optional
from app.db.supabase import supabase
import datetime

router = APIRouter( tags=["Test Pack Graph Selector"])

# Pydantic models
class GraphSelectorPointIn(BaseModel):
    x: float
    y: float
    is_correct: bool = False
    point_label: Optional[str] = None

    @validator('x', 'y')
    def validate_coordinate(cls, v):
        if not isinstance(v, (int, float)):
            raise ValueError('Coordinates must be numeric')
        return float(v)

class GraphSelectorQuestionIn(BaseModel):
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
    points: List[GraphSelectorPointIn]
    test_id: int
    difficulty: int
    question_number: Optional[int] = None
    is_active: Optional[bool] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    subject: Optional[str] = None
    question_category_id: Optional[int] = None

    @validator('x_min')
    def min_x_less_than_max_x(cls, v, values):
        if 'x_max' in values and v >= values['x_max']:
            raise ValueError('x_min must be less than x_max')
        return v

    @validator('y_min')
    def min_y_less_than_max_y(cls, v, values):
        if 'y_max' in values and v >= values['y_max']:
            raise ValueError('y_min must be less than y_max')
        return v

    @validator('grid_interval')
    def grid_interval_positive(cls, v):
        if v is not None and v <= 0:
            raise ValueError('grid_interval must be positive')
        return v

    @validator('max_selectable_points')
    def max_selectable_points_positive(cls, v):
        if v is not None and v <= 0:
            raise ValueError('max_selectable_points must be positive')
        return v

    @validator('points')
    def validate_points(cls, v, values):
        if not v:
            raise ValueError('At least one point is required')
        
        # Check for at least one correct point
        correct_points = [p for p in v if p.is_correct]
        if not correct_points:
            raise ValueError('At least one point must be marked as correct')
        
        # Validate points are within bounds
        if 'x_min' in values and 'x_max' in values and 'y_min' in values and 'y_max' in values:
            x_min, x_max = values['x_min'], values['x_max']
            y_min, y_max = values['y_min'], values['y_max']
            
            for i, point in enumerate(v):
                if point.x < x_min or point.x > x_max:
                    raise ValueError(f'Point {i+1} x-coordinate ({point.x}) must be between {x_min} and {x_max}')
                if point.y < y_min or point.y > y_max:
                    raise ValueError(f'Point {i+1} y-coordinate ({point.y}) must be between {y_min} and {y_max}')
        
        return v

    @validator('graph_type')
    def validate_graph_type(cls, v):
        valid_types = ['cartesian', 'polar']
        if v not in valid_types:
            raise ValueError(f'graph_type must be one of: {valid_types}')
        return v

class GraphSelectorPointOut(GraphSelectorPointIn):
    id: int
    question_id: int
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

class GraphSelectorQuestionOut(BaseModel):
    question_id: int
    test_id: int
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
    difficulty: int
    question_number: Optional[int] = None
    is_active: Optional[bool] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

# Helper to get GRAPH_SELECTOR question_type id
def get_graph_selector_type_id():
    qt_resp = supabase.table('test_pack_question_type').select('id').eq('acronym', 'GRAPH_SELECTOR').single().execute()
    if not qt_resp.data or not qt_resp.data.get('id'):
        raise HTTPException(status_code=500, detail='GRAPH_SELECTOR question type not found')
    return qt_resp.data['id']

@router.get("/debug/check-tables")
def check_tables():
    """Debug endpoint to check if required tables exist"""
    try:
        # Check if test_pack_graph_selector_points table exists
        try:
            points_check = supabase.table('test_pack_graph_selector_points').select('*').limit(1).execute()
            points_table_exists = True
        except Exception as e:
            points_table_exists = False
            points_error = str(e)
        
        # Check if test_pack_questions table exists
        try:
            questions_check = supabase.table('test_pack_questions').select('*').limit(1).execute()
            questions_table_exists = True
        except Exception as e:
            questions_table_exists = False
            questions_error = str(e)
        
        # Check if test_pack_question_type table exists
        try:
            type_check = supabase.table('test_pack_question_type').select('*').eq('acronym', 'GRAPH_SELECTOR').execute()
            type_table_exists = True
            graph_selector_type_exists = len(type_check.data) > 0
        except Exception as e:
            type_table_exists = False
            type_error = str(e)
            graph_selector_type_exists = False
        
        return {
            "points_table_exists": points_table_exists,
            "questions_table_exists": questions_table_exists,
            "type_table_exists": type_table_exists,
            "graph_selector_type_exists": graph_selector_type_exists,
            "errors": {
                "points_error": points_error if not points_table_exists else None,
                "questions_error": questions_error if not questions_table_exists else None,
                "type_error": type_error if not type_table_exists else None
            }
        }
    except Exception as e:
        return {"error": str(e)}

@router.post("/create", response_model=GraphSelectorQuestionOut, status_code=201)
def create_graph_selector_question(data: GraphSelectorQuestionIn):
    try:
        # Get GRAPH_SELECTOR type id
        graph_selector_type_id = get_graph_selector_type_id()
        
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
        
        # Prepare question data
        question_data = {
            'question_id': new_id,
            'question_type': graph_selector_type_id,
            'question': data.question,
            'x_min': data.x_min,
            'x_max': data.x_max,
            'y_min': data.y_min,
            'y_max': data.y_max,
            'max_selectable_points': data.max_selectable_points,
            'graph_instruction': data.graph_instruction,
            'graph_type': data.graph_type,
            'show_axes': data.show_axes,
            'show_labels': data.show_labels,
            'snap_to_grid': data.snap_to_grid,
            'grid_interval': data.grid_interval,
            'x_axis_label': data.x_axis_label,
            'y_axis_label': data.y_axis_label,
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
        }
        
        # Insert question
        q_insert = supabase.table('test_pack_questions').insert(question_data).execute()
        if not q_insert.data or not q_insert.data[0].get('question_id'):
            raise Exception(f'Failed to insert question: {q_insert.error if hasattr(q_insert, "error") else q_insert}')
            
        question_id = q_insert.data[0]['question_id']
        
        # Insert points
        points_payload = [
            {
                'question_id': question_id,
                'x': p.x,
                'y': p.y,
                'is_correct': p.is_correct,
                'point_label': p.point_label,
                'created_by': data.created_by,
                'last_edited_by': data.last_edited_by
            }
            for p in data.points
        ]
        
        if points_payload:
            try:
                points_insert = supabase.table('test_pack_graph_selector_points').insert(points_payload).execute()
                if not points_insert.data:
                    raise Exception(f'Failed to insert points: {points_insert.error if hasattr(points_insert, "error") else points_insert}')
            except Exception as points_error:
                raise Exception(f'Error inserting points into test_pack_graph_selector_points: {str(points_error)}. This might mean the table does not exist. Please run the migration: test_pack_graph_selector_points.sql')
        
        # Fetch and return
        return get_graph_selector_question(question_id)
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        error_details = f"Error creating GRAPH_SELECTOR question: {str(e)}\nTraceback: {traceback.format_exc()}"
        raise HTTPException(status_code=500, detail=error_details)

@router.get("/get/{question_id}", response_model=GraphSelectorQuestionOut)
def get_graph_selector_question(question_id: int):
    try:
        # Get GRAPH_SELECTOR type id
        graph_selector_type_id = get_graph_selector_type_id()
        # Fetch question
        q_resp = supabase.table('test_pack_questions').select('*').eq('question_id', question_id).eq('question_type', graph_selector_type_id).single().execute()
        if not q_resp.data:
            raise HTTPException(status_code=404, detail="GRAPH_SELECTOR question not found")
        q = q_resp.data
        # Fetch points
        points_resp = supabase.table('test_pack_graph_selector_points').select('*').eq('question_id', question_id).execute()
        points = [GraphSelectorPointOut(**p) for p in points_resp.data] if points_resp.data else []
        return GraphSelectorQuestionOut(
            question_id=q['question_id'],
            test_id=q['test_id'],
            question=q['question'],
            x_min=q['x_min'],
            x_max=q['x_max'],
            y_min=q['y_min'],
            y_max=q['y_max'],
            max_selectable_points=q.get('max_selectable_points'),
            graph_instruction=q.get('graph_instruction'),
            graph_type=q['graph_type'],
            show_axes=q['show_axes'],
            show_labels=q['show_labels'],
            snap_to_grid=q['snap_to_grid'],
            grid_interval=q.get('grid_interval'),
            x_axis_label=q.get('x_axis_label'),
            y_axis_label=q.get('y_axis_label'),
            points=points,
            difficulty=q['difficulty'],
            question_number=q.get('question_number'),
            is_active=q.get('is_active'),
            created_by=q.get('created_by'),
            last_edited_by=q.get('last_edited_by'),
            created_at=q.get('created_at'),
            updated_at=q.get('updated_at'),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error fetching GRAPH_SELECTOR question: {e}')

@router.patch("/put/{question_id}", response_model=GraphSelectorQuestionOut)
def update_graph_selector_question(question_id: int, data: GraphSelectorQuestionIn):
    try:
        # Get GRAPH_SELECTOR type id
        graph_selector_type_id = get_graph_selector_type_id()
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        # Prepare update data
        update_data = {
            'question': data.question,
            'question_type': graph_selector_type_id,
            'x_min': data.x_min,
            'x_max': data.x_max,
            'y_min': data.y_min,
            'y_max': data.y_max,
            'max_selectable_points': data.max_selectable_points,
            'graph_instruction': data.graph_instruction,
            'graph_type': data.graph_type,
            'show_axes': data.show_axes,
            'show_labels': data.show_labels,
            'snap_to_grid': data.snap_to_grid,
            'grid_interval': data.grid_interval,
            'x_axis_label': data.x_axis_label,
            'y_axis_label': data.y_axis_label,
            'test_id': data.test_id,
            'difficulty': data.difficulty,
            'last_edited_by': data.last_edited_by,
            'updated_at': now_utc
        }
        if data.question_number is not None:
            update_data['question_number'] = data.question_number
        if data.is_active is not None:
            update_data['is_active'] = data.is_active
        if data.subject is not None:
            update_data['subject'] = data.subject
        if data.question_category_id is not None:
            update_data['question_category_id'] = data.question_category_id
        # Update question
        q_update = supabase.table('test_pack_questions').update(update_data).eq('question_id', question_id).execute()
        if not q_update.data:
            raise Exception('Failed to update question')
        # Delete old points
        supabase.table('test_pack_graph_selector_points').delete().eq('question_id', question_id).execute()
        # Insert new points
        points_payload = [
            {
                'question_id': question_id,
                'x': p.x,
                'y': p.y,
                'is_correct': p.is_correct,
                'point_label': p.point_label,
                'created_by': data.created_by,
                'last_edited_by': data.last_edited_by
            }
            for p in data.points
        ]
        if points_payload:
            supabase.table('test_pack_graph_selector_points').insert(points_payload).execute()
        # Fetch and return
        return get_graph_selector_question(question_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error updating GRAPH_SELECTOR question: {e}')

@router.delete("/delete/{question_id}")
def delete_graph_selector_question(question_id: int):
    try:
        # Get GRAPH_SELECTOR type id
        graph_selector_type_id = get_graph_selector_type_id()
        # Verify question exists and is GRAPH_SELECTOR type
        q_resp = supabase.table('test_pack_questions').select('*').eq('question_id', question_id).eq('question_type', graph_selector_type_id).execute()
        if not q_resp.data:
            raise HTTPException(status_code=404, detail="GRAPH_SELECTOR question not found")
        # Delete question (cascade will delete points)
        del_resp = supabase.table('test_pack_questions').delete().eq('question_id', question_id).execute()
        if not del_resp.data:
            raise HTTPException(status_code=404, detail="Question not found or already deleted")
        return { 'question_id': question_id, 'message': 'GRAPH_SELECTOR question and all related points deleted successfully' }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error deleting GRAPH_SELECTOR question: {e}')

@router.get("/get/{test_id}", response_model=List[GraphSelectorQuestionOut])
def list_graph_selector_questions(test_id: int):
    try:
        # Get GRAPH_SELECTOR type id
        graph_selector_type_id = get_graph_selector_type_id()
        # Fetch all GRAPH_SELECTOR questions for this test
        q_resp = supabase.table('test_pack_questions').select('*').eq('test_id', test_id).eq('question_type', graph_selector_type_id).order('question_number').execute()
        questions = []
        for q in q_resp.data:
            points_resp = supabase.table('test_pack_graph_selector_points').select('*').eq('question_id', q['question_id']).execute()
            points = [GraphSelectorPointOut(**p) for p in points_resp.data] if points_resp.data else []
            questions.append(GraphSelectorQuestionOut(
                question_id=q['question_id'],
                test_id=q['test_id'],
                question=q['question'],
                x_min=q['x_min'],
                x_max=q['x_max'],
                y_min=q['y_min'],
                y_max=q['y_max'],
                max_selectable_points=q.get('max_selectable_points'),
                graph_instruction=q.get('graph_instruction'),
                graph_type=q['graph_type'],
                show_axes=q['show_axes'],
                show_labels=q['show_labels'],
                snap_to_grid=q['snap_to_grid'],
                grid_interval=q.get('grid_interval'),
                x_axis_label=q.get('x_axis_label'),
                y_axis_label=q.get('y_axis_label'),
                points=points,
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
        raise HTTPException(status_code=500, detail=f'Error listing GRAPH_SELECTOR questions: {e}')

@router.get("/details/{question_id}", response_model=GraphSelectorQuestionOut)
def get_graph_selector_question_details(question_id: int):
    """
    Get complete test pack graph selector question details with all points
    Returns the full question configuration including coordinate bounds,
    grid settings, and all defined points with their correct answer status.
    """
    try:
        # Fetch the question
        q_resp = supabase.table('test_pack_questions').select('*').eq('question_id', question_id).single().execute()
        if not q_resp.data:
            raise HTTPException(status_code=404, detail='Question not found')
        question = q_resp.data

        # Fetch the points
        p_resp = supabase.table('test_pack_graph_selector_points').select('*').eq('question_id', question_id).order('id').execute()
        points = p_resp.data or []

        # Compose the response
        return {
            **question,
            'points': points
        }
    except Exception as e:
        print(f"❌ Error fetching test pack graph selector question details: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get test pack graph selector question: {str(e)}") 