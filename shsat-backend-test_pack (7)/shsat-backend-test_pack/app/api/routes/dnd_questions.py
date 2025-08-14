from fastapi import APIRouter, HTTPException
from typing import Dict, Any
from app.db.supabase import supabase
from app.models.pre_shsat_question import DnDQuestionCreate

router = APIRouter()

@router.post("/dnd_single", response_model=Dict[str, Any])
async def create_dnd_question(question: DnDQuestionCreate):
    try:
        # 1. Create the question
        question_data = {
            "question": question.question,
            "question_type": "DND",
            "question_category": "two_buckets_single",
            "explanation": question.explanation,
            "created_by": getattr(question, 'created_by', 'system'),
            "last_edited_by": getattr(question, 'last_edited_by', 'system'),
        }
        question_response = supabase.table("pre_shsat_questions_clone").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["id"]

        # 2. Create buckets
        bucket_ids = []
        for bucket in question.buckets:
            bucket_data = {
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": getattr(bucket, 'created_by', 'system'),
                "last_edited_by": getattr(bucket, 'last_edited_by', 'system'),
            }
            bucket_response = supabase.table("pre_shsat_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(bucket_response.data[0]["id"])

        # 3. Create choices
        choice_ids = []
        for choice in question.choices:
            choice_data = {
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": getattr(choice, 'created_by', 'system'),
                "last_edited_by": getattr(choice, 'last_edited_by', 'system'),
            }
            choice_response = supabase.table("pre_shsat_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(choice_response.data[0]["id"])

        # 4. Create assignments - map array indices to actual database IDs
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                assignment_data = {
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": getattr(assignment, 'created_by', 'system'),
                    "last_edited_by": getattr(assignment, 'last_edited_by', 'system'),
                }
                assignment_response = supabase.table("pre_shsat_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
            else:
                raise HTTPException(status_code=400, detail=f"Invalid assignment: choice_id={assignment.choice_id}, bucket_id={assignment.bucket_id}")

        # Fetch complete question data
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()

        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating DnD question: {str(e)}")

@router.get("/{question_id}", response_model=Dict[str, Any])
async def get_dnd_question(question_id: int):
    try:
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="Question not found")
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).order("bucket_order").execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).order("choice_order").execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()
        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error fetching DnD question: {str(e)}")

