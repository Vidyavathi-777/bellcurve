from typing import List
from app.db.supabase import supabase
from app.models.schemas import QuestionTypeResponse

class QuestionTypeService:
    def __init__(self):
        self.db = supabase

    async def get_all(self) -> List[QuestionTypeResponse]:
        response = self.db.table('question_type')\
            .select('*')\
            .order('id')\
            .execute()
        return [QuestionTypeResponse(**type_data) for type_data in response.data] 