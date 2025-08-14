import os
import uuid
from typing import Optional, Dict, Any
from fastapi import UploadFile, HTTPException
from app.db.supabase import supabase
# Removed magic import - using content-type and PIL validation instead
from PIL import Image
import io

class ImageService:
    MAX_SIZE = 10 * 1024 * 1024  # 10MB
    BUCKET_NAME = 'question-images'  # Supabase storage bucket
    
    @staticmethod
    async def validate_and_get_content(file: UploadFile) -> bytes:
        """Validate uploaded image file and return file content"""
        print(f"Validating image: filename={file.filename}, content_type={file.content_type}")
        
        # Read file content once
        file_content = await file.read()
        print(f"File size: {len(file_content)} bytes")
        
        # Check file size
        if len(file_content) > ImageService.MAX_SIZE:
            raise HTTPException(status_code=413, detail="File too large. Maximum size is 10MB.")
        
        # Check file type - use content type and filename extension
        allowed_content_types = {'image/jpeg', 'image/png'}
        valid_extensions = ['.jpg', '.jpeg', '.png']
        
        content_type_valid = file.content_type in allowed_content_types
        extension_valid = file.filename and any(file.filename.lower().endswith(ext) for ext in valid_extensions)
        
        if not (content_type_valid or extension_valid):
            raise HTTPException(
                status_code=400,
                detail="Invalid file type. Only JPG, JPEG, and PNG files are allowed."
            )
        
        # Validate it's actually an image using PIL (most important validation)
        try:
            print(f"Validating image with PIL, content length: {len(file_content)}")
            image = Image.open(io.BytesIO(file_content))
            image.verify()  # Verify the image is valid
            # Re-open for format info (verify() closes the image)
            image = Image.open(io.BytesIO(file_content))
            print(f"PIL validation successful: format={image.format}, size={image.size}")
        except Exception as e:
            print(f"PIL validation failed: {e}")
            raise HTTPException(status_code=400, detail=f"Invalid image file: {str(e)}")
        
        return file_content

    @staticmethod
    async def upload_image(file: UploadFile, folder: str = "questions") -> str:
        """Upload image to Supabase Storage and return public URL"""
        # Validate the image and get content
        file_content = await ImageService.validate_and_get_content(file)
        
        # Generate unique filename
        file_extension = os.path.splitext(file.filename or "image.jpg")[1].lower()
        unique_filename = f"{folder}/{uuid.uuid4()}{file_extension}"
        
        try:
            # Upload to Supabase Storage
            result = supabase.storage.from_(ImageService.BUCKET_NAME).upload(
                unique_filename,
                file_content,
                file_options={"content-type": file.content_type}
            )
            
            # Check if upload was successful
            if not result or (hasattr(result, 'error') and result.error):
                error_msg = result.error if hasattr(result, 'error') else "Unknown upload error"
                raise HTTPException(status_code=500, detail=f"Upload failed: {error_msg}")
            
            # Get public URL
            public_url_result = supabase.storage.from_(ImageService.BUCKET_NAME).get_public_url(unique_filename)
            
            if not public_url_result:
                raise HTTPException(status_code=500, detail="Failed to generate public URL")
                
            return public_url_result
            
        except Exception as e:
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")
    
    @staticmethod
    async def delete_image(image_url: str) -> bool:
        """Delete image from Supabase Storage"""
        try:
            # Extract filename from URL
            # URL format: https://[project].supabase.co/storage/v1/object/public/question-images/[filename]
            if ImageService.BUCKET_NAME in image_url:
                filename = image_url.split(f'{ImageService.BUCKET_NAME}/')[-1]
                
                result = supabase.storage.from_(ImageService.BUCKET_NAME).remove([filename])
                
                if hasattr(result, 'error') and result.error:
                    print(f"Error deleting image: {result.error}")
                    return False
                    
                return True
            return False
        except Exception as e:
            print(f"Error deleting image: {str(e)}")
            return False
    
    @staticmethod
    def get_image_info(image_url: str) -> Dict[str, Any]:
        """Get image information from URL"""
        return {
            "url": image_url,
            "thumbnail_url": image_url,  # For now, same as original
            "filename": image_url.split('/')[-1] if image_url else None
        } 