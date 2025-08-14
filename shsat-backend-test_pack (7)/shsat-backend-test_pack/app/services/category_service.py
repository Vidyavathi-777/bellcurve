from typing import List, Optional
from app.db.database import get_supabase_client
from app.models.schemas import CategoryResponse

class CategoryService:
    def __init__(self):
        self.supabase = get_supabase_client()
        # Set the schema for all queries
        self.supabase.postgrest.schema("dev")

    async def get_all_categories(self, parent_id: Optional[int] = None) -> List[CategoryResponse]:
        """
        Get all categories, optionally filtered by parent_id
        
        Args:
            parent_id: Optional parent ID to filter categories by parent
            
        Returns:
            List of categories matching the criteria
        """
        query = self.supabase.table('question_categories')\
            .select('id, name, description, parent_id, slug, lft, rgt, status, level')
        
        # If parent_id is provided, filter by it
        if parent_id is not None:
            query = query.eq('parent_id', parent_id)
        
        response = query.execute()
        return [CategoryResponse(**category) for category in response.data]

    async def get_categories_by_parent(self, parent_id: int) -> List[CategoryResponse]:
        """
        Get categories filtered by parent_id
        
        Args:
            parent_id: Parent ID to filter categories by
            
        Returns:
            List of categories that are children of the specified parent
        """
        return await self.get_all_categories(parent_id=parent_id)

    async def get_category_by_id(self, category_id: int) -> Optional[CategoryResponse]:
        """
        Get a single category by its ID
        
        Args:
            category_id: The ID of the category to retrieve
            
        Returns:
            The category if found, None otherwise
        """
        response = self.supabase.table('question_categories')\
            .select('id, name, description, parent_id, slug, lft, rgt, status, level')\
            .eq('id', category_id)\
            .execute()
        
        if response.data:
            return CategoryResponse(**response.data[0])
        return None 