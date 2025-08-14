import stripe
import json
import logging
import os
import traceback
from app.config import settings
from app.models.user import UserCreate, UserResponse
from app.services.user_service import UserService
from app.services.transaction_service import TransactionService
from app.services.email_service import EmailService
from app.models.transaction import TransactionCreate, TransactionUpdate, TransactionStatus
from typing import Dict, Any, Optional

# Initialize Stripe
stripe.api_key = settings.stripe_secret_key

class StripeService:
    @staticmethod
    async def create_checkout_session(user_data: UserCreate, success_url: str, cancel_url: str) -> stripe.checkout.Session:
        """Create a Stripe checkout session with user data in metadata"""
        # Convert user data to JSON string to store in metadata
        user_data_json = json.dumps({
            "name": user_data.name,
            "email": user_data.email,
            "phone_number": user_data.phone_number if user_data.phone_number else ""
        })
        
        # Create a checkout session for a one-time payment
        session = stripe.checkout.Session.create(
            customer_email=user_data.email,  # Pre-fill customer email
            payment_method_types=['card'],
            line_items=[{
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': 'SHSAT Strategy Workbook 2025',
                        'description': 'Digital SHSAT preparation resource',
                        'images': ['https://images.unsplash.com/photo-1581091226825-a6a2a5aee158'],
                    },
                    'unit_amount': 4999,  # $49.99
                },
                'quantity': 1,
            }],
            metadata={
                'user_data': user_data_json,
            },
            mode='payment',
            success_url=f"{success_url}?session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=cancel_url,
        )
        
        return session
    
    @staticmethod
    async def handle_webhook(payload: bytes, sig_header: str) -> Dict[str, Any]:
        """Handle Stripe webhook events"""
        try:
            # Verify the webhook signature
            try:
                event = stripe.Webhook.construct_event(
                    payload, sig_header, settings.stripe_webhook_secret
                )
                logging.info(f"Webhook signature verified for event: {event.id}")
            except stripe.error.SignatureVerificationError as e:
                logging.error(f"Webhook signature verification failed: {str(e)}")
                return {
                    'error': f"Signature verification failed: {str(e)}",
                    'success': False
                }
            
            event_type = event['type']
            data_object = event['data']['object']
            
            logging.info(f"Processing Stripe webhook event: {event_type} (ID: {event.id})")
            
            # Handle the checkout.session.completed event
            if event_type == 'checkout.session.completed':
                session = data_object
                
                # Log session details for debugging
                session_id = session.get('id', 'unknown')
                payment_status = session.get('payment_status', 'unknown')
                logging.info(f"Checkout session completed - ID: {session_id}, Payment Status: {payment_status}")
                
                # Only process events where payment is complete
                if session.get('payment_status') == 'paid':
                    logging.info(f"Processing successful payment for session: {session.id}")
                    
                    # Get user data from metadata
                    if 'user_data' in session.get('metadata', {}):
                        try:
                            user_data_json = session['metadata']['user_data']
                            user_data_dict = json.loads(user_data_json)
                            
                            logging.info(f"Payment metadata - Email: {user_data_dict['email']}, Name: {user_data_dict['name']}")
                            
                            # Create UserCreate model from the data
                            user_create = UserCreate(
                                name=user_data_dict['name'],
                                email=user_data_dict['email'],
                                phone_number=user_data_dict.get('phone_number')
                            )
                            
                            # Create or get the user
                            existing_user = await UserService.get_user_by_email(user_create.email)
                            if existing_user:
                                user = existing_user
                                logging.info(f"Found existing user - ID: {user.user_id}, Email: {user.email}, Name: {user.name}")
                            else:
                                user = await UserService.create_user(user_create)
                                logging.info(f"Created new user - ID: {user.user_id}, Email: {user.email}, Name: {user.name}")
                            
                            # Verify email matches
                            if user.email != user_data_dict['email']:
                                logging.error(f"Email mismatch - Payment: {user_data_dict['email']}, User Record: {user.email}")
                                return {
                                    'event_type': event_type,
                                    'error': 'Email verification failed',
                                    'success': False
                                }
                            
                            logging.info(f"Email verified - Using email: {user.email} for PDF delivery")
                            
                            # Check if transaction already exists
                            existing_transaction = await TransactionService.get_transaction_by_session_id(session.id)
                            
                            if not existing_transaction:
                                # Create a completed transaction
                                transaction = await TransactionService.create_transaction(
                                    TransactionCreate(
                                        user_id=user.user_id, 
                                        status=TransactionStatus.COMPLETED,
                                        stripe_session_id=session.id
                                    )
                                )
                                logging.info(f"Created new transaction record with ID: {transaction.transaction_id}")
                            else:
                                # Update existing transaction if needed
                                if existing_transaction.status != TransactionStatus.COMPLETED:
                                    transaction = await TransactionService.update_transaction_status(
                                        existing_transaction.transaction_id,
                                        TransactionUpdate(
                                            status=TransactionStatus.COMPLETED
                                        )
                                    )
                                    logging.info(f"Updated transaction {transaction.transaction_id} status to COMPLETED")
                                else:
                                    transaction = existing_transaction
                                    logging.info(f"Transaction {transaction.transaction_id} already completed")
                            
                            # Send PDF email after successful transaction
                            pdf_path = os.path.join(settings.pdf_storage_path, "birdinhand.pdf")
                            logging.info(f"Attempting to send PDF email to {user.email} with PDF at {pdf_path}")
                            
                            try:
                                email_result = await EmailService.send_pdf_email(
                                    recipient_email=user.email,
                                    recipient_name=user.name,
                                    pdf_path=pdf_path,
                                    transaction_id=str(transaction.transaction_id)
                                )
                                
                                if email_result.get('success'):
                                    logging.info(f"PDF email sent successfully to {user.email}")
                                else:
                                    logging.error(f"Failed to send PDF email: {email_result.get('error')}")
                            except Exception as e:
                                logging.error(f"Error sending email: {str(e)}")
                                logging.error(traceback.format_exc())
                                email_result = {"success": False, "error": str(e)}
                            
                            return {
                                'event_type': event_type,
                                'user_id': str(user.user_id),
                                'transaction_id': str(transaction.transaction_id),
                                'email_sent': email_result.get('success', False),
                                'success': True
                            }
                        except Exception as e:
                            logging.error(f"Error processing user data: {str(e)}")
                            logging.exception("Full exception details:")
                            return {
                                'event_type': event_type,
                                'error': f"Failed to process user data: {str(e)}",
                                'success': False
                            }
                    else:
                        logging.warning(f"No user_data found in metadata for session: {session.id}")
                        logging.info(f"Session metadata: {json.dumps(session.get('metadata', {}))}")
                        return {
                            'event_type': event_type,
                            'error': 'No user data found in metadata',
                            'success': False
                        }
                else:
                    logging.warning(f"Payment not complete for session: {session.id}. Status: {session.get('payment_status')}")
                    return {
                        'event_type': event_type,
                        'message': 'Payment not complete, no data saved',
                        'success': True
                    }
                
            # Handle payment_intent.succeeded event (alternative payment flow)
            elif event_type == 'payment_intent.succeeded':
                payment_intent = data_object
                # We don't create records here as we rely on checkout.session.completed
                logging.info(f"Received payment_intent.succeeded for intent: {payment_intent.id}")
                return {
                    'event_type': event_type,
                    'success': True
                }
                
            # Handle payment_intent.payment_failed event
            elif event_type == 'payment_intent.payment_failed':
                payment_intent = data_object
                error_message = payment_intent.get('last_payment_error', {}).get('message', 'Unknown error')
                logging.warning(f"Payment failed: {error_message} for intent: {payment_intent.id}")
                return {
                    'event_type': event_type,
                    'message': f'Payment failed: {error_message}',
                    'success': True
                }
                
            # For all other event types
            logging.info(f"Received unhandled event type: {event_type}, no action taken")
            return {
                'event_type': event_type,
                'success': True
            }
            
        except Exception as e:
            logging.error(f"Error handling webhook: {str(e)}")
            logging.exception("Full exception details:")
            return {
                'error': str(e),
                'success': False
            }
            
    @staticmethod
    async def retrieve_session(session_id: str) -> Optional[stripe.checkout.Session]:
        """Retrieve a checkout session by ID"""
        try:
            return stripe.checkout.Session.retrieve(session_id)
        except Exception as e:
            logging.error(f"Error retrieving session: {str(e)}")
            return None 