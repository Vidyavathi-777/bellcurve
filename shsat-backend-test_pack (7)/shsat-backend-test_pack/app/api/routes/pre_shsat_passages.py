from fastapi import APIRouter, HTTPException, Query, Body
from typing import List, Optional, Dict, Any
from app.db.supabase import supabase
from app.models.schemas import (
    PassageCreate, 
    PassageUpdate, 
    PassageResponse, 
    BulkQuestionCreate,
    PassageImageUpdate
)

router = APIRouter()

# --- STATIC ROUTES FIRST ---
@router.post("/passages", response_model=PassageResponse)
async def create_passage(passage: PassageCreate):
    """Create a new passage"""
    try:
        passage_data = {
            "passage": passage.passage,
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
        
        response = supabase.table("pre_shsat_passages").insert(passage_data).execute()
        
        if not response.data:
            raise HTTPException(status_code=500, detail="Failed to create passage")
        
        created_passage = response.data[0]
        created_passage["question_count"] = 0  # New passage has no questions
        
        return created_passage
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating passage: {str(e)}")

@router.get("/passage-list", response_model=List[PassageResponse])
async def get_passages(
    topic_id: Optional[int] = None,
    sub_topic_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100)
):
    """Get all passages with question counts (no route conflict)"""
    try:
        offset = (page - 1) * per_page
        # Build query with topic and subtopic titles
        query = supabase.table("pre_shsat_passages").select("*, pre_shsat_topics(title), pre_shsat_sub_topics(title)")
        if topic_id:
            query = query.eq("topic_id", topic_id)
        if sub_topic_id:
            query = query.eq("sub_topic_id", sub_topic_id)
        query = query.order("created_at", desc=True).range(offset, offset + per_page - 1)
        response = query.execute()
        passages = response.data
        # Get question counts for each passage and add topic titles
        for passage in passages:
            count_response = supabase.table("pre_shsat_questions_clone").select("id", count="exact").eq("passage_id", passage["id"]).execute()
            passage["question_count"] = count_response.count if count_response.count else 0
            # Add topic and subtopic titles
            passage["topic_title"] = passage.get("pre_shsat_topics", {}).get("title") if passage.get("pre_shsat_topics") else None
            passage["sub_topic_title"] = passage.get("pre_shsat_sub_topics", {}).get("title") if passage.get("pre_shsat_sub_topics") else None
        return passages
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching passages: {str(e)}")

