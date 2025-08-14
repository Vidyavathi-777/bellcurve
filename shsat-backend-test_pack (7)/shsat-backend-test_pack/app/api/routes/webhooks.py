from fastapi import APIRouter, Request, HTTPException, Header, Depends
from app.services.stripe_service import StripeService
from app.config import settings
from typing import Optional
import stripe
import json
import traceback
import logging

router = APIRouter()

@router.post("/stripe")
async def stripe_webhook(request: Request, stripe_signature: str = Header(None)):
    """
    Handle Stripe webhook events.
    This endpoint is called by Stripe when events occur.
    """
    try:
        if not stripe_signature:
            logging.error("Webhook received without Stripe signature header")
            raise HTTPException(status_code=400, detail="Stripe signature header is required")
        
        # Get the raw request body
        payload = await request.body()
        
        if not payload:
            logging.error("Webhook received with empty request body")
            raise HTTPException(status_code=400, detail="Empty request body")
        
        # Log webhook received (without sensitive data)
        logging.info(f"Received Stripe webhook with signature: {stripe_signature[:10]}...")
        
        # Debug: Log headers to help diagnose issues
        headers = dict(request.headers)
        sanitized_headers = {k: v for k, v in headers.items() if k.lower() not in ('authorization', 'cookie')}
        logging.info(f"Webhook request headers: {json.dumps(sanitized_headers)}")
        
        # Try to parse the event first for logging
        try:
            event_json = json.loads(payload)
            event_type = event_json.get('type', 'unknown')
            event_id = event_json.get('id', 'unknown')
            logging.info(f"Processing webhook event type: {event_type}, event ID: {event_id}")
        except Exception as e:
            logging.warning(f"Could not parse webhook payload for logging: {str(e)}")
        
        # Process the webhook
        try:
            result = await StripeService.handle_webhook(payload, stripe_signature)
            
            if not result.get('success', False):
                # Log the error
                logging.error(f"Webhook processing failed: {result.get('error', 'Unknown error')}")
                # Return 200 to acknowledge receipt to Stripe, even for errors we handled
                return {
                    "status": "error",
                    "detail": result.get('error', 'Unknown error'),
                    "acknowledged": True
                }
            
            # Log success details
            logging.info(f"Successfully processed webhook: {result.get('event_type', 'unknown')}")
            if 'user_id' in result:
                logging.info(f"Updated user: {result['user_id']}, transaction: {result.get('transaction_id', 'none')}")
            
            # Return a 200 success response to Stripe
            return {
                "status": "success", 
                "data": {
                    "event_type": result.get('event_type', 'unknown'),
                    "processed": True
                }
            }
        except Exception as e:
            # Log detailed error for debugging
            logging.error(f"Error in webhook service: {str(e)}")
            logging.error(traceback.format_exc())
            # Return 200 to acknowledge receipt to Stripe, even though processing failed
            # This prevents Stripe from retrying constantly with same error
            return {
                "status": "error",
                "detail": f"Error processing webhook: {str(e)}",
                "acknowledged": True
            }
    
    except stripe.error.SignatureVerificationError as e:
        # Handle invalid signature
        logging.error(f"Invalid Stripe webhook signature: {str(e)}")
        # For signature errors, return 400 so Stripe knows it's invalid
        raise HTTPException(status_code=400, detail=f"Invalid Stripe signature: {str(e)}")
    
    except Exception as e:
        # Log the error
        logging.error(f"Error processing webhook: {str(e)}")
        logging.error(traceback.format_exc())
        # Still return 200 to acknowledge receipt to Stripe
        return {
            "status": "error",
            "detail": f"Server error: {str(e)}",
            "acknowledged": True
        } 