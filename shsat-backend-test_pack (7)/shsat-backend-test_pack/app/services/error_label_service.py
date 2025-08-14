from typing import List
from uuid import UUID
from app.db.supabase import supabase
from app.models.schemas import ErrorLabelResponse

class ErrorLabelService:
    def __init__(self):
        self.db = supabase

    async def get_error_labels(self, question_id: int) -> List[ErrorLabelResponse]:
        response = self.db.table('answer_error_labels')\
            .select('*')\
            .eq('question_id', question_id)\
            .execute()
        return [ErrorLabelResponse(**label) for label in response.data]

    async def add_or_update_error_label(self, data: dict) -> ErrorLabelResponse:
        # Check if label exists
        response = self.db.table('answer_error_labels')\
            .select('*')\
            .eq('question_id', data['question_id'])\
            .eq('display_order', data['display_order'])\
            .eq('error_type_id', data['error_type_id'])\
            .execute()
        
        if response.data:
            # Update existing label
            response = self.db.table('answer_error_labels')\
                .update(data)\
                .eq('id', response.data[0]['id'])\
                .execute()
        else:
            # Create new label
            response = self.db.table('answer_error_labels')\
                .insert(data)\
                .execute()
        
        return ErrorLabelResponse(**response.data[0])

    async def delete_error_label(self, id: UUID) -> bool:
        response = self.db.table('answer_error_labels')\
            .delete()\
            .eq('id', str(id))\
            .execute()
        return bool(response.data) 