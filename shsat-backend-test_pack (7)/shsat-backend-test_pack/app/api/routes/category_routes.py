from fastapi import APIRouter, Query, HTTPException
from typing import List, Optional

from app.models.schemas import CategoryResponse
from app.services.category_service import CategoryService

router = APIRouter()

@router.get("/get-all", response_model=List[CategoryResponse])
async def get_all_categories(parent_id: Optional[int] = Query(None, description="Filter categories by parent ID")):
    """
    Get all categories, optionally filtered by parent_id
    
    Args:
        parent_id: Optional parent ID to filter categories by parent
        
    Returns:
        List of categories matching the criteria
    """
    service = CategoryService()
    categories = await service.get_all_categories(parent_id=parent_id)
    return categories

@router.get("/{category_id}", response_model=CategoryResponse)
async def get_category_by_id(category_id: int):
    """
    Get a single category by its ID
    
    Args:
        category_id: The ID of the category to retrieve
        
    Returns:
        The category if found
    """
    service = CategoryService()
    category = await service.get_category_by_id(category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category 