import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv
   
load_dotenv()

class Settings(BaseSettings):
    supabase_url: str = os.getenv("SUPABASE_URL")
    supabase_service_role_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    stripe_secret_key: str = os.getenv("STRIPE_SECRET_KEY")
    stripe_webhook_secret: str = os.getenv("STRIPE_WEBHOOK_SECRET")
    frontend_url: str = "https://shsatcenter-git-new-qtypes-bell-curves-educational-services.vercel.app"
    environment: str = os.getenv("ENVIRONMENT", "development")
    
    # Email settings
    resend_api_key: str = os.getenv("RESEND_API_KEY", "")
    email_from: str = os.getenv("EMAIL_FROM", "onboarding@resend.dev")
    sender_email: str = os.getenv("SENDER_EMAIL", "SHSAT Info <noreply@test.shsathq.com>")
    
    # PDF settings
    pdf_storage_path: str = os.getenv(
        "PDF_STORAGE_PATH", 
        "/Users/rakeshk/Documents/shsat-backend/app/storage/pdfs"
    )

    class Config:
        env_file = ".env"

settings = Settings() 