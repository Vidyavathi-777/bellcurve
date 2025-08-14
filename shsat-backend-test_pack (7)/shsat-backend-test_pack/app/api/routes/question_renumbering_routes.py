from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Any
from app.services.question_renumbering_service import QuestionRenumberingService
import logging

router = APIRouter(prefix="/question-renumbering", tags=["Question Renumbering"])

@router.post("/cleanup-sequences")
async def cleanup_existing_sequences():
    """
    Clean up existing gaps in question_number sequences for all test_ids.
    This should be run once after implementing the trigger to fix any existing data.
    """
    try:
        results = QuestionRenumberingService.cleanup_existing_sequences()
        return {
            "message": "Question sequences cleaned up successfully",
            "results": results,
            "total_tests_processed": len(results)
        }
    except Exception as e:
        logging.error(f"Error in cleanup_sequences: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/verify/{test_id}")
async def verify_sequence_integrity(test_id: int):
    """
    Verify that the question sequence for a specific test_id is continuous without gaps.
    """
    try:
        result = QuestionRenumberingService.verify_sequence_integrity(test_id)
        return result
    except Exception as e:
        logging.error(f"Error in verify_sequence_integrity: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sequence/{test_id}")
async def get_question_sequence(test_id: int):
    """
    Get the current question sequence for a specific test_id.
    """
    try:
        sequence = QuestionRenumberingService.get_question_sequence_for_test(test_id)
        return {
            "test_id": test_id,
            "question_count": len(sequence),
            "sequence": sequence
        }
    except Exception as e:
        logging.error(f"Error in get_question_sequence: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/all-sequences")
async def get_all_test_sequences():
    """
    Get question sequences for all test_ids in the database.
    """
    try:
        sequences = QuestionRenumberingService.get_all_test_sequences()
        return {
            "total_tests": len(sequences),
            "sequences": sequences
        }
    except Exception as e:
        logging.error(f"Error in get_all_test_sequences: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/test-trigger/{test_id}/{question_id}")
async def test_trigger_functionality(test_id: int, question_id: int):
    """
    Test the trigger by temporarily deleting and restoring a question.
    This is for testing purposes only.
    """
    try:
        result = QuestionRenumberingService.test_trigger_with_sample_deletion(test_id, question_id)
        return {
            "message": "Trigger test completed",
            "test_results": result
        }
    except Exception as e:
        logging.error(f"Error in test_trigger_functionality: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status")
async def get_renumbering_status():
    """
    Get overall status of the question renumbering system.
    """
    try:
        # Get all sequences
        sequences = QuestionRenumberingService.get_all_test_sequences()
        
        # Check for gaps in each test
        tests_with_gaps = []
        total_gaps = 0
        
        for seq in sequences:
            test_id = seq["test_id"]
            verification = QuestionRenumberingService.verify_sequence_integrity(test_id)
            if not verification["is_valid"]:
                tests_with_gaps.append({
                    "test_id": test_id,
                    "gaps": verification["gaps"],
                    "total_questions": verification["total_questions"]
                })
                total_gaps += len(verification["gaps"])
        
        return {
            "total_tests": len(sequences),
            "tests_with_gaps": len(tests_with_gaps),
            "total_gaps": total_gaps,
            "system_healthy": len(tests_with_gaps) == 0,
            "tests_with_gaps_details": tests_with_gaps
        }
    except Exception as e:
        logging.error(f"Error in get_renumbering_status: {e}")
        raise HTTPException(status_code=500, detail=str(e)) 