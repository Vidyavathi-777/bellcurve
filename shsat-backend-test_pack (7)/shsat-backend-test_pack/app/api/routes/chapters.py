from fastapi import APIRouter, HTTPException, Depends
from typing import List
from app.models.shsat import (
    ChapterCreate,
    ChapterUpdate,
    ChapterResponse,
    SectionResponse
)
from app.db.database import get_supabase_client

router = APIRouter(prefix="/chapters", tags=["chapters"])

@router.get("/", response_model=List[ChapterResponse])
def get_chapters(
    supabase=Depends(get_supabase_client)
):
    """
    Get all chapters ordered by chapter number.
    """
    try:
        response = supabase.table("shsat_chapters").select("*").order("chapter_number").execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{chapter_id}", response_model=ChapterResponse)
def get_chapter(
    chapter_id: int,
    supabase=Depends(get_supabase_client)
):
    """
    Get a specific chapter by ID.
    """
    try:
        response = supabase.table("shsat_chapters").select("*").eq("id", chapter_id).single().execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Chapter not found")
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/", response_model=ChapterResponse)
def create_chapter(
    chapter: ChapterCreate,
    supabase=Depends(get_supabase_client)
):
    """
    Create a new chapter.
    """
    try:
        response = supabase.table("shsat_chapters").insert(chapter.model_dump()).execute()
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{chapter_id}", response_model=ChapterResponse)
def update_chapter(
    chapter_id: int,
    chapter: ChapterUpdate,
    supabase=Depends(get_supabase_client)
):
    """
    Update a specific chapter.
    """
    try:
        # Check if chapter exists
        exists = supabase.table("shsat_chapters").select("*").eq("id", chapter_id).single().execute()
        if not exists.data:
            raise HTTPException(status_code=404, detail="Chapter not found")
        
        # Update chapter
        response = supabase.table("shsat_chapters").update(
            chapter.model_dump(exclude_unset=True)
        ).eq("id", chapter_id).execute()
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{chapter_id}")
def delete_chapter(
    chapter_id: int,
    supabase=Depends(get_supabase_client)
):
    """
    Delete a specific chapter.
    """
    try:
        # Check if chapter exists
        exists = supabase.table("shsat_chapters").select("*").eq("id", chapter_id).single().execute()
        if not exists.data:
            raise HTTPException(status_code=404, detail="Chapter not found")
        
        # Delete chapter
        supabase.table("shsat_chapters").delete().eq("id", chapter_id).execute()
        return {"message": "Chapter deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{chapter_id}/sections", response_model=List[SectionResponse])
def get_chapter_sections(
    chapter_id: int,
    supabase=Depends(get_supabase_client)
):
    """
    Get all sections for a specific chapter.
    """
    try:
        # Check if chapter exists
        chapter = supabase.table("shsat_chapters").select("*").eq("id", chapter_id).single().execute()
        if not chapter.data:
            raise HTTPException(status_code=404, detail="Chapter not found")
        
        # Get sections
        response = supabase.table("shsat_sections").select("*").eq("chapter_id", chapter_id).order("order").execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 