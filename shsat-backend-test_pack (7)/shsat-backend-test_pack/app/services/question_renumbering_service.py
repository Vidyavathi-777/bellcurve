from app.db.supabase import supabase
from typing import List, Dict, Any
import logging

class QuestionRenumberingService:
    """
    Service for handling automatic question renumbering operations.
    This service works with the database trigger to ensure questions are properly sequenced.
    """
    
    @staticmethod
    def cleanup_existing_sequences() -> List[Dict[str, Any]]:
        """
        Clean up existing gaps in question_number sequences for all test_ids.
        This should be run once after implementing the trigger to fix any existing data.
        
        Returns:
            List of dictionaries with test_id and questions_renumbered count
        """
        try:
            result = supabase.rpc('cleanup_question_number_sequences').execute()
            return result.data if result.data else []
        except Exception as e:
            logging.error(f"Error cleaning up question sequences: {e}")
            raise
    
    @staticmethod
    def get_question_sequence_for_test(test_id: int) -> List[Dict[str, Any]]:
        """
        Get the current question sequence for a specific test_id.
        
        Args:
            test_id: The test ID to get questions for
            
        Returns:
            List of questions with their question_numbers
        """
        try:
            result = supabase.table("test_pack_questions") \
                .select("question_id, question_number, prompt") \
                .eq("test_id", test_id) \
                .order("question_number") \
                .execute()
            return result.data if result.data else []
        except Exception as e:
            logging.error(f"Error getting question sequence for test {test_id}: {e}")
            raise
    
    @staticmethod
    def verify_sequence_integrity(test_id: int) -> Dict[str, Any]:
        """
        Verify that the question sequence for a test_id is continuous without gaps.
        
        Args:
            test_id: The test ID to verify
            
        Returns:
            Dictionary with verification results
        """
        try:
            questions = QuestionRenumberingService.get_question_sequence_for_test(test_id)
            
            if not questions:
                return {
                    "test_id": test_id,
                    "is_valid": True,
                    "total_questions": 0,
                    "gaps": [],
                    "message": "No questions found for this test"
                }
            
            gaps = []
            expected_number = 1
            
            for question in questions:
                current_number = question.get("question_number")
                if current_number != expected_number:
                    gaps.append({
                        "expected": expected_number,
                        "actual": current_number,
                        "question_id": question.get("question_id")
                    })
                expected_number += 1
            
            return {
                "test_id": test_id,
                "is_valid": len(gaps) == 0,
                "total_questions": len(questions),
                "gaps": gaps,
                "message": f"Found {len(gaps)} gaps in sequence" if gaps else "Sequence is valid"
            }
        except Exception as e:
            logging.error(f"Error verifying sequence integrity for test {test_id}: {e}")
            raise
    
    @staticmethod
    def get_all_test_sequences() -> List[Dict[str, Any]]:
        """
        Get question sequences for all test_ids in the database.
        
        Returns:
            List of test sequences with their question counts
        """
        try:
            result = supabase.table("test_pack_questions") \
                .select("test_id, question_id, question_number") \
                .not_.is_("test_id", "null") \
                .order("test_id, question_number") \
                .execute()
            
            if not result.data:
                return []
            
            # Group by test_id
            test_sequences = {}
            for question in result.data:
                test_id = question["test_id"]
                if test_id not in test_sequences:
                    test_sequences[test_id] = []
                test_sequences[test_id].append(question)
            
            # Convert to list format
            sequences = []
            for test_id, questions in test_sequences.items():
                sequences.append({
                    "test_id": test_id,
                    "question_count": len(questions),
                    "questions": questions
                })
            
            return sequences
        except Exception as e:
            logging.error(f"Error getting all test sequences: {e}")
            raise
    
    @staticmethod
    def test_trigger_with_sample_deletion(test_id: int, question_id: int) -> Dict[str, Any]:
        """
        Test the trigger by temporarily deleting and restoring a question.
        This is for testing purposes only.
        
        Args:
            test_id: The test ID
            question_id: The question ID to test deletion
            
        Returns:
            Dictionary with test results
        """
        try:
            # Get sequence before deletion
            before_sequence = QuestionRenumberingService.get_question_sequence_for_test(test_id)
            
            # Get the question to be deleted
            question_data = supabase.table("test_pack_questions") \
                .select("*") \
                .eq("question_id", question_id) \
                .single() \
                .execute()
            
            if not question_data.data:
                raise ValueError(f"Question {question_id} not found")
            
            deleted_question = question_data.data
            deleted_question_number = deleted_question.get("question_number")
            
            # Delete the question (this will trigger the renumbering)
            delete_result = supabase.table("test_pack_questions") \
                .delete() \
                .eq("question_id", question_id) \
                .execute()
            
            # Get sequence after deletion
            after_sequence = QuestionRenumberingService.get_question_sequence_for_test(test_id)
            
            # Restore the question (for testing purposes)
            # Remove the id field to avoid conflicts
            restore_data = {k: v for k, v in deleted_question.items() if k != 'id'}
            restore_data['question_number'] = deleted_question_number  # Keep original number
            
            restore_result = supabase.table("test_pack_questions") \
                .insert(restore_data) \
                .execute()
            
            # Get final sequence
            final_sequence = QuestionRenumberingService.get_question_sequence_for_test(test_id)
            
            return {
                "test_id": test_id,
                "deleted_question_id": question_id,
                "deleted_question_number": deleted_question_number,
                "before_count": len(before_sequence),
                "after_count": len(after_sequence),
                "final_count": len(final_sequence),
                "trigger_worked": len(after_sequence) == len(before_sequence) - 1,
                "before_sequence": before_sequence,
                "after_sequence": after_sequence,
                "final_sequence": final_sequence
            }
        except Exception as e:
            logging.error(f"Error testing trigger: {e}")
            raise 