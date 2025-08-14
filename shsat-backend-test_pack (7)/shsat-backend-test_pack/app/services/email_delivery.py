import os
import logging
import traceback
import resend
from typing import Dict, Any, Optional
from app.config import settings
from dotenv import load_dotenv

load_dotenv()

# Initialize Resend
RESEND_API_KEY = os.getenv("RESEND_API_KEY")
resend_client = resend.Resend(api_key=RESEND_API_KEY)
sender_email = os.getenv("SENDER_EMAIL", "onboarding@shsat.dev")

def send_workbook_email_with_resend(
    recipient_email: str,
    recipient_name: str,
    transaction_id: str,
    download_link: str
) -> bool:
    """
    Send workbook email using Resend with a download link
    
    Args:
        recipient_email: Customer's email address
        recipient_name: Customer's name
        transaction_id: Transaction ID for reference
        download_link: URL to download the PDF
        
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    if not recipient_email:
        logging.error("No recipient email provided")
        return False

    logging.info(f"📤 Sending SHSAT workbook email to {recipient_email} (Transaction: {transaction_id})")

    # Validate Resend API key
    if not RESEND_API_KEY:
        logging.error("Resend API key is not configured")
        return False

    subject = "Your SHSAT Workbook is Ready!"
    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2>Thanks for your purchase, {recipient_name}!</h2>
        <p>Your SHSAT Strategy Workbook 2025 is ready. Click below to download:</p>
        <p style="text-align: center; margin: 25px 0;">
            <a href="{download_link}" target="_blank" 
               style="padding: 12px 20px; background-color: #4f46e5; color: white; 
                      text-decoration: none; border-radius: 5px; font-weight: bold;">
               Download Workbook
            </a>
        </p>
        <p>If the button doesn't work, copy and paste this link into your browser:</p>
        <p style="word-break: break-all; background-color: #f0f0f0; padding: 10px; border-radius: 4px; font-size: 14px;">
            {download_link}
        </p>
        <hr style="border: none; border-top: 1px solid #e0e0e0; margin: 20px 0;">
        <p>Good luck with your SHSAT preparation!<br>– SHSAT Info Center Team</p>
        <p style="color: #666; font-size: 12px;">Transaction ID: {transaction_id}</p>
    </div>
    """

    email_data = {
        "from": sender_email,
        "to": recipient_email,
        "subject": subject,
        "html": html_body
    }

    try:
        # Send email using Resend's current API structure
        response = resend_client.emails.send(email_data)
        
        # Log the response
        if hasattr(response, 'id') and response.id:
            logging.info(f"✅ Email sent successfully! Resend ID: {response.id}")
            return True
        else:
            logging.error(f"❌ Failed to send email. Response: {response}")
            return False
            
    except Exception as e:
        logging.error(f"❌ Failed to send email: {str(e)}")
        logging.debug(traceback.format_exc())
        return False 