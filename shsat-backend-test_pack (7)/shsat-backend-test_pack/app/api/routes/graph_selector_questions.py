from fastapi import APIRouter, HTTPException, Path
from typing import List, Dict, Any
from app.services.graph_selector_service import GraphSelectorService
from app.models.pre_shsat_question import (
    GraphSelectorQuestionCreate,
    GraphSelectorQuestionUpdate,
    GraphSelectorQuestionOut
)

router = APIRouter()

@router.post("/create", response_model=GraphSelectorQuestionOut)
async def create_graph_selector_question(payload: GraphSelectorQuestionCreate):
    """
    Create a new graph selector question with points
    
    Creates a graph selector question with defined coordinate bounds,
    grid settings, and clickable points with correct answer marking.
    """
    try:
        print(f"🔵 Received Graph Selector creation payload:")
        print(f"🔵 Question: {payload.question}")
        print(f"🔵 Bounds: x({payload.x_min}, {payload.x_max}), y({payload.y_min}, {payload.y_max})")
        print(f"🔵 Points: {len(payload.points)} points")
        print(f"🔵 Grid settings: interval={payload.grid_interval}, snap={payload.snap_to_grid}")
        
        return await GraphSelectorService.create_question(payload)
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error creating graph selector question: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create graph selector question: {str(e)}")

@router.get("/get-details/{question_id}", response_model=GraphSelectorQuestionOut)
async def get_graph_selector_question_details(
    question_id: int = Path(..., title="The ID of the question", description="Question ID to retrieve")
):
    """
    Get complete graph selector question details with all points
    
    Returns the full question configuration including coordinate bounds,
    grid settings, and all defined points with their correct answer status.
    """
    try:
        print(f"🔵 Fetching graph selector question details for ID: {question_id}")
        
        return await GraphSelectorService.get_question_details(question_id)
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error fetching graph selector question: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get graph selector question: {str(e)}")

@router.put("/update/{question_id}", response_model=GraphSelectorQuestionOut)
async def update_graph_selector_question(
    payload: GraphSelectorQuestionUpdate,
    question_id: int = Path(..., title="The ID of the question", description="Question ID to update")
):
    """
    Update an existing graph selector question
    
    Updates the question configuration, coordinate bounds, grid settings,
    and replaces all points with the new set provided.
    """
    try:
        print(f"🔵 Updating graph selector question ID: {question_id}")
        print(f"🔵 New bounds: x({payload.x_min}, {payload.x_max}), y({payload.y_min}, {payload.y_max})")
        print(f"🔵 New points: {len(payload.points)} points")
        
        return await GraphSelectorService.update_question(question_id, payload)
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error updating graph selector question: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update graph selector question: {str(e)}")

@router.delete("/delete/{question_id}")
async def delete_graph_selector_question(
    question_id: int = Path(..., title="The ID of the question", description="Question ID to delete")
):
    """
    Delete a graph selector question and all its points
    
    Permanently removes the question and all associated point data.
    This action cannot be undone.
    """
    try:
        print(f"🔵 Deleting graph selector question ID: {question_id}")
        
        return await GraphSelectorService.delete_question(question_id)
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error deleting graph selector question: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete graph selector question: {str(e)}")



@router.get("/list")
async def list_graph_selector_questions(
    limit: int = 50,
    offset: int = 0
):
    """
    List all graph selector questions with basic information
    
    Returns a paginated list of graph selector questions without
    the detailed point information (for performance).
    """
    try:
        print(f"🔵 Listing graph selector questions (limit: {limit}, offset: {offset})")
        
        # This would typically use the service, but for now we'll query directly
        from app.db.supabase import supabase
        
        response = supabase.table("pre_shsat_questions_clone")\
            .select("id, question, x_min, x_max, y_min, y_max, graph_type, created_by, created_at")\
            .eq("question_type", "GRAPH_SELECTOR")\
            .order("created_at", desc=True)\
            .range(offset, offset + limit - 1)\
            .execute()
        
        return {
            "questions": response.data or [],
            "count": len(response.data) if response.data else 0
        }
        
    except Exception as e:
        print(f"❌ Error listing graph selector questions: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list questions: {str(e)}") 