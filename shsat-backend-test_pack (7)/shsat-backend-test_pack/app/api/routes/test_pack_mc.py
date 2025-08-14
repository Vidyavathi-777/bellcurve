from fastapi import APIRouter, HTTPException, Body
from typing import List
from app.models.test_pack_mc import TestPackMCQuestionCreate, TestPackMCQuestionOut
from app.db.supabase import supabase
from uuid import uuid4
import logging
import datetime

router = APIRouter(tags=["test-pack"])

@router.post("/create", response_model=TestPackMCQuestionOut)
def create_test_pack_mc_question(payload: TestPackMCQuestionCreate):
    # 1. Get the question_type id for 'MC'
    qtype_resp = supabase.table("test_pack_question_type").select("id").eq("acronym", "MC").single().execute()
    if not qtype_resp.data or "id" not in qtype_resp.data:
        logging.error("Could not find question_type id for MC")
        raise HTTPException(status_code=500, detail="Could not find question_type id for MC")
    qtype_id = qtype_resp.data["id"]

    # 2. Generate next question_id (sequential integer)
    max_id_resp = supabase.table("test_pack_questions").select("question_id").order("question_id", desc=True).limit(1).execute()
    next_question_id = 1
    if max_id_resp.data and len(max_id_resp.data) > 0 and max_id_resp.data[0]["question_id"]:
        next_question_id = max_id_resp.data[0]["question_id"] + 1

    # 2b. Generate next question_number for this test_id
    query = supabase.table("test_pack_questions").select("question_number").eq("test_id", payload.test_id)
    query = query.filter("question_number", "not.is", "null")
    query = query.order("question_number", desc=True).limit(1)
    max_num_resp = query.execute()
    logging.info(f"max_num_resp.data: {max_num_resp.data}")
    next_question_number = 1
    if max_num_resp.data and len(max_num_resp.data) > 0 and max_num_resp.data[0]["question_number"]:
        next_question_number = max_num_resp.data[0]["question_number"] + 1

    # 3. Insert the question
    question_data = {
        "question_id": next_question_id,
        "question_number": next_question_number,
        "test_id": payload.test_id,
        "question_type": qtype_id,
        "question": payload.question,
        "question_category": payload.question_category,
        "difficulty": payload.difficulty,
        "created_by": payload.created_by,
        "last_edited_by": payload.last_edited_by,
        "is_active": False,
        "subject": payload.subject,
        "question_category_id": payload.question_category_id,
    }
    try:
        q_resp = supabase.table("test_pack_questions").insert(question_data).execute()
    except Exception as e:
        logging.error(f"Supabase error: {e}")
        raise HTTPException(status_code=500, detail=f"Supabase error: {e}")
    if not q_resp.data:
        logging.error(f"Supabase insert error: {q_resp}")
        raise HTTPException(status_code=500, detail=f"Failed to create MC question: {q_resp}")

    # 4. Insert choices
    # Enforce only one correct answer for MC
    correct_indices = [i for i, choice in enumerate(payload.choices) if choice.value["is_correct"]]
    if not correct_indices:
        raise HTTPException(status_code=400, detail="MC questions must have exactly one correct answer.")
    # Only the last marked correct will be set as correct
    for idx, choice in enumerate(payload.choices):
        is_correct = (idx == correct_indices[-1])
        choice_data = {
            "question_id": next_question_id,
            "display_order": idx,
            "answer_text": choice.value["text"],
            "is_correct": is_correct,
            "choice_label": choice.letter,
            "id": str(uuid4()),
            "created_by": payload.created_by,
            "last_edited_by": payload.last_edited_by,
            "choice_image_url": choice.value.get("choice_image_url"),
        }
        try:
            supabase.table("test_pack_answer_choices").insert(choice_data).execute()
        except Exception as e:
            logging.error(f"Supabase error (choice insert): {e}")
            raise HTTPException(status_code=500, detail=f"Supabase error (choice insert): {e}")
    out = TestPackMCQuestionOut(
        question_id=next_question_id,
        test_id=payload.test_id,
        question=payload.question,
        choices=payload.choices,
        question_category=payload.question_category,
        difficulty=payload.difficulty,
        created_by=payload.created_by,
        last_edited_by=payload.last_edited_by,
    )
    return out

