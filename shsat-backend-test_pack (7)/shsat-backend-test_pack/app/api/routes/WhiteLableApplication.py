# from fastapi import FastAPI, APIRouter, HTTPException, status
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel, EmailStr
# from typing import List, Optional
# from datetime import datetime
# import os
# import logging
# import resend
# from dotenv import load_dotenv
# from supabase import create_client, Client
# from app.db.supabase import supabase

# load_dotenv()

# app = FastAPI()

# # CORS Configuration
# # app.add_middleware(
# #     CORSMiddleware,
# #     allow_origins=["*"],
# #     allow_credentials=True,
# #     allow_methods=["POST"],
# #     allow_headers=["*"],
# # )

# router = APIRouter()
# logger = logging.getLogger(__name__)

# # Initialize services
# resend.api_key = os.getenv("RESEND_API_KEY")
# supabase: Client = create_client(
#     os.getenv("SUPABASE_URL"),
#     os.getenv("SUPABASE_SERVICE_ROLE_KEY")  # Use anon/public key
# )

# class WhiteLabelApplication(BaseModel):
#     organization_name: str  # Changed to match DB
#     contact_name: str
#     email: EmailStr
#     phone_number: str  # Changed to match DB
#     website: Optional[str] = None
#     number_of_students: Optional[int] = None  # Changed to match DB
#     desired_products: List[str] = []  # Changed to match DB
#     expected_launch_date: Optional[str] = None  # Changed to match DB
#     additional_notes: Optional[str] = None  # Changed to match DB

# @router.post("/whitelabel/submit", status_code=status.HTTP_201_CREATED)
# async def submit_application(application: WhiteLabelApplication):
#     try:
#         # Prepare data for Supabase (matching table columns exactly)
#         application_data = {
#             "organization_name": application.organization_name,
#             "contact_name": application.contact_name,
#             "email": application.email,
#             "phone_number": application.phone_number,
#             "website": application.website,
#             "number_of_students": application.number_of_students,
#             "desired_products": application.desired_products,
#             "expected_launch_date": application.expected_launch_date,
#             "additional_notes": application.additional_notes,
#             "submitted_at": datetime.utcnow().isoformat(),
#             "status": "Pending"
#         }
        
#         # Insert into Supabase
#         response = supabase.table("WhiteLabelApplications").insert(application_data).execute()
        
#         if not response.data:
#             raise Exception("No data returned from Supabase insert")
        
#         # Send confirmation email
#         email_sent = False
#         if resend.api_key:
#             try:
#                 html = f"""
#                 <h2>Thank You, {application.contact_name}!</h2>
#                 <p>We've received your application.</p>
#                 """
#                 resend.emails.send(
#                     to=application.email,
#                     from_email=os.getenv("SENDER_EMAIL"),
#                     subject="Application Received",
#                     html=html
#                 )
#                 email_sent = True
#             except Exception as email_error:
#                 logger.error(f"Email error: {str(email_error)}")
        
#         return {
#             "success": True,
#             "application_id": response.data[0]["id"],
#             "email_sent": email_sent
#         }
        
#     except Exception as e:
#         logger.error(f"Submission error: {str(e)}")
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail=str(e)
#         )


from fastapi import FastAPI, APIRouter, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import List, Optional
from datetime import date, datetime
import os
import logging
import resend
from dotenv import load_dotenv
from supabase import create_client, Client
from app.db.supabase import supabase

load_dotenv()

app = FastAPI()

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Replace with your frontend URL in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Router & Logger
router = APIRouter()
logger = logging.getLogger(__name__)

# Initialize services
resend.api_key = os.getenv("RESEND_API_KEY")
supabase: Client = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_ROLE_KEY")  # Use anon/public key
)

# Pydantic Model
class WhiteLabelApplication(BaseModel):
    organization_name: str
    contact_name: str
    email: EmailStr
    phone_number: str
    website: Optional[str] = None
    number_of_students: Optional[int] = None
    desired_products: List[str] = []
    expected_launch_date: Optional[date] = None
    additional_notes: Optional[str] = None


