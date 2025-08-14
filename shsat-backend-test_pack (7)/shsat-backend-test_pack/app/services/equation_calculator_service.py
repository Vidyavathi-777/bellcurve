from typing import List, Optional, Dict, Any
from app.db.supabase import supabase
from app.models.pre_shsat_question import (
    EquationCalculatorQuestionCreate,
    EquationCalculatorQuestionUpdate,
    EquationCalculatorQuestionOut,
    EquationCalculatorAnswerOut,
    EquationCalculatorAnswer
)
import logging
import json

logger = logging.getLogger(__name__)

class EquationCalculatorService:
    def __init__(self):
        self.db = supabase

    async def create_question(self, question_data: EquationCalculatorQuestionCreate) -> EquationCalculatorQuestionOut:
        """Create a new equation calculator question with answers stored in JSONB"""
        try:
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
            
            # Store answers in the choices field as JSONB
            question_dict["choices"] = {
                "equation_answers": answers_jsonb
            }
            
            # Store primary answer in correct_answer field for compatibility
            primary_answer = next((ans.answer for ans in question_data.correct_answers if ans.is_primary), 
                                question_data.correct_answers[0].answer)
            question_dict["correct_answer"] = primary_answer
            
            # Insert the question
            question_response = self.db.table("pre_shsat_questions_clone").insert(question_dict).execute()
            
            if not question_response.data:
                raise Exception("Failed to create question")
            
            question_id = question_response.data[0]["id"]
            
            # Fetch the complete question with answers
            return await self.get_question(question_id)
            
        except Exception as e:
            logger.error(f"Error creating equation calculator question: {str(e)}")
            raise

    async def get_question(self, question_id: int) -> Optional[EquationCalculatorQuestionOut]:
        """Get an equation calculator question by ID with its answers"""
        try:
            # Get the main question
            question_response = self.db.table("pre_shsat_questions_clone").select(
                "*, pre_shsat_topics(title), pre_shsat_sub_topics(title)"
            ).eq("id", question_id).execute()
            
            if not question_response.data:
                return None
            
            question = question_response.data[0]
            
            # Extract answers from JSONB choices field
            answers = []
            if question.get("choices") and question["choices"].get("equation_answers"):
                for answer_data in question["choices"]["equation_answers"]:
                    answer_out = {
                        "id": answer_data.get("id", 0),
                        "question_id": question["id"],
                        "answer": answer_data["answer"],
                        "is_primary": answer_data.get("is_primary", False),
                        "created_by": answer_data.get("created_by"),
                        "last_edited_by": answer_data.get("last_edited_by"),
                        "created_at": question.get("created_at"),
                        "updated_at": question.get("updated_at")
                    }
                    answers.append(answer_out)
            
            # Transform to output format
            question_out = {
                "id": question["id"],
                "question": question["question"],
                "correct_answers": answers,
                "explanation": question.get("explanation"),
                "question_type": question["question_type"],
                "question_category": question["question_category"],
                "chapter_number": question.get("chapter_number"),
                "topic_id": question.get("topic_id"),
                "sub_topic_id": question.get("sub_topic_id"),
                "page_number": question.get("page_number"),
                "question_number": question.get("question_number"),
                "question_image_url": question.get("question_image_url"),
                "created_by": question.get("created_by"),
                "last_edited_by": question.get("last_edited_by"),
                "created_at": question.get("created_at"),
                "updated_at": question.get("updated_at"),
                "topic_title": question.get("pre_shsat_topics", {}).get("title") if question.get("pre_shsat_topics") else None,
                "sub_topic_title": question.get("pre_shsat_sub_topics", {}).get("title") if question.get("pre_shsat_sub_topics") else None
            }
            
            return EquationCalculatorQuestionOut(**question_out)
            
        except Exception as e:
            logger.error(f"Error getting equation calculator question {question_id}: {str(e)}")
            raise

    async def update_question(self, question_id: int, update_data: EquationCalculatorQuestionUpdate) -> Optional[EquationCalculatorQuestionOut]:
        """Update an equation calculator question"""
        try:
            # Check if question exists
            existing_question = await self.get_question(question_id)
            if not existing_question:
                return None
            
            # Prepare update data
            question_update = update_data.dict(exclude={'correct_answers'}, exclude_none=True)
            
            # Update answers if provided
            if update_data.correct_answers is not None:
                # Convert answers to JSONB format
                answers_jsonb = []
                for i, answer in enumerate(update_data.correct_answers):
                    answer_dict = {
                        "id": i + 1,
                        "answer": answer.answer,
                        "is_primary": answer.is_primary,
                        "created_by": answer.created_by,
                        "last_edited_by": answer.last_edited_by
                    }
                    answers_jsonb.append(answer_dict)
                
                # Update choices field
                question_update["choices"] = {
                    "equation_answers": answers_jsonb
                }
                
                # Update primary answer in correct_answer field
                primary_answer = next((ans.answer for ans in update_data.correct_answers if ans.is_primary), 
                                    update_data.correct_answers[0].answer)
                question_update["correct_answer"] = primary_answer
            
            # Perform the update
            if question_update:
                self.db.table("pre_shsat_questions_clone").update(question_update).eq("id", question_id).execute()
            
            # Return updated question
            return await self.get_question(question_id)
            
        except Exception as e:
            logger.error(f"Error updating equation calculator question {question_id}: {str(e)}")
            raise

    async def delete_question(self, question_id: int) -> bool:
        """Delete an equation calculator question"""
        try:
            # Check if question exists
            existing_question = await self.get_question(question_id)
            if not existing_question:
                return False
            
            # Delete the question
            response = self.db.table("pre_shsat_questions_clone").delete().eq("id", question_id).execute()
            
            return len(response.data) > 0
            
        except Exception as e:
            logger.error(f"Error deleting equation calculator question {question_id}: {str(e)}")
            raise

    async def get_questions_by_chapter(self, chapter_number: int, limit: int = 50, offset: int = 0) -> List[EquationCalculatorQuestionOut]:
        """Get equation calculator questions by chapter number"""
        try:
            # Get questions for the chapter
            questions_response = self.db.table("pre_shsat_questions_clone").select("id").eq("chapter_number", chapter_number).eq("question_type", "EQUATION_CALCULATOR").range(offset, offset + limit - 1).execute()
            
            questions = []
            for question in questions_response.data:
                question_out = await self.get_question(question["id"])
                if question_out:
                    questions.append(question_out)
            
            return questions
            
        except Exception as e:
            logger.error(f"Error getting equation calculator questions for chapter {chapter_number}: {str(e)}")
            raise

    async def get_questions_by_topic(self, topic_id: int, limit: int = 50, offset: int = 0) -> List[EquationCalculatorQuestionOut]:
        """Get equation calculator questions by topic ID"""
        try:
            # Get questions for the topic
            questions_response = self.db.table("pre_shsat_questions_clone").select("id").eq("topic_id", topic_id).eq("question_type", "EQUATION_CALCULATOR").range(offset, offset + limit - 1).execute()
            
            questions = []
            for question in questions_response.data:
                question_out = await self.get_question(question["id"])
                if question_out:
                    questions.append(question_out)
            
            return questions
            
        except Exception as e:
            logger.error(f"Error getting equation calculator questions for topic {topic_id}: {str(e)}")
            raise

    async def search_questions(self, search_term: str, limit: int = 50, offset: int = 0) -> List[EquationCalculatorQuestionOut]:
        """Search equation calculator questions by question text"""
        try:
            # Search questions containing the search term
            questions_response = self.db.table("pre_shsat_questions_clone").select("id").eq("question_type", "EQUATION_CALCULATOR").ilike("question", f"%{search_term}%").range(offset, offset + limit - 1).execute()
            
            questions = []
            for question in questions_response.data:
                question_out = await self.get_question(question["id"])
                if question_out:
                    questions.append(question_out)
            
            return questions
            
        except Exception as e:
            logger.error(f"Error searching equation calculator questions: {str(e)}")
            raise 