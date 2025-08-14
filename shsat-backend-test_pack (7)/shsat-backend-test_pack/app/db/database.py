from supabase import create_client
from fastapi import Depends
from app.config import settings

def get_supabase_client():
    """Get a configured Supabase client instance."""
    client = create_client(settings.supabase_url, settings.supabase_service_role_key)
    return client 