from fastapi import APIRouter, HTTPException, Body, Query
from typing import List, Dict, Any, Optional
from app.services.test_pack_service import TestPackService
from app.models.schemas import TestPackQuestionResponse, ShsatTestResponse, CloneTestRequest, CloneTestResponse, TestPackAnswerChoiceResponse, ToggleQuestionActiveRequest
from app.db.supabase import supabase
from pydantic import BaseModel
import datetime
import uuid

router = APIRouter(tags=["Test Pack"])

# Pydantic model for test pack question text updates
class TestPackQuestionUpdate(BaseModel):
    question: str
    correct_answer: Optional[str] = None
    question_image_url: Optional[str] = None
    difficulty: Optional[int] = None
    last_edited_by: Optional[str] = None

@router.get("/tests", response_model=List[ShsatTestResponse])
def get_all_tests():
    """
    Get all SHSAT tests.
    """
    try:
        service = TestPackService()
        tests = service.get_all_tests()
        return tests
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tests/{test_id}", response_model=ShsatTestResponse)
def get_test(test_id: int):
    """
    Get a specific SHSAT test by ID.
    """
    try:
        service = TestPackService()
        test = service.get_test_by_id(test_id)
        if not test:
            raise HTTPException(status_code=404, detail="Test not found")
        return test
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tests/{test_id}/questions", response_model=List[TestPackQuestionResponse])
def get_test_questions(test_id: int):
    """
    Get all questions for a specific test.
    """
    try:
        service = TestPackService()
        questions = service.get_test_questions(test_id)
        return questions
    except Exception as e:
        if "Test not found" in str(e):
            raise HTTPException(status_code=404, detail="Test not found")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/clone", response_model=CloneTestResponse)
def clone_test(request: CloneTestRequest):
    """
    Clone a test by copying all its questions to a new test.
    """
    try:
        service = TestPackService()
        result = service.clone_test(request.source_test_id)
        return result
    except Exception as e:
        if "Source test not found" in str(e):
            raise HTTPException(status_code=404, detail="Source test not found")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/questions/{question_id}/choices", response_model=List[TestPackAnswerChoiceResponse])
def get_question_choices(question_id: int):
    """
    Get all answer choices for a specific test pack question, regardless of question active status.
    """
    try:
        choices_data = supabase.table("test_pack_answer_choices") \
            .select("id, question_id, display_order, answer_text, answer_explanation, is_correct, choice_label, choice_image_url, choice_category_tags, choice_category_tag_rationale, skill_gap, teaching_action, created_by, last_edited_by, updated_at") \
            .eq("question_id", question_id) \
            .order("display_order") \
            .execute().data
        # Ensure is_correct is a boolean for the response model
        for c in choices_data:
            c["is_correct"] = bool(c["is_correct"])
        return choices_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/questions/{question_id}/choices")
