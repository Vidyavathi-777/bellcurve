from fastapi import APIRouter, HTTPException, Depends
from typing import List
from uuid import UUID
from app.models.shsat import (
    PracticeItemCreate,
    PracticeItemUpdate,
    PracticeItemResponse
)
from app.db.database import get_supabase_client

router = APIRouter(prefix="/practice", tags=["practice"])

@router.get("/", response_model=List[PracticeItemResponse])
async def get_practice_items(
    supabase=Depends(get_supabase_client)
):
    """
    Get all practice items ordered by their order field.
    """
    try:
        response = await supabase.table("shsat_practice_items").select("*").order("order").execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{practice_id}", response_model=PracticeItemResponse)
async def get_practice_item(
    practice_id: UUID,
    supabase=Depends(get_supabase_client)
):
    """
    Get a specific practice item by ID.
    """
    try:
        response = await supabase.table("shsat_practice_items").select("*").eq("id", str(practice_id)).single().execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Practice item not found")
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/", response_model=PracticeItemResponse)
async def create_practice_item(
    practice_item: PracticeItemCreate,
    supabase=Depends(get_supabase_client)
):
    """
    Create a new practice item.
    """
    try:
        # Check if section exists
        section = await supabase.table("shsat_sections").select("*").eq("id", str(practice_item.section_id)).single().execute()
        if not section.data:
            raise HTTPException(status_code=404, detail="Section not found")
        
        response = await supabase.table("shsat_practice_items").insert(practice_item.model_dump()).execute()
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{practice_id}", response_model=PracticeItemResponse)
async def update_practice_item(
    practice_id: UUID,
    practice_item: PracticeItemUpdate,
    supabase=Depends(get_supabase_client)
):
    """
    Update a specific practice item.
    """
    try:
        # Check if practice item exists
        exists = await supabase.table("shsat_practice_items").select("*").eq("id", str(practice_id)).single().execute()
        if not exists.data:
            raise HTTPException(status_code=404, detail="Practice item not found")
        
        # If section_id is being updated, verify the new section exists
        if practice_item.section_id:
            section = await supabase.table("shsat_sections").select("*").eq("id", str(practice_item.section_id)).single().execute()
            if not section.data:
                raise HTTPException(status_code=404, detail="Section not found")
        
        # Update practice item
        response = await supabase.table("shsat_practice_items").update(
            practice_item.model_dump(exclude_unset=True)
        ).eq("id", str(practice_id)).execute()
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{practice_id}")
async def delete_practice_item(
    practice_id: UUID,
    supabase=Depends(get_supabase_client)
):
    """
    Delete a specific practice item.
    """
    try:
        # Check if practice item exists
        exists = await supabase.table("shsat_practice_items").select("*").eq("id", str(practice_id)).single().execute()
        if not exists.data:
            raise HTTPException(status_code=404, detail="Practice item not found")
        
        # Delete practice item
        await supabase.table("shsat_practice_items").delete().eq("id", str(practice_id)).execute()
        return {"message": "Practice item deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 