@router.put("/{question_id}", response_model=Dict[str, Any])
async def update_dnd_question(question_id: int, question: DnDQuestionCreate):
    try:
        question_data = {
            "question": question.question,
            "explanation": question.explanation,
            "created_by": getattr(question, 'created_by', 'system'),
            "last_edited_by": getattr(question, 'last_edited_by', 'system'),
        }
        question_response = supabase.table("pre_shsat_questions_clone").update(question_data).eq("id", question_id).execute()
        if not question_response.data:
            raise HTTPException(status_code=404, detail="Question not found")
        supabase.table("pre_shsat_dnd_assignments").delete().eq("question_id", question_id).execute()
        supabase.table("pre_shsat_dnd_choices").delete().eq("question_id", question_id).execute()
        supabase.table("pre_shsat_dnd_buckets").delete().eq("question_id", question_id).execute()
        bucket_ids = []
        for bucket in question.buckets:
            bucket_data = {
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": getattr(bucket, 'created_by', 'system'),
                "last_edited_by": getattr(bucket, 'last_edited_by', 'system'),
            }
            bucket_response = supabase.table("pre_shsat_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(bucket_response.data[0]["id"])
        choice_ids = []
        for choice in question.choices:
            choice_data = {
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": getattr(choice, 'created_by', 'system'),
                "last_edited_by": getattr(choice, 'last_edited_by', 'system'),
            }
            choice_response = supabase.table("pre_shsat_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(choice_response.data[0]["id"])
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                assignment_data = {
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": getattr(assignment, 'created_by', 'system'),
                    "last_edited_by": getattr(assignment, 'last_edited_by', 'system'),
                }
                assignment_response = supabase.table("pre_shsat_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
            else:
                raise HTTPException(status_code=400, detail=f"Invalid assignment: choice_id={assignment.choice_id}, bucket_id={assignment.bucket_id}")
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()
        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error updating DnD question: {str(e)}")

@router.post("/dnd_multi", response_model=Dict[str, Any])
async def create_dnd_multi_question(question: DnDQuestionCreate):
    try:
        question_data = {
            "question": question.question,
            "question_type": "DND",
            "question_category": "two_buckets_multi",
            "explanation": question.explanation,
            "created_by": getattr(question, 'created_by', 'system'),
            "last_edited_by": getattr(question, 'last_edited_by', 'system'),
        }
        question_response = supabase.table("pre_shsat_questions_clone").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["id"]

        bucket_ids = []
        for bucket in question.buckets:
            bucket_data = {
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": getattr(bucket, 'created_by', 'system'),
                "last_edited_by": getattr(bucket, 'last_edited_by', 'system'),
            }
            bucket_response = supabase.table("pre_shsat_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(bucket_response.data[0]["id"])

        choice_ids = []
        for choice in question.choices:
            choice_data = {
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": getattr(choice, 'created_by', 'system'),
                "last_edited_by": getattr(choice, 'last_edited_by', 'system'),
            }
            choice_response = supabase.table("pre_shsat_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(choice_response.data[0]["id"])

        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                assignment_data = {
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": getattr(assignment, 'created_by', 'system'),
                    "last_edited_by": getattr(assignment, 'last_edited_by', 'system'),
                }
                assignment_response = supabase.table("pre_shsat_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
            else:
                raise HTTPException(status_code=400, detail=f"Invalid assignment: choice_id={assignment.choice_id}, bucket_id={assignment.bucket_id}")

        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()

        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating DnD multi question: {str(e)}")

@router.get("/dnd_multi/{question_id}", response_model=Dict[str, Any])
async def get_dnd_multi_question(question_id: int):
    try:
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="Question not found")
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).order("bucket_order").execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).order("choice_order").execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()
        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error fetching DnD multi question: {str(e)}")

import logging
from fastapi import HTTPException
from typing import Dict, Any

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

@router.put("/dnd_multi/{question_id}", response_model=Dict[str, Any])
async def update_dnd_multi_question(question_id: int, question: DnDQuestionCreate):
    try:
        logger.info(f"Starting update for DnD multi question with ID {question_id}")
        
        # Step 1: Update the main question data
        question_data = {
            "question": question.question,
            "explanation": question.explanation,
            "created_by": getattr(question, 'created_by', 'system'),
            "last_edited_by": getattr(question, 'last_edited_by', 'system'),
        }
        logger.debug(f"Updating question data: {question_data}")
        question_response = supabase.table("pre_shsat_questions_clone").update(question_data).eq("id", question_id).execute()
        if not question_response.data:
            raise HTTPException(status_code=404, detail="Question not found")
        logger.info(f"Question with ID {question_id} updated successfully")

        # Step 2: Delete old data
        logger.info(f"Deleting old data for question ID {question_id} from assignments, choices, and buckets")
        supabase.table("pre_shsat_dnd_assignments").delete().eq("question_id", question_id).execute()
        supabase.table("pre_shsat_dnd_choices").delete().eq("question_id", question_id).execute()
        supabase.table("pre_shsat_dnd_buckets").delete().eq("question_id", question_id).execute()

        # Step 3: Insert new buckets
        bucket_ids = []
        for bucket in question.buckets:
            bucket_data = {
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": getattr(bucket, 'created_by', 'system'),
                "last_edited_by": getattr(bucket, 'last_edited_by', 'system'),
            }
            logger.debug(f"Inserting bucket data: {bucket_data}")
            bucket_response = supabase.table("pre_shsat_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(bucket_response.data[0]["id"])
        logger.info(f"{len(bucket_ids)} buckets inserted successfully")

        # Step 4: Insert new choices
        choice_ids = []
        for choice in question.choices:
            choice_data = {
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": getattr(choice, 'created_by', 'system'),
                "last_edited_by": getattr(choice, 'last_edited_by', 'system'),
            }
            logger.debug(f"Inserting choice data: {choice_data}")
            choice_response = supabase.table("pre_shsat_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(choice_response.data[0]["id"])
        logger.info(f"{len(choice_ids)} choices inserted successfully")

        # Step 5: Insert new assignments
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                assignment_data = {
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": getattr(assignment, 'created_by', 'system'),
                    "last_edited_by": getattr(assignment, 'last_edited_by', 'system'),
                }
                logger.debug(f"Inserting assignment data: {assignment_data}")
                assignment_response = supabase.table("pre_shsat_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
            else:
                raise HTTPException(status_code=400, detail=f"Invalid assignment: choice_id={assignment.choice_id}, bucket_id={assignment.bucket_id}")
        logger.info(f"{len(question.assignments)} assignments inserted successfully")

        # Step 6: Fetch the updated question, buckets, choices, and assignments
        logger.info(f"Fetching updated question data for question ID {question_id}")
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()

        logger.info(f"Successfully fetched updated data for question ID {question_id}")
        
        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }

    except Exception as e:
        logger.error(f"Error while updating DnD multi question: {str(e)}")
        import traceback
        traceback.print_exc()  # This prints the stack trace for debugging
        raise HTTPException(status_code=500, detail=f"Error updating DnD multi question: {str(e)}")


@router.post("/dnd_one_bucket_multi", response_model=Dict[str, Any])
async def create_dnd_one_bucket_multi_question(question: DnDQuestionCreate):
    try:
        question_data = {
            "question": question.question,
            "question_type": "DND",
            "question_category": "one_bucket_multi",
            "explanation": question.explanation,
            "created_by": getattr(question, 'created_by', 'system'),
            "last_edited_by": getattr(question, 'last_edited_by', 'system'),
        }
        question_response = supabase.table("pre_shsat_questions_clone").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["id"]

        bucket_ids = []
        for bucket in question.buckets:
            bucket_data = {
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": getattr(bucket, 'created_by', getattr(question, 'created_by', 'system')),
                "last_edited_by": getattr(bucket, 'last_edited_by', getattr(question, 'last_edited_by', 'system')),
            }
            bucket_response = supabase.table("pre_shsat_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(bucket_response.data[0]["id"])

        choice_ids = []
        for choice in question.choices:
            choice_data = {
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": getattr(choice, 'created_by', getattr(question, 'created_by', 'system')),
                "last_edited_by": getattr(choice, 'last_edited_by', getattr(question, 'last_edited_by', 'system')),
            }
            choice_response = supabase.table("pre_shsat_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(choice_response.data[0]["id"])

        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                assignment_data = {
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": getattr(assignment, 'created_by', getattr(question, 'created_by', 'system')),
                    "last_edited_by": getattr(assignment, 'last_edited_by', getattr(question, 'last_edited_by', 'system')),
                }
                assignment_response = supabase.table("pre_shsat_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
            else:
                raise HTTPException(status_code=400, detail=f"Invalid assignment: choice_id={assignment.choice_id}, bucket_id={assignment.bucket_id}")

        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()

        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating DnD one bucket multi question: {str(e)}")

@router.get("/dnd_one_bucket_multi/{question_id}", response_model=Dict[str, Any])
async def get_dnd_one_bucket_multi_question(question_id: int):
    try:
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="Question not found")
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).order("bucket_order").execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).order("choice_order").execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()
        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error fetching DnD one bucket multi question: {str(e)}")

@router.put("/dnd_one_bucket_multi/{question_id}", response_model=Dict[str, Any])
async def update_dnd_one_bucket_multi_question(question_id: int, question: DnDQuestionCreate):
    try:
        question_data = {
            "question": question.question,
            "explanation": question.explanation,
            "created_by": getattr(question, 'created_by', 'system'),
            "last_edited_by": getattr(question, 'last_edited_by', 'system'),
        }
        question_response = supabase.table("pre_shsat_questions_clone").update(question_data).eq("id", question_id).execute()
        if not question_response.data:
            raise HTTPException(status_code=404, detail="Question not found")
        supabase.table("pre_shsat_dnd_assignments").delete().eq("question_id", question_id).execute()
        supabase.table("pre_shsat_dnd_choices").delete().eq("question_id", question_id).execute()
        supabase.table("pre_shsat_dnd_buckets").delete().eq("question_id", question_id).execute()
        bucket_ids = []
        for bucket in question.buckets:
            bucket_data = {
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": getattr(bucket, 'created_by', getattr(question, 'created_by', 'system')),
                "last_edited_by": getattr(bucket, 'last_edited_by', getattr(question, 'last_edited_by', 'system')),
            }
            bucket_response = supabase.table("pre_shsat_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(bucket_response.data[0]["id"])
        choice_ids = []
        for choice in question.choices:
            choice_data = {
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": getattr(choice, 'created_by', getattr(question, 'created_by', 'system')),
                "last_edited_by": getattr(choice, 'last_edited_by', getattr(question, 'last_edited_by', 'system')),
            }
            choice_response = supabase.table("pre_shsat_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(choice_response.data[0]["id"])
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                assignment_data = {
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": getattr(assignment, 'created_by', getattr(question, 'created_by', 'system')),
                    "last_edited_by": getattr(assignment, 'last_edited_by', getattr(question, 'last_edited_by', 'system')),
                }
                assignment_response = supabase.table("pre_shsat_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
            else:
                raise HTTPException(status_code=400, detail=f"Invalid assignment: choice_id={assignment.choice_id}, bucket_id={assignment.bucket_id}")
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()
        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error updating DnD one bucket multi question: {str(e)}")

@router.delete("/dnd_single/{question_id}")
async def delete_dnd_single_question(question_id: int):
    """
    Delete a DnD single question and all its related data.
    
    This will cascade delete:
    - DnD buckets
    - DnD choices  
    - DnD assignments
    """
    try:
        # Verify question exists and is DnD type
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).eq("question_type", "DND").execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="DnD question not found")
        
        # Delete the main question - cascade will handle related data
        response = supabase.table("pre_shsat_questions_clone").delete().eq("id", question_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Question not found or already deleted")
            
        return {"status": "success", "message": f"DnD single question {question_id} and all related data deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error deleting DnD single question: {str(e)}")

@router.delete("/dnd_multi/{question_id}")
async def delete_dnd_multi_question(question_id: int):
    """
    Delete a DnD multi question and all its related data.
    
    This will cascade delete:
    - DnD buckets
    - DnD choices  
    - DnD assignments
    """
    try:
        # Verify question exists and is DnD type
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).eq("question_type", "DND").execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="DnD question not found")
        
        # Delete the main question - cascade will handle related data
        response = supabase.table("pre_shsat_questions_clone").delete().eq("id", question_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Question not found or already deleted")
            
        return {"status": "success", "message": f"DnD multi question {question_id} and all related data deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error deleting DnD multi question: {str(e)}")

@router.delete("/dnd_one_bucket_multi/{question_id}")
async def delete_dnd_one_bucket_multi_question(question_id: int):
    """
    Delete a DnD one bucket multi question and all its related data.
    
    This will cascade delete:
    - DnD buckets
    - DnD choices  
    - DnD assignments
    """
    try:
        # Verify question exists and is DnD type
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).eq("question_type", "DND").execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="DnD question not found")
        
        # Delete the main question - cascade will handle related data
        response = supabase.table("pre_shsat_questions_clone").delete().eq("id", question_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Question not found or already deleted")
            
        return {"status": "success", "message": f"DnD one bucket multi question {question_id} and all related data deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error deleting DnD one bucket multi question: {str(e)}")

# New Variants for RC Questions

@router.post("/mc_drag_drop", response_model=Dict[str, Any])
async def create_mc_drag_drop_question(question: DnDQuestionCreate):
    """Create MC Drag & Drop question - like DND but with MC-style choices"""
    try:
        # 1. Create the question
        question_data = {
            "question": question.question,
            "question_type": "DND",
            "question_category": "mc_drag_drop",
            "explanation": question.explanation,
            "created_by": getattr(question, 'created_by', 'system'),
            "last_edited_by": getattr(question, 'last_edited_by', 'system'),
        }
        question_response = supabase.table("pre_shsat_questions_clone").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["id"]

        # 2. Create buckets
        bucket_ids = []
        for bucket in question.buckets:
            bucket_data = {
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": getattr(bucket, 'created_by', 'system'),
                "last_edited_by": getattr(bucket, 'last_edited_by', 'system'),
            }
            bucket_response = supabase.table("pre_shsat_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(bucket_response.data[0]["id"])

        # 3. Create choices
        choice_ids = []
        for choice in question.choices:
            choice_data = {
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": getattr(choice, 'created_by', 'system'),
                "last_edited_by": getattr(choice, 'last_edited_by', 'system'),
            }
            choice_response = supabase.table("pre_shsat_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(choice_response.data[0]["id"])

        # 4. Create assignments
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                assignment_data = {
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": getattr(assignment, 'created_by', 'system'),
                    "last_edited_by": getattr(assignment, 'last_edited_by', 'system'),
                }
                assignment_response = supabase.table("pre_shsat_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")

        # Fetch complete question data
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()

        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating MC Drag & Drop question: {str(e)}")

@router.post("/blank_box", response_model=Dict[str, Any])
async def create_blank_box_question(question: DnDQuestionCreate):
    """Create Blank Box question - Fill in the blank with drag & drop interface"""
    try:
        # 1. Create the question
        question_data = {
            "question": question.question,
            "question_type": "DND",
            "question_category": "blank_box",
            "explanation": question.explanation,
            "created_by": getattr(question, 'created_by', 'system'),
            "last_edited_by": getattr(question, 'last_edited_by', 'system'),
        }
        question_response = supabase.table("pre_shsat_questions_clone").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["id"]

        # 2. Create buckets (typically just blank spaces)
        bucket_ids = []
        for bucket in question.buckets:
            bucket_data = {
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": getattr(bucket, 'created_by', 'system'),
                "last_edited_by": getattr(bucket, 'last_edited_by', 'system'),
            }
            bucket_response = supabase.table("pre_shsat_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(bucket_response.data[0]["id"])

        # 3. Create choices (words/phrases to fill blanks)
        choice_ids = []
        for choice in question.choices:
            choice_data = {
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": getattr(choice, 'created_by', 'system'),
                "last_edited_by": getattr(choice, 'last_edited_by', 'system'),
            }
            choice_response = supabase.table("pre_shsat_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(choice_response.data[0]["id"])

        # 4. Create assignments
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                assignment_data = {
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": getattr(assignment, 'created_by', 'system'),
                    "last_edited_by": getattr(assignment, 'last_edited_by', 'system'),
                }
                assignment_response = supabase.table("pre_shsat_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")

        # Fetch complete question data
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()

        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating Blank Box question: {str(e)}")

# Table DND Endpoints

@router.post("/table_dnd", response_model=Dict[str, Any])
async def create_table_dnd_question(question: DnDQuestionCreate):
    """Create Table DND question - table format with drag and drop"""
    try:
        # 1. Create the question
        question_data = {
            "question": question.question,
            "question_type": "DND",
            "question_category": "table_dnd",
            "explanation": question.explanation,
            "created_by": getattr(question, 'created_by', 'system'),
            "last_edited_by": getattr(question, 'last_edited_by', 'system'),
        }
        question_response = supabase.table("pre_shsat_questions_clone").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["id"]

        # 2. Create buckets (table rows)
        bucket_ids = []
        for bucket in question.buckets:
            bucket_data = {
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": getattr(bucket, 'created_by', 'system'),
                "last_edited_by": getattr(bucket, 'last_edited_by', 'system'),
            }
            bucket_response = supabase.table("pre_shsat_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(bucket_response.data[0]["id"])

        # 3. Create choices (answer pool)
        choice_ids = []
        for choice in question.choices:
            choice_data = {
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": getattr(choice, 'created_by', 'system'),
                "last_edited_by": getattr(choice, 'last_edited_by', 'system'),
            }
            choice_response = supabase.table("pre_shsat_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(choice_response.data[0]["id"])

        # 4. Create assignments - map array indices to actual database IDs
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                assignment_data = {
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": getattr(assignment, 'created_by', 'system'),
                    "last_edited_by": getattr(assignment, 'last_edited_by', 'system'),
                }
                assignment_response = supabase.table("pre_shsat_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
            else:
                raise HTTPException(status_code=400, detail=f"Invalid assignment: choice_id={assignment.choice_id}, bucket_id={assignment.bucket_id}")

        # Fetch complete question data
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()

        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating table DND question: {str(e)}")

@router.get("/table_dnd/{question_id}", response_model=Dict[str, Any])
async def get_table_dnd_question(question_id: int):
    try:
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="Question not found")
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).order("bucket_order").execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).order("choice_order").execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()
        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error fetching table DND question: {str(e)}")

@router.put("/table_dnd/{question_id}", response_model=Dict[str, Any])
async def update_table_dnd_question(question_id: int, question: DnDQuestionCreate):
    try:
        question_data = {
            "question": question.question,
            "explanation": question.explanation,
            "created_by": getattr(question, 'created_by', 'system'),
            "last_edited_by": getattr(question, 'last_edited_by', 'system'),
        }
        question_response = supabase.table("pre_shsat_questions_clone").update(question_data).eq("id", question_id).execute()
        if not question_response.data:
            raise HTTPException(status_code=404, detail="Question not found")
        supabase.table("pre_shsat_dnd_assignments").delete().eq("question_id", question_id).execute()
        supabase.table("pre_shsat_dnd_choices").delete().eq("question_id", question_id).execute()
        supabase.table("pre_shsat_dnd_buckets").delete().eq("question_id", question_id).execute()
        bucket_ids = []
        for bucket in question.buckets:
            bucket_data = {
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": getattr(bucket, 'created_by', 'system'),
                "last_edited_by": getattr(bucket, 'last_edited_by', 'system'),
            }
            bucket_response = supabase.table("pre_shsat_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(bucket_response.data[0]["id"])
        choice_ids = []
        for choice in question.choices:
            choice_data = {
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": getattr(choice, 'created_by', 'system'),
                "last_edited_by": getattr(choice, 'last_edited_by', 'system'),
            }
            choice_response = supabase.table("pre_shsat_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(choice_response.data[0]["id"])
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                assignment_data = {
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": getattr(assignment, 'created_by', 'system'),
                    "last_edited_by": getattr(assignment, 'last_edited_by', 'system'),
                }
                assignment_response = supabase.table("pre_shsat_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
            else:
                raise HTTPException(status_code=400, detail=f"Invalid assignment: choice_id={assignment.choice_id}, bucket_id={assignment.bucket_id}")
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()
        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error updating table DND question: {str(e)}")

@router.delete("/table_dnd/{question_id}")
async def delete_table_dnd_question(question_id: int):
    try:
        # Delete assignments first
        supabase.table("pre_shsat_dnd_assignments").delete().eq("question_id", question_id).execute()
        # Delete choices
        supabase.table("pre_shsat_dnd_choices").delete().eq("question_id", question_id).execute()
        # Delete buckets
        supabase.table("pre_shsat_dnd_buckets").delete().eq("question_id", question_id).execute()
        # Delete the question
        question_response = supabase.table("pre_shsat_questions_clone").delete().eq("id", question_id).execute()
        if not question_response.data:
            raise HTTPException(status_code=404, detail="Question not found")
        return {"message": "Table DND question deleted successfully"}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error deleting table DND question: {str(e)}")

# One Bucket Single Endpoints

@router.post("/dnd_one_bucket_single", response_model=Dict[str, Any])
async def create_dnd_one_bucket_single_question(question: DnDQuestionCreate):
    """Create DND one bucket single question (one bucket, single choice)"""
    try:
        question_data = {
            "question": question.question,
            "question_type": "DND",
            "question_category": "one_bucket_single",
            "explanation": question.explanation,
            "created_by": getattr(question, 'created_by', 'system'),
            "last_edited_by": getattr(question, 'last_edited_by', 'system'),
        }
        question_response = supabase.table("pre_shsat_questions_clone").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["id"]

        bucket_ids = []
        for bucket in question.buckets:
            bucket_data = {
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": getattr(bucket, 'created_by', getattr(question, 'created_by', 'system')),
                "last_edited_by": getattr(bucket, 'last_edited_by', getattr(question, 'last_edited_by', 'system')),
            }
            bucket_response = supabase.table("pre_shsat_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(bucket_response.data[0]["id"])

        choice_ids = []
        for choice in question.choices:
            choice_data = {
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": getattr(choice, 'created_by', getattr(question, 'created_by', 'system')),
                "last_edited_by": getattr(choice, 'last_edited_by', getattr(question, 'last_edited_by', 'system')),
            }
            choice_response = supabase.table("pre_shsat_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(choice_response.data[0]["id"])

        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                assignment_data = {
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": getattr(assignment, 'created_by', getattr(question, 'created_by', 'system')),
                    "last_edited_by": getattr(assignment, 'last_edited_by', getattr(question, 'last_edited_by', 'system')),
                }
                assignment_response = supabase.table("pre_shsat_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
            else:
                raise HTTPException(status_code=400, detail=f"Invalid assignment: choice_id={assignment.choice_id}, bucket_id={assignment.bucket_id}")

        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()

        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating DnD one bucket single question: {str(e)}")

@router.get("/dnd_one_bucket_single/{question_id}", response_model=Dict[str, Any])
async def get_dnd_one_bucket_single_question(question_id: int):
    try:
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="Question not found")
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).order("bucket_order").execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).order("choice_order").execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()
        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error fetching DnD one bucket single question: {str(e)}")

@router.put("/dnd_one_bucket_single/{question_id}", response_model=Dict[str, Any])
async def update_dnd_one_bucket_single_question(question_id: int, question: DnDQuestionCreate):
    try:
        question_data = {
            "question": question.question,
            "explanation": question.explanation,
            "created_by": getattr(question, 'created_by', 'system'),
            "last_edited_by": getattr(question, 'last_edited_by', 'system'),
        }
        question_response = supabase.table("pre_shsat_questions_clone").update(question_data).eq("id", question_id).execute()
        if not question_response.data:
            raise HTTPException(status_code=404, detail="Question not found")
        supabase.table("pre_shsat_dnd_assignments").delete().eq("question_id", question_id).execute()
        supabase.table("pre_shsat_dnd_choices").delete().eq("question_id", question_id).execute()
        supabase.table("pre_shsat_dnd_buckets").delete().eq("question_id", question_id).execute()
        bucket_ids = []
        for bucket in question.buckets:
            bucket_data = {
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": getattr(bucket, 'created_by', getattr(question, 'created_by', 'system')),
                "last_edited_by": getattr(bucket, 'last_edited_by', getattr(question, 'last_edited_by', 'system')),
            }
            bucket_response = supabase.table("pre_shsat_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(bucket_response.data[0]["id"])
        choice_ids = []
        for choice in question.choices:
            choice_data = {
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": getattr(choice, 'created_by', getattr(question, 'created_by', 'system')),
                "last_edited_by": getattr(choice, 'last_edited_by', getattr(question, 'last_edited_by', 'system')),
            }
            choice_response = supabase.table("pre_shsat_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(choice_response.data[0]["id"])
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                assignment_data = {
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": getattr(assignment, 'created_by', getattr(question, 'created_by', 'system')),
                    "last_edited_by": getattr(assignment, 'last_edited_by', getattr(question, 'last_edited_by', 'system')),
                }
                assignment_response = supabase.table("pre_shsat_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")
            else:
                raise HTTPException(status_code=400, detail=f"Invalid assignment: choice_id={assignment.choice_id}, bucket_id={assignment.bucket_id}")
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()
        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error updating DnD one bucket single question: {str(e)}")

@router.delete("/dnd_one_bucket_single/{question_id}")
async def delete_dnd_one_bucket_single_question(question_id: int):
    """
    Delete a DnD one bucket single question and all its related data.
    
    This will cascade delete:
    - DnD buckets
    - DnD choices  
    - DnD assignments
    """
    try:
        # Verify question exists and is DnD type
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).eq("question_type", "DND").execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="DnD question not found")
        
        # Delete the main question - cascade will handle related data
        response = supabase.table("pre_shsat_questions_clone").delete().eq("id", question_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Question not found or already deleted")
            
        return {"status": "success", "message": f"DnD one bucket single question {question_id} and all related data deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error deleting DnD one bucket single question: {str(e)}") 