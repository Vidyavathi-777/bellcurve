import os
import logging
import traceback
import resend

# Load environment variables
RESEND_API_KEY = os.getenv("RESEND_API_KEY")
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "onboarding@resend.dev")  # fallback

# Validate environment
if not RESEND_API_KEY:
    raise ValueError("RESEND_API_KEY not set")
if not SENDER_EMAIL:
    print("Warning: SENDER_EMAIL not set, using default.")

# Initialize Resend
resend.api_key = RESEND_API_KEY

# --- Email Sending Logic ---

def send_workbook_email_with_resend(
    recipient_email: str = "punithanandtesla@gmail.com",
    recipient_name: str = "Punith",
    transaction_id: str = "1234567890",
    download_link: str = "https://yourdomain.com/public/SHSAT_Workbook_2025.pdf"
) -> bool:
    """Send workbook email using Resend with a download link instead of attachment"""
    if not recipient_email:
        print("❌ No recipient email provided.")
        return False

    logging.info(f"📤 Sending SHSAT workbook email to {recipient_email}")

    subject = "Your SHSAT Strategy Workbook is Ready!"
    html_body = f"""
    <div style="font-family: Arial, sans-serif;">
        <h2>Thanks for your purchase, {recipient_name}!</h2>
        <p>Your SHSAT Strategy Workbook 2025 is ready. Click below to download:</p>
        <p><a href="{download_link}" target="_blank" style="padding: 10px 15px; background-color: #4f46e5; color: white; text-decoration: none; border-radius: 5px;">Download Workbook</a></p>
        <br>
        <p>Good luck with your prep!<br>– SHSAT Info Center Team</p>
        <p><small>Transaction ID: {transaction_id}</small></p>
    </div>
    """

    email_data = {
        "from": SENDER_EMAIL,
        "to": [recipient_email],
        "subject": subject,
        "html": html_body
    }

    try:
        # 🔄 Official Resend call (this will fail if your SDK version is too old)
        response = resend.send_email(email_data)
        logging.info(f"✅ Email sent! Resend ID: {response.get('id')}")
        return bool(response.get("id"))
    except Exception as e:
        logging.error(f"❌ Failed to send email: {str(e)}")
        logging.debug(traceback.format_exc())
        return False
