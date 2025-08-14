# app/services/send_email_with_attachment.py

import os
import logging
import base64
import resend
from typing import Dict, Any, List

def send_email_with_attachment(
    recipient_email: str,
    subject: str,
    html_content: str,
    pdf_path: str,
    filename: str = "attachment.pdf"
) -> Dict[str, Any]:
    """
    Send an email with PDF attachment using Resend
    
    Args:
        recipient_email: Recipient's email address (from the payment process)
        subject: Email subject
        html_content: HTML content of the email
        pdf_path: Path to the PDF file to attach
        filename: Name of the file as it will appear in the email
        
    Returns:
        Dict with success status and response/error info
    """
    try:
        # Initialize Resend with API key
        api_key = os.getenv("RESEND_API_KEY")
        if not api_key:
            logging.error("RESEND_API_KEY not set")
            return {"success": False, "error": "RESEND_API_KEY not set"}
            
        # Set the global API key
        resend.api_key = api_key
        
        # Check if file exists
        if not os.path.exists(pdf_path):
            logging.error(f"File not found: {pdf_path}")
            return {"success": False, "error": f"File not found: {pdf_path}"}
        
        # Read file as binary and encode as base64
        with open(pdf_path, "rb") as f:
            file_content = f.read()
        
        # Create attachment object with base64 encoding
        attachment = {
            "content": base64.b64encode(file_content).decode("utf-8"),
            "filename": filename
        }
        
        # Prepare email parameters
        params = {
            "from": "onboarding@resend.dev",
            "to": [recipient_email],  # Use customer email from payment process
            "subject": subject,
            "html": html_content,
            "attachments": [attachment]
        }
        
        # Send email using the correct method
        response = resend.Emails.send(params)
        
        if hasattr(response, 'id') and response.id:
            logging.info(f"Email sent successfully! Resend ID: {response.id}")
            return {"success": True, "id": response.id}
        else:
            logging.error(f"Failed to send email. Response: {response}")
            return {"success": False, "error": str(response)}
            
    except Exception as e:
        logging.error(f"Error sending email with attachment: {str(e)}")
        return {"success": False, "error": str(e)}


# Example usage
if __name__ == "__main__":
    # Use the specific path for the PDF
    pdf_path = r"C:\Users\punit\Documents\Alaiy\SHSAT\fastapi-backend\app\storage\pdfs\birdinhand.pdf"
    
    # HTML content for the SHSAT workbook
    html_content = """
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2>Your SHSAT Workbook is Ready!</h2>
        <p>Thank you for purchasing the SHSAT Strategy Workbook 2025!</p>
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
    </div>
    """
    
    # Recipient email from the payment process
    recipient_email = "punithanandtesla@gmail.com"
    
    result = send_email_with_attachment(
        recipient_email=recipient_email,  # Customer's email from payment
        subject="SHSAT Workbook",  # As requested
        html_content=html_content,
        pdf_path=pdf_path,
        filename="birdinhand.pdf"  # As requested
    )
    
    print(f"Result: {result}")
