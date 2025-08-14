from fastapi import APIRouter, HTTPException, Depends
from typing import List
from uuid import UUID
from app.models.shsat import (
    SectionCreate,
    SectionUpdate,
    SectionResponse,
    LessonResponse,
    ExampleResponse,
    PracticeItemResponse,
    DrillItemResponse
)
from app.db.database import get_supabase_client

router = APIRouter(prefix="/sections", tags=["sections"])

@router.get("/", response_model=List[SectionResponse])
async def get_sections(
    supabase=Depends(get_supabase_client)
):
    """
    Get all sections ordered by their order field.
    """
    try:
        response = await supabase.table("shsat_sections").select("*").order("order").execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{section_id}", response_model=SectionResponse)
async def get_section(
    section_id: UUID,
    supabase=Depends(get_supabase_client)
):
    """
    Get a specific section by ID.
    """
    try:
        response = await supabase.table("shsat_sections").select("*").eq("id", str(section_id)).single().execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Section not found")
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/", response_model=SectionResponse)
async def create_section(
    section: SectionCreate,
    supabase=Depends(get_supabase_client)
):
    """
    Create a new section.
    """
    try:
        # Check if chapter exists
        chapter = await supabase.table("shsat_chapters").select("*").eq("id", str(section.chapter_id)).single().execute()
        if not chapter.data:
            raise HTTPException(status_code=404, detail="Chapter not found")
        
        response = await supabase.table("shsat_sections").insert(section.model_dump()).execute()
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{section_id}", response_model=SectionResponse)
async def update_section(
    section_id: UUID,
    section: SectionUpdate,
    supabase=Depends(get_supabase_client)
):
    """
    Update a specific section.
    """
    try:
        # Check if section exists
        exists = await supabase.table("shsat_sections").select("*").eq("id", str(section_id)).single().execute()
        if not exists.data:
            raise HTTPException(status_code=404, detail="Section not found")
        
        # If chapter_id is being updated, verify the new chapter exists
        if section.chapter_id:
            chapter = await supabase.table("shsat_chapters").select("*").eq("id", str(section.chapter_id)).single().execute()
            if not chapter.data:
                raise HTTPException(status_code=404, detail="Chapter not found")
        
        # Update section
        response = await supabase.table("shsat_sections").update(
            section.model_dump(exclude_unset=True)
        ).eq("id", str(section_id)).execute()
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{section_id}")
async def delete_section(
    section_id: UUID,
    supabase=Depends(get_supabase_client)
):
    """
    Delete a specific section.
    """
    try:
        # Check if section exists
        exists = await supabase.table("shsat_sections").select("*").eq("id", str(section_id)).single().execute()
        if not exists.data:
            raise HTTPException(status_code=404, detail="Section not found")
        
        # Delete section
        await supabase.table("shsat_sections").delete().eq("id", str(section_id)).execute()
        return {"message": "Section deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{section_id}/lessons", response_model=List[LessonResponse])
async def get_section_lessons(
    section_id: UUID,
    supabase=Depends(get_supabase_client)
):
    """
    Get all lessons for a specific section.
    """
    try:
        # Check if section exists
        section = await supabase.table("shsat_sections").select("*").eq("id", str(section_id)).single().execute()
        if not section.data:
            raise HTTPException(status_code=404, detail="Section not found")
        
        # Get lessons
        response = await supabase.table("shsat_lessons").select("*").eq("section_id", str(section_id)).order("order").execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{section_id}/examples", response_model=List[ExampleResponse])
async def get_section_examples(
    section_id: UUID,
    supabase=Depends(get_supabase_client)
):
    """
    Get all examples for a specific section.
    """
    try:
        # Check if section exists
        section = await supabase.table("shsat_sections").select("*").eq("id", str(section_id)).single().execute()
        if not section.data:
            raise HTTPException(status_code=404, detail="Section not found")
        
        # Get examples
        response = await supabase.table("shsat_examples").select("*").eq("section_id", str(section_id)).order("order").execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{section_id}/practice", response_model=List[PracticeItemResponse])
async def get_section_practice_items(
    section_id: UUID,
    supabase=Depends(get_supabase_client)
):
    """
    Get all practice items for a specific section.
    """
    try:
        # Check if section exists
        section = await supabase.table("shsat_sections").select("*").eq("id", str(section_id)).single().execute()
        if not section.data:
            raise HTTPException(status_code=404, detail="Section not found")
        
        # Get practice items
        response = await supabase.table("shsat_practice_items").select("*").eq("section_id", str(section_id)).order("order").execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{section_id}/drills", response_model=List[DrillItemResponse])
async def get_section_drill_items(
    section_id: UUID,
    supabase=Depends(get_supabase_client)
):
    """
    Get all drill items for a specific section.
    """
    try:
        # Check if section exists
        section = await supabase.table("shsat_sections").select("*").eq("id", str(section_id)).single().execute()
        if not section.data:
            raise HTTPException(status_code=404, detail="Section not found")
        
        # Get drill items
        response = await supabase.table("drill_items").select("*").eq("section_id", str(section_id)).order("order").execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 