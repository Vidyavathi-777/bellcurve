from fastapi import APIRouter, HTTPException, Depends, Request
from app.models.user import UserCreate, UserResponse
from app.models.transaction import TransactionCreate, TransactionResponse, TransactionStatus
from app.services.user_service import UserService
from app.services.transaction_service import TransactionService
from app.services.stripe_service import StripeService
from app.config import settings
from typing import Dict
import stripe
import logging

router = APIRouter()

@router.post("/create-checkout-session")
async def create_checkout_session(user_data: UserCreate, request: Request):
    """
    Create a Stripe checkout session for one-time payment.
    Returns the checkout URL and session ID.
    """
    try:
        # Check if user exists first
        existing_user = await UserService.get_user_by_email(user_data.email)
        if existing_user:
            logging.info(f"Using existing user with ID: {existing_user.user_id}")
            user = existing_user
        else:
            # Create new user if doesn't exist
            user = await UserService.create_user(user_data)
            logging.info(f"Created new user with ID: {user.user_id}")
        
        # Get frontend URL from settings
        frontend_url = settings.frontend_url
        logging.info(f"FRONTEND_URL at runtime: {frontend_url}")
        logging.info(f"Using frontend URL: {frontend_url}")
        
        # Set up success and cancel URLs with the frontend domain
        success_url = f"{frontend_url}/checkout-success"
        cancel_url = f"{frontend_url}/checkout-cancel"
        
        logging.info(f"Success URL: {success_url}")
        logging.info(f"Cancel URL: {cancel_url}")
        
        # Create Stripe checkout session with user data in metadata
        checkout_session = await StripeService.create_checkout_session(
            user_data=user_data,
            success_url=success_url,
            cancel_url=cancel_url
        )
        
        # Log checkout URL for debugging
        logging.info(f"Created checkout session with ID: {checkout_session.id}")
        logging.info(f"Checkout URL: {checkout_session.url}")
        
        # Create a pending transaction
        transaction = await TransactionService.create_transaction(
            TransactionCreate(
                user_id=str(user.user_id),  # Convert UUID to string
                status=TransactionStatus.PENDING,
                stripe_session_id=checkout_session.id
            )
        )
        
        logging.info(f"Created pending transaction with ID: {transaction.transaction_id}")
        
        # Return checkout URL and session ID
        return {
            "status": "success",
            "checkout_url": checkout_session.url,
            "session_id": checkout_session.id,
            "amount": checkout_session.amount_total / 100,  # Convert cents to dollars
            "currency": checkout_session.currency
        }
        
    except stripe.error.StripeError as e:
        # Handle Stripe-specific errors
        error_message = str(e)
        status_code = 400
        
        # Log the error
        logging.error(f"Stripe error: {error_message}")
        
        # Map Stripe error types to appropriate status codes
        if isinstance(e, stripe.error.CardError):
            status_code = 400
        elif isinstance(e, stripe.error.RateLimitError):
            status_code = 429
        elif isinstance(e, stripe.error.InvalidRequestError):
            status_code = 400
        elif isinstance(e, stripe.error.AuthenticationError):
            status_code = 401
        elif isinstance(e, stripe.error.APIConnectionError):
            status_code = 503
        elif isinstance(e, stripe.error.StripeError):
            status_code = 500
            
        raise HTTPException(status_code=status_code, detail=error_message)
        
    except Exception as e:
        # Log the error for debugging
        logging.error(f"Error creating checkout session: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create checkout session: {str(e)}")

@router.get("/session/{session_id}")
async def get_checkout_session(session_id: str):
    """
    Retrieve information about a checkout session.
    Used to verify payment status directly from Stripe.
    """
    try:
        session = await StripeService.retrieve_session(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Checkout session not found")
            
        return {
            "status": "success",
            "session": {
                "id": session.id,
                "payment_status": session.payment_status,
                "amount_total": session.amount_total / 100,  # Convert cents to dollars
                "currency": session.currency,
                "customer_email": session.customer_email
            }
        }
        
    except stripe.error.StripeError as e:
        raise HTTPException(status_code=400, detail=str(e))
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving session: {str(e)}")

@router.get("/verify-success")
async def verify_checkout_success(session_id: str):
    """
    Verify the success of a checkout session and return session details.
    This endpoint is called by the frontend after redirect from Stripe.
    """
    try:
        # Retrieve the session from Stripe
        session = await StripeService.retrieve_session(session_id)
        
        if not session:
            raise HTTPException(status_code=404, detail="Checkout session not found")
            
        # Get the transaction for this session
        transaction = await TransactionService.get_transaction_by_session_id(session_id)
        
        if not transaction:
            raise HTTPException(status_code=404, detail="Transaction not found")
            
        return {
            "status": "success",
            "session": {
                "id": session.id,
                "payment_status": session.payment_status,
                "amount_total": session.amount_total / 100,  # Convert cents to dollars
                "currency": session.currency,
                "customer_email": session.customer_email
            },
            "transaction": {
                "id": str(transaction.transaction_id),
                "status": transaction.status,
                "user_id": str(transaction.user_id)
            }
        }
        
    except stripe.error.StripeError as e:
        raise HTTPException(status_code=400, detail=str(e))
        
    except Exception as e:
        logging.error(f"Error verifying checkout success: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error verifying checkout: {str(e)}") 