@router.get("/get/{question_id}", response_model=TestPackMCQuestionOut)
def get_test_pack_mc_question(question_id: int):
    """Get a single MC question by its ID"""
    try:
        # Get the question_type id for 'MC'
        qtype_resp = supabase.table("test_pack_question_type").select("id").eq("acronym", "MC").single().execute()
        if not qtype_resp.data or "id" not in qtype_resp.data:
            logging.error("Could not find question_type id for MC")
            raise HTTPException(status_code=500, detail="Could not find question_type id for MC")
        qtype_id = qtype_resp.data["id"]

        # Get the specific question
        q_resp = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("question_type", qtype_id).single().execute()
        if not q_resp.data:
            raise HTTPException(status_code=404, detail=f"MC question with id {question_id} not found")

        # Get the choices for this question
        choices_resp = supabase.table("test_pack_answer_choices").select("*").eq("question_id", question_id).order('display_order').execute()
        
        choices = []
        for c in choices_resp.data:
            choices.append({
                "letter": c["choice_label"],
                "value": {
                    "text": c["answer_text"],
                    "is_correct": c["is_correct"],
                    "choice_image_url": c.get("choice_image_url"),
                }
            })

        return TestPackMCQuestionOut(
            question_id=q_resp.data["question_id"],
            test_id=q_resp.data["test_id"],
            question=q_resp.data["question"],
            choices=choices,
            question_type=q_resp.data["question_type"],
            question_category=q_resp.data.get("question_category"),
            difficulty=q_resp.data.get("difficulty"),
            created_by=q_resp.data.get("created_by"),
            last_edited_by=q_resp.data.get("last_edited_by"),
            created_at=q_resp.data.get("created_at"),
            updated_at=q_resp.data.get("updated_at"),
        )

    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error retrieving MC question: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve MC question: {str(e)}")

@router.put("/edit/{question_id}", response_model=TestPackMCQuestionOut)
def edit_test_pack_mc_question(question_id: int, payload: TestPackMCQuestionCreate):
    """Edit an MC question and its choices"""
    try:
        # Verify if the question exists and is of type MC
        qtype_resp = supabase.table("test_pack_question_type").select("id").eq("acronym", "MC").single().execute()
        if not qtype_resp.data or "id" not in qtype_resp.data:
            raise HTTPException(status_code=404, detail="MC question type not found")
        qtype_id = qtype_resp.data["id"]
        
        # Check if question exists and is MC type
        q_check = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("question_type", qtype_id).single().execute()
        if not q_check.data:
            raise HTTPException(status_code=404, detail="MC question not found")

        # Update question data
        question_data = {
            "question": payload.question,
            "question_category": payload.question_category,
            "difficulty": payload.difficulty,
            "last_edited_by": payload.last_edited_by,
            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "subject": payload.subject,
            "question_category_id": payload.question_category_id,
        }
        
        q_resp = supabase.table("test_pack_questions").update(question_data).eq("question_id", question_id).execute()
        if not q_resp.data:
            raise HTTPException(status_code=500, detail="Failed to update MC question")

        # Delete existing choices
        supabase.table("test_pack_answer_choices").delete().eq("question_id", question_id).execute()

        # Enforce only one correct answer for MC
        correct_indices = [i for i, choice in enumerate(payload.choices) if choice.value["is_correct"]]
        if not correct_indices:
            raise HTTPException(status_code=400, detail="MC questions must have exactly one correct answer.")
        for idx, choice in enumerate(payload.choices):
            is_correct = (idx == correct_indices[-1])
            choice_data = {
                "question_id": question_id,
                "display_order": idx,
                "answer_text": choice.value["text"],
                "is_correct": is_correct,
                "choice_label": choice.letter,
                "id": str(uuid4()),
                "created_by": payload.created_by,
                "last_edited_by": payload.last_edited_by,
                "choice_image_url": choice.value.get("choice_image_url"),
            }
            supabase.table("test_pack_answer_choices").insert(choice_data).execute()

        # Return updated question
        return TestPackMCQuestionOut(
            question_id=question_id,
            test_id=payload.test_id,
            question=payload.question,
            choices=payload.choices,
            question_category=payload.question_category,
            difficulty=payload.difficulty,
            created_by=payload.created_by,
            last_edited_by=payload.last_edited_by,
        )

    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error updating MC question: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update MC question: {str(e)}")

