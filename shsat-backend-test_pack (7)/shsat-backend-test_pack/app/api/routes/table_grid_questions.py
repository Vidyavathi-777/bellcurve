from fastapi import APIRouter, HTTPException, Path
from typing import List
from app.db.supabase import supabase
from app.models.pre_shsat_question import TableGridQuestionCreate, TableGridQuestionUpdate, TableGridQuestionOut, TableGridAnswer
import datetime

router = APIRouter()

@router.post("/create", response_model=TableGridQuestionOut)
async def create_table_grid_question(payload: TableGridQuestionCreate):
    try:
        print(f"🔵 Received Table Grid creation payload:")
        print(f"🔵 Question: {payload.question}")
        print(f"🔵 Selection mode: {payload.selection_mode}")
        print(f"🔵 Row labels: {payload.row_labels}")
        print(f"🔵 Column labels: {payload.column_labels}")
        print(f"🔵 Answers: {payload.answers}")
        
        # Get the current UTC timestamp
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()

        # Insert the new question into the database
        q_insert = supabase.table("pre_shsat_questions_clone").insert({
            "question": payload.question,
            "selection_mode": payload.selection_mode,
            "row_labels": payload.row_labels,
            "column_labels": payload.column_labels,
            "row_order": payload.row_order,
            "column_order": payload.column_order,
            "first_column_header": payload.first_column_header,
            "question_type": "TABLE_GRID",
            "question_category": payload.selection_mode,  # single or multi
            "created_by": payload.created_by,
            "last_edited_by": payload.last_edited_by,
            "created_at": now_utc
        }).execute()

        if not q_insert.data or not q_insert.data[0].get("id"):
            raise HTTPException(status_code=500, detail="Failed to create table grid question")

        question_id = q_insert.data[0]["id"]
        print(f"🔵 Created question with ID: {question_id}")
        
        answer_rows = []
        for ans in payload.answers:
            answer_rows.append({
                "question_id": question_id,
                "row_index": ans.row_index,
                "column_index": ans.column_index,
                "is_correct": ans.is_correct,
                "created_by": payload.created_by,
                "last_edited_by": payload.last_edited_by
            })

        # Insert the answers into the database
        if answer_rows:
            print(f"🔵 Inserting {len(answer_rows)} answers")
            answers_insert = supabase.table("pre_shsat_table_grid_answers").insert(answer_rows).execute()
            print(f"🔵 Answers inserted successfully")

        # Fetch the question and answers to return
        q = supabase.table("pre_shsat_questions_clone").select("*", count="exact").eq("id", question_id).single().execute()
        answers = supabase.table("pre_shsat_table_grid_answers").select("*").eq("question_id", question_id).execute()
        answer_matrix = [TableGridAnswer(**a) for a in answers.data]

        print(f"🔵 Successfully created Table Grid question")
        return TableGridQuestionOut(
            id=q.data["id"],
            question=q.data["question"],
            selection_mode=q.data["selection_mode"],
            row_labels=q.data["row_labels"],
            column_labels=q.data["column_labels"],
            row_order=q.data.get("row_order"),
            column_order=q.data.get("column_order"),
            first_column_header=q.data.get("first_column_header"),
            answer_matrix=answer_matrix,
            created_by=q.data.get("created_by", ""),
            last_edited_by=q.data.get("last_edited_by", ""),
            updated_at=q.data.get("updated_at"),
        )
    except Exception as e:
        print(f"❌ Error creating Table Grid question: {str(e)}")
        print(f"❌ Error type: {type(e).__name__}")
        # If it's a validation error, preserve the original error message
        if hasattr(e, 'errors'):
            print(f"❌ Validation errors: {e.errors()}")
        raise HTTPException(status_code=422, detail=str(e))