def update_question_choices(question_id: int, payload: dict = Body(...)):
    """
    Update choices for any test pack question (MC, MA, RC, etc.)
    """
    try:
        # Verify the question exists
        question = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).single().execute()
        if not question.data:
            raise HTTPException(status_code=404, detail="Question not found")
        
        # Delete existing choices
        supabase.table("test_pack_answer_choices").delete().eq("question_id", question_id).execute()
        
        # Insert new choices
        choices = payload.get("choices", [])
        for idx, choice in enumerate(choices):
            choice_data = {
                "question_id": question_id,
                "display_order": idx,
                "answer_text": choice.get("value", {}).get("text", ""),
                "is_correct": choice.get("value", {}).get("is_correct", False),
                "choice_label": choice.get("letter", ""),
                "id": str(uuid.uuid4()),
                "created_by": payload.get("created_by", "system"),
                "last_edited_by": payload.get("last_edited_by", "system"),
                "choice_image_url": choice.get("value", {}).get("choice_image_url"),
            }
            supabase.table("test_pack_answer_choices").insert(choice_data).execute()
        
        return {
            "message": f"Successfully updated choices for question {question_id}",
            "question_id": question_id,
            "updated_choices": len(choices)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update choices: {str(e)}")

@router.patch("/questions/{question_id}/active", response_model=TestPackQuestionResponse)
def toggle_question_active(question_id: int, request: ToggleQuestionActiveRequest):
    """
    Toggle a question's active status. Only allows activation if the test has less than 114 active questions.
    """
    try:
        service = TestPackService()
        updated_question = service.toggle_question_active(question_id, request.test_id, request.is_active)
        return updated_question
    except Exception as e:
        if "Maximum active questions" in str(e):
            raise HTTPException(status_code=400, detail=str(e))
        if "Question not found" in str(e):
            raise HTTPException(status_code=404, detail=str(e))
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/tests/{test_id}/questions", response_model=TestPackQuestionResponse)
def create_test_pack_question(test_id: int, question: dict):
    """
    Create a new question for a test pack. Sets test_id and is_active (default False).
    Accepts all fields as a dict for now (to be refined per question type).
    """
    try:
        service = TestPackService()
        # Ensure test_id and is_active are set
        question_data = dict(question)
        question_data["test_id"] = test_id
        question_data["is_active"] = False
        created = service.create_test_pack_question(question_data)
        return created
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/tests/{test_id}/questions-with-choices")
def get_questions_with_choices(
    test_id: int,
    question_type: str = "all",
    question_number: str = "nothing",
    has_passage: str = "any",
    question_category: str = None,
    is_active: str = None,  # <-- Add is_active filter
):
    """
    Get all questions for a test_id, each with their choices (all types),
    and include question_type_acronym and question_type_name from the view.
    """
    try:

        questions = []
         # Handle filtering by question_type and/or question_number
        query = supabase.table("test_pack_questions_with_type").select("*").eq("test_id", test_id)

        # Filter by question_type if provided and not "all" or empty
        if question_type and question_type.lower() != "all":
            if question_type.upper() == "RC":
                # RC means "Reading Comprehension" - filter by passage presence
                # This includes all question types (MC, MA, REA, REB, etc.) that have passages
                query = query.not_.is_("passage_id", "null")
            else:
                # Regular question type filtering by numeric question_type
                try:
                    query = query.eq("question_type", int(question_type))
                except ValueError:
                    raise HTTPException(status_code=400, detail="Invalid question_type")

        # Filter by question_category if provided
        if question_category:
            query = query.eq("question_category", question_category)

        # Filter by question_number if provided and not "nothing"
        if question_number and question_number.lower() != "nothing":
            try:
                query = query.eq("question_number", int(question_number))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid question_number")
        
        # Filter by has_passage if provided
        if has_passage and has_passage.lower() != "any":
            if has_passage.lower() == "yes":
                # Filter to show only questions with passages (passage_id not null)
                query = query.not_.is_("passage_id", "null")
            elif has_passage.lower() == "no":
                # Filter to show only questions without passages (passage_id is null)
                query = query.is_("passage_id", "null")

        # --- Add is_active filter ---
        if is_active is not None and is_active != "":
            if is_active.lower() == "true":
                query = query.eq("is_active", True)
            elif is_active.lower() == "false":
                query = query.eq("is_active", False)

        questions = query.order("question_number").execute().data
        if not questions:
            return []
        
        # --- Add category name/slug join logic ---
        category_ids = list({q["question_category_id"] for q in questions if q.get("question_category_id")})
        if category_ids:
            categories = supabase.table("question_categories_view").select("id, name, slug").in_("id", category_ids).execute().data
            category_map = {c["id"]: c for c in categories}
        else:
            category_map = {}
        for q in questions:
            cat_id = q.get("question_category_id")
            if cat_id and cat_id in category_map:
                q["category_name"] = category_map[cat_id]["name"]
                q["category_slug"] = category_map[cat_id].get("slug")
        # --- end join logic ---
        
        passage_ids = [q["passage_id"] for q in questions if q.get("passage_id")]
        passages = supabase.table("test_pack_passages")\
            .select("*")\
            .in_("id", passage_ids)\
            .execute().data
        
        passages_map = {p["id"]: p for p in passages}
        
        for q in questions:
            required_passage_id = q.get("passage_id")
            if required_passage_id and required_passage_id in passages_map:
                q["passage"] = passages_map[required_passage_id]["passage"]

        # Fetch all choices in one query
        question_ids = [q["question_id"] for q in questions]
        choices = supabase.table("test_pack_answer_choices")\
            .select("*")\
            .in_("question_id", question_ids)\
            .order("display_order")\
            .execute().data

        # Map choices by question_id
        from collections import defaultdict
        choices_map = defaultdict(list)
        for choice in choices:
            choices_map[choice["question_id"]].append(choice)

        # Fetch all regions for HOT_TEXT questions in one query
        hot_text_question_ids = [q["question_id"] for q in questions if q.get("question_type_acronym") == "HOT_TEXT"]
        regions_map = defaultdict(list)
        if hot_text_question_ids:
            regions = supabase.table("test_pack_hot_text_regions")\
                .select("phrase, start_idx, end_idx, is_correct, question_id")\
                .in_("question_id", hot_text_question_ids)\
                .order("start_idx")\
                .execute().data
            for region in regions:
                regions_map[region["question_id"]].append(region)

        # Fetch all points for GRAPH_SELECTOR questions in one query
        graph_selector_question_ids = [q["question_id"] for q in questions if q.get("question_type_acronym") == "GRAPH_SELECTOR"]
        points_map = defaultdict(list)
        if graph_selector_question_ids:
            points = supabase.table("test_pack_graph_selector_points")\
                .select("id, x, y, is_correct, point_label, question_id")\
                .in_("question_id", graph_selector_question_ids)\
                .order("id")\
                .execute().data
            for point in points:
                points_map[point["question_id"]].append(point)

        # Attach choices, regions, and points to questions
        for q in questions:
            q["choices"] = choices_map.get(q["question_id"], [])
            if q.get("question_type_acronym") == "HOT_TEXT":
                q["regions"] = regions_map.get(q["question_id"], [])
            elif q.get("question_type_acronym") == "GRAPH_SELECTOR":
                q["points"] = points_map.get(q["question_id"], [])

        return questions
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching questions with choices: {str(e)}")

@router.get("/get/all-choices")
def get_all_choices(group_by_question_id: bool = False):
    """
    Get all choices for all questions (across all tests). Optionally group by question_id.
    """
    try:
        choices = supabase.table("test_pack_answer_choices").select("*").order("question_id").order("display_order").execute().data
        if group_by_question_id:
            grouped = {}
            for c in choices:
                qid = c["question_id"]
                if qid not in grouped:
                    grouped[qid] = []
                grouped[qid].append(c)
            return grouped
        return choices
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching all choices: {str(e)}")

@router.patch("/questions/{question_id}/text")
async def update_test_pack_question_text(question_id: int, question_update: TestPackQuestionUpdate):
    """
    Update question text, correct_answer, and other basic fields for any test pack question type.
    """
    try:
        update_data = {"question": question_update.question}
        if question_update.question_image_url is not None:
            update_data["question_image_url"] = question_update.question_image_url
        if question_update.correct_answer is not None:
            update_data["correct_answer"] = question_update.correct_answer
        if question_update.difficulty is not None:
            update_data["difficulty"] = question_update.difficulty
        update_data["updated_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        if question_update.last_edited_by:
            update_data["last_edited_by"] = question_update.last_edited_by
        response = supabase.table("test_pack_questions").update(update_data).eq("question_id", question_id).execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Test pack question not found")
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating test pack question text: {str(e)}")

@router.get("/tests/{test_id}/questions-paginated")
def get_test_questions_paginated(
    test_id: int,
    page: int = Query(1, ge=1),
    per_page: int = Query(15, ge=1, le=100)
):
    """
    Get paginated questions for a test, with all relevant related data.
    """
    try:
        service = TestPackService()
        result = service.get_test_questions_paginated(test_id, page, per_page)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 