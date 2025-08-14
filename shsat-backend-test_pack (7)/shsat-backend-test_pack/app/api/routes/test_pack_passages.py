from fastapi import APIRouter, HTTPException, Query, Body, Path
from typing import List, Optional, Dict
from pydantic import BaseModel
from app.db.supabase import supabase
import datetime
import traceback
import uuid

router = APIRouter(tags=["Test Pack Passages"])

# Pydantic models
class PassageBase(BaseModel):
    passage: str
    topic_id: Optional[int] = None
    sub_topic_id: Optional[int] = None
    image_url: Optional[str] = None
    start_page: Optional[int] = None
    end_page: Optional[int] = None
    media: Optional[dict] = None
    test_id: Optional[int] = None

class PassageCreate(PassageBase):
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

class PassageUpdate(PassageBase):
    last_edited_by: Optional[str] = None

class PassageResponse(PassageBase):
    id: int
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    question_count: Optional[int] = None
    topic_title: Optional[str] = None
    sub_topic_title: Optional[str] = None
    
class PassageImageUpdate(BaseModel):
    image_url: str

class BulkQuestionCreate(BaseModel):
    question_types: Dict[str, int]  # type -> count mapping
    test_id: int
    difficulty: Optional[int] = None
    start_question_number: Optional[int] = None  # If provided, will start numbering from this number
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None

class QuestionResponse(BaseModel):
    question_id: int
    passage_id: int
    test_id: int
    question: str
    question_type: int
    question_category: Optional[str] = None
    question_number: Optional[int] = None
    difficulty: Optional[int] = None
    is_active: bool = False
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    choices: Optional[List[dict]] = None  # For MC/MA questions
    dnd_data: Optional[dict] = None  # For DND questions

def get_question_type_id(acronym: str):
    """Get question type ID by acronym"""
    qt_resp = supabase.table('test_pack_question_type').select('id').eq('acronym', acronym).single().execute()
    if not qt_resp.data or not qt_resp.data.get('id'):
        raise HTTPException(status_code=500, detail=f'{acronym} question type not found')
    return qt_resp.data['id']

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

def convert_datetimes_to_str(d):
    for k, v in d.items():
        if isinstance(v, datetime.datetime):
            d[k] = v.isoformat()
    return d