@router.get("/get-details/{question_id}", response_model=TableGridQuestionOut)
async def get_table_grid_question(question_id: int):
    # Fetch the question from the database
    q = supabase.table("pre_shsat_questions_clone").select("*", count="exact").eq("id", question_id).single().execute()

    if not q.data:
        raise HTTPException(status_code=404, detail="Table grid question not found")

    # Fetch the answers associated with the question
    answers = supabase.table("pre_shsat_table_grid_answers").select("*").eq("question_id", question_id).execute()
    answer_matrix = [TableGridAnswer(**a) for a in answers.data]

    return TableGridQuestionOut(
        id=q.data["id"],
        question=q.data["question"],
        selection_mode=q.data["selection_mode"],
        row_labels=q.data["row_labels"],
        column_labels=q.data["column_labels"],
        row_order=q.data.get("row_order"),
        column_order=q.data.get("column_order"),
        first_column_header=q.data.get("first_column_header"),
        answer_matrix=answer_matrix,
        created_by=q.data.get("created_by", ""),
        last_edited_by=q.data.get("last_edited_by", ""),
        updated_at=q.data.get("updated_at"),
    )

@router.put("/update/{question_id}", response_model=TableGridQuestionOut)
async def update_table_grid_question(
    payload: TableGridQuestionUpdate,
    question_id: int = Path(..., title="The ID of the question", description="Question ID to be updated")
):
    # Log received question_id for debugging
    print(f"Received question_id: {question_id}")  # Debugging line
    
    # Get the current UTC timestamp
    now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()

    # Update the question in the database
    q_update = supabase.table("pre_shsat_questions_clone").update({
        "question": payload.question,
        "selection_mode": payload.selection_mode,
        "row_labels": payload.row_labels,
        "column_labels": payload.column_labels,
        "row_order": payload.row_order,
        "column_order": payload.column_order,
        "first_column_header": payload.first_column_header,
        "question_category": payload.selection_mode,  # single or multi
        "last_edited_by": payload.last_edited_by,
        "updated_at": now_utc
    }).eq("id", question_id).execute()

    if not q_update.data:
        raise HTTPException(status_code=404, detail="Table grid question not found for update")

    # Delete existing answers for the question
    supabase.table("pre_shsat_table_grid_answers").delete().eq("question_id", question_id).execute()

    # Prepare new answers based on the payload
    answer_rows = []
    for ans in payload.answers:
        answer_rows.append({
            "question_id": question_id,
            "row_index": ans.row_index,
            "column_index": ans.column_index,
            "is_correct": ans.is_correct,
            "created_by": ans.created_by if hasattr(ans, 'created_by') and ans.created_by else payload.last_edited_by,
            "last_edited_by": payload.last_edited_by,
            "updated_at": now_utc
        })
    
    # Insert the new answers into the database
    if answer_rows:
        supabase.table("pre_shsat_table_grid_answers").insert(answer_rows).execute()

    # Fetch the updated question and its associated answers
    q = supabase.table("pre_shsat_questions_clone").select("*", count="exact").eq("id", question_id).single().execute()
    if not q.data:
        raise HTTPException(status_code=404, detail="Table grid question not found after update")

    answers = supabase.table("pre_shsat_table_grid_answers").select("*").eq("question_id", question_id).execute()
    answer_matrix = [TableGridAnswer(**a) for a in answers.data]

    # Return the updated question with answers
    return TableGridQuestionOut(
        id=q.data["id"],
        question=q.data["question"],
        selection_mode=q.data["selection_mode"],
        row_labels=q.data["row_labels"],
        column_labels=q.data["column_labels"],
        row_order=q.data.get("row_order"),
        column_order=q.data.get("column_order"),
        first_column_header=q.data.get("first_column_header"),
        answer_matrix=answer_matrix,
        created_by=q.data.get("created_by", ""),
        last_edited_by=q.data.get("last_edited_by", ""),
        updated_at=q.data.get("updated_at"),
    )

@router.delete("/delete/{question_id}")
async def delete_table_grid_question(question_id: int = Path(..., title="The ID of the question", description="Question ID to delete")):
    """
    Delete a TABLE_GRID question and all its related data.
    
    This will cascade delete:
    - Table grid answers
    """
    try:
        print(f"🔵 Deleting Table Grid question ID: {question_id}")
        
        # Verify question exists and is TABLE_GRID type
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).eq("question_type", "TABLE_GRID").execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="TABLE_GRID question not found")
        
        # Delete the main question - cascade will handle table grid answers
        response = supabase.table("pre_shsat_questions_clone").delete().eq("id", question_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Question not found or already deleted")
            
        print(f"🔵 Successfully deleted Table Grid question")
        return {
            "status": "success", 
            "message": f"TABLE_GRID question {question_id} and all related data deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error deleting Table Grid question: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete TABLE_GRID question: {str(e)}")