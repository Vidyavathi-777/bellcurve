from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional
from app.db.supabase import supabase
import datetime

router = APIRouter( tags=["Test Pack Table Grid"])

# Pydantic models
class TableGridAnswerIn(BaseModel):
    row_index: int
    column_index: int
    is_correct: bool = False

class TableGridQuestionIn(BaseModel):
    question: str
    selection_mode: str = Field(..., pattern="^(single|multiple)$")
    row_labels: List[str]
    column_labels: List[str]
    row_order: Optional[List[int]] = None
    column_order: Optional[List[int]] = None
    first_column_header: Optional[str] = None
    answer_matrix: List[TableGridAnswerIn]
    test_id: int
    difficulty: int
    question_number: Optional[int] = None
    is_active: Optional[bool] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    subject: Optional[str] = None
    question_category_id: Optional[int] = None

class TableGridAnswerOut(TableGridAnswerIn):
    id: int
    question_id: int
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

class TableGridQuestionOut(BaseModel):
    question_id: int
    test_id: int
    question: str
    selection_mode: str
    row_labels: List[str]
    column_labels: List[str]
    row_order: Optional[List[int]] = None
    column_order: Optional[List[int]] = None
    first_column_header: Optional[str] = None
    answer_matrix: List[TableGridAnswerOut]
    difficulty: int
    question_number: Optional[int] = None
    is_active: Optional[bool] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

# Helper to get TABLE_GRID question_type id
def get_table_grid_type_id():
    qt_resp = supabase.table('test_pack_question_type').select('id').eq('acronym', 'TABLE_GRID').single().execute()
    if not qt_resp.data or not qt_resp.data.get('id'):
        raise HTTPException(status_code=500, detail='TABLE_GRID question type not found')
    return qt_resp.data['id']

@router.post("/create", response_model=TableGridQuestionOut, status_code=201)
def create_table_grid_question(data: TableGridQuestionIn):
    try:
        # Get TABLE_GRID type id
        table_grid_type_id = get_table_grid_type_id()
        # Get new question_id
        max_id_resp = supabase.table('test_pack_questions').select('question_id').order('question_id', desc=True).limit(1).execute()
        if max_id_resp.data and len(max_id_resp.data) > 0:
            new_id = max_id_resp.data[0]['question_id'] + 1
        else:
            new_id = 1
        # Find max question_number for this test_id
        max_qn_resp = supabase.table('test_pack_questions').select('question_number').eq('test_id', data.test_id).order('question_number', desc=True).limit(1).execute()
        if max_qn_resp.data and len(max_qn_resp.data) > 0 and max_qn_resp.data[0]['question_number'] is not None:
            new_question_number = max_qn_resp.data[0]['question_number'] + 1
        else:
            new_question_number = 1
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        # Insert question
        q_insert = supabase.table('test_pack_questions').insert({
            'question_id': new_id,
            'question_type': table_grid_type_id,
            'question': data.question,
            'selection_mode': data.selection_mode,
            'question_category': data.selection_mode,
            'row_labels': data.row_labels,
            'column_labels': data.column_labels,
            'row_order': data.row_order,
            'column_order': data.column_order,
            'first_column_header': data.first_column_header,
            'test_id': data.test_id,
            'difficulty': data.difficulty,
            'question_number': new_question_number,
            'is_active': data.is_active if data.is_active is not None else False,
            'created_by': data.created_by,
            'last_edited_by': data.last_edited_by,
            'created_at': now_utc,
            'updated_at': now_utc,
            'subject': data.subject,
            'question_category_id': data.question_category_id,
        }).execute()
        if not q_insert.data or not q_insert.data[0].get('question_id'):
            raise Exception(f'Failed to insert question: {q_insert}')
        question_id = q_insert.data[0]['question_id']
        # Insert answers
        answers_payload = [
            {
                'question_id': question_id,
                'row_index': a.row_index,
                'column_index': a.column_index,
                'is_correct': a.is_correct,
                'created_by': data.created_by,
                'last_edited_by': data.last_edited_by
            }
            for a in data.answer_matrix
        ]
        if answers_payload:
            supabase.table('test_pack_table_grid_answers').insert(answers_payload).execute()
        # Fetch and return
        return get_table_grid_question(question_id)
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f'Error creating TABLE_GRID question: {e}')

