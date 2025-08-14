from fastapi import FastAPI, HTTPException, APIRouter
from pydantic import BaseModel
import httpx
from typing import Optional, List
import os
from fastapi.middleware.cors import CORSMiddleware

# Initialize FastAPI app
app = FastAPI()

# CORS Middleware
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# Router for API endpoints
router = APIRouter()

# Load Cal.com API key from environment variables
CALCOM_API_KEY = os.getenv("CALCOM_API_KEY")
CALCOM_API_BASE_URL = "https://api.cal.com/v1"

# Request Models
class ScheduleEventRequest(BaseModel):
    event_type_id: int
    start_time: str  # Format: "2023-05-24T13:00:00.000Z"
    end_time: str    # Format: "2023-05-24T13:30:00.000Z"
    invitee_email: str
    invitee_name: str
    time_zone: str   # Example: "Europe/London"
    language: str    # Example: "en"
    title: Optional[str] = None
    description: Optional[str] = None
    sms_reminder_number: Optional[str] = None
    location_type: Optional[str] = "inPerson"  # or "userPhone", "integrations:google:meet", etc.
    status: Optional[str] = "PENDING"
    metadata: Optional[dict] = None

class EventType(BaseModel):
    id: int
    title: str
    slug: str
    length: int
    # userId: Optional[int] = None
    # description: Optional[str] = None
    # hidden: Optional[bool] = False

# Response Models
class BookingResponse(BaseModel):
    eventTypeId : int
    start : str
    end : str
    name : str
    email :str
    timeZone : str
    language : str
    notes : str

class EventTypesResponse(BaseModel):
    event_types: List[EventType]

# API Endpoints
@router.post("/schedule", response_model=BookingResponse)
async def schedule_event(request: ScheduleEventRequest):
    """Schedule a new event/booking on Cal.com"""
    headers = {
        "Authorization": f"Bearer {CALCOM_API_KEY}",
        "Content-Type": "application/json",
    }
    
    payload = {
        "eventTypeId": request.event_type_id,
        "start": request.start_time,
        "end": request.end_time,
        "responses": {
            "name": request.invitee_name,
            "email": request.invitee_email,
            "smsReminderNumber": request.sms_reminder_number,
            "location": {
                "value": request.location_type,
                "optionValue": ""
            }
        },
        "timeZone": request.time_zone,
        "language": request.language,
        "title": request.title or f"Meeting with {request.invitee_name}",
        "description": request.description,
        "status": request.status,
        "metadata": request.metadata or {}
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{CALCOM_API_BASE_URL}/bookings",
                json=payload,
                headers=headers,
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Cal.com API error: {e.response.text}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error: {str(e)}"
        )

@router.get("/event-types", response_model=EventTypesResponse)
async def get_event_types():
    """Retrieve all available event types from Cal.com"""
    headers = {
        "Authorization": f"Bearer {CALCOM_API_KEY}",
        "Content-Type": "application/json",
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{CALCOM_API_BASE_URL}/event-types",
                headers=headers,
                timeout=30.0
            )
            response.raise_for_status()
            return {"event_types": response.json().get("event_types", [])}
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Cal.com API error: {e.response.text}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error: {str(e)}"
        )

# Include the router in the app
# app.include_router(router)

# # Health check endpoint
# @app.get("/health")
# async def health_check():
#     return {"status": "healthy"}

# # Main entry point (for development)
# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run(app, host="0.0.0.0", port=8000)