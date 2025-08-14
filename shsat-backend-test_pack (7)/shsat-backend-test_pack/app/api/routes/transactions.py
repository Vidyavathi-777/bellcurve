from fastapi import APIRouter, HTTPException, Depends
from app.models.transaction import TransactionResponse, TransactionStatus
from app.services.transaction_service import TransactionService
from app.services.user_service import UserService
from typing import List
from uuid import UUID
import logging

router = APIRouter()

@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(transaction_id: UUID):
    """Get a transaction by ID"""
    transaction = await TransactionService.get_transaction(transaction_id)
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return transaction

@router.get("/session/{session_id}", response_model=TransactionResponse)
async def get_transaction_by_session_id(session_id: str):
    """Get a transaction by Stripe session ID"""
    transaction = await TransactionService.get_transaction_by_session_id(session_id)
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found for this session")
    return transaction

@router.get("/user/{user_id}", response_model=List[TransactionResponse])
async def get_user_transactions(user_id: UUID):
    """Get all transactions for a user"""
    transactions = await TransactionService.get_user_transactions(user_id)
    return transactions 