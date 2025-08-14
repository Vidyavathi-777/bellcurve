from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel, Field, validator
from typing import List
from app.db.database import get_supabase_client

router = APIRouter()

class HotTextRegionIn(BaseModel):
    phrase: str
    start_idx: int
    end_idx: int
    is_correct: bool

    @validator('end_idx')
    def check_indices(cls, v, values):
        if 'start_idx' in values and v <= values['start_idx']:
            raise ValueError('end_idx must be greater than start_idx')
        return v

class HotTextQuestionIn(BaseModel):
    question: str
    prompt: str
    passage: str
    min_selections: int = Field(..., gt=0)
    max_selections: int = Field(..., gt=0)
    regions: List[HotTextRegionIn]
    created_by: str = None
    last_edited_by: str = None

    @validator('regions')
    def check_regions(cls, v, values):
        if not v or len(v) == 0:
            raise ValueError('regions must not be empty')
        max_sel = values.get('max_selections', 0)
        if max_sel and len(v) > max_sel:
            raise ValueError('Number of regions cannot exceed max_selections')
        return v

@router.post('/pre-shsat/hot-text-question', status_code=201)
async def create_hot_text_question(
    data: HotTextQuestionIn,
    supabase=Depends(get_supabase_client)
):
    # Get the current max id
    try:
        max_id_resp = supabase.table('pre_shsat_questions_clone').select('id').order('id', desc=True).limit(1).execute()
        if max_id_resp.data and len(max_id_resp.data) > 0:
            new_id = max_id_resp.data[0]['id'] + 1
        else:
            new_id = 1
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error fetching max id: {e}')

    # Insert question with new_id
    try:
        q_insert = supabase.table('pre_shsat_questions_clone').insert({
            'id': new_id,
            'question_type': 'HOT_TEXT',
            'question': data.question,
            'prompt': data.prompt,
            'passage': data.passage,
            'min_selections': data.min_selections,
            'max_selections': data.max_selections,
            'created_by': data.created_by,
            'last_edited_by': data.last_edited_by
        }).execute()
        if not q_insert.data or not q_insert.data[0].get('id'):
            raise Exception('Failed to insert question')
        question_id = q_insert.data[0]['id']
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
        reg_insert = supabase.table('hot_text_regions').insert(regions_payload).execute()
        if not reg_insert.data:
            raise Exception('Failed to insert regions')
    except Exception as e:
        # Rollback: delete the question if regions fail
        supabase.table('pre_shsat_questions_clone').delete().eq('id', question_id).execute()
        raise HTTPException(status_code=500, detail=f'Error inserting regions: {e}')

    return {
        'question_id': question_id,
        'regions_inserted': len(data.regions),
        'message': 'HOT_TEXT question created successfully'
    }

@router.patch('/pre-shsat/hot-text-question/{question_id}', status_code=200)
async def update_hot_text_question(
    question_id: int,
    data: HotTextQuestionIn,
    supabase=Depends(get_supabase_client)
):
    # Update the question fields
    try:
        q_update = supabase.table('pre_shsat_questions_clone').update({
            'question': data.question,
            'prompt': data.prompt,
            'passage': data.passage,
            'min_selections': data.min_selections,
            'max_selections': data.max_selections,
            'last_edited_by': data.last_edited_by
        }).eq('id', question_id).execute()
        if not q_update.data:
            raise Exception('Failed to update question')
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error updating question: {e}')

    # Delete old regions
    try:
        supabase.table('hot_text_regions').delete().eq('question_id', question_id).execute()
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
        reg_insert = supabase.table('hot_text_regions').insert(regions_payload).execute()
        if not reg_insert.data:
            raise Exception('Failed to insert new regions')
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error inserting new regions: {e}')

    return {
        'question_id': question_id,
        'regions_updated': len(data.regions),
        'message': 'HOT_TEXT question updated successfully'
    }

@router.delete('/pre-shsat/hot-text-question/{question_id}', status_code=200)
async def delete_hot_text_question(
    question_id: int,
    supabase=Depends(get_supabase_client)
):
    """
    Delete a HOT_TEXT question and all its related data.
    
    This will cascade delete:
    - Hot text regions
    """
    try:
        # Verify question exists and is HOT_TEXT type
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).eq("question_type", "HOT_TEXT").execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="HOT_TEXT question not found")
        
        # Delete the main question - cascade will handle hot_text_regions
        response = supabase.table("pre_shsat_questions_clone").delete().eq("id", question_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Question not found or already deleted")
            
        return {
            'question_id': question_id,
            'message': 'HOT_TEXT question and all related data deleted successfully'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error deleting HOT_TEXT question: {e}') 