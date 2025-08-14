from typing import List, Optional, Dict, Any
from app.db.supabase import supabase
from app.models.test_pack_equation_calculator import (
    TestPackEquationCalculatorQuestionCreate,
    TestPackEquationCalculatorQuestionUpdate,
    TestPackEquationCalculatorQuestionOut,
    TestPackEquationCalculatorAnswerOut
)

class TestPackEquationCalculatorService:
    def __init__(self):
        self.db = supabase

    def _get_equation_calculator_type_id(self) -> int:
        """Get the question type ID for EQUATION_CALCULATOR from test_pack_question_type table"""
        # EQUATION_CALCULATOR has ID 51 in the test_pack_question_type table
        return 51

    def create_question(self, question_data: TestPackEquationCalculatorQuestionCreate) -> TestPackEquationCalculatorQuestionOut:
        """Create a new test pack equation calculator question"""
        try:
            # Generate next question_id (sequential integer)
            max_id_resp = self.db.table("test_pack_questions").select("question_id").order("question_id", desc=True).limit(1).execute()
            next_question_id = 1
            if max_id_resp.data and len(max_id_resp.data) > 0 and max_id_resp.data[0]["question_id"]:
                next_question_id = max_id_resp.data[0]["question_id"] + 1

            # Generate next question_number for this test_id (sequential numbering within test)
            test_id = question_data.test_id
            max_qn_resp = self.db.table("test_pack_questions").select("question_number").eq("test_id", test_id).order("question_number", desc=True).limit(1).execute()
            next_question_number = 1
            if max_qn_resp.data and len(max_qn_resp.data) > 0 and max_qn_resp.data[0]["question_number"]:
                next_question_number = max_qn_resp.data[0]["question_number"] + 1

            # Convert answers to JSONB format for storage
            answers_jsonb = []
            for i, answer in enumerate(question_data.correct_answers):
                answer_dict = {
                    "id": i + 1,
                    "answer": answer.answer,
                    "is_primary": answer.is_primary,
                    "created_by": answer.created_by,
                    "last_edited_by": answer.last_edited_by
                }
                answers_jsonb.append(answer_dict)

            # Prepare question data
            question_dict = question_data.dict(exclude={'correct_answers'})

            # Add the generated question_id and question_number
            question_dict["question_id"] = next_question_id
            question_dict["question_number"] = next_question_number

            # Store answers in the choices field as JSONB
            question_dict["choices"] = {
                "equation_answers": answers_jsonb
            }

            # Store primary answer in correct_answer field for compatibility
            primary_answer = next((ans.answer for ans in question_data.correct_answers if ans.is_primary),
                                question_data.correct_answers[0].answer)
            question_dict["correct_answer"] = primary_answer

            # Set question type ID
            question_dict["question_type"] = self._get_equation_calculator_type_id()

            # Insert the question
            question_response = self.db.table("test_pack_questions").insert(question_dict).execute()
            
            if not question_response.data:
                raise Exception("Failed to create question")

            # Return the created question
            return self.get_question(next_question_id)

        except Exception as e:
            raise Exception(f"Error creating question: {str(e)}")

    def get_question(self, question_id: int) -> TestPackEquationCalculatorQuestionOut:
        """Get a test pack equation calculator question by question_id"""
        try:
            response = self.db.table("test_pack_questions").select("*").eq("question_id", question_id).eq("question_type", self._get_equation_calculator_type_id()).single().execute()
            
            if not response.data:
                raise Exception("Question not found")

            question_data = response.data
            return self._format_question_response(question_data)

        except Exception as e:
            raise Exception(f"Error retrieving question: {str(e)}")

    def update_question(self, question_id: int, question_data: TestPackEquationCalculatorQuestionUpdate) -> TestPackEquationCalculatorQuestionOut:
        """Update a test pack equation calculator question"""
        try:
            # Get existing question to verify it exists
            existing_question = self.get_question(question_id)
            
            # Prepare update data
            update_data = question_data.dict(exclude_unset=True)
            
            # Handle correct_answers if provided
            if question_data.correct_answers is not None:
                answers_jsonb = []
                for i, answer in enumerate(question_data.correct_answers):
                    answer_dict = {
                        "id": i + 1,
                        "answer": answer.answer,
                        "is_primary": answer.is_primary,
                        "created_by": answer.created_by,
                        "last_edited_by": answer.last_edited_by
                    }
                    answers_jsonb.append(answer_dict)

                update_data["choices"] = {
                    "equation_answers": answers_jsonb
                }

                # Update primary answer
                primary_answer = next((ans.answer for ans in question_data.correct_answers if ans.is_primary),
                                    question_data.correct_answers[0].answer)
                update_data["correct_answer"] = primary_answer

            # Remove correct_answers from update_data as it's not a database field
            update_data.pop("correct_answers", None)

            # Update the question using question_id
            response = self.db.table("test_pack_questions").update(update_data).eq("question_id", question_id).execute()
            
            if not response.data:
                raise Exception("Failed to update question")

            return self.get_question(question_id)

        except Exception as e:
            raise Exception(f"Error updating question: {str(e)}")

    def delete_question(self, question_id: int) -> bool:
        """Delete a test pack equation calculator question"""
        try:
            response = self.db.table("test_pack_questions").delete().eq("question_id", question_id).eq("question_type", self._get_equation_calculator_type_id()).execute()
            return len(response.data) > 0
        except Exception as e:
            raise Exception(f"Error deleting question: {str(e)}")

    def get_questions_by_test(self, test_id: int, limit: int = 10, offset: int = 0) -> Dict[str, Any]:
        """Get equation calculator questions by test ID"""
        try:
            response = self.db.table("test_pack_questions").select("*").eq("test_id", test_id).eq("question_type", self._get_equation_calculator_type_id()).range(offset, offset + limit - 1).execute()
            
            questions = [self._format_question_response(q) for q in response.data]
            
            # Get total count
            count_response = self.db.table("test_pack_questions").select("id", count="exact").eq("test_id", test_id).eq("question_type", self._get_equation_calculator_type_id()).execute()
            total = count_response.count if count_response.count is not None else 0

            return {
                "questions": questions,
                "total": total,
                "limit": limit,
                "offset": offset
            }

        except Exception as e:
            raise Exception(f"Error retrieving questions by test: {str(e)}")

    def search_questions(self, query: str, limit: int = 10, offset: int = 0) -> Dict[str, Any]:
        """Search equation calculator questions"""
        try:
            response = self.db.table("test_pack_questions").select("*").eq("question_type", self._get_equation_calculator_type_id()).ilike("question", f"%{query}%").range(offset, offset + limit - 1).execute()
            
            questions = [self._format_question_response(q) for q in response.data]
            
            # Get total count
            count_response = self.db.table("test_pack_questions").select("id", count="exact").eq("question_type", self._get_equation_calculator_type_id()).ilike("question", f"%{query}%").execute()
            total = count_response.count if count_response.count is not None else 0

            return {
                "questions": questions,
                "total": total,
                "limit": limit,
                "offset": offset
            }

        except Exception as e:
            raise Exception(f"Error searching questions: {str(e)}")

    def get_all_questions(self, limit: int = 10, offset: int = 0) -> Dict[str, Any]:
        """Get all equation calculator questions"""
        try:
            response = self.db.table("test_pack_questions").select("*").eq("question_type", self._get_equation_calculator_type_id()).range(offset, offset + limit - 1).execute()
            
            questions = [self._format_question_response(q) for q in response.data]
            
            # Get total count
            count_response = self.db.table("test_pack_questions").select("id", count="exact").eq("question_type", self._get_equation_calculator_type_id()).execute()
            total = count_response.count if count_response.count is not None else 0

            return {
                "questions": questions,
                "total": total,
                "limit": limit,
                "offset": offset
            }

        except Exception as e:
            raise Exception(f"Error retrieving all questions: {str(e)}")

    def _format_question_response(self, question_data: Dict[str, Any]) -> TestPackEquationCalculatorQuestionOut:
        """Format database response to output model"""
        # Extract answers from choices JSONB
        correct_answers = []
        if question_data.get("choices") and "equation_answers" in question_data["choices"]:
            for answer_data in question_data["choices"]["equation_answers"]:
                answer = TestPackEquationCalculatorAnswerOut(
                    id=answer_data.get("id", 0),
                    question_id=question_data["question_id"],
                    answer=answer_data["answer"],
                    is_primary=answer_data["is_primary"],
                    created_by=answer_data.get("created_by"),
                    last_edited_by=answer_data.get("last_edited_by"),
                    created_at=question_data.get("created_at"),
                    updated_at=question_data.get("updated_at")
                )
                correct_answers.append(answer)

        return TestPackEquationCalculatorQuestionOut(
            id=question_data["id"],
            question_id=question_data["question_id"],  # This is the bigint field
            question=question_data["question"],
            correct_answers=correct_answers,
            test_id=question_data.get("test_id"),
            question_number=question_data.get("question_number"),
            page_number=question_data.get("page_number"),
            question_image_url=question_data.get("question_image_url"),
            is_active=question_data.get("is_active", True),
            subject=question_data.get("subject"),
            difficulty=question_data.get("difficulty"),
            question_type=question_data.get("question_type"),
            question_category_id=question_data.get("question_category_id"),
            created_by=question_data.get("created_by"),
            last_edited_by=question_data.get("last_edited_by"),
            created_at=question_data.get("created_at"),
            updated_at=question_data.get("updated_at")
        )