@router.get("/passages/{passage_id}", response_model=PassageResponse)
async def get_passage(passage_id: int):
    """Get a specific passage by ID"""
    try:
        response = supabase.table("pre_shsat_passages").select("*, pre_shsat_topics(title), pre_shsat_sub_topics(title)").eq("id", passage_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        passage = response.data[0]
        
        # Get question count
        count_response = supabase.table("pre_shsat_questions_clone").select("id", count="exact").eq("passage_id", passage_id).execute()
        passage["question_count"] = count_response.count if count_response.count else 0
        
        # Add topic and subtopic titles
        passage["topic_title"] = passage.get("pre_shsat_topics", {}).get("title") if passage.get("pre_shsat_topics") else None
        passage["sub_topic_title"] = passage.get("pre_shsat_sub_topics", {}).get("title") if passage.get("pre_shsat_sub_topics") else None
        
        return passage
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching passage: {str(e)}")

@router.put("/passages/update/{passage_id}", response_model=PassageResponse)
async def update_passage(passage_id: int, passage_update: PassageUpdate):
    """Update a passage"""
    try:
        # Build update data (only include non-None fields)
        update_data = {}
        if passage_update.topic_id is not None:
            update_data["topic_id"] = passage_update.topic_id
        if passage_update.sub_topic_id is not None:
            update_data["sub_topic_id"] = passage_update.sub_topic_id
        if passage_update.passage is not None:
            update_data["passage"] = passage_update.passage
        if passage_update.image_url is not None:
            update_data["image_url"] = passage_update.image_url
        if passage_update.start_page is not None:
            update_data["start_page"] = passage_update.start_page
        if passage_update.end_page is not None:
            update_data["end_page"] = passage_update.end_page
            
        if not update_data:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        response = supabase.table("pre_shsat_passages").update(update_data).eq("id", passage_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        updated_passage = response.data[0]
        
        # Get question count
        count_response = supabase.table("pre_shsat_questions_clone").select("id", count="exact").eq("passage_id", passage_id).execute()
        updated_passage["question_count"] = count_response.count if count_response.count else 0
        
        return updated_passage
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating passage: {str(e)}")

@router.delete("/passages/{passage_id}")
async def delete_passage(passage_id: int):
    """Delete a passage and all associated questions (cascade)"""
    try:
        # Check if passage exists
        check_response = supabase.table("pre_shsat_passages").select("id").eq("id", passage_id).execute()
        if not check_response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        # Get all questions associated with this passage
        questions_response = supabase.table("pre_shsat_questions_clone").select("id, question_type").eq("passage_id", passage_id).execute()
        questions = questions_response.data
        question_count = len(questions)
        
        # Delete associated data for each question based on its type
        for question in questions:
            question_id = question["id"]
            question_type = question["question_type"]
            
            # Delete choices for MC/MA questions
            if question_type in ["MC", "MA"]:
                supabase.table("pre_shsat_choices").delete().eq("question_id", question_id).execute()
            
            # Delete DND related data
            elif question_type == "DND":
                # Delete assignments first (due to foreign key constraints)
                supabase.table("pre_shsat_dnd_assignments").delete().eq("question_id", question_id).execute()
                # Delete choices and buckets
                supabase.table("pre_shsat_dnd_choices").delete().eq("question_id", question_id).execute()
                supabase.table("pre_shsat_dnd_buckets").delete().eq("question_id", question_id).execute()
            
            # Delete hot text regions
            elif question_type == "HOT_TEXT":
                supabase.table("hot_text_regions").delete().eq("question_id", question_id).execute()
        
        # Delete all questions associated with this passage
        if question_count > 0:
            supabase.table("pre_shsat_questions_clone").delete().eq("passage_id", passage_id).execute()
        
        # Finally, delete the passage
        delete_response = supabase.table("pre_shsat_passages").delete().eq("id", passage_id).execute()
        
        return {
            "message": "Passage and all associated questions deleted successfully",
            "passage_id": passage_id,
            "questions_deleted": question_count
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting passage: {str(e)}")

@router.get("/passages/{passage_id}/questions")
async def get_passage_questions(passage_id: int):
    """Get all questions for a specific passage with complete data"""
    try:
        # Get passage with topic titles
        passage_response = supabase.table("pre_shsat_passages").select("*, pre_shsat_topics(title), pre_shsat_sub_topics(title)").eq("id", passage_id).execute()
        if not passage_response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        passage = passage_response.data[0]
        passage["topic_title"] = passage.get("pre_shsat_topics", {}).get("title") if passage.get("pre_shsat_topics") else None
        passage["sub_topic_title"] = passage.get("pre_shsat_sub_topics", {}).get("title") if passage.get("pre_shsat_sub_topics") else None
        
        # Get questions
        questions_response = supabase.table("pre_shsat_questions_clone").select("*").eq("passage_id", passage_id).order("question_number").execute()
        
        questions = questions_response.data
        
        # Get choices for each question (all types)
        for question in questions:
            question["choices_list"] = []
            
            if question["question_type"] in ["MC", "MA"]:
                choices_response = supabase.table("pre_shsat_choices").select("*").eq("question_id", question["id"]).order("choice_label").execute()
                question["choices_list"] = choices_response.data
            
            elif question["question_type"] == "DND":
                # Get DND specific data
                buckets_response = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question["id"]).order("bucket_order").execute()
                choices_response = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question["id"]).order("choice_order").execute()
                assignments_response = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question["id"]).execute()
                
                question["dnd_buckets"] = buckets_response.data
                question["dnd_choices"] = choices_response.data
                question["dnd_assignments"] = assignments_response.data
        
        return {
            "passage": passage,
            "questions": questions,
            "total_questions": len(questions)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching passage questions: {str(e)}")

@router.post("/passages/{passage_id}/questions/bulk")
async def create_bulk_questions(passage_id: int, bulk_create: BulkQuestionCreate):
    """Create multiple questions for a passage based on question types"""
    try:
        # Check if passage exists
        passage_response = supabase.table("pre_shsat_passages").select("*").eq("id", passage_id).execute()
        if not passage_response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        passage = passage_response.data[0]
        created_questions = []
        
        # Get current max question number for this passage to ensure sequential numbering
        max_q_response = supabase.table("pre_shsat_questions_clone").select("id").eq("passage_id", passage_id).execute()
        current_max = len(max_q_response.data)
        question_number = current_max + 1
        
        # Map of question types to their database values
        valid_types = {
            "MC_STANDARD": {"db_type": "MC", "category": "standard"},
            "MC_DRAG_DROP": {"db_type": "MC", "category": "drag_drop"},
            "MA": {"db_type": "MA", "category": None},
            "BLANK_PLACEHOLDER": {"db_type": "BLANK", "category": "placeholder"},
            "BLANK_FILL_BOX": {"db_type": "BLANK", "category": "fill_box"},
            "DND_TWO_BUCKETS_SINGLE": {"db_type": "DND", "category": "two_buckets_single"},
            "DND_TWO_BUCKETS_MULTI": {"db_type": "DND", "category": "two_buckets_multi"},
            "DND_ONE_BUCKET_MULTI": {"db_type": "DND", "category": "one_bucket_multi"}
        }
        
        for q_type, count in bulk_create.question_types.items():
            if q_type not in valid_types:
                raise HTTPException(status_code=400, detail=f"Invalid question type: {q_type}")
            
            db_type = valid_types[q_type]["db_type"]
            category = valid_types[q_type]["category"]
            
            for i in range(count):
                # Create question
                question_data = {
                    "passage_id": passage_id,
                    "question_type": db_type,
                    "question_category": category,
                    "question_number": question_number,
                    "created_by": bulk_create.created_by or "system",
                    "last_edited_by": bulk_create.last_edited_by or bulk_create.created_by or "system"
                }
                
                # Insert question
                question_response = supabase.table("pre_shsat_questions_clone").insert(question_data).execute()
                if not question_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create question")
                
                question = question_response.data[0]
                question_id = question["id"]
                
                # Create default choices based on question type
                if db_type == "MC":
                    # Create 4 choices (A, B, C, D) for MC
                    choices = [
                        {"choice_label": "A", "choice_text": "Choice A", "is_correct": True},
                        {"choice_label": "B", "choice_text": "Choice B", "is_correct": False},
                        {"choice_label": "C", "choice_text": "Choice C", "is_correct": False},
                        {"choice_label": "D", "choice_text": "Choice D", "is_correct": False}
                    ]
                    for choice in choices:
                        choice["question_id"] = question_id
                        choice["created_by"] = bulk_create.created_by or "system"
                        choice["last_edited_by"] = bulk_create.last_edited_by or bulk_create.created_by or "system"
                        supabase.table("pre_shsat_choices").insert(choice).execute()
                
                elif db_type == "MA":
                    # Create 4 choices (A, B, C, D) for MA, with A and B correct
                    choices = [
                        {"choice_label": "A", "choice_text": "Choice A", "is_correct": True},
                        {"choice_label": "B", "choice_text": "Choice B", "is_correct": True},
                        {"choice_label": "C", "choice_text": "Choice C", "is_correct": False},
                        {"choice_label": "D", "choice_text": "Choice D", "is_correct": False}
                    ]
                    for choice in choices:
                        choice["question_id"] = question_id
                        choice["created_by"] = bulk_create.created_by or "system"
                        choice["last_edited_by"] = bulk_create.last_edited_by or bulk_create.created_by or "system"
                        supabase.table("pre_shsat_choices").insert(choice).execute()
                
                elif db_type == "DND":
                    # Create regular DND choices and buckets
                    choices = [
                        {"label": "Choice 1", "choice_order": 1},
                        {"label": "Choice 2", "choice_order": 2},
                        {"label": "Choice 3", "choice_order": 3}
                    ]
                    buckets = [
                        {"label": "Bucket 1", "bucket_order": 1},
                        {"label": "Bucket 2", "bucket_order": 2}
                    ] if category != "one_bucket_multi" else [
                        {"label": "Bucket", "bucket_order": 1}
                    ]
                    
                    # Create buckets
                    bucket_ids = []
                    for bucket in buckets:
                        bucket["question_id"] = question_id
                        bucket["created_by"] = bulk_create.created_by or "system"
                        bucket["last_edited_by"] = bulk_create.last_edited_by or bulk_create.created_by or "system"
                        bucket_response = supabase.table("pre_shsat_dnd_buckets").insert(bucket).execute()
                        bucket_ids.append(bucket_response.data[0]["id"])
                    
                    # Create choices
                    choice_ids = []
                    for choice in choices:
                        choice["question_id"] = question_id
                        choice["created_by"] = bulk_create.created_by or "system"
                        choice["last_edited_by"] = bulk_create.last_edited_by or bulk_create.created_by or "system"
                        choice_response = supabase.table("pre_shsat_dnd_choices").insert(choice).execute()
                        choice_ids.append(choice_response.data[0]["id"])
                    
                    # Create default assignments based on category
                    if category == "two_buckets_single":
                        # Each choice goes to one bucket
                        assignments = [
                            {"choice_id": choice_ids[0], "bucket_id": bucket_ids[0]},
                            {"choice_id": choice_ids[1], "bucket_id": bucket_ids[1]},
                            {"choice_id": choice_ids[2], "bucket_id": bucket_ids[0]}
                        ]
                    elif category == "two_buckets_multi":
                        # First choice goes to both buckets, but we need to handle it differently
                        # to avoid unique constraint violation
                        assignments = [
                            {"choice_id": choice_ids[1], "bucket_id": bucket_ids[0]},  # Second choice to first bucket
                            {"choice_id": choice_ids[2], "bucket_id": bucket_ids[1]},  # Third choice to second bucket
                            {"choice_id": choice_ids[0], "bucket_id": bucket_ids[0]},  # First choice to first bucket
                            {"choice_id": choice_ids[0], "bucket_id": bucket_ids[1]},  # First choice to second bucket
                        ]
                    else:  # one_bucket_multi
                        # All choices go to the single bucket
                        assignments = [
                            {"choice_id": choice_ids[0], "bucket_id": bucket_ids[0]},
                            {"choice_id": choice_ids[1], "bucket_id": bucket_ids[0]},
                            {"choice_id": choice_ids[2], "bucket_id": bucket_ids[0]}
                        ]
                    
                    # Insert assignments one by one to handle any unique constraint violations
                    for assignment in assignments:
                        try:
                            assignment["question_id"] = question_id
                            assignment["created_by"] = bulk_create.created_by or "system"
                            assignment["last_edited_by"] = bulk_create.last_edited_by or bulk_create.created_by or "system"
                            supabase.table("pre_shsat_dnd_assignments").insert(assignment).execute()
                        except Exception as e:
                            # If there's a unique constraint violation, just skip this assignment
                            if "23505" not in str(e):  # Only re-raise if it's not a unique constraint error
                                raise
                
                created_questions.append(question)
                question_number += 1
        
        return {"status": "success", "questions": created_questions}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/passages/{passage_id}/with-questions")
async def get_passage_with_questions(passage_id: int):
    """Get passage with all its questions in a complete format"""
    try:
        # Get passage
        passage_response = supabase.table("pre_shsat_passages").select("*, pre_shsat_topics(title), pre_shsat_sub_topics(title)").eq("id", passage_id).execute()
        if not passage_response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        passage = passage_response.data[0]
        
        # Get questions
        questions_response = supabase.table("pre_shsat_questions_clone").select("*").eq("passage_id", passage_id).order("question_number").execute()
        
        return {
            "passage": passage,
            "questions": questions_response.data,
            "total_questions": len(questions_response.data) if questions_response.data else 0
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching passage with questions: {str(e)}")

@router.post("/passages/{passage_id}/image")
async def add_passage_image(passage_id: int, image_data: PassageImageUpdate):
    """Add or update image for a passage"""
    try:
        response = supabase.table("pre_shsat_passages").update({
            "image_url": image_data.image_url
        }).eq("id", passage_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        updated_passage = response.data[0]
        
        # Get question count and topic titles
        count_response = supabase.table("pre_shsat_questions_clone").select("id", count="exact").eq("passage_id", passage_id).execute()
        updated_passage["question_count"] = count_response.count if count_response.count else 0
        
        # Get topic titles if they exist
        if updated_passage.get("topic_id"):
            topic_response = supabase.table("pre_shsat_topics").select("title").eq("id", updated_passage["topic_id"]).execute()
            updated_passage["topic_title"] = topic_response.data[0]["title"] if topic_response.data else None
        
        if updated_passage.get("sub_topic_id"):
            subtopic_response = supabase.table("pre_shsat_sub_topics").select("title").eq("id", updated_passage["sub_topic_id"]).execute()
            updated_passage["sub_topic_title"] = subtopic_response.data[0]["title"] if subtopic_response.data else None
        
        return {
            "message": "Image added successfully",
            "passage": updated_passage
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error adding image to passage: {str(e)}")

@router.delete("/passages/{passage_id}/image")
async def remove_passage_image(passage_id: int):
    """Remove image from a passage"""
    try:
        response = supabase.table("pre_shsat_passages").update({
            "image_url": None
        }).eq("id", passage_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        updated_passage = response.data[0]
        
        # Get question count and topic titles
        count_response = supabase.table("pre_shsat_questions_clone").select("id", count="exact").eq("passage_id", passage_id).execute()
        updated_passage["question_count"] = count_response.count if count_response.count else 0
        
        # Get topic titles if they exist
        if updated_passage.get("topic_id"):
            topic_response = supabase.table("pre_shsat_topics").select("title").eq("id", updated_passage["topic_id"]).execute()
            updated_passage["topic_title"] = topic_response.data[0]["title"] if topic_response.data else None
        
        if updated_passage.get("sub_topic_id"):
            subtopic_response = supabase.table("pre_shsat_sub_topics").select("title").eq("id", updated_passage["sub_topic_id"]).execute()
            updated_passage["sub_topic_title"] = subtopic_response.data[0]["title"] if subtopic_response.data else None
        
        return {
            "message": "Image removed successfully",
            "passage": updated_passage
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error removing image from passage: {str(e)}")

@router.put("/passages/{passage_id}/image")
async def update_passage_image(passage_id: int, image_data: PassageImageUpdate):
    """Update/replace image for a passage"""
    try:
        response = supabase.table("pre_shsat_passages").update({
            "image_url": image_data.image_url
        }).eq("id", passage_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        updated_passage = response.data[0]
        
        # Get question count and topic titles
        count_response = supabase.table("pre_shsat_questions_clone").select("id", count="exact").eq("passage_id", passage_id).execute()
        updated_passage["question_count"] = count_response.count if count_response.count else 0
        
        # Get topic titles if they exist
        if updated_passage.get("topic_id"):
            topic_response = supabase.table("pre_shsat_topics").select("title").eq("id", updated_passage["topic_id"]).execute()
            updated_passage["topic_title"] = topic_response.data[0]["title"] if topic_response.data else None
        
        if updated_passage.get("sub_topic_id"):
            subtopic_response = supabase.table("pre_shsat_sub_topics").select("title").eq("id", updated_passage["sub_topic_id"]).execute()
            updated_passage["sub_topic_title"] = subtopic_response.data[0]["title"] if subtopic_response.data else None
        
        return {
            "message": "Image updated successfully",
            "passage": updated_passage
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating passage image: {str(e)}")

@router.delete("/passages/{passage_id}/questions/{question_id}")
async def delete_passage_question(passage_id: int, question_id: int):
    """Delete a specific question from a passage"""
    try:
        # Check if passage exists
        passage_response = supabase.table("pre_shsat_passages").select("id").eq("id", passage_id).execute()
        if not passage_response.data:
            raise HTTPException(status_code=404, detail="Passage not found")
        
        # Check if question exists and belongs to this passage
        question_response = supabase.table("pre_shsat_questions_clone").select("id, question_type, question_number").eq("id", question_id).eq("passage_id", passage_id).execute()
        if not question_response.data:
            raise HTTPException(status_code=404, detail="Question not found or does not belong to this passage")
        
        question = question_response.data[0]
        question_type = question["question_type"]
        deleted_question_number = question.get("question_number")
        
        # Delete associated data based on question type
        if question_type in ["MC", "MA"]:
            # Delete choices for MC/MA questions
            supabase.table("pre_shsat_choices").delete().eq("question_id", question_id).execute()
        
        elif question_type == "DND":
            # Delete assignments first (due to foreign key constraints)
            supabase.table("pre_shsat_dnd_assignments").delete().eq("question_id", question_id).execute()
            # Delete choices and buckets
            supabase.table("pre_shsat_dnd_choices").delete().eq("question_id", question_id).execute()
            supabase.table("pre_shsat_dnd_buckets").delete().eq("question_id", question_id).execute()
        
        elif question_type == "HOT_TEXT":
            # Delete hot text regions
            supabase.table("hot_text_regions").delete().eq("question_id", question_id).execute()
        
        # Delete the question itself
        delete_response = supabase.table("pre_shsat_questions_clone").delete().eq("id", question_id).execute()
        
        # Renumber remaining questions if the deleted question had a number
        if deleted_question_number is not None:
            # Get all questions for this passage with higher numbers
            remaining_questions = supabase.table("pre_shsat_questions_clone") \
                .select("id, question_number") \
                .eq("passage_id", passage_id) \
                .gte("question_number", deleted_question_number) \
                .order("question_number") \
                .execute()
            
            # Update question numbers
            for question in remaining_questions.data:
                supabase.table("pre_shsat_questions_clone") \
                    .update({"question_number": question["question_number"] - 1}) \
                    .eq("id", question["id"]) \
                    .execute()
        
        return {
            "message": f"Question {question_id} deleted successfully from passage {passage_id}",
            "question_id": question_id,
            "passage_id": passage_id,
            "question_type": question_type,
            "renumbered": deleted_question_number is not None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting question: {str(e)}") 