from fastapi import APIRouter, HTTPException, Path
from typing import Optional
from app.db.supabase import supabase
from app.models.pre_shsat_question import RaySelectorQuestionCreate, RaySelectorType
import datetime

router = APIRouter()

@router.post("/create", response_model=dict)
async def create_ray_selector_question(payload: RaySelectorQuestionCreate):
    now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    # Insert the new Ray Selector question into the database
    q_insert = supabase.table("pre_shsat_questions_clone").insert({
        "question": payload.question,
        "numberline_min": payload.numberline_min,
        "numberline_max": payload.numberline_max,
        "tick_interval": payload.tick_interval,
        "ray_correct_type": payload.ray_correct_type,
        "ray_correct_position": payload.ray_correct_position,
        "explanation": payload.explanation,
        "question_type": "RAY_SELECTOR",
        "created_by": payload.created_by,
        "last_edited_by": payload.last_edited_by,
        "created_at": now_utc
    }).execute()
    if not q_insert.data or not q_insert.data[0].get("id"):
        raise HTTPException(status_code=500, detail="Failed to create Ray Selector question")
    return {"status": "success", "question": q_insert.data[0]}

@router.get("/get/{question_id}", response_model=dict)
async def get_ray_selector_question(question_id: int):
    q = supabase.table("pre_shsat_questions_clone").select("*", count="exact").eq("id", question_id).single().execute()
    if not q.data:
        raise HTTPException(status_code=404, detail="Ray Selector question not found")
    return q.data

@router.put("/update/{question_id}", response_model=dict)
async def update_ray_selector_question(payload: RaySelectorQuestionCreate, question_id: int = Path(..., title="The ID of the question", description="Question ID to be updated")):
    now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    q_update = supabase.table("pre_shsat_questions_clone").update({
        "question": payload.question,
        "numberline_min": payload.numberline_min,
        "numberline_max": payload.numberline_max,
        "tick_interval": payload.tick_interval,
        "ray_correct_type": payload.ray_correct_type,
        "ray_correct_position": payload.ray_correct_position,
        "explanation": payload.explanation,
        "question_type": "RAY_SELECTOR",
        "last_edited_by": payload.last_edited_by,
        "updated_at": now_utc
    }).eq("id", question_id).execute()
    if not q_update.data:
        raise HTTPException(status_code=404, detail="Ray Selector question not found for update")
    return {"status": "success", "question": q_update.data[0]}

@router.delete("/delete/{question_id}")
async def delete_ray_selector_question(question_id: int = Path(..., title="The ID of the question", description="Question ID to delete")):
    """
    Delete a RAY_SELECTOR question.
    
    Ray selector questions only store data in the main questions table,
    so this is a simple delete operation.
    """
    try:
        # Verify question exists and is RAY_SELECTOR type
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).eq("question_type", "RAY_SELECTOR").execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="RAY_SELECTOR question not found")
        
        # Delete the main question
        response = supabase.table("pre_shsat_questions_clone").delete().eq("id", question_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Question not found or already deleted")
            
        return {
            "status": "success", 
            "message": f"RAY_SELECTOR question {question_id} deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete RAY_SELECTOR question: {str(e)}") 