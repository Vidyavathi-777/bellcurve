from typing import List, Dict, Optional, Any
from uuid import UUID
from app.db.supabase import supabase
from app.models.quiz import (
    QuizQuestion,
    QuizAnswer,
    QuizAttemptCreate,
    QuizResult,
    QuizState,
    QuizSubmission
)
from app.services.email_service import send_quiz_results_email
import logging
import json
import traceback

class QuizService:
    @staticmethod
    async def get_questions() -> List[QuizQuestion]:
        """Get all quiz questions from Supabase"""
        response = await supabase.table("quiz_questions").select("*").execute()
        return [QuizQuestion(**q) for q in response.data]

    @staticmethod
    async def save_quiz_state(user_id: UUID, state: Dict[str, Any]) -> None:
        """Save quiz state to Supabase"""
        await supabase.table("quiz_attempts").upsert({
            "user_id": str(user_id),
            "state": state
        }).execute()

    @staticmethod
    async def get_quiz_state(user_id: UUID) -> Optional[QuizState]:
        """Get saved quiz state from Supabase"""
        response = await supabase.table("quiz_attempts").select("*").eq("user_id", str(user_id)).execute()
        if response.data:
            return QuizState(**response.data[0]["state"])
        return None

    @staticmethod
    async def submit_quiz(attempt: QuizAttemptCreate) -> QuizResult:
        """Submit quiz answers and calculate results"""
        try:
            # Get all questions to calculate score
            questions = await QuizService.get_questions()
            question_map = {str(q.id): q for q in questions}
            
            # Calculate score
            score = 0
            answers_with_explanations = []
            
            for answer in attempt.answers:
                question = question_map[str(answer.question_id)]
                is_correct = answer.selected_option == question.correct_answer
                if is_correct:
                    score += 1
                
                answers_with_explanations.append({
                    'question': question.question,
                    'selected_answer': answer.selected_option,
                    'correct_answer': question.correct_answer,
                    'explanation': question.explanation,
                    'is_correct': is_correct
                })

            # Calculate percentage
            total_questions = len(questions)
            percentage = (score / total_questions) * 100

            # Save attempt
            await supabase.table('quiz_attempts').insert({
                'user_id': str(attempt.user_id),
                'answers': [answer.dict() for answer in attempt.answers],
                'score': score,
                'completed': True
            }).execute()

            # Create result
            result = QuizResult(
                score=score,
                total_questions=total_questions,
                percentage=percentage,
                answers=answers_with_explanations
            )

            return result
        except Exception as e:
            print(f"Error submitting quiz: {str(e)}")
            raise

    @staticmethod
    async def send_results_email(email: str, result: QuizResult) -> None:
        """Send quiz results via email"""
        try:
            await send_quiz_results_email(email, result)
        except Exception as e:
            print(f"Error sending results email: {str(e)}")
            raise

async def calculate_score(submission: QuizSubmission) -> QuizResult:
    """Calculate quiz score and prepare results"""
    try:
        # Get all questions
        questions = await QuizService.get_questions()
        logging.info(f"Retrieved {len(questions)} questions from database")
        
        # Calculate score
        score = 0
        answers = []
        
        for answer in submission.answers:
            question = next((q for q in questions if q.id == answer.question_id), None)
            if not question:
                logging.warning(f"Question {answer.question_id} not found")
                continue
                
            is_correct = answer.selected_answer == question.correct_answer
            if is_correct:
                score += 1
                
            answer_data = {
                "question": question.question,
                "selected_answer": answer.selected_answer,
                "correct_answer": question.correct_answer,
                "is_correct": is_correct,
                "explanation": question.explanation
            }
            answers.append(answer_data)
            logging.debug(f"Processed answer for question {answer.question_id}: {json.dumps(answer_data)}")
        
        # Calculate percentage
        total_questions = len(questions)
        percentage = (score / total_questions) * 100 if total_questions > 0 else 0
        
        result = QuizResult(
            score=score,
            total_questions=total_questions,
            percentage=percentage,
            answers=answers
        )
        
        logging.info(f"Quiz result calculated - Score: {score}/{total_questions} ({percentage:.1f}%)")
        logging.debug(f"Full result: {json.dumps(result.dict(), indent=2)}")
        
        return result
        
    except Exception as e:
        logging.error(f"Error calculating quiz score: {str(e)}")
        logging.error(f"Traceback: {traceback.format_exc()}")
        raise 