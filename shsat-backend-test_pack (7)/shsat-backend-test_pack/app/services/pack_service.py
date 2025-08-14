from typing import List
from app.db.supabase import supabase
from app.models.schemas import PracticePackResponse

class PackService:
    def __init__(self):
        self.db = supabase

    async def add_or_update_pack_entry(self, data: dict) -> PracticePackResponse:
        # Check if entry exists
        response = self.db.table('practice_pack_questions')\
            .select('*')\
            .eq('question_id', str(data['question_id']))\
            .eq('pack_name', data['pack_name'])\
            .execute()
        
        if response.data:
            # Update existing entry
            response = self.db.table('practice_pack_questions')\
                .update(data)\
                .eq('id', response.data[0]['id'])\
                .execute()
        else:
            # Create new entry
            response = self.db.table('practice_pack_questions')\
                .insert(data)\
                .execute()
        
        return PracticePackResponse(**response.data[0])

    async def get_pack_questions(self, pack_name: str) -> List[PracticePackResponse]:
        response = self.db.table('practice_pack_questions')\
            .select('*')\
            .eq('pack_name', pack_name)\
            .order('pack_position')\
            .execute()
        return [PracticePackResponse(**pack) for pack in response.data] 