# @router.post("/whitelabel/submit", status_code=status.HTTP_201_CREATED)
# async def submit_application(application: WhiteLabelApplication):
#     try:
#         # Prepare data for Supabase
#         application_data = {
#             "organization_name": application.organization_name,
#             "contact_name": application.contact_name,
#             "email": application.email,
#             "phone_number": application.phone_number,
#             "website": application.website,
#             "number_of_students": application.number_of_students,
#             "desired_products": application.desired_products,
#             "expected_launch_date": application.expected_launch_date.isoformat() if application.expected_launch_date else None,
#             "additional_notes": application.additional_notes,
#             "submitted_at": datetime.utcnow().isoformat(),
#             "status": "Pending"
#         }

#         # Insert into Supabase
#         response = supabase.table("WhiteLabelApplications").insert(application_data).execute()
#         if response.error:
#             raise Exception(response.error.message)

#         # Send confirmation email
#         email_sent = False
#         try:
#             html = f"""
#             <h2>Thank You, {application.contact_name}!</h2>
#             <p>We've received your application to launch your SHSAT program.</p>
#             """
#             resp = resend.emails.send(
#                 to=application.email,
#                 from_email=os.getenv("SENDER_EMAIL"),
#                 subject="Application Received",
#                 html=html
#             )
#             email_sent = resp.id is not None
#         except Exception as email_error:
#             logger.error(f"Email error: {str(email_error)}")

#         return {
#             "success": True,
#             "application_id": response.data[0]["id"],
#             "email_sent": email_sent
#         }

#     except Exception as e:
#         logger.error(f"Submission error: {str(e)}")
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail=str(e)
#         )



@router.post("/whitelabel/submit", status_code=status.HTTP_201_CREATED)
async def submit_application(application: WhiteLabelApplication):
    try:
        print("\n--- New WhiteLabel Application Submission ---")
        print("Incoming Application Model:", application)

        # Prepare data for Supabase
        application_data = {
            "organization_name": application.organization_name,
            "contact_name": application.contact_name,
            "email": application.email,
            "phone_number": application.phone_number,
            "website": application.website,
            "number_of_students": application.number_of_students,
            "desired_products": application.desired_products,
            "expected_launch_date": application.expected_launch_date.isoformat() if application.expected_launch_date else None,
            "additional_notes": application.additional_notes,
            "submitted_at": datetime.utcnow().isoformat(),
            "status": "Pending"
        }

        print("Prepared Payload for Supabase:", application_data)

        # Insert into Supabase
        print("📡 Sending insert to Supabase...")
        response = supabase.table("WhiteLabelApplications").insert(application_data).execute()

        print("Supabase Raw Response:", response)

        if getattr(response, "error", None):
            print("❌ Supabase Insert Error:", response.error)
            raise Exception(response.error.message)

        if not response.data or len(response.data) == 0:
            print("❌ No data returned from Supabase insert.")
            raise Exception("Supabase insert returned no data. Check RLS or table config.")

        inserted_id = response.data[0].get("id")
        print(f"✅ Insert successful, new row ID: {inserted_id}")

        # Send confirmation email
        email_sent = False
        try:
            print("📧 Sending confirmation email...")
            html = f"""
            <h2>Thank You, {application.contact_name}!</h2>
            <p>We've received your application to launch your SHSAT program.</p>
            """
            resp = resend.emails.send(
                to=application.email,
                from_email=os.getenv("SENDER_EMAIL"),
                subject="Application Received",
                html=html
            )
            print("Resend API Response:", resp)
            email_sent = getattr(resp, "id", None) is not None
            print("✅ Email sent:", email_sent)
        except Exception as email_error:
            print("❌ Email sending failed:", str(email_error))
            logger.error(f"Email error: {str(email_error)}")

        return {
            "success": True,
            "application_id": inserted_id,
            "email_sent": email_sent
        }

    except Exception as e:
        print("❌ Submission Exception:", str(e))
        import traceback
        traceback.print_exc()
        logger.error(f"Submission error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
