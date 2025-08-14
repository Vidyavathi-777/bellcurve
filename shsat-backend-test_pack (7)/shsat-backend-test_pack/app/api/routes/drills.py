from fastapi import APIRouter, HTTPException, Depends
from typing import List
from uuid import UUID
from app.models.shsat import (
    DrillItemCreate,
    DrillItemUpdate,
    DrillItemResponse
)
from app.db.database import get_supabase_client

router = APIRouter(prefix="/drills", tags=["drills"])

@router.get("/", response_model=List[DrillItemResponse])
async def get_drill_items(
    supabase=Depends(get_supabase_client)
):
    """
    Get all drill items ordered by their order field.
    """
    try:
        response = await supabase.table("drill_items").select("*").order("order").execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{drill_id}", response_model=DrillItemResponse)
async def get_drill_item(
    drill_id: UUID,
    supabase=Depends(get_supabase_client)
):
    """
    Get a specific drill item by ID.
    """
    try:
        response = await supabase.table("drill_items").select("*").eq("id", str(drill_id)).single().execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Drill item not found")
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/", response_model=DrillItemResponse)
async def create_drill_item(
    drill_item: DrillItemCreate,
    supabase=Depends(get_supabase_client)
):
    """
    Create a new drill item.
    """
    try:
        # Check if section exists
        section = await supabase.table("shsat_sections").select("*").eq("id", str(drill_item.section_id)).single().execute()
        if not section.data:
            raise HTTPException(status_code=404, detail="Section not found")
        
        response = await supabase.table("drill_items").insert(drill_item.model_dump()).execute()
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{drill_id}", response_model=DrillItemResponse)
async def update_drill_item(
    drill_id: UUID,
    drill_item: DrillItemUpdate,
    supabase=Depends(get_supabase_client)
):
    """
    Update a specific drill item.
    """
    try:
        # Check if drill item exists
        exists = await supabase.table("drill_items").select("*").eq("id", str(drill_id)).single().execute()
        if not exists.data:
            raise HTTPException(status_code=404, detail="Drill item not found")
        
        # If section_id is being updated, verify the new section exists
        if drill_item.section_id:
            section = await supabase.table("shsat_sections").select("*").eq("id", str(drill_item.section_id)).single().execute()
            if not section.data:
                raise HTTPException(status_code=404, detail="Section not found")
        
        # Update drill item
        response = await supabase.table("drill_items").update(
            drill_item.model_dump(exclude_unset=True)
        ).eq("id", str(drill_id)).execute()
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{drill_id}")
async def delete_drill_item(
    drill_id: UUID,
    supabase=Depends(get_supabase_client)
):
    """
    Delete a specific drill item.
    """
    try:
        # Check if drill item exists
        exists = await supabase.table("drill_items").select("*").eq("id", str(drill_id)).single().execute()
        if not exists.data:
            raise HTTPException(status_code=404, detail="Drill item not found")
        
        # Delete drill item
        await supabase.table("drill_items").delete().eq("id", str(drill_id)).execute()
        return {"message": "Drill item deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 