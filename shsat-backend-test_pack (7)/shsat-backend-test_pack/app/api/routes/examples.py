from fastapi import APIRouter, HTTPException, Depends
from typing import List
from uuid import UUID
from app.models.shsat import (
    ExampleCreate,
    ExampleUpdate,
    ExampleResponse
)
from app.db.database import get_supabase_client

router = APIRouter(prefix="/examples", tags=["examples"])

@router.get("/", response_model=List[ExampleResponse])
async def get_examples(
    supabase=Depends(get_supabase_client)
):
    """
    Get all examples ordered by their order field.
    """
    try:
        response = await supabase.table("shsat_examples").select("*").order("order").execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{example_id}", response_model=ExampleResponse)
async def get_example(
    example_id: UUID,
    supabase=Depends(get_supabase_client)
):
    """
    Get a specific example by ID.
    """
    try:
        response = await supabase.table("shsat_examples").select("*").eq("id", str(example_id)).single().execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Example not found")
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/", response_model=ExampleResponse)
async def create_example(
    example: ExampleCreate,
    supabase=Depends(get_supabase_client)
):
    """
    Create a new example.
    """
    try:
        # Check if section exists
        section = await supabase.table("shsat_sections").select("*").eq("id", str(example.section_id)).single().execute()
        if not section.data:
            raise HTTPException(status_code=404, detail="Section not found")
        
        response = await supabase.table("shsat_examples").insert(example.model_dump()).execute()
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{example_id}", response_model=ExampleResponse)
async def update_example(
    example_id: UUID,
    example: ExampleUpdate,
    supabase=Depends(get_supabase_client)
):
    """
    Update a specific example.
    """
    try:
        # Check if example exists
        exists = await supabase.table("shsat_examples").select("*").eq("id", str(example_id)).single().execute()
        if not exists.data:
            raise HTTPException(status_code=404, detail="Example not found")
        
        # If section_id is being updated, verify the new section exists
        if example.section_id:
            section = await supabase.table("shsat_sections").select("*").eq("id", str(example.section_id)).single().execute()
            if not section.data:
                raise HTTPException(status_code=404, detail="Section not found")
        
        # Update example
        response = await supabase.table("shsat_examples").update(
            example.model_dump(exclude_unset=True)
        ).eq("id", str(example_id)).execute()
        return response.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{example_id}")
async def delete_example(
    example_id: UUID,
    supabase=Depends(get_supabase_client)
):
    """
    Delete a specific example.
    """
    try:
        # Check if example exists
        exists = await supabase.table("shsat_examples").select("*").eq("id", str(example_id)).single().execute()
        if not exists.data:
            raise HTTPException(status_code=404, detail="Example not found")
        
        # Delete example
        await supabase.table("shsat_examples").delete().eq("id", str(example_id)).execute()
        return {"message": "Example deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 