@router.delete("/delete/{question_id}")
def delete_test_pack_mc_question(question_id: int):
    """Delete an entire MC question and its associated choices"""
    try:
        # Verify if the question exists and is of type MC
        qtype_resp = supabase.table("test_pack_question_type").select("id").eq("acronym", "MC").single().execute()
        if not qtype_resp.data or "id" not in qtype_resp.data:
            raise HTTPException(status_code=404, detail="MC question type not found")
        qtype_id = qtype_resp.data["id"]
        
        # Check if question exists and is MC type
        q_check = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("question_type", qtype_id).single().execute()
        if not q_check.data:
            raise HTTPException(status_code=404, detail="MC question not found")

        # Delete all associated choices first (due to foreign key constraints)
        supabase.table("test_pack_answer_choices").delete().eq("question_id", question_id).execute()
        
        # Then delete the question
        supabase.table("test_pack_questions").delete().eq("question_id", question_id).execute()
        
        return {
            "message": f"Successfully deleted MC question {question_id} and its choices",
            "question_id": question_id
        }
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error deleting MC question: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete MC question: {str(e)}")

@router.put("/edit-choices/{question_id}")
def edit_test_pack_mc_choices(
    question_id: int,
    choices: List[dict] = Body(..., description="List of choices to update")
):
    """Edit specific choices of an MC question"""
    try:
        # Verify if the question exists and is of type MC
        qtype_resp = supabase.table("test_pack_question_type").select("id").eq("acronym", "MC").single().execute()
        if not qtype_resp.data or "id" not in qtype_resp.data:
            raise HTTPException(status_code=404, detail="MC question type not found")
        qtype_id = qtype_resp.data["id"]
        
        # Check if question exists and is MC type
        q_check = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("question_type", qtype_id).single().execute()
        if not q_check.data:
            raise HTTPException(status_code=404, detail="MC question not found")

        # Update each choice
        for choice in choices:
            choice_data = {
                "answer_text": choice["value"]["text"],
                "is_correct": choice["value"]["is_correct"],
                "choice_image_url": choice["value"].get("choice_image_url"),
                "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
            }
            supabase.table("test_pack_answer_choices").update(choice_data).eq("question_id", question_id).eq("choice_label", choice["letter"]).execute()

        return {
            "message": f"Successfully updated choices for MC question {question_id}",
            "question_id": question_id,
            "updated_choices": len(choices)
        }
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error updating MC choices: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update MC choices: {str(e)}")

@router.delete("/delete-choices/{question_id}")
def delete_test_pack_mc_choices(
    question_id: int,
    choice_letters: List[str] = Body(..., description="List of choice letters to delete")
):
    """Delete specific choices from an MC question"""
    try:
        # Verify if the question exists and is of type MC
        qtype_resp = supabase.table("test_pack_question_type").select("id").eq("acronym", "MC").single().execute()
        if not qtype_resp.data or "id" not in qtype_resp.data:
            raise HTTPException(status_code=404, detail="MC question type not found")
        qtype_id = qtype_resp.data["id"]
        
        # Check if question exists and is MC type
        q_check = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("question_type", qtype_id).single().execute()
        if not q_check.data:
            raise HTTPException(status_code=404, detail="MC question not found")

        # Get current choices count
        current_choices = supabase.table("test_pack_answer_choices").select("choice_label").eq("question_id", question_id).execute()
        if len(current_choices.data) <= len(choice_letters):
            raise HTTPException(
                status_code=400, 
                detail="Cannot delete all choices. MC question must have at least one choice"
            )

        # Delete specified choices
        for letter in choice_letters:
            supabase.table("test_pack_answer_choices").delete().eq("question_id", question_id).eq("choice_label", letter).execute()

        return {
            "message": f"Successfully deleted choices from MC question {question_id}",
            "question_id": question_id,
            "deleted_choices": choice_letters
        }
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error deleting MC choices: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete MC choices: {str(e)}")

