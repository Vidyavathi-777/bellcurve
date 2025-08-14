from fastapi import APIRouter, HTTPException, Body, Path
from typing import List
from app.models.test_pack_ma import TestPackMAQuestionCreate, TestPackMAQuestionOut, TestPackMAChoice
from app.db.supabase import supabase
from uuid import uuid4
import logging

router = APIRouter(tags=["test-pack-ma"])

@router.post("/create", response_model=TestPackMAQuestionOut)
def create_test_pack_ma_question(payload: TestPackMAQuestionCreate):
    # 1. Get the question_type id for 'MA'
    qtype_resp = supabase.table("test_pack_question_type").select("id").eq("acronym", "MA").single().execute()
    if not qtype_resp.data or "id" not in qtype_resp.data:
        logging.error("Could not find question_type id for MA")
        raise HTTPException(status_code=500, detail="Could not find question_type id for MA")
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

    correct_labels = [c.choice_label for c in payload.choices if c.is_correct]
    answer = correct_answer = ",".join(correct_labels)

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
        raise HTTPException(status_code=500, detail=f"Failed to create MA question: {q_resp}")

    # 4. Insert choices
    for idx, choice in enumerate(payload.choices):
        choice_data = {
            "question_id": next_question_id,
            "display_order": idx,
            "answer_text": choice.choice_text,
            "is_correct": choice.is_correct,
            "choice_label": choice.choice_label,
            "id": str(uuid4()),
            "created_by": payload.created_by,
            "last_edited_by": payload.last_edited_by,
            "choice_image_url": choice.choice_image_url,
        }
        try:
            supabase.table("test_pack_answer_choices").insert(choice_data).execute()
        except Exception as e:
            logging.error(f"Supabase error (choice insert): {e}")
            raise HTTPException(status_code=500, detail=f"Supabase error (choice insert): {e}")
    out = TestPackMAQuestionOut(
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

@router.get("/get/{question_id}", response_model=TestPackMAQuestionOut)
def get_test_pack_ma_question(question_id: int):
    # Get the question_type id for 'MA'
    qtype_resp = supabase.table("test_pack_question_type").select("id").eq("acronym", "MA").single().execute()
    if not qtype_resp.data or "id" not in qtype_resp.data:
        logging.error("Could not find question_type id for MA")
        raise HTTPException(status_code=500, detail="Could not find question_type id for MA")
    qtype_id = qtype_resp.data["id"]
    q_resp = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("question_type", qtype_id).single().execute()
    if not q_resp.data:
        raise HTTPException(status_code=404, detail=f"MA question with id {question_id} not found")
    q = q_resp.data
    choices_resp = supabase.table("test_pack_answer_choices").select("*").eq("question_id", question_id).execute()
    choices = []
    for c in choices_resp.data:
        choices.append(TestPackMAChoice(
            choice_label=c["choice_label"],
            choice_text=c["answer_text"],
            is_correct=c["is_correct"],
            created_by=c.get("created_by"),
            last_edited_by=c.get("last_edited_by"),
            choice_image_url=c.get("choice_image_url"),
        ))
    return TestPackMAQuestionOut(
        question_id=q["question_id"],
        test_id=q["test_id"],
        question=q["question"],
        question_type=q["question_type"],
        choices=choices,
        question_category=q.get("question_category"),
        difficulty=q.get("difficulty"),
        created_by=q.get("created_by"),
        last_edited_by=q.get("last_edited_by"),
        created_at=q.get("created_at"),
        updated_at=q.get("updated_at"),
    )

@router.put("/put/{question_id}", response_model=TestPackMAQuestionOut)
def update_test_pack_ma_question(question_id: int, payload: TestPackMAQuestionCreate):
    # 1. Update the question row
    qtype_resp = supabase.table("test_pack_question_type").select("id").eq("acronym", "MA").single().execute()
    if not qtype_resp.data or "id" not in qtype_resp.data:
        logging.error("Could not find question_type id for MA")
        raise HTTPException(status_code=500, detail="Could not find question_type id for MA")
    qtype_id = qtype_resp.data["id"]

    # Update the question fields
    update_data = {
        "question": payload.question,
        "question_category": payload.question_category,
        "difficulty": payload.difficulty,
        "test_id": payload.test_id,
        "question_type": qtype_id,
        "last_edited_by": payload.last_edited_by,
    }
    q_resp = supabase.table("test_pack_questions").update(update_data).eq("question_id", question_id).execute()
    if not q_resp.data:
        raise HTTPException(status_code=404, detail="Question not found or not updated")

    # Delete old choices
    supabase.table("test_pack_answer_choices").delete().eq("question_id", question_id).execute()
    # Insert new choices
    for idx, choice in enumerate(payload.choices):
        choice_data = {
            "question_id": question_id,
            "display_order": idx,
            "answer_text": choice.choice_text,
            "is_correct": choice.is_correct,
            "choice_label": choice.choice_label,
            "id": str(uuid4()),
            "created_by": payload.created_by,
            "last_edited_by": payload.last_edited_by,
            "choice_image_url": choice.choice_image_url,
        }
        supabase.table("test_pack_answer_choices").insert(choice_data).execute()
    # Return the updated question
    choices_resp = supabase.table("test_pack_answer_choices").select("*").eq("question_id", question_id).execute()
    choices = [TestPackMAChoice(
        choice_label=c["choice_label"],
        choice_text=c["answer_text"],
        is_correct=c["is_correct"],
        created_by=c.get("created_by"),
        last_edited_by=c.get("last_edited_by"),
        choice_image_url=c.get("choice_image_url"),
    ) for c in choices_resp.data]
    q = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).single().execute().data
    return TestPackMAQuestionOut(
        question_id=q["question_id"],
        test_id=q["test_id"],
        question=q["question"],
        choices=choices,
        question_category=q.get("question_category"),
        difficulty=q.get("difficulty"),
        created_by=q.get("created_by"),
        last_edited_by=q.get("last_edited_by"),
        created_at=q.get("created_at"),
        updated_at=q.get("updated_at"),
    )

@router.delete("/delete/{question_id}")
def delete_test_pack_ma_question(question_id: int):
    # Delete choices first (if not ON DELETE CASCADE)
    supabase.table("test_pack_answer_choices").delete().eq("question_id", question_id).execute()
    # Delete the question
    q_resp = supabase.table("test_pack_questions").delete().eq("question_id", question_id).execute()
    if not q_resp.data:
        raise HTTPException(status_code=404, detail="Question not found or already deleted")
    return {"detail": "Question and choices deleted"} 