@router.post("/create", response_model=PassageResponse, status_code=201)
async def create_passage(passage: PassageCreate):
    """Create a new passage"""
    try:
        now = datetime.datetime.now().isoformat()
        
        # Build passage_data manually (like pre_shsat_passages.py) to avoid ID conflicts
        passage_data = {
            "passage": passage.passage,
            "created_at": now,
            "updated_at": now
        }
        
        # Add optional fields only if provided
        if passage.topic_id is not None:
            passage_data["topic_id"] = passage.topic_id
        if passage.sub_topic_id is not None:
            passage_data["sub_topic_id"] = passage.sub_topic_id
        if passage.image_url is not None:
            passage_data["image_url"] = passage.image_url
        if passage.start_page is not None:
            passage_data["start_page"] = passage.start_page
        if passage.end_page is not None:
            passage_data["end_page"] = passage.end_page
        if passage.media is not None:
            passage_data["media"] = passage.media
        if passage.test_id is not None:
            passage_data["test_id"] = passage.test_id
        if passage.created_by is not None:
            passage_data["created_by"] = passage.created_by
        if passage.last_edited_by is not None:
            passage_data["last_edited_by"] = passage.last_edited_by
            
        response = supabase.table("test_pack_passages").insert(passage_data).execute()
        if not response.data:
            raise HTTPException(status_code=500, detail="Failed to create passage")
        
        created_passage = response.data[0]
        
        # If topic_id is provided, get topic title
        topic_title = None
        if created_passage.get("topic_id"):
            topic_resp = supabase.table("test_pack_topics").select("title").eq("id", created_passage["topic_id"]).single().execute()
            if topic_resp.data:
                topic_title = topic_resp.data.get("title")
        
        # If sub_topic_id is provided, get sub_topic title
        sub_topic_title = None
        if created_passage.get("sub_topic_id"):
            sub_topic_resp = supabase.table("test_pack_sub_topics").select("title").eq("id", created_passage["sub_topic_id"]).single().execute()
            if sub_topic_resp.data:
                sub_topic_title = sub_topic_resp.data.get("title")

        # Get test id if test_id exists
        test_id = None
        if created_passage.get("test_id"):
            test_id = created_passage["test_id"]
       
        
        # Get question count
        question_count = 0
        question_resp = supabase.table("test_pack_questions").select("question_id").eq("passage_id", created_passage["id"]).execute()
        if question_resp.data:
            question_count = len(question_resp.data)
        
        return PassageResponse(
            **created_passage,
            topic_title=topic_title,
            sub_topic_title=sub_topic_title,
            question_count=question_count
        )
        
    except Exception as e:
        print(f"Error creating passage: {str(e)}")  # Debug log
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/get", response_model=List[PassageResponse])
async def get_passages(
    topic_id: Optional[int] = None,
    sub_topic_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100)
):
    """Get all passages with optional filtering"""
    try:
        query = supabase.table("test_pack_passages").select("*")
        
        if topic_id is not None:
            query = query.eq("topic_id", topic_id)
        if sub_topic_id is not None:
            query = query.eq("sub_topic_id", sub_topic_id)
        
        # Add pagination
        offset = (page - 1) * per_page
        query = query.range(offset, offset + per_page - 1)
        
        response = query.execute()
        
        passages = []
        for passage in response.data:
            # Get topic title if topic_id exists
            topic_title = None
            if passage.get("topic_id"):
                topic_resp = supabase.table("test_pack_topics").select("title").eq("id", passage["topic_id"]).single().execute()
                if topic_resp.data:
                    topic_title = topic_resp.data.get("title")
            
            # Get sub_topic title if sub_topic_id exists
            sub_topic_title = None
            if passage.get("sub_topic_id"):
                sub_topic_resp = supabase.table("test_pack_sub_topics").select("title").eq("id", passage["sub_topic_id"]).single().execute()
                if sub_topic_resp.data:
                    sub_topic_title = sub_topic_resp.data.get("title")
            
            # Get question count
            question_count = 0
            question_resp = supabase.table("test_pack_questions").select("question_id").eq("passage_id", passage["id"]).execute()
            if question_resp.data:
                question_count = len(question_resp.data)
            
            passages.append({
                **passage,
                "topic_title": topic_title,
                "sub_topic_title": sub_topic_title,
                "question_count": question_count
            })
        
        return passages
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/get/{passage_id}", response_model=PassageResponse)
async def get_passage(passage_id: int):
    """Get a specific passage by ID"""
    try:
        response = supabase.table("test_pack_passages").select("*").eq("id", passage_id).single().execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        passage = response.data
        
        # Get topic title if topic_id exists
        topic_title = None
        if passage.get("topic_id"):
            topic_resp = supabase.table("test_pack_topics").select("title").eq("id", passage["topic_id"]).single().execute()
            if topic_resp.data:
                topic_title = topic_resp.data.get("title")
        
        # Get sub_topic title if sub_topic_id exists
        sub_topic_title = None
        if passage.get("sub_topic_id"):
            sub_topic_resp = supabase.table("test_pack_sub_topics").select("title").eq("id", passage["sub_topic_id"]).single().execute()
            if sub_topic_resp.data:
                sub_topic_title = sub_topic_resp.data.get("title")
        
        # Get question count
        question_count = 0
        question_resp = supabase.table("test_pack_questions").select("question_id").eq("passage_id", passage["id"]).execute()
        if question_resp.data:
            question_count = len(question_resp.data)
        
        return {
            **passage,
            "topic_title": topic_title,
            "sub_topic_title": sub_topic_title,
            "question_count": question_count
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/update/{passage_id}", response_model=PassageResponse)
async def update_passage(passage_id: int, passage_update: PassageUpdate):
    """Update a passage"""
    try:
        # Check if passage exists
        existing = supabase.table("test_pack_passages").select("*").eq("id", passage_id).single().execute()
        if not existing.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        # Update passage
        update_data = {
            **passage_update.dict(exclude_unset=True),
            "updated_at": datetime.datetime.now().isoformat()
        }
        
        response = supabase.table("test_pack_passages").update(update_data).eq("id", passage_id).execute()
        if not response.data:
            raise HTTPException(status_code=500, detail="Failed to update passage")
        
        updated_passage = response.data[0]
        
        # Convert datetime fields to ISO strings for JSON serialization
        updated_passage = convert_datetimes_to_str(updated_passage)
        
        # Get topic title if topic_id exists
        topic_title = None
        if updated_passage.get("topic_id"):
            topic_resp = supabase.table("test_pack_topics").select("title").eq("id", updated_passage["topic_id"]).single().execute()
            if topic_resp.data:
                topic_title = topic_resp.data.get("title")
        
        # Get sub_topic title if sub_topic_id exists
        sub_topic_title = None
        if updated_passage.get("sub_topic_id"):
            sub_topic_resp = supabase.table("test_pack_sub_topics").select("title").eq("id", updated_passage["sub_topic_id"]).single().execute()
            if sub_topic_resp.data:
                sub_topic_title = sub_topic_resp.data.get("title")
        
        # Get question count
        question_count = 0
        question_resp = supabase.table("test_pack_questions").select("question_id").eq("passage_id", updated_passage["id"]).execute()
        if question_resp.data:
            question_count = len(question_resp.data)
        
        updated_passage["topic_title"] = topic_title
        updated_passage["sub_topic_title"] = sub_topic_title
        updated_passage["question_count"] = question_count
        
        return updated_passage
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/delete/{passage_id}")
async def delete_passage(passage_id: int):
    """Delete a passage and all its questions"""
    try:
        # Check if passage exists
        existing = supabase.table("test_pack_passages").select("*").eq("id", passage_id).single().execute()
        if not existing.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        # Delete all questions associated with this passage
        questions = supabase.table("test_pack_questions").select("question_id, question_type").eq("passage_id", passage_id).execute()
        if questions.data:
            for question in questions.data:
                question_id = question["question_id"]
                question_type = question["question_type"]
                
                # Delete choices for MC/MA questions
                if question_type in ["MC", "MA"]:
                    supabase.table("test_pack_answer_choices").delete().eq("question_id", question_id).execute()
                
                # Delete DND related data
                if question_type == "DND":
                    # Delete assignments first due to foreign key constraints
                    supabase.table("test_pack_dnd_assignments").delete().eq("question_id", question_id).execute()
                    # Delete choices and buckets
                    supabase.table("test_pack_dnd_choices").delete().eq("question_id", question_id).execute()
                    supabase.table("test_pack_dnd_buckets").delete().eq("question_id", question_id).execute()
                
                # Delete the question itself
                supabase.table("test_pack_questions").delete().eq("question_id", question_id).execute()
        
        # Delete the passage
        response = supabase.table("test_pack_passages").delete().eq("id", passage_id).execute()
        if not response.data:
            raise HTTPException(status_code=500, detail="Failed to delete passage")
        
        return {"message": "Passage and all associated questions deleted successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/add/image/{passage_id}")
async def add_passage_image(passage_id: int, image_data: PassageImageUpdate):
    """Add or update image for a passage"""
    try:
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        response = supabase.table("test_pack_passages").update({
            "image_url": image_data.image_url,
            "updated_at": now_utc
        }).eq("id", passage_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        updated_passage = response.data[0]
        
        # Get question count and topic titles
        count_response = supabase.table("test_pack_questions").select("id", count="exact").eq("passage_id", passage_id).execute()
        updated_passage["question_count"] = count_response.count if count_response.count else 0
        
        # Get topic titles if they exist
        if updated_passage.get("topic_id"):
            topic_response = supabase.table("test_pack_topics").select("title").eq("id", updated_passage["topic_id"]).execute()
            updated_passage["topic_title"] = topic_response.data[0]["title"] if topic_response.data else None
        
        if updated_passage.get("sub_topic_id"):
            subtopic_response = supabase.table("test_pack_sub_topics").select("title").eq("id", updated_passage["sub_topic_id"]).execute()
            updated_passage["sub_topic_title"] = subtopic_response.data[0]["title"] if subtopic_response.data else None
        
        return {
            "message": "Image added successfully",
            "passage": updated_passage
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error adding image to passage: {str(e)}")

@router.delete("/delete/image/{passage_id}")
async def remove_passage_image(passage_id: int):
    """Remove image from a passage"""
    try:
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        response = supabase.table("test_pack_passages").update({
            "image_url": None,
            "updated_at": now_utc
        }).eq("id", passage_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        updated_passage = response.data[0]
        
        # Get question count and topic titles
        count_response = supabase.table("test_pack_questions").select("id", count="exact").eq("passage_id", passage_id).execute()
        updated_passage["question_count"] = count_response.count if count_response.count else 0
        
        # Get topic titles if they exist
        if updated_passage.get("topic_id"):
            topic_response = supabase.table("test_pack_topics").select("title").eq("id", updated_passage["topic_id"]).execute()
            updated_passage["topic_title"] = topic_response.data[0]["title"] if topic_response.data else None
        
        if updated_passage.get("sub_topic_id"):
            subtopic_response = supabase.table("test_pack_sub_topics").select("title").eq("id", updated_passage["sub_topic_id"]).execute()
            updated_passage["sub_topic_title"] = subtopic_response.data[0]["title"] if subtopic_response.data else None
        
        return {
            "message": "Image removed successfully",
            "passage": updated_passage
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error removing image from passage: {str(e)}")

@router.get("/get/{passage_id}/with-questions")
async def get_passage_with_questions(passage_id: int):
    """Get passage with all its questions"""
    try:
        # Get passage
        passage_response = supabase.table("test_pack_passages").select("*").eq("id", passage_id).single().execute()
        if not passage_response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        passage = passage_response.data
        
        # Get topic and subtopic titles if they exist
        if passage.get("topic_id"):
            topic_response = supabase.table("test_pack_topics").select("title").eq("id", passage["topic_id"]).single().execute()
            passage["topic_title"] = topic_response.data["title"] if topic_response.data else None
        else:
            passage["topic_title"] = None
            
        if passage.get("sub_topic_id"):
            subtopic_response = supabase.table("test_pack_sub_topics").select("title").eq("id", passage["sub_topic_id"]).single().execute()
            passage["sub_topic_title"] = subtopic_response.data["title"] if subtopic_response.data else None
        else:
            passage["sub_topic_title"] = None
        
        # Get questions
        questions_response = supabase.table("test_pack_questions").select("*").eq("passage_id", passage_id).order("question_number").execute()
        
        return {
            "passage": passage,
            "questions": questions_response.data,
            "total_questions": len(questions_response.data) if questions_response.data else 0
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching passage with questions: {str(e)}")

@router.post("/create/{passage_id}/questions/bulk")
async def create_bulk_questions(passage_id: int, bulk_create: BulkQuestionCreate):
    """Create multiple questions for a passage based on question types"""
    try:
        # Check if passage exists
        passage_response = supabase.table("test_pack_passages").select("*").eq("id", passage_id).execute()
        if not passage_response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        # Get DND type id for DND questions
        dnd_type_id = None
        if any(q_type.startswith("DND_") for q_type in bulk_create.question_types.keys()):
            qt_resp = supabase.table('test_pack_question_type').select('id').eq('acronym', 'DND').single().execute()
            if not qt_resp.data or not qt_resp.data.get('id'):
                raise HTTPException(status_code=500, detail='DND question type not found')
            dnd_type_id = qt_resp.data['id']
        
        # Map of question types to their database values
        valid_types = {
            "MC_STANDARD": {"db_type": "MC", "category": "standard"},
            "MC_DRAG_DROP": {"db_type": "MC", "category": "drag_drop"},
            "MA": {"db_type": "MA", "category": None},
            "DND_TWO_BUCKETS_SINGLE": {"db_type": dnd_type_id, "category": "two_buckets_single"},
            "DND_TWO_BUCKETS_MULTI": {"db_type": dnd_type_id, "category": "two_buckets_multi"},
            "DND_ONE_BUCKET_MULTI": {"db_type": dnd_type_id, "category": "one_bucket_multi"},
            "DND_ONE_BUCKET_SINGLE": {"db_type": dnd_type_id, "category": "one_bucket_single"},
            "DND_MC_STYLE": {"db_type": dnd_type_id, "category": "mc_drag_drop"},
            "DND_FILL_BLANKS": {"db_type": dnd_type_id, "category": "blank_box"}
        }
        
        created_questions = []
        questions_to_insert = []
        question_type_info = []  # To keep track of type/category for each question

        # Get current max question number for this test to ensure sequential numbering
        if bulk_create.start_question_number is not None:
            start_number = bulk_create.start_question_number
        else:
            max_q_response = supabase.table("test_pack_questions").select("question_number").eq("test_id", bulk_create.test_id).order("question_number", desc=True).limit(1).execute()
            if max_q_response.data and len(max_q_response.data) > 0 and max_q_response.data[0]["question_number"] is not None:
                start_number = max_q_response.data[0]["question_number"] + 1
            else:
                start_number = 1

        # Get current max question_id for this test
        max_id_resp = supabase.table("test_pack_questions").select("question_id").order("question_id", desc=True).limit(1).execute()
        if max_id_resp.data and len(max_id_resp.data) > 0 and max_id_resp.data[0]["question_id"] is not None:
            next_question_id = max_id_resp.data[0]["question_id"] + 1
        else:
            next_question_id = 1

        # Calculate total number of questions to be created
        total_questions = sum(bulk_create.question_types.values())
        current_question_number = start_number

        # Build all questions in memory with sequential numbering
        for q_type, count in bulk_create.question_types.items():
            if q_type not in valid_types:
                raise HTTPException(status_code=400, detail=f"Invalid question type: {q_type}")
            db_type = valid_types[q_type]["db_type"]
            if isinstance(db_type, str):
                question_type_id = get_question_type_id(db_type)
            else:
                question_type_id = db_type
            category = valid_types[q_type]["category"]
            
            for i in range(count):
                question_data = {
                    "passage_id": passage_id,
                    "test_id": bulk_create.test_id,
                    "question_id": next_question_id,
                    "question_type": question_type_id,
                    "question_category": category,
                    "question_number": current_question_number,
                    "difficulty": bulk_create.difficulty or 2,
                    "is_active": False,
                    "created_by": bulk_create.created_by or "system",
                    "last_edited_by": bulk_create.last_edited_by or bulk_create.created_by or "system",
                    "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "question": f"Sample question {current_question_number} ({q_type})"
                }
                questions_to_insert.append(question_data)
                question_type_info.append((db_type, category))
                current_question_number += 1
                next_question_id += 1

        # Bulk insert all questions
        insert_resp = supabase.table("test_pack_questions").insert(questions_to_insert).execute()
        if not insert_resp.data:
            raise HTTPException(status_code=500, detail="Failed to create questions in bulk")

        # Now insert choices/components for each question
        for idx, question in enumerate(insert_resp.data):
            db_type, category = question_type_info[idx]
            question_id = question["question_id"]
            
            if db_type == "MC":
                # Create 4 choices (A, B, C, D) for MC
                choices = [
                    {"choice_label": "A", "answer_text": "Choice A", "is_correct": True},
                    {"choice_label": "B", "answer_text": "Choice B", "is_correct": False},
                    {"choice_label": "C", "answer_text": "Choice C", "is_correct": False},
                    {"choice_label": "D", "answer_text": "Choice D", "is_correct": False}
                ]
                # Enforce only one correct
                correct_indices = [i for i, c in enumerate(choices) if c["is_correct"]]
                if not correct_indices:
                    raise HTTPException(status_code=400, detail="MC questions must have exactly one correct answer.")
                for i, c in enumerate(choices):
                    c["is_correct"] = (i == correct_indices[-1])
                for display_order, choice in enumerate(choices, start=1):
                    choice["question_id"] = question_id
                    choice["created_by"] = bulk_create.created_by or "system"
                    choice["last_edited_by"] = bulk_create.last_edited_by or bulk_create.created_by or "system"
                    choice["id"] = str(uuid.uuid4())
                    choice["display_order"] = display_order
                    supabase.table("test_pack_answer_choices").insert(choice).execute()
            elif db_type == "MA":
                # Create 4 choices (A, B, C, D) for MA, with A and B correct
                choices = [
                    {"choice_label": "A", "answer_text": "Choice A", "is_correct": True},
                    {"choice_label": "B", "answer_text": "Choice B", "is_correct": True},
                    {"choice_label": "C", "answer_text": "Choice C", "is_correct": False},
                    {"choice_label": "D", "answer_text": "Choice D", "is_correct": False}
                ]
                for display_order, choice in enumerate(choices, start=1):
                    choice["question_id"] = question_id
                    choice["created_by"] = bulk_create.created_by or "system"
                    choice["last_edited_by"] = bulk_create.last_edited_by or bulk_create.created_by or "system"
                    choice["id"] = str(uuid.uuid4())
                    choice["display_order"] = display_order
                    supabase.table("test_pack_answer_choices").insert(choice).execute()
            elif db_type == dnd_type_id:
                # Create DND components based on category
                if category in ["two_buckets_single", "two_buckets_multi"]:
                    buckets = [
                        {"label": "Bucket 1", "bucket_order": 1},
                        {"label": "Bucket 2", "bucket_order": 2}
                    ]
                elif category in ["one_bucket_multi", "one_bucket_single"]:
                    buckets = [
                        {"label": "Bucket", "bucket_order": 1}
                    ]
                elif category == "mc_drag_drop":
                    buckets = [
                        {"label": "Answer Area", "bucket_order": 1}
                    ]
                else:  # blank_box
                    buckets = [
                        {"label": "Blank 1", "bucket_order": 1},
                        {"label": "Blank 2", "bucket_order": 2},
                        {"label": "Blank 3", "bucket_order": 3}
                    ]
                
                choices = [
                    {"label": "Choice 1", "choice_order": 1},
                    {"label": "Choice 2", "choice_order": 2},
                    {"label": "Choice 3", "choice_order": 3}
                ]
                
                # Create buckets
                bucket_ids = []
                next_bucket_id = get_next_id("test_pack_dnd_buckets")
                for bucket in buckets:
                    bucket["id"] = next_bucket_id
                    bucket["question_id"] = question_id
                    bucket["created_by"] = bulk_create.created_by or "system"
                    bucket["last_edited_by"] = bulk_create.last_edited_by or bulk_create.created_by or "system"
                    bucket_response = supabase.table("test_pack_dnd_buckets").insert(bucket).execute()
                    bucket_ids.append(next_bucket_id)
                    next_bucket_id += 1
                
                # Create choices
                choice_ids = []
                next_choice_id = get_next_id("test_pack_dnd_choices")
                for choice in choices:
                    choice["id"] = next_choice_id
                    choice["question_id"] = question_id
                    choice["created_by"] = bulk_create.created_by or "system"
                    choice["last_edited_by"] = bulk_create.last_edited_by or bulk_create.created_by or "system"
                    choice_response = supabase.table("test_pack_dnd_choices").insert(choice).execute()
                    choice_ids.append(next_choice_id)
                    next_choice_id += 1
                
                # Create default assignments based on category
                assignments = []
                if category == "two_buckets_single":
                    assignments = [
                        {"choice_id": choice_ids[0], "bucket_id": bucket_ids[0]},
                        {"choice_id": choice_ids[1], "bucket_id": bucket_ids[1]},
                        {"choice_id": choice_ids[2], "bucket_id": bucket_ids[0]}
                    ]
                elif category == "two_buckets_multi":
                    # For multi-bucket, each choice can be assigned to multiple buckets
                    # but we need to ensure no duplicate (question_id, choice_id) pairs
                    assignments = [
                        {"choice_id": choice_ids[0], "bucket_id": bucket_ids[0]},
                        {"choice_id": choice_ids[1], "bucket_id": bucket_ids[0]},
                        {"choice_id": choice_ids[2], "bucket_id": bucket_ids[1]}
                    ]
                elif category == "one_bucket_multi":
                    assignments = [
                        {"choice_id": choice_ids[0], "bucket_id": bucket_ids[0]},
                        {"choice_id": choice_ids[1], "bucket_id": bucket_ids[0]},
                        {"choice_id": choice_ids[2], "bucket_id": bucket_ids[0]}
                    ]
                elif category == "one_bucket_single":
                    # For single assignment, only assign one choice to the bucket
                    assignments = [
                        {"choice_id": choice_ids[0], "bucket_id": bucket_ids[0]}
                    ]
                elif category == "mc_drag_drop":
                    assignments = [
                        {"choice_id": choice_ids[0], "bucket_id": bucket_ids[0]}
                    ]
                else:  # blank_box
                    assignments = [
                        {"choice_id": choice_ids[0], "bucket_id": bucket_ids[0]},
                        {"choice_id": choice_ids[1], "bucket_id": bucket_ids[1]},
                        {"choice_id": choice_ids[2], "bucket_id": bucket_ids[2]}
                    ]
                
                # Ensure no duplicate assignments before inserting
                unique_assignments = []
                seen_pairs = set()
                for assignment in assignments:
                    pair = (assignment["choice_id"], assignment["bucket_id"])
                    if pair not in seen_pairs:
                        seen_pairs.add(pair)
                        unique_assignments.append(assignment)
                
                # Create assignments with unique IDs
                next_assignment_id = get_next_id("test_pack_dnd_assignments")
                for assignment in unique_assignments:
                    assignment["id"] = next_assignment_id
                    assignment["question_id"] = question_id
                    assignment["created_by"] = bulk_create.created_by or "system"
                    assignment["last_edited_by"] = bulk_create.last_edited_by or bulk_create.created_by or "system"
                    supabase.table("test_pack_dnd_assignments").insert(assignment).execute()
                    next_assignment_id += 1
            # BLANK logic is already handled above if needed
            created_questions.append(question)

        return {
            "status": "success",
            "message": f"Created {len(created_questions)} questions",
            "questions": created_questions
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating bulk questions: {str(e)}")

@router.delete("/delete/{passage_id}/questions/{question_id}")
async def delete_passage_question(passage_id: int, question_id: int):
    """Delete a question and reorder remaining questions in the passage"""
    try:
        # First verify the question exists and belongs to this passage
        question = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("passage_id", passage_id).single().execute()
        if not question.data:
            raise HTTPException(status_code=404, detail="Question not found or does not belong to this passage")
        
        deleted_question_number = question.data["question_number"]
        question_type = question.data["question_type"]
        
        # Delete associated data based on question type
        try:
            # Delete answer choices for MC/MA questions
            supabase.table("test_pack_answer_choices").delete().eq("question_id", question_id).execute()
            
            # Delete DND related data if it's a DND question
            if question_type == "DND":
                # Delete assignments first (due to foreign key constraints)
                supabase.table("test_pack_dnd_assignments").delete().eq("question_id", question_id).execute()
                # Delete choices and buckets
                supabase.table("test_pack_dnd_choices").delete().eq("question_id", question_id).execute()
                supabase.table("test_pack_dnd_buckets").delete().eq("question_id", question_id).execute()
            
            # Now delete the question
            supabase.table("test_pack_questions").delete().eq("question_id", question_id).execute()
            
            # Get the test_id for proper renumbering scope
            test_id = question.data["test_id"]
            
            # Get all questions for this TEST (not just passage) with higher question numbers
            questions_to_update = supabase.table("test_pack_questions") \
                .select("question_id, question_number") \
                .eq("test_id", test_id) \
                .gt("question_number", deleted_question_number) \
                .order("question_number") \
                .execute()
            
            # Update question numbers for all subsequent questions
            if questions_to_update.data:
                for q in questions_to_update.data:
                    supabase.table("test_pack_questions") \
                        .update({"question_number": q["question_number"] - 1}) \
                        .eq("question_id", q["question_id"]) \
                        .execute()
            
            return {
                "message": "Question deleted and question numbers reordered successfully",
                "deleted_question_id": question_id,
                "reordered_questions": len(questions_to_update.data) if questions_to_update.data else 0
            }
            
        except Exception as e:
            print(f"Error during deletion process: {str(e)}")  # Debug log
            raise HTTPException(status_code=500, detail=f"Error during deletion process: {str(e)}")
            
    except Exception as e:
        print(f"Error deleting question: {str(e)}")  # Debug log
        print(traceback.format_exc())  # Print full traceback
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/get/{passage_id}/test/{test_id}/questions", response_model=List[QuestionResponse])
async def get_questions_by_passage_and_test(
    passage_id: int,
    test_id: int,
    include_choices: bool = Query(True, description="Include choices for MC/MA questions"),
    include_dnd: bool = Query(True, description="Include DND data for DND questions")
):
    """Get all questions for a specific passage and test"""
    try:
        # First verify the passage exists
        passage = supabase.table("test_pack_passages").select("*").eq("id", passage_id).single().execute()
        if not passage.data:
            raise HTTPException(status_code=404, detail="Passage not found")

        # Get all questions for this passage and test
        questions = supabase.table("test_pack_questions") \
            .select("*") \
            .eq("passage_id", passage_id) \
            .eq("test_id", test_id) \
            .order("question_number") \
            .execute()

        if not questions.data:
            return []

        response_questions = []
        for q in questions.data:
            question_data = {**q}

            if include_choices and q["question_type"] in [40, 41]:  # MC or MA type IDs
                # Get choices for MC/MA questions
                choices = supabase.table("test_pack_answer_choices") \
                    .select("*") \
                    .eq("question_id", q["question_id"]) \
                    .order("display_order") \
                    .execute()
                question_data["choices"] = choices.data if choices.data else []

            if include_dnd and q["question_type"] == 42:  # DND type ID
                # Get DND data
                buckets = supabase.table("test_pack_dnd_buckets") \
                    .select("*") \
                    .eq("question_id", q["question_id"]) \
                    .order("bucket_order") \
                    .execute()
                
                choices = supabase.table("test_pack_dnd_choices") \
                    .select("*") \
                    .eq("question_id", q["question_id"]) \
                    .order("choice_order") \
                    .execute()
                
                assignments = supabase.table("test_pack_dnd_assignments") \
                    .select("*") \
                    .eq("question_id", q["question_id"]) \
                    .execute()

                question_data["dnd_data"] = {
                    "buckets": buckets.data if buckets.data else [],
                    "choices": choices.data if choices.data else [],
                    "assignments": assignments.data if assignments.data else []
                }

            response_questions.append(question_data)

        return response_questions

    except Exception as e:
        print(f"Error getting questions: {str(e)}")  # Debug log
        print(traceback.format_exc())  # Print full traceback
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/update/{passage_id}/questions/{question_id}")
async def update_passage_question(passage_id: int, question_id: int, update_data: dict = Body(...)):
    """Update a specific question in a passage by question_id"""
    try:
        # Check if question exists and belongs to this passage
        question = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("passage_id", passage_id).single().execute()
        if not question.data:
            raise HTTPException(status_code=404, detail="Question not found or does not belong to this passage")
        # Remove keys that should not be updated
        for key in ["question_id", "passage_id", "test_id", "created_at"]:
            update_data.pop(key, None)
        update_data["updated_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        # Update the question
        response = supabase.table("test_pack_questions").update(update_data).eq("question_id", question_id).execute()
        if not response.data:
            raise HTTPException(status_code=500, detail="Failed to update question")
        updated_question = response.data[0]
        return updated_question
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/passages/{passage_id}/questions/{question_id}/choices")
async def add_answer_choice(passage_id: int, question_id: int, choice: dict = Body(...)):
    """Add a new answer choice to an MC/MA question"""
    try:
        # Check if question exists and is MC/MA
        question = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("passage_id", passage_id).single().execute()
        if not question.data or question.data["question_type"] not in [get_question_type_id("MC"), get_question_type_id("MA")]:
            raise HTTPException(status_code=404, detail="MC/MA question not found for this passage")
        # For MC, enforce only one correct
        if question.data["question_type"] == get_question_type_id("MC") and choice.get("is_correct"):
            # Set all other choices to is_correct=False
            supabase.table("test_pack_answer_choices").update({"is_correct": False}).eq("question_id", question_id).execute()
        # Prepare choice data
        choice_data = {
            "id": str(uuid.uuid4()),
            "question_id": question_id,
            "choice_label": choice.get("choice_label"),
            "answer_text": choice.get("answer_text"),
            "is_correct": choice.get("is_correct", False),
            "display_order": choice.get("display_order"),
            "created_by": choice.get("created_by", "system"),
            "last_edited_by": choice.get("last_edited_by", "system")
        }
        resp = supabase.table("test_pack_answer_choices").insert(choice_data).execute()
        if not resp.data:
            raise HTTPException(status_code=500, detail="Failed to add answer choice")
        return resp.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/passages/{passage_id}/questions/{question_id}/choices/{choice_id}")
async def update_answer_choice(passage_id: int, question_id: int, choice_id: str = Path(...), update_data: dict = Body(...)):
    """Update an answer choice for an MC/MA question"""
    try:
        # Check if question exists and is MC/MA
        question = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("passage_id", passage_id).single().execute()
        if not question.data or question.data["question_type"] not in [get_question_type_id("MC"), get_question_type_id("MA")]:
            raise HTTPException(status_code=404, detail="MC/MA question not found for this passage")
        # For MC, enforce only one correct
        if question.data["question_type"] == get_question_type_id("MC") and update_data.get("is_correct"):
            # Set all other choices to is_correct=False
            supabase.table("test_pack_answer_choices").update({"is_correct": False}).eq("question_id", question_id).execute()
        update_data["last_edited_by"] = update_data.get("last_edited_by", "system")
        resp = supabase.table("test_pack_answer_choices").update(update_data).eq("id", choice_id).execute()
        if not resp.data:
            raise HTTPException(status_code=500, detail="Failed to update answer choice")
        return resp.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/passages/{passage_id}/questions/{question_id}/choices/{choice_id}")
async def delete_answer_choice(passage_id: int, question_id: int, choice_id: str = Path(...)):
    """Delete an answer choice from an MC/MA question"""
    try:
        # Check if question exists and is MC/MA
        question = supabase.table("test_pack_questions").select("*").eq("question_id", question_id).eq("passage_id", passage_id).single().execute()
        if not question.data or question.data["question_type"] not in [get_question_type_id("MC"), get_question_type_id("MA")]:
            raise HTTPException(status_code=404, detail="MC/MA question not found for this passage")
        # Check if choice exists
        choice = supabase.table("test_pack_answer_choices").select("*").eq("id", choice_id).eq("question_id", question_id).single().execute()
        if not choice.data:
            raise HTTPException(status_code=404, detail="Choice not found for this question")
        resp = supabase.table("test_pack_answer_choices").delete().eq("id", choice_id).execute()
        if not resp.data:
            raise HTTPException(status_code=500, detail="Failed to delete answer choice")
        return {"message": "Choice deleted successfully", "choice_id": choice_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/question-types")
async def get_test_pack_question_types():
    try:
        response = supabase.table("test_pack_question_type").select("id,acronym").order("id").execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 

@router.post("/admin/reset-sequence", tags=["Admin"])
async def reset_passage_sequence():
    """Reset the sequence for test_pack_passages table to fix primary key conflicts"""
    try:
        # Get the current max id from the table
        max_id_resp = supabase.table("test_pack_passages").select("id").order("id", desc=True).limit(1).execute()
        
        if not max_id_resp.data:
            # Table is empty, sequence should start from 1
            return {
                "status": "success",
                "message": "Table is empty. Sequence should start from 1.",
                "next_id": 1
            }
        else:
            # Get the max id
            max_id = max_id_resp.data[0]["id"]
            
            # Try to execute the sequence reset commands
            success_commands = []
            failed_commands = []
            
            # List of possible sequence names to try
            sequence_commands = [
                f"SELECT setval('dev.test_pack_passages_id_seq', {max_id}, true)",
                f"SELECT setval('test_pack_passages_id_seq', {max_id}, true)",
                f"SELECT setval('public.test_pack_passages_id_seq', {max_id}, true)",
            ]
            
            for sql_command in sequence_commands:
                try:
                    # Try to execute the SQL command using Supabase RPC
                    result = supabase.rpc('exec_sql', {'sql': sql_command}).execute()
                    if result.data:
                        success_commands.append(sql_command)
                        break  # If one succeeds, we're done
                except Exception as e:
                    failed_commands.append(f"{sql_command} - Error: {str(e)}")
                    continue
            
            if success_commands:
                return {
                    "status": "success", 
                    "message": f"Sequence reset successfully! Next ID will be {max_id + 1}",
                    "current_max_id": max_id,
                    "next_id": max_id + 1,
                    "executed_command": success_commands[0]
                }
            else:
                # If RPC doesn't work, provide manual instructions
                return {
                    "status": "manual_required",
                    "message": "Automatic sequence reset failed. Please run this SQL command manually in your database:",
                    "current_max_id": max_id,
                    "next_id_should_be": max_id + 1,
                    "sql_command": f"SELECT setval('dev.test_pack_passages_id_seq', {max_id}, true);",
                    "alternative_commands": [
                        f"SELECT setval('test_pack_passages_id_seq', {max_id}, true);",
                        f"ALTER SEQUENCE dev.test_pack_passages_id_seq RESTART WITH {max_id + 1};",
                        f"SELECT pg_get_serial_sequence('dev.test_pack_passages', 'id');"
                    ],
                    "failed_attempts": failed_commands
                }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error checking sequence: {str(e)}")

@router.post("/admin/reset-questions-sequence", tags=["Admin"])
async def reset_questions_sequence():
    """Reset the sequence for test_pack_questions table to fix primary key conflicts"""
    try:
        # Get the current max question_id from the table
        max_id_resp = supabase.table("test_pack_questions").select("question_id").order("question_id", desc=True).limit(1).execute()
        
        if not max_id_resp.data:
            # Table is empty, sequence should start from 1
            return {
                "status": "success",
                "message": "Questions table is empty. Sequence should start from 1.",
                "next_question_id": 1
            }
        else:
            # Get the max question_id
            max_id = max_id_resp.data[0]["question_id"]
            
            return {
                "status": "manual_required",
                "message": f"Please run one of these SQL commands in your database to reset the questions sequence. Try them in order until one works:",
                "current_max_question_id": max_id,
                "next_question_id_should_be": max_id + 1,
                "sql_commands": [
                    f"SELECT setval('test_pack_questions_question_id_seq', {max_id}, true);",
                    f"SELECT setval('dev.test_pack_questions_question_id_seq', {max_id}, true);",
                    f"SELECT setval('public.test_pack_questions_question_id_seq', {max_id}, true);",
                    f"SELECT setval('questions_question_id_seq', {max_id}, true);",
                    f"ALTER SEQUENCE test_pack_questions_question_id_seq RESTART WITH {max_id + 1};",
                    f"SELECT pg_get_serial_sequence('test_pack_questions', 'question_id');"
                ],
                "note": "The last command will show you the exact sequence name to use."
            }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error checking questions sequence: {str(e)}") 