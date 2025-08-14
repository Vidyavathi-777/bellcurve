from fastapi import APIRouter, HTTPException, Query, Depends, Body
from typing import List, Optional, Dict, Any
from app.db.supabase import supabase
from app.models.pre_shsat_question import (
    QuestionBase, 
    QuestionCreate, 
    QuestionUpdate, 
    QuestionOut, 
    QuestionType, 
    ChoiceOut, 
    ChoiceUpdateRequest,
    MCQuestionCreate,
    MCChoice,
    DnDQuestionCreate,
    DnDBucketCreate,
    DnDChoiceCreate,
    DnDAssignmentCreate,
    TableGridQuestionCreate,
    TableGridQuestionUpdate,
    TableGridQuestionOut,
    TableGridAnswer,
    EquationCalculatorQuestionCreate,
    EquationCalculatorQuestionUpdate,
    EquationCalculatorQuestionOut
)
from app.models.requests import UnifiedQuestionCreate

router = APIRouter()

def clean_question_data(question_data: Dict[str, Any]) -> Dict[str, Any]:
    """Remove TABLE_GRID specific fields for non-TABLE_GRID questions and fetch passage data"""
    if question_data.get("question_type") != "TABLE_GRID":
        table_grid_fields = [
            "selection_mode", "row_labels", "column_labels", 
            "row_order", "column_order", "answer_matrix"
        ]
        for field in table_grid_fields:
            question_data.pop(field, None)
    
    # Handle passage data based on question type
    if question_data.get("question_type") == "HOT_TEXT":
        # HOT_TEXT questions store passage directly in the passage column
        # No need to fetch from pre_shsat_passages table
        pass
    elif question_data.get("passage_id"):
        # For RC questions, fetch passage text from pre_shsat_passages table
        try:
            from app.db.supabase import supabase
            passage_response = supabase.table("pre_shsat_passages").select("passage").eq("id", question_data["passage_id"]).execute()
            if passage_response.data:
                question_data["passage"] = passage_response.data[0]["passage"]
        except Exception:
            # If passage fetch fails, keep the question data without passage
            pass
    
    # Handle equation calculator questions - extract answers from JSONB
    if question_data.get("question_type") == "EQUATION_CALCULATOR":
        try:
            # Extract answers from the choices JSONB field
            if question_data.get("choices") and question_data["choices"].get("equation_answers"):
                question_data["correct_answers"] = question_data["choices"]["equation_answers"]
        except Exception:
            # If answers extraction fails, keep the question data without answers
            pass
    
    return question_data

# Test endpoint
@router.get("/ping")
async def test_endpoint():
    return {"message": "DnD endpoint is working", "status": "ok"}

# Specialized Endpoints (define these first)
@router.get("/questions/by-page-range", response_model=List[Dict[str, Any]])
async def get_questions_by_page_range(
    start_page: int = Query(..., description="Start page number (required)"),
    end_page: Optional[int] = Query(None, description="End page number (optional)"),
    chapter_number: Optional[int] = Query(None, description="Chapter number (optional)")
):
    try:
        # Start with a join query to include topic and sub-topic information
        query = supabase.table("pre_shsat_questions_clone").select(
            "id, question_number, question, page_number, topic_id, sub_topic_id, pre_shsat_topics(title), pre_shsat_sub_topics(title)"
        )
        
        # If end_page is not provided, use start_page as both start and end
        if end_page is None:
            query = query.eq("page_number", start_page)
        else:
            # Apply page range filters
            query = query.gte("page_number", start_page)
            query = query.lte("page_number", end_page)
            
        if chapter_number:
            query = query.eq("chapter_number", chapter_number)
        
        # Order by page number and question number
        query = query.order("page_number").order("question_number")
        
        response = query.execute()
        
        if not response.data:
            return []
            
        # Transform the response to include topic and sub-topic titles
        transformed_data = []
        for item in response.data:
            transformed_item = {
                "id": item["id"],
                "question_number": item["question_number"],
                "question": item["question"],
                "page_number": item["page_number"],
                "topic_title": item["pre_shsat_topics"]["title"] if item.get("pre_shsat_topics") and item["pre_shsat_topics"] else None,
                "sub_topic_title": item["pre_shsat_sub_topics"]["title"] if item.get("pre_shsat_sub_topics") and item["pre_shsat_sub_topics"] else None
            }
            transformed_data.append(transformed_item)
            
        return transformed_data
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching questions: {str(e)}")

@router.get("/questions/by-number/{question_number}", response_model=List[QuestionOut])
async def get_questions_by_number(
    question_number: int,
    chapter_number: Optional[int] = None
):
    query = supabase.table("pre_shsat_questions_clone").select("*").eq("question_number", question_number)
    if chapter_number:
        query = query.eq("chapter_number", chapter_number)
    response = query.execute()
    cleaned_data = [clean_question_data(question_data) for question_data in response.data]
    return cleaned_data

@router.get("/questions/by-topic-combination", response_model=List[QuestionOut])
async def get_questions_by_topic_combination(
    topic_title: str,
    sub_topic_title: Optional[str] = None,
    chapter_number: Optional[int] = None
):
    try:
        # Start with a join query to include topic and sub-topic information
        query = supabase.table("pre_shsat_questions_clone").select(
            "*, pre_shsat_topics!inner(*), pre_shsat_sub_topics!inner(*)"
        ).eq("pre_shsat_topics.title", topic_title)
        
        if sub_topic_title:
            query = query.eq("pre_shsat_sub_topics.title", sub_topic_title)
        if chapter_number:
            query = query.eq("chapter_number", chapter_number)
        
        response = query.execute()
        
        if not response.data:
            return []
            
        return response.data
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching questions: {str(e)}")

@router.get("/questions/passage-based", response_model=List[QuestionOut])
async def get_passage_based_questions(
    passage_id: Optional[int] = None,
    chapter_number: Optional[int] = None,
    question_type: Optional[QuestionType] = None
):
    query = supabase.table("pre_shsat_questions_clone").select("*").not_.is_("passage_id", "null")
    
    if passage_id:
        query = query.eq("passage_id", passage_id)
    if chapter_number:
        query = query.eq("chapter_number", chapter_number)
    if question_type:
        query = query.eq("question_type", question_type)
    
    response = query.execute()
    cleaned_data = [clean_question_data(question_data) for question_data in response.data]
    return cleaned_data

