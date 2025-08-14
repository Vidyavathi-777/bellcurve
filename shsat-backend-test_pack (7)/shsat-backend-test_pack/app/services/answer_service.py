import logging
from typing import List, Optional
from app.db.supabase import supabase
from app.models.schemas import AnswerChoiceResponse, AnswerChoiceBase

logger = logging.getLogger(__name__)

class AnswerService:
    def __init__(self):
        self.db = supabase

    async def create_answer(self, question_id: int, data: AnswerChoiceBase, display_order: int) -> AnswerChoiceResponse:
        answer_data = data.dict()
        answer_data['question_id'] = question_id
        answer_data['display_order'] = display_order
        
        # Convert boolean is_correct to string
        if 'is_correct' in answer_data and answer_data['is_correct'] is not None:
            answer_data['is_correct'] = str(answer_data['is_correct']).lower()
        
        # First check if an answer already exists
        existing = await self.get_answer_choice(question_id, display_order)
        if existing:
            # If it exists, update it
            return await self.update_choice(question_id, display_order, answer_data)
        
        # If it doesn't exist, create it
        response = self.db.table('answer_choices')\
            .insert(answer_data, returning='representation')\
            .execute()
        
        logger.info(f"Create response data: {response.data}")
        if not response.data:
            raise Exception("No data returned from insert operation")
            
        response_data = response.data[0]
        logger.info(f"Response data fields: {list(response_data.keys())}")
        return AnswerChoiceResponse(**response_data)

    async def get_answer_choices(self, question_id: int) -> List[AnswerChoiceResponse]:
        response = self.db.table('answer_choices')\
            .select('*')\
            .eq('question_id', question_id)\
            .order('display_order')\
            .execute()
        return [AnswerChoiceResponse(**choice) for choice in response.data]

    async def get_answer_choice(self, question_id: int, display_order: int) -> Optional[AnswerChoiceResponse]:
        response = self.db.table('answer_choices')\
            .select('id, question_id, display_order, answer_text, is_correct, choice_label, answer_explanation, updated_at')\
            .eq('question_id', question_id)\
            .eq('display_order', display_order)\
            .execute()
        return AnswerChoiceResponse(**response.data[0]) if response.data else None

    async def update_choice(self, question_id: int, display_order: int, data: dict) -> Optional[AnswerChoiceResponse]:
        # First, get the original answer
        original = await self.get_answer_choice(question_id, display_order)
        if not original:
            return None
        
        # Merge the original data with the updates
        update_data = original.dict()
        update_data.update(data)
        
        # Convert boolean is_correct to string
        if 'is_correct' in update_data and update_data['is_correct'] is not None:
            update_data['is_correct'] = str(update_data['is_correct']).lower()
        
        # Remove fields that shouldn't be updated
        update_data.pop('id', None)
        update_data.pop('question_id', None)  # Don't allow changing question_id
        update_data.pop('display_order', None)  # Don't allow changing display_order
        
        # Convert datetime to ISO format string if present
        if 'updated_at' in update_data and update_data['updated_at'] is not None:
            update_data['updated_at'] = update_data['updated_at'].isoformat()
        
        # Perform the update
        response = self.db.table('answer_choices')\
            .update(update_data, returning='representation')\
            .eq('question_id', question_id)\
            .eq('display_order', display_order)\
            .execute()
        
        logger.info(f"Update response data: {response.data}")
        if not response.data:
            raise Exception("No data returned from update operation")
            
        response_data = response.data[0]
        logger.info(f"Response data fields: {list(response_data.keys())}")
        return AnswerChoiceResponse(**response_data)

    async def delete_answer(self, question_id: int, display_order: int) -> bool:
        response = self.db.table('answer_choices')\
            .delete()\
            .eq('question_id', question_id)\
            .eq('display_order', display_order)\
            .execute()
        return bool(response.data) 