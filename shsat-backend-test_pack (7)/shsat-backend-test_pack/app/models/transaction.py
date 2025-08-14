from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum

class TransactionStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"
    CANCELLED = "cancelled"

class TransactionBase(BaseModel):
    user_id: str
    status: TransactionStatus
    stripe_session_id: Optional[str] = None
    stripe_payment_intent_id: Optional[str] = None

class TransactionCreate(TransactionBase):
    pass

class TransactionUpdate(BaseModel):
    status: Optional[TransactionStatus] = None
    stripe_session_id: Optional[str] = None
    stripe_payment_intent_id: Optional[str] = None

class TransactionResponse(TransactionBase):
    transaction_id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True 