@router.patch("/patch/{question_id}", response_model=TestPackMCQuestionOut)
def patch_test_pack_mc_question_text(question_id: int, payload: dict = Body(...)):
    """Patch only the question text and/or explanation for an MC question."""
    try:
        update_data = {}
        if "question" in payload:
            update_data["question"] = payload["question"]
        if "question_category" in payload:
            update_data["question_category"] = payload["question_category"]
        if "explanation" in payload:
            update_data["explanation"] = payload["explanation"]
        if "last_edited_by" in payload:
            update_data["last_edited_by"] = payload["last_edited_by"]
        update_data["updated_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        if not update_data:
            raise HTTPException(status_code=400, detail="No valid fields to update.")
        q_resp = supabase.table("test_pack_questions").update(update_data).eq("question_id", question_id).execute()
        if not q_resp.data:
            raise HTTPException(status_code=404, detail="MC Question not found")
        # Get updated choices
        choices_resp = supabase.table("test_pack_answer_choices").select("*").eq("question_id", question_id).order('display_order').execute()
        choices = []
        for c in choices_resp.data:
            choices.append({
                "letter": c["choice_label"],
                "value": {
                    "text": c["answer_text"],
                    "is_correct": c["is_correct"],
                    "choice_image_url": c.get("choice_image_url"),
                }
            })
        return TestPackMCQuestionOut(
            question_id=q_resp.data[0]["question_id"],
            test_id=q_resp.data[0]["test_id"],
            question=q_resp.data[0]["question"],
            choices=choices,
            question_category=q_resp.data[0].get("question_category"),
            created_by=q_resp.data[0].get("created_by"),
            last_edited_by=q_resp.data[0].get("last_edited_by"),
            created_at=q_resp.data[0].get("created_at"),
            updated_at=q_resp.data[0].get("updated_at"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error patching MC question: {str(e)}")

@router.patch("/patch-choices/{question_id}")
def patch_test_pack_mc_choices(question_id: int, payload: dict = Body(...)):
    """Patch (add/update/delete) choices for an MC question. Payload should have 'choices' (list of dicts) and/or 'deleted_choice_labels' (list of str)."""
    try:
        updated_choices = []
        # Handle deleted choices
        deleted_choice_labels = payload.get("deleted_choice_labels", [])
        for choice_label in deleted_choice_labels:
            supabase.table("test_pack_answer_choices").delete().eq("question_id", question_id).eq("choice_label", choice_label).execute()
            updated_choices.append({"deleted_choice": choice_label})
        # Handle upserts
        choices = payload.get("choices", [])
        for idx, choice in enumerate(choices):
            # Check if choice exists
            choice_resp = supabase.table("test_pack_answer_choices").select("id").eq("question_id", question_id).eq("choice_label", choice["letter"]).execute()
            choice_data = {
                "answer_text": choice["value"]["text"],
                "is_correct": choice["value"].get("is_correct", False),
                "choice_image_url": choice["value"].get("choice_image_url"),
                "last_edited_by": choice.get("last_edited_by"),
                "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            if choice_resp.data:
                # Update existing
                supabase.table("test_pack_answer_choices").update(choice_data).eq("id", choice_resp.data[0]["id"]).execute()
            else:
                # Insert new
                insert_data = {
                    **choice_data,
                    "question_id": question_id,
                    "display_order": idx,
                    "choice_label": choice["letter"],
                    "id": str(uuid4()),
                    "created_by": choice.get("created_by"),
                }
                supabase.table("test_pack_answer_choices").insert(insert_data).execute()
            updated_choices.append({"choice_label": choice["letter"]})
        # Return all current choices
        all_choices = supabase.table("test_pack_answer_choices").select("*").eq("question_id", question_id).order('display_order').execute().data
        return all_choices
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error patching MC choices: {str(e)}")

