from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, validator
from typing import List, Optional
from app.db.supabase import supabase

router = APIRouter(tags=["Test Pack Hot Text"])

class HotTextRegionIn(BaseModel):
    phrase: str
    start_idx: int
    end_idx: int
    is_correct: bool = False

    @validator('end_idx')
    def check_indices(cls, v, values):
        if 'start_idx' in values and v <= values['start_idx']:
            raise ValueError('end_idx must be greater than start_idx')
        return v

class HotTextQuestionIn(BaseModel):
    question: str
    custom_passage: str
    min_selections: int = Field(..., gt=0)
    max_selections: int = Field(..., gt=0)
    regions: List[HotTextRegionIn]
    test_id: int
    difficulty: int
    question_number: Optional[int] = None
    is_active: Optional[bool] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    subject: Optional[str] = None
    question_category_id: Optional[int] = None

    @validator('regions')
    def check_regions(cls, v, values):
        if not v or len(v) == 0:
            raise ValueError('regions must not be empty')
        max_sel = values.get('max_selections', 0)
        if max_sel and len(v) > max_sel:
            raise ValueError('Number of regions cannot exceed max_selections')
        return v

@router.post("/create", status_code=201)
def create_hot_text_question(data: HotTextQuestionIn):
    # Get the current max question_id
    try:
        max_id_resp = supabase.table('test_pack_questions').select('question_id').order('question_id', desc=True).limit(1).execute()
        if max_id_resp.data and len(max_id_resp.data) > 0:
            new_id = max_id_resp.data[0]['question_id'] + 1
        else:
            new_id = 1
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error fetching max question_id: {e}')

    # Find max question_number for this test_id
    try:
        max_qn_resp = supabase.table('test_pack_questions') \
            .select('question_number') \
            .eq('test_id', data.test_id) \
            .order('question_number', desc=True) \
            .limit(1) \
            .execute()
        if max_qn_resp.data and len(max_qn_resp.data) > 0 and max_qn_resp.data[0]['question_number'] is not None:
            new_question_number = max_qn_resp.data[0]['question_number'] + 1
        else:
            new_question_number = 1
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error fetching max question_number: {e}')

    # Fetch the question_type id for HOT_TEXT
    try:
        qt_resp = supabase.table('test_pack_question_type').select('id').eq('acronym', 'HOT_TEXT').single().execute()
        if not qt_resp.data or not qt_resp.data.get('id'):
            raise Exception('HOT_TEXT question type not found')
        hot_text_type_id = qt_resp.data['id']
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error fetching HOT_TEXT question type id: {e}')

    # Insert question with new_id
    try:
        q_insert = supabase.table('test_pack_questions').insert({
            'question_id': new_id,
            'question_type': hot_text_type_id,
            'question': data.question,
            'custom_passage': data.custom_passage,
            'min_selections': data.min_selections,
            'max_selections': data.max_selections,
            'test_id': data.test_id,
            'difficulty': data.difficulty,
            'question_number': new_question_number,
            'is_active': False,
            'created_by': data.created_by,
            'last_edited_by': data.last_edited_by,
            'subject': data.subject,
            'question_category_id': data.question_category_id,
        }).execute()
        if not q_insert.data or not q_insert.data[0].get('question_id'):
            raise Exception('Failed to insert question')
        question_id = q_insert.data[0]['question_id']
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error inserting question: {e}')

    # Insert regions
    try:
        regions_payload = [
            {
                'question_id': question_id,
                'phrase': r.phrase,
                'start_idx': r.start_idx,
                'end_idx': r.end_idx,
                'is_correct': r.is_correct
            }
            for r in data.regions
        ]
        reg_insert = supabase.table('test_pack_hot_text_regions').insert(regions_payload).execute()
        if not reg_insert.data:
            raise Exception('Failed to insert regions')
    except Exception as e:
        # Rollback: delete the question if regions fail
        supabase.table('test_pack_questions').delete().eq('question_id', question_id).execute()
        raise HTTPException(status_code=500, detail=f'Error inserting regions: {e}')

    return {
        'question_id': question_id,
        'regions_inserted': len(data.regions),
        'message': 'HOT_TEXT question created successfully'
    }

