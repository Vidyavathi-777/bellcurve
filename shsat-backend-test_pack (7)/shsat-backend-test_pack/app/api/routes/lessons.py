from fastapi import APIRouter, HTTPException, Depends
from typing import List
from uuid import UUID
from app.models.shsat import (
    LessonCreate,
    LessonUpdate,
    LessonResponse
)
from app.db.database import get_supabase_client

router = APIRouter(prefix="/lessons", tags=["lessons"])

@router.get("/", response_model=List[LessonResponse])
async def get_lessons(
    supabase=Depends(get_supabase_client)
):
    """
    Get all lessons ordered by their order field.
    """
    try:
        response = await supabase.table("shsat_lessons").select("*").order("order").execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{lesson_id}", response_model=LessonResponse)
async def get_lesson(
    lesson_id: UUID,
    supabase=Depends(get_supabase_client)
):
    """
    Get a specific lesson by ID.
    """
    try:
        response = await supabase.table("shsat_lessons").select("*").eq("id", str(lesson_id)).single().execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Lesson not found")
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/", response_model=LessonResponse)
async def create_lesson(
    lesson: LessonCreate,
    supabase=Depends(get_supabase_client)
):
    """
    Create a new lesson.
    """
    try:
        # Check if section exists
        section = await supabase.table("shsat_sections").select("*").eq("id", str(lesson.section_id)).single().execute()
        if not section.data:
            raise HTTPException(status_code=404, detail="Section not found")
        
        response = await supabase.table("shsat_lessons").insert(lesson.model_dump()).execute()
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{lesson_id}", response_model=LessonResponse)
async def update_lesson(
    lesson_id: UUID,
    lesson: LessonUpdate,
    supabase=Depends(get_supabase_client)
):
    """
    Update a specific lesson.
    """
    try:
        # Check if lesson exists
        exists = await supabase.table("shsat_lessons").select("*").eq("id", str(lesson_id)).single().execute()
        if not exists.data:
            raise HTTPException(status_code=404, detail="Lesson not found")
        
        # If section_id is being updated, verify the new section exists
        if lesson.section_id:
            section = await supabase.table("shsat_sections").select("*").eq("id", str(lesson.section_id)).single().execute()
            if not section.data:
                raise HTTPException(status_code=404, detail="Section not found")
        
        # Update lesson
        response = await supabase.table("shsat_lessons").update(
            lesson.model_dump(exclude_unset=True)
        ).eq("id", str(lesson_id)).execute()
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{lesson_id}")
async def delete_lesson(
    lesson_id: UUID,
    supabase=Depends(get_supabase_client)
):
    """
    Delete a specific lesson.
    """
    try:
        # Check if lesson exists
        exists = await supabase.table("shsat_lessons").select("*").eq("id", str(lesson_id)).single().execute()
        if not exists.data:
            raise HTTPException(status_code=404, detail="Lesson not found")
        
        # Delete lesson
        await supabase.table("shsat_lessons").delete().eq("id", str(lesson_id)).execute()
        return {"message": "Lesson deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 