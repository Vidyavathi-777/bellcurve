from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from app.db.supabase import supabase
import datetime

router = APIRouter(tags=["Test Pack Blank"])

# Pydantic models
class BlankQuestionCreate(BaseModel):
    question: str
    correct_answer: str
    test_id: int
    difficulty: int = 2
    is_active: bool = False
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    subject: Optional[str] = None
    question_category_id: Optional[int] = None

# Helper to get BLANK question_type id
def get_blank_type_id():
    qt_resp = supabase.table('test_pack_question_type').select('id').eq('acronym', 'BLANK').single().execute()
    if not qt_resp.data or not qt_resp.data.get('id'):
        raise HTTPException(status_code=500, detail='BLANK question type not found')
    return qt_resp.data['id']

# Helper to get next question number
def get_next_question_number(test_id: int) -> int:
    query = supabase.table("test_pack_questions").select("question_number").eq("test_id", test_id)
    query = query.filter("question_number", "not.is", "null")
    query = query.order("question_number", desc=True).limit(1)
    max_num_resp = query.execute()
    next_question_number = 1
    if max_num_resp.data and len(max_num_resp.data) > 0 and max_num_resp.data[0]["question_number"]:
        next_question_number = max_num_resp.data[0]["question_number"] + 1
    return next_question_number

@router.post("/create/placeholder", response_model=Dict[str, Any])
async def create_blank_placeholder_question(question: BlankQuestionCreate):
    """Create blank placeholder question ([blank] style)"""
    try:
        blank_type_id = get_blank_type_id()
        max_id_resp = supabase.table('test_pack_questions').select('question_id').order('question_id', desc=True).limit(1).execute()
        if max_id_resp.data and len(max_id_resp.data) > 0:
            new_id = max_id_resp.data[0]['question_id'] + 1
        else:
            new_id = 1
        new_question_number = get_next_question_number(question.test_id)
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        question_data = {
            "question_id": new_id,
            "question": question.question,
            "question_type": blank_type_id,
            "question_category": "placeholder",
            "test_id": question.test_id,
            "difficulty": question.difficulty,
            "question_number": new_question_number,
            "is_active": question.is_active,
            "created_by": question.created_by,
            "last_edited_by": question.last_edited_by,
            "created_at": now_utc,
            "updated_at": now_utc,
            "correct_answer": question.correct_answer,
            "subject": question.subject,
            "question_category_id": question.question_category_id,
        }
        question_response = supabase.table("test_pack_questions").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        return question_response.data[0]
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating blank placeholder question: {str(e)}")

@router.post("/create/fill-box", response_model=Dict[str, Any])
async def create_blank_fill_box_question(question: BlankQuestionCreate):
    """Create blank fill box question (_____ style)"""
    try:
        blank_type_id = get_blank_type_id()
        max_id_resp = supabase.table('test_pack_questions').select('question_id').order('question_id', desc=True).limit(1).execute()
        if max_id_resp.data and len(max_id_resp.data) > 0:
            new_id = max_id_resp.data[0]['question_id'] + 1
        else:
            new_id = 1
        new_question_number = get_next_question_number(question.test_id)
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        question_data = {
            "question_id": new_id,
            "question": question.question,
            "question_type": blank_type_id,
            "question_category": "fill_box",
            "test_id": question.test_id,
            "difficulty": question.difficulty,
            "question_number": new_question_number,
            "is_active": question.is_active,
            "created_by": question.created_by,
            "last_edited_by": question.last_edited_by,
            "created_at": now_utc,
            "updated_at": now_utc,
            "correct_answer": question.correct_answer,
            "subject": question.subject,
            "question_category_id": question.question_category_id,
        }
        question_response = supabase.table("test_pack_questions").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        return question_response.data[0]
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating blank fill box question: {str(e)}")

@router.get("/get/{question_id}", response_model=Dict[str, Any])
async def get_blank_question(question_id: int):
    """Get blank question"""
    try:
        # Get BLANK type id
        blank_type_id = get_blank_type_id()
        
        # Fetch question
        question_data = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("question_type", blank_type_id).execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="Question not found")

        return question_data.data[0]

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error fetching blank question: {str(e)}")

@router.put("/put/{question_id}", response_model=Dict[str, Any])
async def update_blank_question(question_id: int, question: BlankQuestionCreate):
    """Update blank question"""
    try:
        blank_type_id = get_blank_type_id()
        existing = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("question_type", blank_type_id).execute()
        if not existing.data:
            raise HTTPException(status_code=404, detail="Question not found")
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        question_data = {
            "question": question.question,
            "test_id": question.test_id,
            "difficulty": question.difficulty,
            "is_active": question.is_active,
            "last_edited_by": question.last_edited_by,
            "updated_at": now_utc,
            "correct_answer": question.correct_answer
        }
        question_response = supabase.table("test_pack_questions").update(question_data).eq("question_id", question_id).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to update question")
        return question_response.data[0]
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error updating blank question: {str(e)}")

@router.delete("/delete/{question_id}")
async def delete_blank_question(question_id: int):
    """Delete blank question"""
    try:
        # Get BLANK type id
        blank_type_id = get_blank_type_id()
        
        # Verify question exists
        existing = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("question_type", blank_type_id).execute()
        if not existing.data:
            raise HTTPException(status_code=404, detail="Question not found")

        # Delete question
        response = supabase.table("test_pack_questions").delete().eq("question_id", question_id).execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Question not found or already deleted")

        return {
            "status": "success",
            "message": f"Blank question {question_id} deleted successfully"
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error deleting blank question: {str(e)}")

# Add endpoint to get questions by test_id
@router.get("/get/{test_id}", response_model=List[Dict[str, Any]])
async def get_blank_questions_by_test(test_id: int):
    """Get all blank questions for a specific test"""
    try:
        # Get BLANK type id
        blank_type_id = get_blank_type_id()
        
        # Fetch questions
        questions_data = supabase.table("test_pack_questions").select("*").eq("test_id", test_id).eq("question_type", blank_type_id).order("question_number").execute()
        
        if not questions_data.data:
            return []

        return questions_data.data

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error fetching blank questions for test: {str(e)}")

# Variant-specific endpoints for placeholder
@router.get("/placeholder/get/{question_id}", response_model=Dict[str, Any])
async def get_blank_placeholder_question(question_id: int):
    """Get blank placeholder question"""
    return await get_blank_question(question_id)

@router.put("/placeholder/put/{question_id}", response_model=Dict[str, Any])
async def update_blank_placeholder_question(question_id: int, question: BlankQuestionCreate):
    """Update blank placeholder question"""
    return await update_blank_question(question_id, question)

@router.delete("/placeholder/delete/{question_id}")
async def delete_blank_placeholder_question(question_id: int):
    """Delete blank placeholder question"""
    return await delete_blank_question(question_id)

# Variant-specific endpoints for fill box
@router.get("/fill-box/get/{question_id}", response_model=Dict[str, Any])
async def get_blank_fill_box_question(question_id: int):
    """Get blank fill box question"""
    return await get_blank_question(question_id)

@router.put("/fill-box/put/{question_id}", response_model=Dict[str, Any])
async def update_blank_fill_box_question(question_id: int, question: BlankQuestionCreate):
    """Update blank fill box question"""
    return await update_blank_question(question_id, question)

@router.delete("/fill-box/delete/{question_id}")
async def delete_blank_fill_box_question(question_id: int):
    """Delete blank fill box question"""
    return await delete_blank_question(question_id) 