@router.get("/get/{question_id}", status_code=200)
def get_hot_text_question(question_id: int):
    try:
        # Fetch the HOT_TEXT question_type id
        qt_resp = supabase.table('test_pack_question_type').select('id').eq('acronym', 'HOT_TEXT').single().execute()
        if not qt_resp.data or not qt_resp.data.get('id'):
            raise Exception('HOT_TEXT question type not found')
        hot_text_type_id = qt_resp.data['id']
        # Fetch the HOT_TEXT question
        question_resp = supabase.table('test_pack_questions') \
            .select('*') \
            .eq('question_id', question_id) \
            .eq('question_type', hot_text_type_id) \
            .single() \
            .execute()
        if not question_resp.data:
            raise HTTPException(status_code=404, detail="HOT_TEXT question not found")
        question = question_resp.data
        # Fetch the regions for this question
        regions_resp = supabase.table('test_pack_hot_text_regions') \
            .select('id, phrase, start_idx, end_idx, is_correct') \
            .eq('question_id', question_id) \
            .order('start_idx') \
            .execute()
        regions = regions_resp.data if regions_resp.data else []
        return {
            'question': question,
            'regions': regions
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching HOT_TEXT question: {str(e)}")

@router.patch("/update/{question_id}", status_code=200)
def update_hot_text_question(question_id: int, data: HotTextQuestionIn):
    # Fetch the question_type id for HOT_TEXT
    try:
        qt_resp = supabase.table('test_pack_question_type').select('id').eq('acronym', 'HOT_TEXT').single().execute()
        if not qt_resp.data or not qt_resp.data.get('id'):
            raise Exception('HOT_TEXT question type not found')
        hot_text_type_id = qt_resp.data['id']
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error fetching HOT_TEXT question type id: {e}')

    # Prepare update data
    update_data = {
        'question': data.question,
        'question_type': hot_text_type_id,
        'custom_passage': data.custom_passage,
        'min_selections': data.min_selections,
        'max_selections': data.max_selections,
        'test_id': data.test_id,
        'difficulty': data.difficulty,
        'last_edited_by': data.last_edited_by
    }
    if data.question_number is not None:
        update_data['question_number'] = data.question_number
    if data.is_active is not None:
        update_data['is_active'] = data.is_active

    # Update the question fields
    try:
        q_update = supabase.table('test_pack_questions').update(update_data).eq('question_id', question_id).execute()
        if not q_update.data:
            raise Exception('Failed to update question')
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error updating question: {e}')

    # Delete old regions
    try:
        supabase.table('test_pack_hot_text_regions').delete().eq('question_id', question_id).execute()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error deleting old regions: {e}')

    # Insert new regions
    try:
        regions_payload = [
            {
                'question_id': question_id,
                'phrase': r.phrase,
                'start_idx': r.start_idx,
                'end_idx': r.end_idx,
                'is_correct': r.is_correct
            }
            for r in data.regions
        ]
        reg_insert = supabase.table('test_pack_hot_text_regions').insert(regions_payload).execute()
        if not reg_insert.data:
            raise Exception('Failed to insert new regions')
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error inserting new regions: {e}')

    return {
        'question_id': question_id,
        'regions_updated': len(data.regions),
        'message': 'HOT_TEXT question updated successfully'
    }

@router.delete("/delete/{question_id}", status_code=200)
def delete_hot_text_question(question_id: int):
    """
    Delete a HOT_TEXT question and all its related regions.
    """
    try:
        # Fetch the HOT_TEXT question_type id
        qt_resp = supabase.table('test_pack_question_type').select('id').eq('acronym', 'HOT_TEXT').single().execute()
        if not qt_resp.data or not qt_resp.data.get('id'):
            raise Exception('HOT_TEXT question type not found')
        hot_text_type_id = qt_resp.data['id']
        # Verify question exists and is HOT_TEXT type
        question_data = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("question_type", hot_text_type_id).execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="HOT_TEXT question not found")
        # Delete the main question - cascade will handle regions
        response = supabase.table("test_pack_questions").delete().eq("question_id", question_id).execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Question not found or already deleted")
        return {
            'question_id': question_id,
            'message': 'HOT_TEXT question and all related regions deleted successfully'
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error deleting HOT_TEXT question: {e}') 