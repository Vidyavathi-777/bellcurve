from app.db.supabase import supabase
from app.models.transaction import TransactionCreate, TransactionUpdate, TransactionResponse
from app.services.email_service import EmailService
from app.config import settings
from typing import Optional, List, Dict, Any
from uuid import UUID
import os
import logging
import json
from datetime import datetime
import traceback

class TransactionService:
    @staticmethod
    async def create_transaction(transaction: TransactionCreate) -> TransactionResponse:
        """Create a new transaction"""
        insert_data = {
            "user_id": str(transaction.user_id),
            "status": transaction.status.value
        }
        
        # Add session ID if provided
        if transaction.stripe_session_id:
            insert_data["stripe_session_id"] = transaction.stripe_session_id
            
        result = supabase.table("transactions").insert(insert_data).execute()
        
        created_transaction = result.data[0]
        return TransactionResponse(
            transaction_id=created_transaction["transaction_id"],
            user_id=created_transaction["user_id"],
            status=created_transaction["status"],
            stripe_session_id=created_transaction.get("stripe_session_id"),
            created_at=created_transaction["created_at"],
            updated_at=created_transaction["updated_at"]
        )
    
    @staticmethod
    async def update_transaction_status(
        transaction_id: UUID,
        status_update: TransactionUpdate
    ) -> TransactionResponse:
        """Update a transaction's status with robust handling of enums, datetimes, and Supabase behavior."""

        def _enum_or_str(value):
            """Returns enum.value if it's an Enum, else returns the string itself."""
            if value is None:
                return None
            return value.value if hasattr(value, "value") else value

        update_data: Dict[str, Any] = {}

        # Populate update_data with safe conversions
        if status_update.status is not None:
            update_data["status"] = _enum_or_str(status_update.status)

        if status_update.stripe_session_id:
            update_data["stripe_session_id"] = status_update.stripe_session_id

        # Log the full update request
        logging.info(
            f"Updating transaction {transaction_id} with data: {json.dumps(update_data)}"
        )

        # Perform the Supabase update
        result = (
            supabase
            .table("transactions")
            .update(update_data)
            .eq("transaction_id", str(transaction_id))
            .execute()
        )

        if not result.data:
            error_msg = f"No data returned from update query for transaction {transaction_id}"
            logging.error(error_msg)
            raise ValueError(error_msg)

        updated_transaction = result.data[0]

        logging.info(
            f"Update successful for transaction {transaction_id}"
        )

        return TransactionResponse(
            transaction_id=updated_transaction["transaction_id"],
            user_id=updated_transaction["user_id"],
            status=updated_transaction["status"],
            stripe_session_id=updated_transaction.get("stripe_session_id"),
            created_at=updated_transaction["created_at"],
            updated_at=updated_transaction["updated_at"]
        )
    
    @staticmethod
    async def get_transaction(transaction_id: UUID) -> Optional[TransactionResponse]:
        """Get a transaction by ID"""
        result = supabase.table("transactions").select("*").eq("transaction_id", str(transaction_id)).execute()
        
        if not result.data:
            return None
            
        transaction_data = result.data[0]
        return TransactionResponse(
            transaction_id=transaction_data["transaction_id"],
            user_id=transaction_data["user_id"],
            status=transaction_data["status"],
            stripe_session_id=transaction_data.get("stripe_session_id"),
            created_at=transaction_data["created_at"],
            updated_at=transaction_data["updated_at"]
        )
    
    @staticmethod
    async def get_transaction_by_session_id(session_id: str) -> Optional[TransactionResponse]:
        """Get a transaction by Stripe session ID"""
        result = supabase.table("transactions").select("*").eq("stripe_session_id", session_id).execute()
        
        if not result.data:
            return None
            
        transaction_data = result.data[0]
        return TransactionResponse(
            transaction_id=transaction_data["transaction_id"],
            user_id=transaction_data["user_id"],
            status=transaction_data["status"],
            stripe_session_id=transaction_data.get("stripe_session_id"),
            created_at=transaction_data["created_at"],
            updated_at=transaction_data["updated_at"]
        )
    
    @staticmethod
    async def get_user_transactions(user_id: UUID) -> List[TransactionResponse]:
        """Get all transactions for a user"""
        result = supabase.table("transactions").select("*").eq("user_id", str(user_id)).execute()
        
        return [
            TransactionResponse(
                transaction_id=t["transaction_id"],
                user_id=t["user_id"],
                status=t["status"],
                stripe_session_id=t.get("stripe_session_id"),
                created_at=t["created_at"],
                updated_at=t["updated_at"]
            )
            for t in result.data
        ] 