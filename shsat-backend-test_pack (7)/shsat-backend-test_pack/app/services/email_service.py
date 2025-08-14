# app/services/email_service.py

import logging
import os
import json
import traceback
from resend import Resend
from app.config import settings
from typing import Optional, List, Dict, Any
import base64
from app.models.quiz import QuizResult
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

# Initialize Resend client
resend = Resend(settings.resend_api_key)

class EmailService:
    """Service for sending emails using Resend"""
    
    @staticmethod
    async def send_pdf_email(
        recipient_email: str, 
        recipient_name: str, 
        pdf_path: str,
        transaction_id: str
    ) -> Dict[str, Any]:
        """
        Send an email with PDF attachment to the customer
        
        Args:
            recipient_email: Customer email address
            recipient_name: Customer name
            pdf_path: Path to the PDF file to attach
            transaction_id: Transaction ID for tracking
            
        Returns:
            Dictionary with the response from Resend
        """
        try:
            logging.info(f"Starting email send process for {recipient_email}")
            logging.info(f"Email parameters - Name: {recipient_name}, Transaction: {transaction_id}")
            
            # Check if PDF exists
            if not os.path.exists(pdf_path):
                logging.error(f"PDF file not found at path: {pdf_path}")
                return {"success": False, "error": "PDF file not found"}
            
            pdf_size = os.path.getsize(pdf_path)
            logging.info(f"PDF file verified - Path: {pdf_path}, Size: {pdf_size} bytes")
            
            # Read file as binary
            with open(pdf_path, "rb") as f:
                file_content = f.read()
            
            logging.info(f"PDF file read successfully - Content size: {len(file_content)} bytes")
            
            # Create attachment object in Resend's expected format
            attachment = {
                "content": list(file_content),  # Convert bytes to list as per Resend's format
                "filename": "birdinhand.pdf"
            }
            
            logging.info("PDF converted to attachment format successfully")
            
            # Create email HTML content
            html_content = f"""
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h2>Your SHSAT Workbook is Ready!</h2>
                <p>Thank you for your purchase, {recipient_name}!</p>
                <p>This comprehensive guide includes:</p>
                <ul>
                    <li>Strategic approaches to all SHSAT sections</li>
                    <li>Practice problems with detailed solutions</li>
                    <li>Time management techniques</li>
                    <li>Test-taking strategies specific to the SHSAT format</li>
                </ul>
                <p>The workbook is attached to this email as a PDF file.</p>
                <p>Good luck with your SHSAT preparation!</p>
                <br>
                <p>Best regards,</p>
                <p>The SHSAT Team</p>
                <p><small>Order Reference: {transaction_id}</small></p>
            </div>
            """
            
            # Send email using Resend
            response = resend.emails.send({
                "from": settings.sender_email,
                "to": recipient_email,
                "subject": "Your SHSAT Strategy Workbook is here!",
                "html": html_content,
                "attachments": [attachment]
            })
            
            logging.info(f"Email sent successfully - ID: {response.id}")
            return {"success": True, "email_id": response.id}
                
        except Exception as e:
            logging.error(f"Error in email sending process: {str(e)}")
            logging.error(f"Traceback: {traceback.format_exc()}")
            return {"success": False, "error": str(e)}

async def send_quiz_results_email(email: str, name: str, result: Dict[str, Any]) -> None:
    """
    Send quiz results email using Resend.
    
    Args:
        email: Recipient's email address
        name: Recipient's name
        result: Quiz result data including score and answers
    """
    try:
        # Debug log the incoming result
        logging.info(f"Preparing to send quiz results email to {email}")
        logging.info(f"Result data: {json.dumps(result, indent=2)}")
        
        # Load and render email template
        template_dir = Path(__file__).parent.parent / "email_templates"
        env = Environment(loader=FileSystemLoader(template_dir))
        template = env.get_template("quiz_results.html")
        
        # Prepare template data
        template_data = {
            "name": name,
            "score": result["score"],
            "total_questions": result["total_questions"],
            "percentage": f"{result['percentage']:.1f}",
            "answers": result["answers"] 
        }
        
        # Debug log the template data
        logging.info(f"Template data: {json.dumps(template_data, indent=2)}")
        
        # Render HTML content
        html_content = template.render(**template_data)
        
        # Debug log the rendered HTML
        logging.info("HTML content rendered successfully")
        logging.debug(f"First 500 chars of HTML: {html_content[:500]}")
        
        # Send email using Resend
        response = resend.emails.send({
            "from": "SHSAT Prep <quiz@shsatprep.com>",
            "to": email,
            "subject": "Your SHSAT Quiz Results",
            "html": html_content
        })
        
        logging.info(f"Quiz results email sent successfully - ID: {response.id}")
        
    except Exception as e:
        logging.error(f"Error sending quiz results email: {str(e)}")
        logging.error(f"Traceback: {traceback.format_exc()}")
        raise
