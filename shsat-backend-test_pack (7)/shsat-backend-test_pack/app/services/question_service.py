from typing import Optional, List, Dict
from uuid import UUID
from app.db.supabase import supabase
from app.models.schemas import QuestionResponse, QuestionBase
import logging

logger = logging.getLogger(__name__)

class QuestionService:
    def __init__(self):
        self.db = supabase

    async def get_all_questions(self, limit: int = 100, offset: int = 0) -> List[QuestionResponse]:
        response = self.db.table('myadmin_raw_questions_new')\
            .select('*')\
            .order('question_id')\
            .range(offset, offset + limit - 1)\
            .execute()
        
        return [QuestionResponse(**question) for question in response.data]

    async def create_question(self, data: QuestionBase) -> QuestionResponse:
        # Get the latest question_id to generate the next one
        response = self.db.table('myadmin_raw_questions_new')\
            .select('question_id')\
            .order('question_id', desc=True)\
            .limit(1)\
            .execute()
        
        # Generate new question_id starting from 20000
        if not response.data:
            new_question_id = 20000
        else:
            latest_id = response.data[0].get('question_id')
            new_question_id = max(20000, (latest_id or 19999) + 1)
        
        # Prepare the data with generated question_id and default test_type_id
        question_data = data.dict(exclude={'has_multiple_correct'})  # Exclude has_multiple_correct
        question_data['question_id'] = new_question_id
        question_data['test_type_id'] = 23  # Set default test_type_id
        
        # Insert the new question
        response = self.db.table('myadmin_raw_questions_new')\
            .insert(question_data)\
            .execute()
        
        return QuestionResponse(**response.data[0])

    async def get_question(self, question_id: UUID) -> Optional[QuestionResponse]:
        response = self.db.table('myadmin_raw_questions_new')\
            .select('*')\
            .eq('id', str(question_id))\
            .execute()
        return QuestionResponse(**response.data[0]) if response.data else None

    async def get_questions_by_category(self, category_id: int, limit: int = 10, offset: int = 0) -> List[QuestionResponse]:
        # First, get questions with non-null question_id
        response = self.db.table('myadmin_raw_questions_new')\
            .select('*')\
            .eq('category_id', category_id)\
            .not_.is_('question_id', 'null')\
            .order('question_id')\
            .range(offset, offset + limit - 1)\
            .execute()
        
        # If no questions found with non-null question_id, get questions with null question_id
        if not response.data:
            response = self.db.table('myadmin_raw_questions_new')\
                .select('*')\
                .eq('category_id', category_id)\
                .is_('question_id', 'null')\
                .order('id')\
                .range(offset, offset + limit - 1)\
                .execute()
        
        return [QuestionResponse(**question) for question in response.data]

    async def update_question(self, question_id: UUID, data: dict) -> Optional[QuestionResponse]:
        # First, get the original question
        original = await self.get_question(question_id)
        if not original:
            return None
        
        # Merge the original data with the updates
        update_data = original.dict()
        update_data.update(data)
        
        # Remove fields that shouldn't be updated
        update_data.pop('id', None)
        update_data.pop('question_id', None)  # Don't allow changing question_id
        update_data.pop('test_type_id', None)  # Don't allow changing test_type_id
        update_data.pop('has_multiple_correct', None)  # Remove has_multiple_correct
        
        # Perform the update
        response = self.db.table('myadmin_raw_questions_new')\
            .update(update_data)\
            .eq('id', str(question_id))\
            .execute()
        
        return QuestionResponse(**response.data[0]) if response.data else None

    async def delete_question(self, question_id: UUID) -> bool:
        # First get the question to get its question_id
        question = await self.get_question(question_id)
        if not question:
            raise Exception("Question not found")
        
        # First delete all associated answer choices
        try:
            self.db.table('answer_choices')\
                .delete()\
                .eq('question_id', question.question_id)\
                .execute()
        except Exception as e:
            logger.error(f"Error deleting answer choices: {str(e)}")
            raise Exception("Failed to delete associated answer choices")
        
        # Then delete the question
        try:
            response = self.db.table('myadmin_raw_questions_new')\
                .delete()\
                .eq('id', str(question_id))\
                .execute()
            return bool(response.data)
        except Exception as e:
            logger.error(f"Error deleting question: {str(e)}")
            raise Exception("Failed to delete question")

    async def revise_question(self, question_id: UUID, data: dict) -> Optional[QuestionResponse]:
        # First, get the original question
        original = await self.get_question(question_id)
        if not original:
            return None
        
        # Merge the original data with the updates
        update_data = original.dict()
        update_data.update(data)
        
        # Remove fields that shouldn't be updated
        update_data.pop('id', None)
        update_data.pop('question_id', None)  # Don't allow changing question_id
        update_data.pop('test_type_id', None)  # Don't allow changing test_type_id
        
        # Perform the update
        response = self.db.table('myadmin_raw_questions_new')\
            .update(update_data)\
            .eq('id', str(question_id))\
            .execute()
        
        return QuestionResponse(**response.data[0]) if response.data else None 