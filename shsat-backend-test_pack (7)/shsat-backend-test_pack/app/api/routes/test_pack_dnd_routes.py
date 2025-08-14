from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from app.db.supabase import supabase
import datetime

router = APIRouter(prefix="/api/test-pack/dnd", tags=["Test Pack DND"]) # TODO: change to /api/test-pack/questions/dnd      

# Pydantic models
class DnDBucket(BaseModel):
    label: str
    bucket_order: int = 0
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

class DnDChoice(BaseModel):
    label: str
    choice_order: int = 0
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

class DnDAssignment(BaseModel):
    choice_id: int
    bucket_id: int
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

class DnDQuestionCreate(BaseModel):
    question: str
    explanation: Optional[str] = None
    buckets: List[DnDBucket]
    choices: List[DnDChoice]
    assignments: List[DnDAssignment]
    test_id: int
    difficulty: int = 2
    is_active: bool = False
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    subject: Optional[str] = None
    question_category_id: Optional[int] = None
    column_headers: Optional[List[str]] = None

# Helper to get DND question_type id
def get_dnd_type_id():
    qt_resp = supabase.table('test_pack_question_type').select('id').eq('acronym', 'DND').single().execute()
    if not qt_resp.data or not qt_resp.data.get('id'):
        raise HTTPException(status_code=500, detail='DND question type not found')
    return qt_resp.data['id']

# Helper to get next question number for a test
def get_next_question_number(test_id: int) -> int:
    """Get the next question number for a specific test_id"""
    try:
        # Query for max question_number in this test, handle nulls properly (same as MC)
        query = supabase.table('test_pack_questions').select('question_number').eq('test_id', test_id)
        query = query.filter("question_number", "not.is", "null")
        query = query.order("question_number", desc=True).limit(1)
        max_qn_resp = query.execute()
        
        print(f"DEBUG: Getting next question number for test_id {test_id}")
        print(f"DEBUG: Query response: {max_qn_resp.data}")
        
        next_question_number = 1
        if max_qn_resp.data and len(max_qn_resp.data) > 0 and max_qn_resp.data[0]["question_number"]:
            next_question_number = max_qn_resp.data[0]["question_number"] + 1
            print(f"DEBUG: Found max question_number {max_qn_resp.data[0]['question_number']}, returning {next_question_number}")
        else:
            print(f"DEBUG: No questions found for test_id {test_id}, returning 1")
            
        return next_question_number
            
    except Exception as e:
        print(f"ERROR: Failed to get next question number for test_id {test_id}: {str(e)}")
        # If there's an error, return 1 as fallback
        return 1

