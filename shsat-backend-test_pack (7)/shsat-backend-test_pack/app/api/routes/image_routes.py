from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import Optional, Dict, Any
from app.services.image_service import ImageService
from app.db.supabase import supabase
import logging
from PIL import Image
from io import BytesIO

# Configure logging
logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/upload/question/{question_id}")
async def upload_question_image(
    question_id: int,
    file: UploadFile = File(...),
    last_edited_by: str = Form(...),
    replace_existing: bool = Form(False)
):
    """Upload an image for a question"""
    try:
        logger.info(f"Uploading question image for question_id: {question_id}")
        
        # Check if question exists
        question_result = supabase.table("pre_shsat_questions_clone").select("question_image_url").eq("id", question_id).execute()
        if not question_result.data or len(question_result.data) == 0:
            raise HTTPException(status_code=404, detail=f"Question with ID {question_id} not found")
        question_data = question_result.data[0]
        
        # If replacing existing image, delete the old one
        if replace_existing and question_data.get("question_image_url"):
            await ImageService.delete_image(question_data["question_image_url"])
        
        # Upload new image
        image_url = await ImageService.upload_image(file, folder="questions")
        logger.info(f"Question image uploaded successfully: {image_url}")
        
        # Update question with image URL
        update_result = supabase.table("pre_shsat_questions_clone").update({
            "question_image_url": image_url,
            "last_edited_by": last_edited_by
        }).eq("id", question_id).execute()
        
        if not update_result.data:
            # If database update fails, clean up the uploaded image
            await ImageService.delete_image(image_url)
            raise HTTPException(status_code=500, detail="Failed to update question with image")
        
        return {
            "success": True,
            "image_url": image_url,
            "question_id": question_id,
            "message": "Question image uploaded successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading question image: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.post("/upload/new-choice/{question_id}")
async def upload_new_choice_image(
    question_id: int,
    file: UploadFile = File(...),
    choice_index: int = Form(...),
    choice_label: str = Form(...),
    choice_text: str = Form(""),
    created_by: str = Form(...),
    last_edited_by: str = Form(...),
    replace_existing: bool = Form(False)
):
    """Create a new choice and upload an image for it"""
    try:
        logger.info(f"Creating new choice for question {question_id} with label {choice_label}, text '{choice_text}', index {choice_index}")
        
        # Check if question exists
        question_result = supabase.table("pre_shsat_questions_clone").select("id").eq("id", question_id).execute()
        if not question_result.data or len(question_result.data) == 0:
            logger.error(f"Question with ID {question_id} not found")
            raise HTTPException(status_code=404, detail=f"Question with ID {question_id} not found")

        logger.info(f"Question {question_id} found, uploading image...")
        
        # Upload image first
        image_url = await ImageService.upload_image(file, folder="choices")
        logger.info(f"Image uploaded successfully: {image_url}")
        
        # Create the choice with the image URL
        choice_data = {
            "question_id": question_id,
            "choice_label": choice_label,
            "choice_text": choice_text,
            "is_correct": False,
            "explanation": "",
            "choice_image_url": image_url,
            "created_by": created_by,
            "last_edited_by": last_edited_by
        }
        
        logger.info(f"Creating choice in database with data: {choice_data}")
        choice_result = supabase.table("pre_shsat_choices").insert(choice_data).execute()
        
        if not choice_result.data:
            # If database insert fails, clean up the uploaded image
            logger.error(f"Failed to create choice in database. Supabase response: {choice_result}")
            await ImageService.delete_image(image_url)
            raise HTTPException(status_code=500, detail="Failed to create choice in database")
        
        new_choice = choice_result.data[0]
        logger.info(f"Choice created successfully with ID: {new_choice['id']}")
        
        return {
            "success": True,
            "image_url": image_url,
            "choice_id": new_choice["id"],
            "question_id": question_id,
            "choice_label": choice_label,
            "choice_text": choice_text,
            "message": "Choice created and image uploaded successfully"
        }
        
    except HTTPException as e:
        logger.error(f"HTTP Exception in upload_new_choice_image: {e.detail}")
        raise
    except Exception as e:
        logger.error(f"Error creating choice with image: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.post("/upload/choice/{choice_id}")
async def upload_choice_image(
    choice_id: int,
    file: UploadFile = File(...),
    last_edited_by: str = Form(...),
    replace_existing: bool = Form(False)
):
    """Upload an image for an existing choice"""
    try:
        logger.info(f"Uploading image for existing choice_id: {choice_id}")
        
        # Check if choice exists
        choice_result = supabase.table("pre_shsat_choices").select("choice_image_url").eq("id", choice_id).execute()
        if not choice_result.data or len(choice_result.data) == 0:
            logger.error(f"Choice with ID {choice_id} not found")
            raise HTTPException(status_code=404, detail=f"Choice with ID {choice_id} not found")
        choice_data = choice_result.data[0]
        
        # If replacing existing image, delete the old one
        if replace_existing and choice_data.get("choice_image_url"):
            logger.info(f"Deleting existing image: {choice_data['choice_image_url']}")
            await ImageService.delete_image(choice_data["choice_image_url"])
        
        # Upload new image
        image_url = await ImageService.upload_image(file, folder="choices")
        logger.info(f"Choice image uploaded successfully: {image_url}")
        
        # Update choice with image URL
        update_result = supabase.table("pre_shsat_choices").update({
            "choice_image_url": image_url,
            "last_edited_by": last_edited_by
        }).eq("id", choice_id).execute()
        
        if not update_result.data:
            # If database update fails, clean up the uploaded image
            logger.error(f"Failed to update choice with image. Supabase response: {update_result}")
            await ImageService.delete_image(image_url)
            raise HTTPException(status_code=500, detail="Failed to update choice with image")
        
        return {
            "success": True,
            "image_url": image_url,
            "choice_id": choice_id,
            "message": "Choice image uploaded successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading choice image: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.delete("/question/{question_id}/image")
async def delete_question_image(question_id: int):
    """Delete question image"""
    try:
        # Get current image URL
        question_result = supabase.table("pre_shsat_questions_clone").select("question_image_url").eq("id", question_id).execute()
        if not question_result.data or len(question_result.data) == 0:
            raise HTTPException(status_code=404, detail=f"Question with ID {question_id} not found")
        
        question_data = question_result.data[0]
        image_url = question_data.get("question_image_url")
        if not image_url:
            raise HTTPException(status_code=404, detail="Question has no image")
        
        # Delete from storage
        deleted = await ImageService.delete_image(image_url)
        
        # Update database to remove image URL
        supabase.table("pre_shsat_questions_clone").update({
            "question_image_url": None
        }).eq("id", question_id).execute()
        
        return {
            "success": True,
            "message": "Question image deleted successfully",
            "storage_deleted": deleted
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error deleting question image: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.delete("/choice/{choice_id}/image")
async def delete_choice_image(choice_id: int):
    """Delete choice image"""
    try:
        # Get current image URL
        choice_result = supabase.table("pre_shsat_choices").select("choice_image_url").eq("id", choice_id).execute()
        if not choice_result.data or len(choice_result.data) == 0:
            raise HTTPException(status_code=404, detail=f"Choice with ID {choice_id} not found")
        
        choice_data = choice_result.data[0]
        image_url = choice_data.get("choice_image_url")
        if not image_url:
            raise HTTPException(status_code=404, detail="Choice has no image")
        
        # Delete from storage
        deleted = await ImageService.delete_image(image_url)
        
        # Update database to remove image URL
        update_result = supabase.table("pre_shsat_choices").update({
            "choice_image_url": None
        }).eq("id", choice_id).execute()
        
        if not update_result.data:
            logging.warning(f"Failed to update choice {choice_id} to remove image URL from database")
            # Don't fail the request since the image was deleted from storage
        
        return {
            "success": True,
            "message": "Choice image deleted successfully",
            "storage_deleted": deleted
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error deleting choice image: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/question/{question_id}")
async def get_question_image_info(question_id: int):
    """Get question image information"""
    try:
        question_result = supabase.table("pre_shsat_questions_clone").select("question_image_url").eq("id", question_id).execute()
        if not question_result.data or len(question_result.data) == 0:
            raise HTTPException(status_code=404, detail=f"Question with ID {question_id} not found")
        
        question_data = question_result.data[0]
        image_url = question_data.get("question_image_url")
        if not image_url:
            return {"has_image": False}
        
        return {
            "has_image": True,
            **ImageService.get_image_info(image_url)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error getting question image info: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error") 

# --- NEW: Test Pack Question Image Upload ---
@router.post("/test-pack/upload/question/{question_id}")
async def upload_test_pack_question_image(
    question_id: int,
    file: UploadFile = File(...),
    last_edited_by: str = Form(...),
    replace_existing: bool = Form(False)
):
    """Upload an image for a test pack question"""
    try:
        logger.info(f"Uploading test pack question image for question_id: {question_id}")
        # Check if question exists
        question_result = supabase.table("test_pack_questions").select("question_image_url").eq("question_id", question_id).execute()
        if not question_result.data or len(question_result.data) == 0:
            raise HTTPException(status_code=404, detail=f"Test pack question with ID {question_id} not found")
        question_data = question_result.data[0]
        # If replacing existing image, delete the old one
        if replace_existing and question_data.get("question_image_url"):
            await ImageService.delete_image(question_data["question_image_url"])
        # Upload new image (allow SVG, JPG, JPEG)
        image_url = await ImageService.upload_image(file, folder="questions")
        logger.info(f"Test pack question image uploaded successfully: {image_url}")
        # Update question with image URL
        update_result = supabase.table("test_pack_questions").update({
            "question_image_url": image_url,
            "last_edited_by": last_edited_by
        }).eq("question_id", question_id).execute()
        if not update_result.data:
            await ImageService.delete_image(image_url)
            raise HTTPException(status_code=500, detail="Failed to update test pack question with image")
        return {
            "success": True,
            "image_url": image_url,
            "question_id": question_id,
            "message": "Test pack question image uploaded successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading test pack question image: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# --- NEW: Test Pack Choice Image Upload ---
@router.post("/test-pack/upload/choice/{choice_id}")
async def upload_test_pack_choice_image(
    choice_id: int,
    file: UploadFile = File(...),
    last_edited_by: str = Form(...),
    replace_existing: bool = Form(False)
):
    """Upload an image for a test pack choice"""
    try:
        logger.info(f"Uploading image for test pack choice_id: {choice_id}")
        # Check if choice exists
        choice_result = supabase.table("test_pack_answer_choices").select("choice_image_url").eq("id", choice_id).execute()
        if not choice_result.data or len(choice_result.data) == 0:
            logger.error(f"Test pack choice with ID {choice_id} not found")
            raise HTTPException(status_code=404, detail=f"Test pack choice with ID {choice_id} not found")
        choice_data = choice_result.data[0]
        # If replacing existing image, delete the old one
        if replace_existing and choice_data.get("choice_image_url"):
            logger.info(f"Deleting existing image: {choice_data['choice_image_url']}")
            await ImageService.delete_image(choice_data["choice_image_url"])
        # Upload new image (allow SVG, JPG, JPEG)
        image_url = await ImageService.upload_image(file, folder="choices")
        logger.info(f"Test pack choice image uploaded successfully: {image_url}")
        # Update choice with image URL
        update_result = supabase.table("test_pack_answer_choices").update({
            "choice_image_url": image_url,
            "last_edited_by": last_edited_by
        }).eq("id", choice_id).execute()
        if not update_result.data:
            logger.error(f"Failed to update test pack choice with image. Supabase response: {update_result}")
            await ImageService.delete_image(image_url)
            raise HTTPException(status_code=500, detail="Failed to update test pack choice with image")
        return {
            "success": True,
            "image_url": image_url,
            "choice_id": choice_id,
            "message": "Test pack choice image uploaded successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading test pack choice image: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}") 