@router.get("/get/{question_id}", response_model=TableGridQuestionOut)
def get_table_grid_question(question_id: int):
    try:
        # Get TABLE_GRID type id
        table_grid_type_id = get_table_grid_type_id()
        # Fetch question
        q_resp = supabase.table('test_pack_questions').select('*').eq('question_id', question_id).eq('question_type', table_grid_type_id).single().execute()
        if not q_resp.data:
            raise HTTPException(status_code=404, detail="TABLE_GRID question not found")
        q = q_resp.data
        # Fetch answers
        answers_resp = supabase.table('test_pack_table_grid_answers').select('*').eq('question_id', question_id).execute()
        answer_matrix = [TableGridAnswerOut(**a) for a in answers_resp.data] if answers_resp.data else []
        return TableGridQuestionOut(
            question_id=q['question_id'],
            test_id=q['test_id'],
            question=q['question'],
            selection_mode=q['selection_mode'],
            row_labels=q['row_labels'],
            column_labels=q['column_labels'],
            row_order=q.get('row_order'),
            column_order=q.get('column_order'),
            first_column_header=q.get('first_column_header'),
            answer_matrix=answer_matrix,
            difficulty=q['difficulty'],
            question_number=q.get('question_number'),
            is_active=q.get('is_active'),
            created_by=q.get('created_by'),
            last_edited_by=q.get('last_edited_by'),
            created_at=q.get('created_at'),
            updated_at=q.get('updated_at'),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error fetching TABLE_GRID question: {e}')

@router.put("/put/{question_id}", response_model=TableGridQuestionOut)
def update_table_grid_question(question_id: int, data: TableGridQuestionIn):
    try:
        # Get TABLE_GRID type id
        table_grid_type_id = get_table_grid_type_id()
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        # Prepare update data
        update_data = {
            'question': data.question,
            'question_type': table_grid_type_id,
            'selection_mode': data.selection_mode,
            'question_category': data.selection_mode,
            'row_labels': data.row_labels,
            'column_labels': data.column_labels,
            'row_order': data.row_order,
            'column_order': data.column_order,
            'first_column_header': data.first_column_header,
            'test_id': data.test_id,
            'difficulty': data.difficulty,
            'last_edited_by': data.last_edited_by,
            'updated_at': now_utc
        }
        if data.question_number is not None:
            update_data['question_number'] = data.question_number
        if data.is_active is not None:
            update_data['is_active'] = data.is_active
        # Update question
        q_update = supabase.table('test_pack_questions').update(update_data).eq('question_id', question_id).execute()
        if not q_update.data:
            raise Exception('Failed to update question')
        # Delete old answers
        supabase.table('test_pack_table_grid_answers').delete().eq('question_id', question_id).execute()
        # Insert new answers
        answers_payload = [
            {
                'question_id': question_id,
                'row_index': a.row_index,
                'column_index': a.column_index,
                'is_correct': a.is_correct,
                'created_by': data.created_by,
                'last_edited_by': data.last_edited_by
            }
            for a in data.answer_matrix
        ]
        if answers_payload:
            supabase.table('test_pack_table_grid_answers').insert(answers_payload).execute()
        # Fetch and return
        return get_table_grid_question(question_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error updating TABLE_GRID question: {e}')

@router.delete("/delete/{question_id}")
def delete_table_grid_question(question_id: int):
    try:
        # Get TABLE_GRID type id
        table_grid_type_id = get_table_grid_type_id()
        # Verify question exists and is TABLE_GRID type
        q_resp = supabase.table('test_pack_questions').select('*').eq('question_id', question_id).eq('question_type', table_grid_type_id).execute()
        if not q_resp.data:
            raise HTTPException(status_code=404, detail="TABLE_GRID question not found")
        # Delete question (cascade will delete answers)
        del_resp = supabase.table('test_pack_questions').delete().eq('question_id', question_id).execute()
        if not del_resp.data:
            raise HTTPException(status_code=404, detail="Question not found or already deleted")
        return { 'question_id': question_id, 'message': 'TABLE_GRID question and all related answers deleted successfully' }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error deleting TABLE_GRID question: {e}')

@router.get("/get/{test_id}", response_model=List[TableGridQuestionOut])
def list_table_grid_questions(test_id: int):
    try:
        # Get TABLE_GRID type id
        table_grid_type_id = get_table_grid_type_id()
        # Fetch all TABLE_GRID questions for this test
        q_resp = supabase.table('test_pack_questions').select('*').eq('test_id', test_id).eq('question_type', table_grid_type_id).order('question_number').execute()
        questions = []
        for q in q_resp.data:
            answers_resp = supabase.table('test_pack_table_grid_answers').select('*').eq('question_id', q['question_id']).execute()
            answer_matrix = [TableGridAnswerOut(**a) for a in answers_resp.data] if answers_resp.data else []
            questions.append(TableGridQuestionOut(
                question_id=q['question_id'],
                test_id=q['test_id'],
                question=q['question'],
                selection_mode=q['selection_mode'],
                row_labels=q['row_labels'],
                column_labels=q['column_labels'],
                row_order=q.get('row_order'),
                column_order=q.get('column_order'),
                first_column_header=q.get('first_column_header'),
                answer_matrix=answer_matrix,
                difficulty=q['difficulty'],
                question_number=q.get('question_number'),
                is_active=q.get('is_active'),
                created_by=q.get('created_by'),
                last_edited_by=q.get('last_edited_by'),
                created_at=q.get('created_at'),
                updated_at=q.get('updated_at'),
            ))
        return questions
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Error listing TABLE_GRID questions: {e}') 