# Debug endpoint to check database state
@router.get("/debug/{question_id}")
async def debug_dnd_question(question_id: int):
    """Debug endpoint to check database state for a DND question"""
    try:
        print(f"DEBUG: Checking database state for question_id: {question_id}")
        
        # Check if question exists
        question_data = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).execute()
        print(f"DEBUG: Question exists: {len(question_data.data) > 0}")
        if question_data.data:
            print(f"DEBUG: Question data: {question_data.data[0]}")
        
        # Check buckets
        buckets_data = supabase.table("test_pack_dnd_buckets").select("*").eq("question_id", question_id).execute()
        print(f"DEBUG: Buckets count: {len(buckets_data.data)}")
        print(f"DEBUG: Buckets data: {buckets_data.data}")
        
        # Check choices
        choices_data = supabase.table("test_pack_dnd_choices").select("*").eq("question_id", question_id).execute()
        print(f"DEBUG: Choices count: {len(choices_data.data)}")
        print(f"DEBUG: Choices data: {choices_data.data}")
        
        # Check assignments
        assignments_data = supabase.table("test_pack_dnd_assignments").select("*").eq("question_id", question_id).execute()
        print(f"DEBUG: Assignments count: {len(assignments_data.data)}")
        print(f"DEBUG: Assignments data: {assignments_data.data}")
        
        return {
            "question_exists": len(question_data.data) > 0,
            "question_data": question_data.data[0] if question_data.data else None,
            "buckets_count": len(buckets_data.data),
            "buckets_data": buckets_data.data,
            "choices_count": len(choices_data.data),
            "choices_data": choices_data.data,
            "assignments_count": len(assignments_data.data),
            "assignments_data": assignments_data.data
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error debugging DND question: {str(e)}")

# Helper to get next ID for any table
def get_next_id(table: str, id_col: str = "id") -> int:
    """Get the next ID for a table to avoid primary key conflicts"""
    try:
        resp = supabase.table(table).select(id_col).order(id_col, desc=True).limit(1).execute()
        if resp.data and len(resp.data) > 0:
            return resp.data[0][id_col] + 1
        return 1
    except Exception as e:
        print(f"ERROR: Failed to get next ID for table {table}: {str(e)}")
        return 1

@router.post("/create/two-buckets-single", response_model=Dict[str, Any])
async def create_dnd_single_question(question: DnDQuestionCreate):
    """Create DND single question (two buckets, single choice)"""
    try:
        # Get DND type id
        dnd_type_id = get_dnd_type_id()
        
        # Get new question_id
        max_id_resp = supabase.table('test_pack_questions').select('question_id').order('question_id', desc=True).limit(1).execute()
        if max_id_resp.data and len(max_id_resp.data) > 0:
            new_id = max_id_resp.data[0]['question_id'] + 1
        else:
            new_id = 1

        # Get next question number for this test
        new_question_number = get_next_question_number(question.test_id)

        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        
        # Create question
        question_data = {
            "question_id": new_id,
            "question": question.question,
            "question_type": dnd_type_id,
            "question_category": "two_buckets_single",
            "test_id": question.test_id,
            "difficulty": question.difficulty,
            "question_number": new_question_number,
            "is_active": question.is_active,
            "created_by": question.created_by,
            "last_edited_by": question.last_edited_by,
            "created_at": now_utc,
            "updated_at": now_utc,
            "subject": question.subject,
            "question_category_id": question.question_category_id,
        }
        question_response = supabase.table("test_pack_questions").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["question_id"]

        # Create buckets
        bucket_ids = []
        next_bucket_id = get_next_id("test_pack_dnd_buckets")
        for bucket in question.buckets:
            bucket_data = {
                "id": next_bucket_id,
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": bucket.created_by or question.created_by,
                "last_edited_by": bucket.last_edited_by or question.last_edited_by
            }
            bucket_response = supabase.table("test_pack_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(next_bucket_id)
            next_bucket_id += 1

        # Create choices
        choice_ids = []
        next_choice_id = get_next_id("test_pack_dnd_choices")
        for choice in question.choices:
            choice_data = {
                "id": next_choice_id,
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": choice.created_by or question.created_by,
                "last_edited_by": choice.last_edited_by or question.last_edited_by
            }
            choice_response = supabase.table("test_pack_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(next_choice_id)
            next_choice_id += 1

        # Create assignments - deduplicate by choice_id to avoid constraint violations
        next_assignment_id = get_next_id("test_pack_dnd_assignments")
        seen_choice_ids = set()
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                
                # Skip if this choice_id already has an assignment for this question
                if actual_choice_id in seen_choice_ids:
                    print(f"Skipping duplicate assignment for choice_id {actual_choice_id} in question {question_id}")
                    continue
                    
                seen_choice_ids.add(actual_choice_id)
                assignment_data = {
                    "id": next_assignment_id,
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": assignment.created_by or question.created_by,
                    "last_edited_by": assignment.last_edited_by or question.last_edited_by
                }
                assignment_response = supabase.table("test_pack_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
                next_assignment_id += 1

        # Fetch complete question data
        return await get_dnd_question(question_id)

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating DND single question: {str(e)}")

@router.get("/get/{question_id}", response_model=Dict[str, Any])
async def get_dnd_question(question_id: int):
    """Get DND question with all its components"""
    try:
        # Get DND type id
        dnd_type_id = get_dnd_type_id()
        
        # Fetch question
        question_data = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("question_type", dnd_type_id).execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="Question not found")

        question_obj = question_data.data[0]
        print(f"DEBUG: Found question: {question_obj}")
        
        # Ensure question_category is always present in the returned object for frontend rendering
        if "question_category" not in question_obj:
            question_obj["question_category"] = None  # or set a default if needed

        # Fetch related data
        print(f"DEBUG: Fetching buckets for question_id: {question_id}")
        buckets_data = supabase.table("test_pack_dnd_buckets").select("*").eq("question_id", question_id).order("bucket_order").execute()
        print(f"DEBUG: Buckets query result: {buckets_data.data}")
        
        # Patch: fetch choices from answer_choices for mc_drag_drop
        if question_obj.get("question_category") == "drag_drop":
            print(f"DEBUG: Fetching choices from answer_choices for drag_drop")
            choices_data = supabase.table("test_pack_answer_choices") \
                .select("*") \
                .eq("question_id", question_id) \
                .order("display_order") \
                .execute()
        else:
            print(f"DEBUG: Fetching choices from test_pack_dnd_choices")
            choices_data = supabase.table("test_pack_dnd_choices").select("*").eq("question_id", question_id).order("choice_order").execute()
        print(f"DEBUG: Choices query result: {choices_data.data}")
        
        print(f"DEBUG: Fetching assignments for question_id: {question_id}")
        assignments_data = supabase.table("test_pack_dnd_assignments").select("*").eq("question_id", question_id).execute()
        print(f"DEBUG: Assignments query result: {assignments_data.data}")

        result = {
            "question": question_obj,
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }
        
        # Debug logging
        print(f"DEBUG: Returning DND question data for question_id {question_id}")
        print(f"DEBUG: Question: {question_obj}")
        print(f"DEBUG: Buckets count: {len(buckets_data.data)}")
        print(f"DEBUG: Choices count: {len(choices_data.data)}")
        print(f"DEBUG: Assignments count: {len(assignments_data.data)}")
        print(f"DEBUG: Buckets: {buckets_data.data}")
        print(f"DEBUG: Choices: {choices_data.data}")
        print(f"DEBUG: Assignments: {assignments_data.data}")
        
        return result

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error fetching DND question: {str(e)}")

@router.put("/put/{question_id}", response_model=Dict[str, Any])
async def update_dnd_question(question_id: int, question: DnDQuestionCreate):
    """Update DND question and all its components"""
    try:
        # Get DND type id
        dnd_type_id = get_dnd_type_id()
        
        # Verify question exists
        existing = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("question_type", dnd_type_id).execute()
        if not existing.data:
            raise HTTPException(status_code=404, detail="Question not found")

        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        
        # Update question
        question_data = {
            "question": question.question,
            "test_id": question.test_id,
            "difficulty": question.difficulty,
            "is_active": question.is_active,
            "last_edited_by": question.last_edited_by,
            "updated_at": now_utc
        }
        question_response = supabase.table("test_pack_questions").update(question_data).eq("question_id", question_id).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to update question")

        # Delete existing related data (cascade will handle this)
        supabase.table("test_pack_dnd_assignments").delete().eq("question_id", question_id).execute()
        supabase.table("test_pack_dnd_choices").delete().eq("question_id", question_id).execute()
        supabase.table("test_pack_dnd_buckets").delete().eq("question_id", question_id).execute()

        # Create new buckets
        bucket_ids = []
        next_bucket_id = get_next_id("test_pack_dnd_buckets")
        for bucket in question.buckets:
            bucket_data = {
                "id": next_bucket_id,
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": bucket.created_by or question.created_by,
                "last_edited_by": bucket.last_edited_by or question.last_edited_by
            }
            bucket_response = supabase.table("test_pack_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(next_bucket_id)
            next_bucket_id += 1

        # Create new choices
        choice_ids = []
        next_choice_id = get_next_id("test_pack_dnd_choices")
        for choice in question.choices:
            choice_data = {
                "id": next_choice_id,
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": choice.created_by or question.created_by,
                "last_edited_by": choice.last_edited_by or question.last_edited_by
            }
            choice_response = supabase.table("test_pack_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(next_choice_id)
            next_choice_id += 1

        # Create new assignments - deduplicate by choice_id to avoid constraint violations
        next_assignment_id = get_next_id("test_pack_dnd_assignments")
        seen_choice_ids = set()
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                
                # Skip if this choice_id already has an assignment for this question
                if actual_choice_id in seen_choice_ids:
                    print(f"Skipping duplicate assignment for choice_id {actual_choice_id} in question {question_id}")
                    continue
                    
                seen_choice_ids.add(actual_choice_id)
                assignment_data = {
                    "id": next_assignment_id,
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": assignment.created_by or question.created_by,
                    "last_edited_by": assignment.last_edited_by or question.last_edited_by
                }
                assignment_response = supabase.table("test_pack_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
                next_assignment_id += 1

        # Fetch and return updated data
        return await get_dnd_question(question_id)

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error updating DND question: {str(e)}")

@router.delete("/delete/{question_id}")
async def delete_dnd_question(question_id: int):
    """Delete DND question and all its components"""
    try:
        # Get DND type id
        dnd_type_id = get_dnd_type_id()
        
        # Verify question exists
        existing = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("question_type", dnd_type_id).execute()
        if not existing.data:
            raise HTTPException(status_code=404, detail="Question not found")

        # Delete question (cascade will handle related data)
        response = supabase.table("test_pack_questions").delete().eq("question_id", question_id).execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Question not found or already deleted")

        return {
            "status": "success",
            "message": f"DND question {question_id} and all related data deleted successfully"
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error deleting DND question: {str(e)}")

@router.post("/create/two-buckets-multi", response_model=Dict[str, Any])
async def create_dnd_multi_question(question: DnDQuestionCreate):
    """Create DND multi question (two buckets, multiple choices)"""
    try:
        # Get DND type id
        dnd_type_id = get_dnd_type_id()
        
        # Get new question_id
        max_id_resp = supabase.table('test_pack_questions').select('question_id').order('question_id', desc=True).limit(1).execute()
        if max_id_resp.data and len(max_id_resp.data) > 0:
            new_id = max_id_resp.data[0]['question_id'] + 1
        else:
            new_id = 1

        # Get next question number for this test
        new_question_number = get_next_question_number(question.test_id)

        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        
        # Create question
        question_data = {
            "question_id": new_id,
            "question": question.question,
            "question_type": dnd_type_id,
            "question_category": "two_buckets_multi",
            "test_id": question.test_id,
            "difficulty": question.difficulty,
            "question_number": new_question_number,
            "is_active": question.is_active,
            "created_by": question.created_by,
            "last_edited_by": question.last_edited_by,
            "created_at": now_utc,
            "updated_at": now_utc,
            "subject": question.subject,
            "question_category_id": question.question_category_id,
        }
        question_response = supabase.table("test_pack_questions").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["question_id"]

        # Create buckets
        bucket_ids = []
        next_bucket_id = get_next_id("test_pack_dnd_buckets")
        for bucket in question.buckets:
            bucket_data = {
                "id": next_bucket_id,
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": bucket.created_by or question.created_by,
                "last_edited_by": bucket.last_edited_by or question.last_edited_by
            }
            bucket_response = supabase.table("test_pack_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(next_bucket_id)
            next_bucket_id += 1

        # Create choices
        choice_ids = []
        next_choice_id = get_next_id("test_pack_dnd_choices")
        for choice in question.choices:
            choice_data = {
                "id": next_choice_id,
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": choice.created_by or question.created_by,
                "last_edited_by": choice.last_edited_by or question.last_edited_by
            }
            choice_response = supabase.table("test_pack_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(next_choice_id)
            next_choice_id += 1

        # Create assignments - deduplicate by choice_id to avoid constraint violations
        next_assignment_id = get_next_id("test_pack_dnd_assignments")
        seen_choice_ids = set()
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                
                # Skip if this choice_id already has an assignment for this question
                if actual_choice_id in seen_choice_ids:
                    print(f"Skipping duplicate assignment for choice_id {actual_choice_id} in question {question_id}")
                    continue
                    
                seen_choice_ids.add(actual_choice_id)
                assignment_data = {
                    "id": next_assignment_id,
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": assignment.created_by or question.created_by,
                    "last_edited_by": assignment.last_edited_by or question.last_edited_by
                }
                assignment_response = supabase.table("test_pack_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
                next_assignment_id += 1

        # Fetch complete question data
        return await get_dnd_question(question_id)

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating DND multi question: {str(e)}")

@router.post("/create/one-bucket-multi", response_model=Dict[str, Any])
async def create_dnd_one_bucket_multi_question(question: DnDQuestionCreate):
    """Create DND one bucket multi question (one bucket, multiple choices)"""
    try:
        # Get DND type id
        dnd_type_id = get_dnd_type_id()
        
        # Get new question_id
        max_id_resp = supabase.table('test_pack_questions').select('question_id').order('question_id', desc=True).limit(1).execute()
        if max_id_resp.data and len(max_id_resp.data) > 0:
            new_id = max_id_resp.data[0]['question_id'] + 1
        else:
            new_id = 1

        # Get next question number for this test
        new_question_number = get_next_question_number(question.test_id)

        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        
        # Create question
        question_data = {
            "question_id": new_id,
            "question": question.question,
            "question_type": dnd_type_id,
            "question_category": "one_bucket_multi",
            "test_id": question.test_id,
            "difficulty": question.difficulty,
            "question_number": new_question_number,
            "is_active": question.is_active,
            "created_by": question.created_by,
            "last_edited_by": question.last_edited_by,
            "created_at": now_utc,
            "updated_at": now_utc,
            "subject": question.subject,
            "question_category_id": question.question_category_id,
        }
        question_response = supabase.table("test_pack_questions").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["question_id"]

        # Create buckets
        bucket_ids = []
        next_bucket_id = get_next_id("test_pack_dnd_buckets")
        for bucket in question.buckets:
            bucket_data = {
                "id": next_bucket_id,
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": bucket.created_by or question.created_by,
                "last_edited_by": bucket.last_edited_by or question.last_edited_by
            }
            bucket_response = supabase.table("test_pack_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(next_bucket_id)
            next_bucket_id += 1

        # Create choices
        choice_ids = []
        next_choice_id = get_next_id("test_pack_dnd_choices")
        for choice in question.choices:
            choice_data = {
                "id": next_choice_id,
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": choice.created_by or question.created_by,
                "last_edited_by": choice.last_edited_by or question.last_edited_by
            }
            choice_response = supabase.table("test_pack_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(next_choice_id)
            next_choice_id += 1

        # Create assignments - deduplicate by choice_id to avoid constraint violations
        next_assignment_id = get_next_id("test_pack_dnd_assignments")
        seen_choice_ids = set()
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                
                # Skip if this choice_id already has an assignment for this question
                if actual_choice_id in seen_choice_ids:
                    print(f"Skipping duplicate assignment for choice_id {actual_choice_id} in question {question_id}")
                    continue
                    
                seen_choice_ids.add(actual_choice_id)
                assignment_data = {
                    "id": next_assignment_id,
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": assignment.created_by or question.created_by,
                    "last_edited_by": assignment.last_edited_by or question.last_edited_by
                }
                assignment_response = supabase.table("test_pack_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
                next_assignment_id += 1

        # Fetch complete question data
        return await get_dnd_question(question_id)

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating DND one bucket multi question: {str(e)}")

@router.post("/create/mc-style", response_model=Dict[str, Any])
async def create_mc_drag_drop_question(question: DnDQuestionCreate):
    """Create MC Drag & Drop question - like DND but with MC-style choices"""
    try:
        # Get DND type id
        dnd_type_id = get_dnd_type_id()
        
        # Get new question_id
        max_id_resp = supabase.table('test_pack_questions').select('question_id').order('question_id', desc=True).limit(1).execute()
        if max_id_resp.data and len(max_id_resp.data) > 0:
            new_id = max_id_resp.data[0]['question_id'] + 1
        else:
            new_id = 1

        # Get next question number for this test
        new_question_number = get_next_question_number(question.test_id)

        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        
        # Create question
        question_data = {
            "question_id": new_id,
            "question": question.question,
            "question_type": dnd_type_id,
            "question_category": "drag_drop",
            "test_id": question.test_id,
            "difficulty": question.difficulty,
            "question_number": new_question_number,
            "is_active": question.is_active,
            "created_by": question.created_by,
            "last_edited_by": question.last_edited_by,
            "created_at": now_utc,
            "updated_at": now_utc,
            "subject": question.subject,
            "question_category_id": question.question_category_id,
        }
        question_response = supabase.table("test_pack_questions").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["question_id"]

        # Create buckets
        bucket_ids = []
        next_bucket_id = get_next_id("test_pack_dnd_buckets")
        for bucket in question.buckets:
            bucket_data = {
                "id": next_bucket_id,
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": bucket.created_by or question.created_by,
                "last_edited_by": bucket.last_edited_by or question.last_edited_by
            }
            bucket_response = supabase.table("test_pack_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(next_bucket_id)
            next_bucket_id += 1

        # Create choices
        choice_ids = []
        next_choice_id = get_next_id("test_pack_dnd_choices")
        for choice in question.choices:
            choice_data = {
                "id": next_choice_id,
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": choice.created_by or question.created_by,
                "last_edited_by": choice.last_edited_by or question.last_edited_by
            }
            choice_response = supabase.table("test_pack_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(next_choice_id)
            next_choice_id += 1

        # Create assignments - deduplicate by choice_id to avoid constraint violations
        next_assignment_id = get_next_id("test_pack_dnd_assignments")
        seen_choice_ids = set()
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                
                # Skip if this choice_id already has an assignment for this question
                if actual_choice_id in seen_choice_ids:
                    print(f"Skipping duplicate assignment for choice_id {actual_choice_id} in question {question_id}")
                    continue
                    
                seen_choice_ids.add(actual_choice_id)
                assignment_data = {
                    "id": next_assignment_id,
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": assignment.created_by or question.created_by,
                    "last_edited_by": assignment.last_edited_by or question.last_edited_by
                }
                assignment_response = supabase.table("test_pack_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
                next_assignment_id += 1

        # Fetch complete question data
        return await get_dnd_question(question_id)

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating MC Drag & Drop question: {str(e)}")

@router.post("/create/fill-blanks", response_model=Dict[str, Any])
async def create_blank_box_question(question: DnDQuestionCreate):
    """Create Blank Box question - Fill in the blank with drag & drop interface"""
    try:
        # Get DND type id
        dnd_type_id = get_dnd_type_id()
        
        # Get new question_id
        max_id_resp = supabase.table('test_pack_questions').select('question_id').order('question_id', desc=True).limit(1).execute()
        if max_id_resp.data and len(max_id_resp.data) > 0:
            new_id = max_id_resp.data[0]['question_id'] + 1
        else:
            new_id = 1

        # Get next question number for this test
        new_question_number = get_next_question_number(question.test_id)

        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        
        # Create question
        question_data = {
            "question_id": new_id,
            "question": question.question,
            "question_type": dnd_type_id,
            "question_category": "blank_box",
            "test_id": question.test_id,
            "difficulty": question.difficulty,
            "question_number": new_question_number,
            "is_active": question.is_active,
            "created_by": question.created_by,
            "last_edited_by": question.last_edited_by,
            "created_at": now_utc,
            "updated_at": now_utc,
            "subject": question.subject,
            "question_category_id": question.question_category_id,
        }
        question_response = supabase.table("test_pack_questions").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["question_id"]

        # Create buckets (blank spaces)
        bucket_ids = []
        next_bucket_id = get_next_id("test_pack_dnd_buckets")
        for bucket in question.buckets:
            bucket_data = {
                "id": next_bucket_id,
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": bucket.created_by or question.created_by,
                "last_edited_by": bucket.last_edited_by or question.last_edited_by
            }
            bucket_response = supabase.table("test_pack_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(next_bucket_id)
            next_bucket_id += 1

        # Create choices (words/phrases)
        choice_ids = []
        next_choice_id = get_next_id("test_pack_dnd_choices")
        for choice in question.choices:
            choice_data = {
                "id": next_choice_id,
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": choice.created_by or question.created_by,
                "last_edited_by": choice.last_edited_by or question.last_edited_by
            }
            choice_response = supabase.table("test_pack_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(next_choice_id)
            next_choice_id += 1

        # Create assignments - deduplicate by choice_id to avoid constraint violations
        next_assignment_id = get_next_id("test_pack_dnd_assignments")
        seen_choice_ids = set()
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                
                # Skip if this choice_id already has an assignment for this question
                if actual_choice_id in seen_choice_ids:
                    print(f"Skipping duplicate assignment for choice_id {actual_choice_id} in question {question_id}")
                    continue
                    
                seen_choice_ids.add(actual_choice_id)
                assignment_data = {
                    "id": next_assignment_id,
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": assignment.created_by or question.created_by,
                    "last_edited_by": assignment.last_edited_by or question.last_edited_by
                }
                assignment_response = supabase.table("test_pack_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
                next_assignment_id += 1

        # Fetch complete question data
        return await get_dnd_question(question_id)

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating Blank Box question: {str(e)}")

@router.post("/create/table-dnd", response_model=Dict[str, Any])
async def create_table_dnd_question(question: DnDQuestionCreate):
    """Create Table DND question (any number of buckets, custom column headers)"""
    try:
        dnd_type_id = get_dnd_type_id()
        # Get new question_id
        max_id_resp = supabase.table('test_pack_questions').select('question_id').order('question_id', desc=True).limit(1).execute()
        if max_id_resp.data and len(max_id_resp.data) > 0:
            new_id = max_id_resp.data[0]['question_id'] + 1
        else:
            new_id = 1
        new_question_number = get_next_question_number(question.test_id)
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        # Store column_headers as JSON/text (add migration if needed)
        question_data = {
            "question_id": new_id,
            "question": question.question,
            "question_type": dnd_type_id,
            "question_category": "table_dnd",
            "test_id": question.test_id,
            "difficulty": question.difficulty,
            "question_number": new_question_number,
            "is_active": question.is_active,
            "created_by": question.created_by,
            "last_edited_by": question.last_edited_by,
            "created_at": now_utc,
            "updated_at": now_utc,
            "subject": question.subject,
            "question_category_id": question.question_category_id,
            "column_headers": question.column_headers if question.column_headers else ["Row", "Answer"],
        }
        question_response = supabase.table("test_pack_questions").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["question_id"]
        # Create buckets
        bucket_ids = []
        next_bucket_id = get_next_id("test_pack_dnd_buckets")
        for bucket in question.buckets:
            bucket_data = {
                "id": next_bucket_id,
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": bucket.created_by or question.created_by,
                "last_edited_by": bucket.last_edited_by or question.last_edited_by
            }
            bucket_response = supabase.table("test_pack_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(next_bucket_id)
            next_bucket_id += 1
        # Create choices
        choice_ids = []
        next_choice_id = get_next_id("test_pack_dnd_choices")
        for choice in question.choices:
            choice_data = {
                "id": next_choice_id,
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": choice.created_by or question.created_by,
                "last_edited_by": choice.last_edited_by or question.last_edited_by
            }
            choice_response = supabase.table("test_pack_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(next_choice_id)
            next_choice_id += 1
        # Create assignments - deduplicate by choice_id to avoid constraint violations
        next_assignment_id = get_next_id("test_pack_dnd_assignments")
        seen_choice_ids = set()
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                
                # Skip if this choice_id already has an assignment for this question
                if actual_choice_id in seen_choice_ids:
                    print(f"Skipping duplicate assignment for choice_id {actual_choice_id} in question {question_id}")
                    continue
                    
                seen_choice_ids.add(actual_choice_id)
                assignment_data = {
                    "id": next_assignment_id,
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": assignment.created_by or question.created_by,
                    "last_edited_by": assignment.last_edited_by or question.last_edited_by
                }
                assignment_response = supabase.table("test_pack_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
                next_assignment_id += 1
        # Fetch complete question data
        return await get_dnd_question(question_id)
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating Table DND question: {str(e)}")

# Add endpoint to get questions by test_id
@router.get("/get/{test_id}", response_model=List[Dict[str, Any]])
async def get_dnd_questions_by_test(test_id: int):
    """Get all DND questions for a specific test"""
    try:
        # Get DND type id
        dnd_type_id = get_dnd_type_id()
        
        # Fetch questions
        questions_data = supabase.table("test_pack_questions").select("*").eq("test_id", test_id).eq("question_type", dnd_type_id).order("question_number").execute()
        
        if not questions_data.data:
            return []

        result = []
        for q in questions_data.data:
            # Fetch related data for each question
            buckets_data = supabase.table("test_pack_dnd_buckets").select("*").eq("question_id", q["question_id"]).order("bucket_order").execute()
            choices_data = supabase.table("test_pack_dnd_choices").select("*").eq("question_id", q["question_id"]).order("choice_order").execute()
            assignments_data = supabase.table("test_pack_dnd_assignments").select("*").eq("question_id", q["question_id"]).execute()

            result.append({
                "question": q,
                "buckets": buckets_data.data,
                "choices": choices_data.data,
                "assignments": assignments_data.data
            })

        return result

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error fetching DND questions for test: {str(e)}")

# Variant-specific endpoints for two buckets single
@router.get("/two-buckets-single/{question_id}", response_model=Dict[str, Any])
async def get_dnd_single_question(question_id: int):
    """Get DND single question with all its components"""
    return await get_dnd_question(question_id)

@router.put("/two-buckets-single/{question_id}", response_model=Dict[str, Any])
async def update_dnd_single_question(question_id: int, question: DnDQuestionCreate):
    """Update DND single question and all its components"""
    return await update_dnd_question(question_id, question)

@router.delete("/two-buckets-single/{question_id}")
async def delete_dnd_single_question(question_id: int):
    """Delete DND single question and all its components"""
    return await delete_dnd_question(question_id)

# Variant-specific endpoints for two buckets multi
@router.get("/two-buckets-multi/{question_id}", response_model=Dict[str, Any])
async def get_dnd_multi_question(question_id: int):
    """Get DND multi question with all its components"""
    return await get_dnd_question(question_id)

@router.put("/two-buckets-multi/{question_id}", response_model=Dict[str, Any])
async def update_dnd_multi_question(question_id: int, question: DnDQuestionCreate):
    """Update DND multi question and all its components"""
    return await update_dnd_question(question_id, question)

@router.delete("/two-buckets-multi/{question_id}")
async def delete_dnd_multi_question(question_id: int):
    """Delete DND multi question and all its components"""
    return await delete_dnd_question(question_id)

# Variant-specific endpoints for one bucket multi
@router.get("/one-bucket-multi/{question_id}", response_model=Dict[str, Any])
async def get_dnd_one_bucket_multi_question(question_id: int):
    """Get DND one bucket multi question with all its components"""
    return await get_dnd_question(question_id)

@router.put("/one-bucket-multi/{question_id}", response_model=Dict[str, Any])
async def update_dnd_one_bucket_multi_question(question_id: int, question: DnDQuestionCreate):
    """Update DND one bucket multi question and all its components"""
    return await update_dnd_question(question_id, question)

@router.delete("/one-bucket-multi/{question_id}")
async def delete_dnd_one_bucket_multi_question(question_id: int):
    """Delete DND one bucket multi question and all its components"""
    return await delete_dnd_question(question_id)

# Variant-specific endpoints for one bucket single
@router.post("/create/one-bucket-single", response_model=Dict[str, Any])
async def create_dnd_one_bucket_single_question(question: DnDQuestionCreate):
    """Create DND one bucket single question (one bucket, single choice)"""
    try:
        # Get DND type id
        dnd_type_id = get_dnd_type_id()
        
        # Get new question_id
        max_id_resp = supabase.table('test_pack_questions').select('question_id').order('question_id', desc=True).limit(1).execute()
        if max_id_resp.data and len(max_id_resp.data) > 0:
            new_id = max_id_resp.data[0]['question_id'] + 1
        else:
            new_id = 1

        # Get next question number for this test
        new_question_number = get_next_question_number(question.test_id)

        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        
        # Create question
        question_data = {
            "question_id": new_id,
            "question": question.question,
            "question_type": dnd_type_id,
            "question_category": "one_bucket_single",
            "test_id": question.test_id,
            "difficulty": question.difficulty,
            "question_number": new_question_number,
            "is_active": question.is_active,
            "created_by": question.created_by,
            "last_edited_by": question.last_edited_by,
            "created_at": now_utc,
            "updated_at": now_utc,
            "subject": question.subject,
            "question_category_id": question.question_category_id,
        }
        question_response = supabase.table("test_pack_questions").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["question_id"]

        # Create buckets
        bucket_ids = []
        next_bucket_id = get_next_id("test_pack_dnd_buckets")
        for bucket in question.buckets:
            bucket_data = {
                "id": next_bucket_id,
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": bucket.created_by or question.created_by,
                "last_edited_by": bucket.last_edited_by or question.last_edited_by
            }
            bucket_response = supabase.table("test_pack_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(next_bucket_id)
            next_bucket_id += 1

        # Create choices
        choice_ids = []
        next_choice_id = get_next_id("test_pack_dnd_choices")
        for choice in question.choices:
            choice_data = {
                "id": next_choice_id,
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": choice.created_by or question.created_by,
                "last_edited_by": choice.last_edited_by or question.last_edited_by
            }
            choice_response = supabase.table("test_pack_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(next_choice_id)
            next_choice_id += 1

        # Create assignments - ensure only one choice per bucket for single assignment
        next_assignment_id = get_next_id("test_pack_dnd_assignments")
        bucket_assignments = {}  # Track assignments per bucket to ensure single assignment
        
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                
                # Check if bucket already has an assignment (single assignment rule)
                if actual_bucket_id in bucket_assignments:
                    # Skip this assignment as bucket already has one
                    continue
                
                assignment_data = {
                    "id": next_assignment_id,
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": assignment.created_by or question.created_by,
                    "last_edited_by": assignment.last_edited_by or question.last_edited_by
                }
                assignment_response = supabase.table("test_pack_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
                
                bucket_assignments[actual_bucket_id] = actual_choice_id
                next_assignment_id += 1
            else:
                raise HTTPException(status_code=400, detail=f"Invalid assignment: choice_id={assignment.choice_id}, bucket_id={assignment.bucket_id}")

        # Fetch complete question data
        question_data = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).execute()
        buckets_data = supabase.table("test_pack_dnd_buckets").select("*").eq("question_id", question_id).order("bucket_order").execute()
        choices_data = supabase.table("test_pack_dnd_choices").select("*").eq("question_id", question_id).order("choice_order").execute()
        assignments_data = supabase.table("test_pack_dnd_assignments").select("*").eq("question_id", question_id).execute()

        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating DND one bucket single question: {str(e)}")

@router.get("/one-bucket-single/{question_id}", response_model=Dict[str, Any])
async def get_dnd_one_bucket_single_question(question_id: int):
    """Get DND one bucket single question with all its components"""
    return await get_dnd_question(question_id)

@router.put("/one-bucket-single/{question_id}", response_model=Dict[str, Any])
async def update_dnd_one_bucket_single_question(question_id: int, question: DnDQuestionCreate):
    """Update DND one bucket single question and all its components"""
    return await update_dnd_question(question_id, question)

@router.delete("/one-bucket-single/{question_id}")
async def delete_dnd_one_bucket_single_question(question_id: int):
    """Delete DND one bucket single question and all its components"""
    return await delete_dnd_question(question_id)

# Variant-specific endpoints for MC style
@router.get("/mc-style/{question_id}", response_model=Dict[str, Any])
async def get_mc_drag_drop_question(question_id: int):
    """Get MC drag drop question with all its components"""
    return await get_dnd_question(question_id)

@router.put("/mc-style/{question_id}", response_model=Dict[str, Any])
async def update_mc_drag_drop_question(question_id: int, question: DnDQuestionCreate):
    """Update MC drag drop question and all its components"""
    return await update_dnd_question(question_id, question)

@router.delete("/mc-style/{question_id}")
async def delete_mc_drag_drop_question(question_id: int):
    """Delete MC drag drop question and all its components"""
    return await delete_dnd_question(question_id)

# Variant-specific endpoints for fill blanks
@router.get("/fill-blanks/{question_id}", response_model=Dict[str, Any])
async def get_blank_box_question(question_id: int):
    """Get blank box question with all its components"""
    return await get_dnd_question(question_id)

@router.put("/fill-blanks/{question_id}", response_model=Dict[str, Any])
async def update_blank_box_question(question_id: int, question: DnDQuestionCreate):
    """Update blank box question and all its components"""
    return await update_dnd_question(question_id, question)

@router.delete("/fill-blanks/{question_id}")
async def delete_blank_box_question(question_id: int):
    """Delete blank box question and all its components"""
    return await delete_dnd_question(question_id) 

@router.post("/admin/repair-dnd-questions", tags=["Admin"])
async def repair_dnd_questions():
    """
    Scan all DND questions in test_pack_questions and ensure each has at least 2 buckets, 3 choices, and assignments.
    If missing, insert default buckets, choices, and assignments.
    """
    try:
        # Get DND type id
        dnd_type_id = get_dnd_type_id()
        # Get all DND questions
        questions_resp = supabase.table("test_pack_questions").select("question_id, question_category").eq("question_type", dnd_type_id).execute()
        repaired = []
        for q in questions_resp.data:
            qid = q["question_id"]
            category = q.get("question_category", "two_buckets_single")
            # Check for buckets
            buckets_resp = supabase.table("test_pack_dnd_buckets").select("id").eq("question_id", qid).execute()
            if not buckets_resp.data:
                # Insert default buckets
                next_bucket_id = get_next_id("test_pack_dnd_buckets")
                if category == "one_bucket_multi":
                    buckets = [{"id": next_bucket_id, "question_id": qid, "label": "Bucket", "bucket_order": 1}]
                elif category == "mc_drag_drop":
                    buckets = [{"id": next_bucket_id, "question_id": qid, "label": "Answer Area", "bucket_order": 1}]
                else:
                    buckets = [
                        {"id": next_bucket_id, "question_id": qid, "label": "Bucket 1", "bucket_order": 1},
                        {"id": next_bucket_id+1, "question_id": qid, "label": "Bucket 2", "bucket_order": 2}
                    ]
                for b in buckets:
                    supabase.table("test_pack_dnd_buckets").insert(b).execute()
                repaired.append({"question_id": qid, "fixed": "buckets"})
            # Check for choices
            choices_resp = supabase.table("test_pack_dnd_choices").select("id").eq("question_id", qid).execute()
            if not choices_resp.data:
                next_choice_id = get_next_id("test_pack_dnd_choices")
                choices = [
                    {"id": next_choice_id, "question_id": qid, "label": "Choice 1", "choice_order": 1},
                    {"id": next_choice_id+1, "question_id": qid, "label": "Choice 2", "choice_order": 2},
                    {"id": next_choice_id+2, "question_id": qid, "label": "Choice 3", "choice_order": 3}
                ]
                for c in choices:
                    supabase.table("test_pack_dnd_choices").insert(c).execute()
                repaired.append({"question_id": qid, "fixed": "choices"})
            # Check for assignments
            assignments_resp = supabase.table("test_pack_dnd_assignments").select("id").eq("question_id", qid).execute()
            if not assignments_resp.data:
                # Get bucket and choice IDs
                buckets = supabase.table("test_pack_dnd_buckets").select("id").eq("question_id", qid).order("bucket_order").execute().data
                choices = supabase.table("test_pack_dnd_choices").select("id").eq("question_id", qid).order("choice_order").execute().data
                if not buckets or not choices:
                    continue
                next_assignment_id = get_next_id("test_pack_dnd_assignments")
                # Default assignments: assign each choice to first bucket
                for idx, c in enumerate(choices):
                    assignment = {
                        "id": next_assignment_id,
                        "question_id": qid,
                        "choice_id": c["id"],
                        "bucket_id": buckets[0]["id"],
                    }
                    supabase.table("test_pack_dnd_assignments").insert(assignment).execute()
                    next_assignment_id += 1
                repaired.append({"question_id": qid, "fixed": "assignments"})
        return {"status": "success", "repaired": repaired}
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"status": "error", "error": str(e)} 

@router.get("/table_dnd/get/{question_id}", response_model=Dict[str, Any])
async def get_table_dnd_question(question_id: int):
    """Get Table DND question with all its components"""
    return await get_dnd_question(question_id)

@router.put("/table_dnd/put/{question_id}", response_model=Dict[str, Any])
async def update_table_dnd_question(question_id: int, question: DnDQuestionCreate):
    """Update Table DND question and all its components"""
    return await update_dnd_question(question_id, question) 