# Basic CRUD Endpoints (define these after specialized endpoints)
@router.get("/questions", response_model=Dict[str, Any])
async def get_questions(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(15, ge=1, le=100, description="Items per page"),
    question_type: Optional[str] = None,
    category: Optional[str] = None,
    question_category: Optional[str] = None,
    page_number: Optional[int] = None,
    question_number: Optional[int] = None,
    chapter_number: Optional[int] = None,
    topic_title: Optional[str] = None,
    sub_topic_title: Optional[str] = None,
    topic_id: Optional[int] = None,
    sub_topic_id: Optional[int] = None,
    passage_id: Optional[int] = None,
    has_passage: Optional[str] = None,
    has_choices: Optional[bool] = None,
    has_media: Optional[bool] = None,
    search: Optional[str] = None,
    sort_by: Optional[str] = Query("id", description="Field to sort by (id, created_at, question_number, etc.)"),
    sort_order: Optional[str] = Query("asc", description="Sort order (asc or desc)")
):
    try:
        offset = (page - 1) * per_page
        
        # If has_passage is 'true', return passages instead of questions
        if has_passage and has_passage.lower() == 'true':
            # Query passages table
            select_columns = (
                """
                id,
                passage,
                topic_id,
                sub_topic_id,
                image_url,
                start_page,
                end_page,
                created_at,
                updated_at,
                pre_shsat_topics (
                    id,
                    title
                ),
                pre_shsat_sub_topics (
                    id,
                    title
                )
                """
            )
            query = supabase.table("pre_shsat_passages").select(select_columns, count="exact")
            
            # Apply filters for passages
            if topic_id:
                query = query.eq("topic_id", topic_id)
            if sub_topic_id:
                query = query.eq("sub_topic_id", sub_topic_id)
            if search:
                # Search in passage text
                query = query.ilike("passage", f"%{search}%")
            
            # Apply sorting
            valid_sort_fields = ['id', 'created_at', 'updated_at']
            if sort_by not in valid_sort_fields:
                sort_by = 'id'
            
            if sort_order.lower() == 'desc':
                query = query.order(sort_by, desc=True)
            else:
                query = query.order(sort_by)
            
            query = query.range(offset, offset + per_page - 1)
            response = query.execute()
            
            if not response.data:
                return {"total": 0, "passages": [], "page": page, "per_page": per_page}
            
            # Transform passage data
            transformed_passages = []
            for passage in response.data:
                # Get question count for this passage
                count_response = supabase.table("pre_shsat_questions_clone").select("id", count="exact").eq("passage_id", passage["id"]).execute()
                question_count = count_response.count if count_response.count else 0
                
                # Extract topic and subtopic titles
                topic_title = None
                sub_topic_title = None
                if passage.get("pre_shsat_topics"):
                    topic_title = passage["pre_shsat_topics"].get("title") if isinstance(passage["pre_shsat_topics"], dict) else None
                if passage.get("pre_shsat_sub_topics"):
                    sub_topic_title = passage["pre_shsat_sub_topics"].get("title") if isinstance(passage["pre_shsat_sub_topics"], dict) else None
                
                transformed_passage = {
                    "id": passage["id"],
                    "passage": passage.get("passage"),
                    "topic_id": passage.get("topic_id"),
                    "sub_topic_id": passage.get("sub_topic_id"),
                    "image_url": passage.get("image_url"),
                    "start_page": passage.get("start_page"),
                    "end_page": passage.get("end_page"),
                    "topic_title": topic_title,
                    "sub_topic_title": sub_topic_title,
                    "question_count": question_count,
                    "created_at": passage.get("created_at"),
                    "updated_at": passage.get("updated_at"),
                    "type": "passage"  # Add type to distinguish from questions
                }
                transformed_passages.append(transformed_passage)
            
            return {
                "total": response.count,
                "passages": transformed_passages,
                "page": page,
                "per_page": per_page
            }
        
        # Original question filtering logic
        table_name = "pre_shsat_questions_clone" 

        # Select all relevant columns for HOT_TEXT and audit fields
        select_columns = (
            """
            id,
            question_number,
            question,
            page_number,
            question_type,
            question_category,
            choices,
            prompt,
            passage,
            passage_id,
            min_selections,
            max_selections,
            topic_id,
            sub_topic_id,
            created_by,
            last_edited_by,
            created_at,
            updated_at,
            question_image_url,
            pre_shsat_topics (
                id,
                title
            ),
            pre_shsat_sub_topics (
                id,
                title
            )
            """
        )
        query = supabase.table(table_name).select(select_columns, count="exact")
        # Special logic for MC Full: if question_type == 'MC' and no question_category, fetch all MC questions
        if question_type == 'MC' and not question_category:
            query = query.eq('question_type', 'MC')
        elif question_type:
            query = query.eq('question_type', question_type)
        if category:
            query = query.eq('question_category', category)
        if question_category:
            query = query.eq('question_category', question_category)
        if page_number:
            query = query.eq("page_number", page_number)
        if question_number:
            query = query.eq("question_number", question_number)
        if chapter_number:
            query = query.eq("chapter_number", chapter_number)
        if topic_id:
            query = query.eq("topic_id", topic_id)
        if sub_topic_id:
            query = query.eq("sub_topic_id", sub_topic_id)
        if topic_title:
            query = query.eq("pre_shsat_topics.title", topic_title)
        if sub_topic_title:
            query = query.eq("pre_shsat_sub_topics.title", sub_topic_title)
        if passage_id:
            query = query.eq("passage_id", passage_id)
        if has_passage:
            if has_passage.lower() == 'true':
                query = query.not_.is_("passage_id", "null")
            elif has_passage.lower() == 'false':
                query = query.is_("passage_id", "null")
        if has_choices:
            query = query.not_.is_("choices", "null")
        if has_media:
            query = query.not_.is_("media", "null")
        if search:
            # Search in question text and prompt
            query = query.or_(f"question.ilike.%{search}%,prompt.ilike.%{search}%")
        query = query.range(offset, offset + per_page - 1)
        
        # Apply sorting
        valid_sort_fields = ['id', 'created_at', 'updated_at', 'question_number', 'page_number', 'question_type']
        if sort_by not in valid_sort_fields:
            sort_by = 'id'  # Default fallback
        
        if sort_order.lower() == 'desc':
            query = query.order(sort_by, desc=True)
        else:
            query = query.order(sort_by)
            
        response = query.execute()
        if not response.data:
            return {"total": 0, "questions": [], "page": page, "per_page": per_page}

        def extract_title(obj):
            if not obj:
                return None
            if isinstance(obj, list):
                return obj[0]["title"] if obj and "title" in obj[0] else None
            if isinstance(obj, dict):
                return obj.get("title")
            return None

        transformed_data = []
        for item in response.data:
            # Fetch choices from pre_shsat_choices for this question
            choices_data = supabase.table("pre_shsat_choices").select("choice_label, choice_text, is_correct, explanation, choice_image_url, id").eq("question_id", item["id"]).order("choice_label").execute().data
            # Normalize is_correct to boolean
            for c in choices_data:
                if isinstance(c["is_correct"], str):
                    c["is_correct"] = c["is_correct"].lower() == "true"
                else:
                    c["is_correct"] = bool(c["is_correct"])
            # Fallback: if no choices in table, use old logic
            if not choices_data and item.get("choices"):
                choices_data = [
                    {"choice_label": key, "choice_text": value, "is_correct": False, "explanation": ""}
                    for key, value in item["choices"].items()
                ]
                choices_data.sort(key=lambda x: x["choice_label"])
            # Get passage text based on question type
            passage_text = None
            if item.get("question_type") == "HOT_TEXT":
                # HOT_TEXT questions store passage directly in the passage column
                passage_text = item.get("passage")
            elif item.get("passage_id"):
                # For RC questions, fetch passage text from pre_shsat_passages table
                passage_response = supabase.table("pre_shsat_passages").select("passage").eq("id", item["passage_id"]).execute()
                if passage_response.data:
                    passage_text = passage_response.data[0]["passage"]

            transformed_item = {
                "id": item["id"],
                "question_number": item.get("question_number"),
                "question": item.get("question"),
                "page_number": item.get("page_number"),
                "question_type": item.get("question_type"),
                "question_category": item.get("question_category"),
                "choices": choices_data,
                "prompt": item.get("prompt"),
                "passage": passage_text,  # Use passage from pre_shsat_passages table
                "passage_id": item.get("passage_id"),
                "min_selections": item.get("min_selections"),
                "max_selections": item.get("max_selections"),
                "topic_title": extract_title(item.get("pre_shsat_topics")),
                "sub_topic_title": extract_title(item.get("pre_shsat_sub_topics")),
                # Image field
                "question_image_url": item.get("question_image_url"),
                # Audit fields
                "created_by": item.get("created_by"),
                "last_edited_by": item.get("last_edited_by"),
                "created_at": item.get("created_at"),
                "updated_at": item.get("updated_at"),
                # ... other fields as needed ...
            }
            # If HOT_TEXT, fetch regions
            if item.get("question_type") == "HOT_TEXT":
                regions_resp = supabase.table("hot_text_regions").select("phrase, start_idx, end_idx, is_correct").eq("question_id", item["id"]).order("start_idx").execute()
                transformed_item["regions"] = regions_resp.data if regions_resp.data else []
            transformed_data.append(transformed_item)
        return {
            "total": response.count,
            "questions": transformed_data,
            "page": page,
            "per_page": per_page
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching questions: {str(e)}")

@router.get("/questions/{question_id}", response_model=QuestionOut)
async def get_question(question_id: int):
    response = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Question not found")
    
    question_data = response.data[0]
    return clean_question_data(question_data)

@router.post("/questions", response_model=QuestionOut)
async def create_question(question: QuestionCreate):
    response = supabase.table("pre_shsat_questions_clone").insert(question.dict()).execute()
    return response.data[0]

@router.put("/questions/{question_id}", response_model=QuestionOut)
async def update_question(question_id: int, question: QuestionUpdate):
    # Always update audit fields
    update_data = question.dict(exclude_unset=True)
    from datetime import datetime, timezone
    update_data['updated_at'] = update_data.get('updated_at') or datetime.now(timezone.utc).isoformat()
    update_data['last_edited_by'] = update_data.get('last_edited_by')
    response = supabase.table("pre_shsat_questions_clone").update(update_data).eq("id", question_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Question not found")
    return response.data[0]

@router.delete("/questions/{question_id}")
async def delete_question(question_id: int):
    response = supabase.table("pre_shsat_questions_clone").delete().eq("id", question_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Question not found")
    return {"message": "Question deleted successfully"}

# Filtered/Scoped Endpoints
@router.get("/chapters/{chapter_number}/questions", response_model=List[QuestionOut])
async def get_chapter_questions(chapter_number: int):
    response = supabase.table("pre_shsat_questions_clone").select("*").eq("chapter_number", chapter_number).execute()
    
    # Remove TABLE_GRID specific fields for non-TABLE_GRID questions
    cleaned_data = [clean_question_data(question_data) for question_data in response.data]
    return cleaned_data

@router.get("/topics/{topic_id}/questions", response_model=List[QuestionOut])
async def get_topic_questions(topic_id: int):
    response = supabase.table("pre_shsat_questions_clone").select("*").eq("topic_id", topic_id).execute()
    cleaned_data = [clean_question_data(question_data) for question_data in response.data]
    return cleaned_data

@router.get("/sub-topics/{sub_topic_id}/questions", response_model=List[QuestionOut])
async def get_subtopic_questions(sub_topic_id: int):
    response = supabase.table("pre_shsat_questions_clone").select("*").eq("sub_topic_id", sub_topic_id).execute()
    cleaned_data = [clean_question_data(question_data) for question_data in response.data]
    return cleaned_data

@router.get("/passages/{passage_id}/questions", response_model=List[QuestionOut])
async def get_passage_questions(passage_id: int):
    response = supabase.table("pre_shsat_questions_clone").select("*").eq("passage_id", passage_id).execute()
    cleaned_data = [clean_question_data(question_data) for question_data in response.data]
    return cleaned_data

# Composite & Enriched Endpoints
@router.get("/questions/{question_id}/with-passage", response_model=Dict[str, Any])
async def get_question_with_passage(question_id: int):
    # Get question
    question_response = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
    if not question_response.data:
        raise HTTPException(status_code=404, detail="Question not found")
    
    question = clean_question_data(question_response.data[0])
    
    # If question has a passage, get it
    if question.get("passage_id"):
        passage_response = supabase.table("pre_shsat_passages").select("*").eq("id", question["passage_id"]).execute()
        if passage_response.data:
            question["passage"] = passage_response.data[0]
    
    return question

@router.get("/sub-topics/{sub_topic_id}/questions/summary", response_model=List[Dict[str, Any]])
async def get_subtopic_questions_summary(sub_topic_id: int):
    response = supabase.table("pre_shsat_questions_clone").select("id, question, question_type, correct_answer").eq("sub_topic_id", sub_topic_id).execute()
    return response.data

@router.get("/topics/{topic_id}/questions/detailed", response_model=List[QuestionOut])
async def get_topic_questions_detailed(topic_id: int):
    response = supabase.table("pre_shsat_questions_clone").select("*").eq("topic_id", topic_id).execute()
    cleaned_data = [clean_question_data(question_data) for question_data in response.data]
    return cleaned_data

@router.get("/questions/full", response_model=List[Dict[str, Any]])
async def get_questions_full(chapter_number: int):
    # Get questions with all related data
    questions_response = supabase.table("pre_shsat_questions_clone").select("*").eq("chapter_number", chapter_number).execute()
    questions = [clean_question_data(q) for q in questions_response.data]
    
    # Enrich questions with related data
    for question in questions:
        if question.get("topic_id"):
            topic_response = supabase.table("pre_shsat_topics").select("*").eq("id", question["topic_id"]).execute()
            if topic_response.data:
                question["topic"] = topic_response.data[0]
        
        if question.get("sub_topic_id"):
            subtopic_response = supabase.table("pre_shsat_sub_topics").select("*").eq("id", question["sub_topic_id"]).execute()
            if subtopic_response.data:
                question["sub_topic"] = subtopic_response.data[0]
        
        if question.get("passage_id"):
            passage_response = supabase.table("pre_shsat_passages").select("*").eq("id", question["passage_id"]).execute()
            if passage_response.data:
                question["passage"] = passage_response.data[0]
    
    return questions

@router.get("/chapters/{chapter_number}/question-coverage", response_model=Dict[str, Any])
async def get_chapter_question_coverage(chapter_number: int):
    # Get all questions for the chapter
    questions_response = supabase.table("pre_shsat_questions_clone").select("*").eq("chapter_number", chapter_number).execute()
    questions = questions_response.data
    
    # Initialize coverage counters
    coverage = {
        "by_topic": {},
        "by_subtopic": {},
        "by_type": {}
    }
    
    # Count questions by topic, subtopic, and type
    for question in questions:
        # Count by topic
        if question.get("topic_id"):
            topic_id = str(question["topic_id"])
            coverage["by_topic"][topic_id] = coverage["by_topic"].get(topic_id, 0) + 1
        
        # Count by subtopic
        if question.get("sub_topic_id"):
            subtopic_id = str(question["sub_topic_id"])
            coverage["by_subtopic"][subtopic_id] = coverage["by_subtopic"].get(subtopic_id, 0) + 1
        
        # Count by type
        if question.get("question_type"):
            q_type = question["question_type"]
            coverage["by_type"][q_type] = coverage["by_type"].get(q_type, 0) + 1
    
    return coverage

# Additional Filtered Endpoints
@router.get("/questions/by-topic-combination", response_model=List[QuestionOut])
async def get_questions_by_topic_combination(
    topic_id: int,
    sub_topic_id: Optional[int] = None,
    chapter_number: Optional[int] = None
):
    query = supabase.table("pre_shsat_questions_clone").select("*").eq("topic_id", topic_id)
    
    if sub_topic_id:
        query = query.eq("sub_topic_id", sub_topic_id)
    if chapter_number:
        query = query.eq("chapter_number", chapter_number)
    
    response = query.execute()
    cleaned_data = [clean_question_data(question_data) for question_data in response.data]
    return cleaned_data

@router.get("/questions/passage-based/summary", response_model=List[Dict[str, Any]])
async def get_passage_based_questions_summary(
    chapter_number: Optional[int] = None
):
    # First get all passage-based questions
    query = supabase.table("pre_shsat_questions_clone").select("*").not_.is_("passage_id", "null")
    if chapter_number:
        query = query.eq("chapter_number", chapter_number)
    
    questions_response = query.execute()
    questions = questions_response.data
    
    # Get unique passage IDs
    passage_ids = set(q["passage_id"] for q in questions if q.get("passage_id"))
    
    # Get passage details
    passages = {}
    for pid in passage_ids:
        passage_response = supabase.table("pre_shsat_passages").select("*").eq("id", pid).execute()
        if passage_response.data:
            passages[pid] = passage_response.data[0]
    
    # Create summary
    summary = []
    for question in questions:
        passage_id = question.get("passage_id")
        if passage_id and passage_id in passages:
            summary.append({
                "question_id": question["id"],
                "question": question["question"],
                "question_type": question["question_type"],
                "passage": {
                    "id": passages[passage_id]["id"],
                    "start_page": passages[passage_id]["start_page"],
                    "end_page": passages[passage_id]["end_page"]
                }
            })
    
    return summary

@router.patch("/questions/{question_id}/choices", response_model=List[ChoiceOut])
async def update_question_choices(question_id: int, choice_updates: ChoiceUpdateRequest):
    try:
        # First verify the question exists
        question_response = supabase.table("pre_shsat_questions_clone").select("id").eq("id", question_id).execute()
        if not question_response.data:
            raise HTTPException(status_code=404, detail="Question not found")

        updated_choices = []
        
        # Handle deleted choices first
        if choice_updates.deleted_choice_labels:
            for choice_label in choice_updates.deleted_choice_labels:
                # Delete choice from pre_shsat_choices table
                delete_response = supabase.table("pre_shsat_choices").delete().eq("question_id", question_id).eq("choice_label", choice_label).execute()
                print(f"Deleted choice {choice_label} for question {question_id}: {delete_response}")
        
        # Process each choice update
        for choice_update in choice_updates.choices:
            # Check if choice exists
            choice_response = supabase.table("pre_shsat_choices").select("*").eq("question_id", question_id).eq("choice_label", choice_update.choice_label).execute()
            last_edited_by = choice_update.last_edited_by or getattr(choice_updates, 'last_edited_by', None) or 'system'
            if choice_response.data:
                # Update existing choice
                choice_id = choice_response.data[0]["id"]
                update_data = {}
                if choice_update.choice_text is not None:
                    update_data["choice_text"] = choice_update.choice_text
                if choice_update.is_correct is not None:
                    update_data["is_correct"] = choice_update.is_correct
                if choice_update.explanation is not None:
                    update_data["explanation"] = choice_update.explanation
                if hasattr(choice_update, 'choice_image_url') and choice_update.choice_image_url is not None:
                    update_data["choice_image_url"] = choice_update.choice_image_url
                update_data["last_edited_by"] = last_edited_by
                from datetime import datetime, timezone
                update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
                if update_data:
                    updated_choice = supabase.table("pre_shsat_choices").update(update_data).eq("id", choice_id).execute()
                    updated_choices.append(updated_choice.data[0])
            else:
                # Create new choice
                new_choice = {
                    "question_id": question_id,
                    "choice_label": choice_update.choice_label,
                    "choice_text": choice_update.choice_text or "",
                    "is_correct": choice_update.is_correct or False,
                    "explanation": choice_update.explanation,
                    "choice_image_url": getattr(choice_update, 'choice_image_url', None),
                    "last_edited_by": last_edited_by
                }
                created_choice = supabase.table("pre_shsat_choices").insert(new_choice).execute()
                updated_choices.append(created_choice.data[0])

        # Update the choices JSONB in pre_shsat_questions
        choices_response = supabase.table("pre_shsat_choices").select("*").eq("question_id", question_id).execute()
        
        # Format choices for JSONB
        choices_jsonb = {}
        for choice in choices_response.data:
            choices_jsonb[choice["choice_label"]] = {
                "text": choice["choice_text"],
                "is_correct": choice["is_correct"]
            }
        
        # Update the question's choices field and audit fields
        from datetime import datetime, timezone
        update_data = {
            "choices": choices_jsonb,
            "last_edited_by": getattr(choice_updates, 'last_edited_by', 'system'),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Add question_category if provided
        if hasattr(choice_updates, 'question_category') and choice_updates.question_category:
            update_data["question_category"] = choice_updates.question_category
            
        supabase.table("pre_shsat_questions_clone").update(update_data).eq("id", question_id).execute()
        
        return updated_choices

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating choices: {str(e)}")

@router.patch("/questions/{question_id}/text", response_model=QuestionOut)
async def update_question_text(question_id: int, question_update: QuestionUpdate):
    try:
        from datetime import datetime, timezone
        
        # Prepare update data with audit fields
        update_data = {"question": question_update.question}
        
        # Add question_image_url if provided
        if question_update.question_image_url is not None:
            update_data["question_image_url"] = question_update.question_image_url
            
        # Add explanation if provided (useful for BLANK questions)
        if hasattr(question_update, 'explanation') and question_update.explanation is not None:
            update_data["explanation"] = question_update.explanation
            
        # Add correct_answer if provided (useful for BLANK questions)
        if hasattr(question_update, 'correct_answer') and question_update.correct_answer is not None:
            update_data["correct_answer"] = question_update.correct_answer
            update_data["answer"] = question_update.correct_answer  # Also update answer field for consistency
        
        # Add audit fields
        update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        if question_update.last_edited_by:
            update_data["last_edited_by"] = question_update.last_edited_by
        
        # Update the question text in the database
        response = supabase.table("pre_shsat_questions_clone").update(update_data).eq("id", question_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Question not found")
        
        # Return the updated question
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating question text: {str(e)}")

@router.patch("/questions/blank/{question_id}", response_model=Dict[str, Any])
async def update_blank_question_text(question_id: int, question_update: QuestionUpdate):
    try:
        from datetime import datetime, timezone
        
        # Prepare update data with audit fields 
        update_data = {"question": question_update.question}
        
        # Add explanation if provided
        if hasattr(question_update, 'explanation') and question_update.explanation is not None:
            update_data["explanation"] = question_update.explanation
            
        # Add correct_answer if provided
        if hasattr(question_update, 'correct_answer') and question_update.correct_answer is not None:
            update_data["correct_answer"] = question_update.correct_answer
            update_data["answer"] = question_update.correct_answer  # Also update answer field
            
        # Add question_image_url if provided
        if question_update.question_image_url is not None:
            update_data["question_image_url"] = question_update.question_image_url
        
        # Add audit fields
        update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        if question_update.last_edited_by:
            update_data["last_edited_by"] = question_update.last_edited_by
        
        # Update the question text in the database
        response = supabase.table("pre_shsat_questions_clone").update(update_data).eq("id", question_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Blank Question not found")
        
        # Return the updated question
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating Blank question text: {str(e)}")

@router.post("/questions/add", response_model=Dict[str, Any])
async def add_question(payload: UnifiedQuestionCreate):
    try:
        if payload.question_type == QuestionType.MC:
            if not payload.mc_question:
                raise HTTPException(status_code=422, detail="MC question data is required")
            # Insert MC question logic
            question_data = payload.mc_question.dict(exclude={"choices"})
            question_data["created_by"] = getattr(payload.mc_question, 'created_by', None) or getattr(payload.mc_question, 'last_edited_by', None) or 'system'
            question_data["last_edited_by"] = getattr(payload.mc_question, 'last_edited_by', None) or getattr(payload.mc_question, 'created_by', None) or 'system'
            question_response = supabase.table("pre_shsat_questions_clone").insert(question_data).execute()
            question_id = question_response.data[0]["id"]
            # Insert choices
            for choice in payload.mc_question.choices:
                choice_data = choice.dict()
                choice_data["question_id"] = question_id
                choice_data["created_by"] = getattr(choice, 'created_by', None) or getattr(payload.mc_question, 'created_by', None) or 'system'
                choice_data["last_edited_by"] = getattr(choice, 'last_edited_by', None) or getattr(payload.mc_question, 'last_edited_by', None) or 'system'
                supabase.table("pre_shsat_choices").insert(choice_data).execute()
            # Update choices JSONB field
            choices_jsonb = {choice.label: choice.text for choice in payload.mc_question.choices}
            supabase.table("pre_shsat_questions_clone").update({"choices": choices_jsonb}).eq("id", question_id).execute()
            return {"status": "success", "question": question_response.data[0]}

        elif payload.question_type == QuestionType.BLANK:
            if not payload.blank_question:
                raise HTTPException(status_code=422, detail="Blank question data is required")
            # Insert BLANK question logic
            question = payload.blank_question.question
            correct_answer = payload.blank_question.correct_answer
            explanation = payload.blank_answer.explanation

            if not question or not correct_answer:
                raise HTTPException(status_code=422, detail="Both 'question' and 'correct_answer' are required.")
            if payload.blank_question.question_type != "BLANK":
                raise HTTPException(status_code=422, detail="'question_type' must be 'BLANK'.")

            # Prepare insert dict
            insert_data = {
                "question": question,
                "question_type": "BLANK",
                "correct_answer": correct_answer,
                "explanation": explanation,
                "created_by": payload.get('created_by', 'system'),
                "last_edited_by": payload.get('last_edited_by', 'system'),
            }
            # Remove None values
            insert_data = {k: v for k, v in insert_data.items() if v is not None}

            # Insert into clone table
            try:
                # Insert into clone table only
                response = supabase.table("pre_shsat_questions_clone").insert(insert_data).execute()
                if not response.data or len(response.data) == 0:
                    raise HTTPException(status_code=500, detail="Failed to insert BLANK question.")
                
                return response.data[0]
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Error inserting BLANK question: {str(e)}")

        elif payload.question_type == QuestionType.RC:
            if not payload.rc_question:
                raise HTTPException(status_code=422, detail="RC question data is required")
            # Insert RC passage
            passage_data = {"passage": payload.rc_question.passage}
            passage_data["created_by"] = getattr(payload.rc_question, 'created_by', 'system')
            passage_data["last_edited_by"] = getattr(payload.rc_question, 'last_edited_by', 'system')
            passage_response = supabase.table("pre_shsat_passages").insert(passage_data).execute()
            passage_id = passage_response.data[0]["id"]
            # Insert questions related to the passage
            inserted_questions = []
            for question in payload.rc_question.questions:
                question_data = question.dict(exclude={"choices"})
                question_data["passage_id"] = passage_id
                question_data["created_by"] = getattr(question, 'created_by', 'system')
                question_data["last_edited_by"] = getattr(question, 'last_edited_by', 'system')
                question_response = supabase.table("pre_shsat_questions_clone").insert(question_data).execute()
                question_id = question_response.data[0]["id"]
                # Insert choices if MC
                if question.question_type == QuestionType.MC:
                    for choice in question.choices:
                        choice_data = choice.dict()
                        choice_data["question_id"] = question_id
                        choice_data["created_by"] = getattr(choice, 'created_by', 'system')
                        choice_data["last_edited_by"] = getattr(choice, 'last_edited_by', 'system')
                        supabase.table("pre_shsat_choices").insert(choice_data).execute()
                    # Update choices JSONB field
                    choices_jsonb = {choice.label: choice.text for choice in question.choices}
                    supabase.table("pre_shsat_questions_clone").update({"choices": choices_jsonb}).eq("id", question_id).execute()
                inserted_questions.append(question_response.data[0])
            return {"status": "success", "passage": passage_response.data[0], "questions": inserted_questions}

        elif payload.question_type == QuestionType.EQUATION_CALCULATOR:
            if not payload.equation_calculator_question:
                raise HTTPException(status_code=422, detail="Equation calculator question data is required")
            
            # Use the equation calculator service to create the question
            from app.services.equation_calculator_service import EquationCalculatorService
            service = EquationCalculatorService()
            created_question = await service.create_question(payload.equation_calculator_question)
            return {"status": "success", "question": created_question.dict()}

        else:
            raise HTTPException(status_code=422, detail="Unsupported question type")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error adding question: {str(e)}")

@router.post("/questions/mc", response_model=QuestionOut)
async def create_mc_question(question: MCQuestionCreate):
    try:
        # Convert choices list to dictionary format for JSONB storage
        choices_dict = {}
        for choice in question.choices:
            choices_dict[choice.letter] = choice.value

        # Prepare question data
        question_data = {
            "question": question.question,
            "question_type": "MC",
            "question_category": getattr(question, 'question_category', 'standard'),  # Support MC variants
            "explanation": question.explanation,
            "chapter_number": question.chapter_number,
            "topic_id": question.topic_id,
            "sub_topic_id": question.subtopic_id,
            "page_number": question.page_number,
            "question_number": question.question_number,
            "choices": choices_dict,
            "created_by": getattr(question, 'created_by', None) or getattr(question, 'last_edited_by', None) or 'system',
            "last_edited_by": getattr(question, 'last_edited_by', None) or getattr(question, 'created_by', None) or 'system',
            # Explicitly set TABLE_GRID fields to None for MC questions
            "selection_mode": None,
            "row_labels": None,
            "column_labels": None,
            "row_order": None,
            "column_order": None,
        }

        # Insert into clone table only
        question_response = supabase.table("pre_shsat_questions_clone").insert(question_data).execute()
        
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        
        question_id = question_response.data[0]["id"]

        # Insert choices into pre_shsat_choices table using the clone table question_id
        for choice in question.choices:
            choice_data = {
                "question_id": question_id,
                "choice_label": choice.letter,
                "choice_text": choice.value.get("text", ""),
                "is_correct": choice.value.get("is_correct", False),
                "explanation": choice.value.get("explanation"),
                "choice_image_url": choice.value.get("choice_image_url"),
                "created_by": getattr(choice, 'created_by', None) or getattr(question, 'created_by', None) or 'system',
                "last_edited_by": getattr(choice, 'last_edited_by', None) or getattr(question, 'last_edited_by', None) or 'system',
            }
            supabase.table("pre_shsat_choices").insert(choice_data).execute()
            
        return question_response.data[0]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/questions/blank", response_model=Dict[str, Any])
async def create_blank_question(
    payload: Dict[str, Any] = Body(...)
):
    # Validate required fields
    question = payload.get("question")
    question_type = payload.get("question_type")
    correct_answer = payload.get("correct_answer")
    explanation = payload.get("explanation")
    question_category = payload.get("question_category", "placeholder")

    if not question or not correct_answer:
        raise HTTPException(status_code=422, detail="Both 'question' and 'correct_answer' are required.")
    if question_type != "BLANK":
        raise HTTPException(status_code=422, detail="'question_type' must be 'BLANK'.")

    # Prepare insert dict
    insert_data = {
        "question": question,
        "question_type": "BLANK",
        "question_category": question_category,
        "correct_answer": correct_answer,
        "answer": correct_answer,  # Set both fields
        "explanation": explanation,
        "created_by": payload.get('created_by', 'system'),
        "last_edited_by": payload.get('last_edited_by', 'system'),
        # Explicitly set TABLE_GRID fields to None for BLANK questions
        "selection_mode": None,
        "row_labels": None,
        "column_labels": None,
        "row_order": None,
        "column_order": None,
    }
    # Remove None values except TABLE_GRID fields which we want to explicitly set to NULL
    table_grid_fields = {"selection_mode", "row_labels", "column_labels", "row_order", "column_order"}
    insert_data = {k: v for k, v in insert_data.items() if v is not None or k in table_grid_fields}

    # Insert into clone table
    try:
        # Insert into clone table only
        response = supabase.table("pre_shsat_questions_clone").insert(insert_data).execute()
        if not response.data or len(response.data) == 0:
            raise HTTPException(status_code=500, detail="Failed to insert BLANK question.")
        
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error inserting BLANK question: {str(e)}")

@router.post("/questions/ma", response_model=Dict[str, Any])
async def create_ma_question(payload: Dict[str, Any] = Body(...)):
    # Extract and validate fields
    question = payload.get("question")
    question_type = payload.get("question_type")
    choices = payload.get("choices")
    explanation = payload.get("explanation")

    if question_type != "MA":
        raise HTTPException(status_code=422, detail="'question_type' must be 'MA'.")
    if not question or not choices or not isinstance(choices, list):
        raise HTTPException(status_code=422, detail="'question' and 'choices' are required.")
    if len(choices) < 3:
        raise HTTPException(status_code=422, detail="At least 3 choices are required for MA questions.")
    correct_labels = [c["choice_label"] for c in choices if c.get("is_correct")]
    if len(correct_labels) < 2:
        raise HTTPException(status_code=422, detail="At least 2 correct answers are required for MA questions.")

    # Compose answer/correct_answer as comma-separated labels
    answer = correct_answer = ",".join(correct_labels)
    # Compose choices JSONB for question row
    choices_jsonb = {c["choice_label"]: c["choice_text"] for c in choices}

    # Insert question
    insert_data = {
        "question": question,
        "question_type": "MA",
        "answer": answer,
        "correct_answer": correct_answer,
        "explanation": explanation,
        "choices": choices_jsonb,
        "created_by": payload.get('created_by', 'system'),
        "last_edited_by": payload.get('last_edited_by', 'system'),
        # Explicitly set TABLE_GRID fields to None for MA questions
        "selection_mode": None,
        "row_labels": None,
        "column_labels": None,
        "row_order": None,
        "column_order": None,
    }
    # Remove None values except TABLE_GRID fields which we want to explicitly set to NULL
    table_grid_fields = {"selection_mode", "row_labels", "column_labels", "row_order", "column_order"}
    insert_data = {k: v for k, v in insert_data.items() if v is not None or k in table_grid_fields}
    try:
        # Insert into clone table only
        q_resp = supabase.table("pre_shsat_questions_clone").insert(insert_data).execute()
        if not q_resp.data or len(q_resp.data) == 0:
            raise HTTPException(status_code=500, detail="Failed to insert MA question.")
        
        question_row = q_resp.data[0]
        question_id = question_row["id"]
        
        # Insert choices using clone table question_id
        for c in choices:
            choice_data = {
                "question_id": question_id,  # Use clone table ID
                "choice_label": c["choice_label"],
                "choice_text": c["choice_text"],
                "is_correct": bool(c.get("is_correct", False)),
                "explanation": c.get("explanation"),
                "created_by": c.get('created_by', payload.get('created_by', 'system')),
                "last_edited_by": c.get('last_edited_by', payload.get('last_edited_by', 'system')),
            }
            supabase.table("pre_shsat_choices").insert(choice_data).execute()
        # Fetch all choices for this question
        all_choices = supabase.table("pre_shsat_choices").select("choice_label, choice_text, is_correct, explanation").eq("question_id", question_id).order("choice_label").execute().data
        question_row["choices"] = all_choices
        return question_row
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error inserting MA question: {str(e)}")

@router.post("/questions/tf", response_model=Dict[str, Any])
async def create_tf_question(
    payload: Dict[str, Any] = Body(...)
):
    # Validate required fields
    question = payload.get("question")
    question_type = payload.get("question_type")
    answer = payload.get("answer")
    explanation = payload.get("explanation")

    if not question or answer is None:
        raise HTTPException(status_code=422, detail="Both 'question' and 'answer' are required.")
    if question_type != "TF":
        raise HTTPException(status_code=422, detail="'question_type' must be 'TF'.")

    # Prepare insert dict
    insert_data = {
        "question": question,
        "question_type": "TF",
        "answer": answer,
        "explanation": explanation,
        "created_by": payload.get('created_by', 'system'),
        "last_edited_by": payload.get('last_edited_by', 'system'),
        # Explicitly set TABLE_GRID fields to None for TF questions
        "selection_mode": None,
        "row_labels": None,
        "column_labels": None,
        "row_order": None,
        "column_order": None,
    }
    # Remove None values except TABLE_GRID fields which we want to explicitly set to NULL
    table_grid_fields = {"selection_mode", "row_labels", "column_labels", "row_order", "column_order"}
    insert_data = {k: v for k, v in insert_data.items() if v is not None or k in table_grid_fields}

    # Insert into clone table
    try:
        # Insert into clone table only
        response = supabase.table("pre_shsat_questions_clone").insert(insert_data).execute()
        if not response.data or len(response.data) == 0:
            raise HTTPException(status_code=500, detail="Failed to insert TF question.")
        
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error inserting TF question: {str(e)}")

@router.patch("/questions/ma/{question_id}/text", response_model=Dict[str, Any])
async def update_ma_question_text(question_id: int, payload: Dict[str, Any] = Body(...)):
    question = payload.get("question")
    explanation = payload.get("explanation")
    last_edited_by = payload.get("last_edited_by")
    
    if not question:
        raise HTTPException(status_code=422, detail="'question' is required.")
    
    from datetime import datetime, timezone
    
    update_data = {"question": question}
    
    # Add question_image_url if provided
    question_image_url = payload.get("question_image_url")
    if question_image_url is not None:
        update_data["question_image_url"] = question_image_url
    
    # Add audit fields
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    if last_edited_by:
        update_data["last_edited_by"] = last_edited_by
    
    if explanation is not None:
        update_data["explanation"] = explanation
        
    try:
        q_resp = supabase.table("pre_shsat_questions_clone").update(update_data).eq("id", question_id).execute()
        if not q_resp.data or len(q_resp.data) == 0:
            raise HTTPException(status_code=404, detail="MA question not found.")
        return q_resp.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating MA question text: {str(e)}")

@router.patch("/questions/ma/{question_id}/choices", response_model=Dict[str, Any])
async def update_ma_question_choices(question_id: int, payload: Dict[str, Any] = Body(...)):
    choices = payload.get("choices")
    if not choices or not isinstance(choices, list):
        raise HTTPException(status_code=422, detail="'choices' are required and must be a list.")
    if len(choices) < 3:
        raise HTTPException(status_code=422, detail="At least 3 choices are required for MA questions.")
    correct_labels = [c["choice_label"] for c in choices if c.get("is_correct")]
    if len(correct_labels) < 2:
        raise HTTPException(status_code=422, detail="At least 2 correct answers are required for MA questions.")
    answer = correct_answer = ",".join(correct_labels)
    choices_jsonb = {c["choice_label"]: c["choice_text"] for c in choices}
    try:
        # Update choices: delete old, insert new
        supabase.table("pre_shsat_choices").delete().eq("question_id", question_id).execute()
        for c in choices:
            choice_data = {
                "question_id": question_id,
                "choice_label": c["choice_label"],
                "choice_text": c["choice_text"],
                "is_correct": bool(c.get("is_correct", False)),
                "explanation": c.get("explanation"),
                "created_by": c.get('created_by', payload.get('created_by', 'system')),
                "last_edited_by": c.get('last_edited_by', payload.get('last_edited_by', 'system')),
            }
            supabase.table("pre_shsat_choices").insert(choice_data).execute()
        # Update the choices JSONB and answer fields in the question row
        from datetime import datetime, timezone
        update_data = {
            "choices": choices_jsonb,
            "answer": answer,
            "correct_answer": correct_answer,
            "last_edited_by": payload.get('last_edited_by', 'system'),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        q_resp = supabase.table("pre_shsat_questions_clone").update(update_data).eq("id", question_id).execute()
        if not q_resp.data or len(q_resp.data) == 0:
            raise HTTPException(status_code=404, detail="MA question not found.")
        question_row = q_resp.data[0]
        # Fetch all choices for this question
        all_choices = supabase.table("pre_shsat_choices").select("choice_label, choice_text, is_correct, explanation").eq("question_id", question_id).order("choice_label").execute().data
        question_row["choices"] = all_choices
        return question_row
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating MA question choices: {str(e)}")

@router.post("/questions/rc", response_model=Dict[str, Any])
async def create_rc_question(question: dict):
    try:
        # Create the question
        question_data = {
            "question": question["question"],
            "passage": question["passage"],
            "question_type": "RC",
            "created_by": question["created_by"],
            "last_edited_by": question["last_edited_by"],
            "explanation": question.get("explanation")
        }
        
        # Insert question
        question_response = supabase.table("pre_shsat_questions_clone").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create RC question")
        
        question_id = question_response.data[0]["id"]
        
        # Insert choices
        for choice in question["choices"]:
            choice_data = {
                "question_id": question_id,
                "choice_label": choice["letter"],
                "choice_text": choice["value"]["text"],
                "is_correct": choice["value"]["is_correct"],
                "explanation": choice["value"].get("explanation"),
                "created_by": question["created_by"],
                "last_edited_by": question["last_edited_by"]
            }
            supabase.table("pre_shsat_choices").insert(choice_data).execute()
        
        # Update choices JSONB field
        choices_jsonb = {choice["letter"]: choice["value"]["text"] for choice in question["choices"]}
        supabase.table("pre_shsat_questions_clone").update({"choices": choices_jsonb}).eq("id", question_id).execute()
        
        return {"status": "success", "question": question_response.data[0]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating RC question: {str(e)}")

@router.put("/questions/rc/{question_id}", response_model=Dict[str, Any])
async def update_rc_question(question_id: int, question: dict):
    try:
        # Update the question
        question_data = {
            "question": question["question"],
            "passage": question["passage"],
            "explanation": question.get("explanation"),
            "last_edited_by": question["last_edited_by"]
        }
        
        # Update question
        question_response = supabase.table("pre_shsat_questions_clone").update(question_data).eq("id", question_id).execute()
        if not question_response.data:
            raise HTTPException(status_code=404, detail="Question not found")
        
        # Delete existing choices
        supabase.table("pre_shsat_choices").delete().eq("question_id", question_id).execute()
        
        # Insert new choices
        for choice in question["choices"]:
            choice_data = {
                "question_id": question_id,
                "choice_label": choice["letter"],
                "choice_text": choice["value"]["text"],
                "is_correct": choice["value"]["is_correct"],
                "explanation": choice["value"].get("explanation"),
                "created_by": question["created_by"],
                "last_edited_by": question["last_edited_by"]
            }
            supabase.table("pre_shsat_choices").insert(choice_data).execute()
        
        # Update choices JSONB field
        choices_jsonb = {choice["letter"]: choice["value"]["text"] for choice in question["choices"]}
        supabase.table("pre_shsat_questions_clone").update({"choices": choices_jsonb}).eq("id", question_id).execute()
        
        return {"status": "success", "question": question_response.data[0]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating RC question: {str(e)}")