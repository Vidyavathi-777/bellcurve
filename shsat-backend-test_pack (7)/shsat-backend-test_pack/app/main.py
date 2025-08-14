from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.api.routes import users, checkout, webhooks, transactions, quiz, pre_shsat_chapters, pre_shsat_topics, pre_shsat_sub_topics, pre_shsat_questions, dnd_questions, answer_routes, table_grid_questions, ray_selector_questions, graph_selector_questions, image_routes, test_pack_hot_text_routes, test_pack_table_grid_routes, test_pack_ray_selector_routes, test_pack_graph_selector_routes, test_pack_passages, test_pack_dnd_routes, test_pack_blank_routes, category_routes, equation_calculator_routes, test_pack_equation_calculator_routes
from app.api.routes import api_router, test_pack_mc, test_pack_ma
from app.config import settings
from mangum import Mangum
import stripe
import logging
import httpx
import os
from app.api.routes import pdf_routes
from app.api.routes import schedule_call
from app.api.routes import WhiteLableApplication

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Initialize Stripe
stripe.api_key = settings.stripe_secret_key

# Print Stripe API version (for debugging)
if settings.environment == 'development':
    logging.info(f"Using Stripe API version: {stripe.api_version}")
    logging.info(f"Stripe Mode: {'TEST' if 'test' in settings.stripe_secret_key else 'LIVE'}")

app = FastAPI(
    title="Stripe Checkout API",
    description="API for handling Stripe payments and user management",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins in development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
logging.info("CORS: Allowing all origins")

# Custom exception handler for validation errors
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": str(exc)},
    )

# Include the routers
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(checkout.router, prefix="/api/checkout", tags=["checkout"])
app.include_router(webhooks.router, prefix="/api/webhooks", tags=["webhooks"])
app.include_router(transactions.router, prefix="/api/transactions", tags=["transactions"])
app.include_router(api_router, prefix="/api")
app.include_router(quiz.router, prefix="/api/quiz", tags=["quiz"])
app.include_router(pre_shsat_chapters.router, prefix="/api/pre-shsat", tags=["pre-shsat"])
app.include_router(pre_shsat_topics.router, prefix="/api/pre-shsat", tags=["pre-shsat"])
app.include_router(pre_shsat_sub_topics.router, prefix="/api/pre-shsat", tags=["pre-shsat"])
app.include_router(pre_shsat_questions.router, prefix="/api/pre-shsat", tags=["pre-shsat"])
app.include_router(dnd_questions.router, prefix="/api/pre-shsat/dnd-questions", tags=["pre-shsat-dnd"])
app.include_router(answer_routes.router, prefix="/api/answers", tags=["answers"])
app.include_router(table_grid_questions.router, prefix="/api/table-grid-questions")
app.include_router(ray_selector_questions.router, prefix="/api/ray-selector", tags=["Ray Selector Questions"])
app.include_router(graph_selector_questions.router, prefix="/api/graph-selector", tags=["Graph Selector Questions"])
app.include_router(test_pack_mc.router, prefix="/api/test-pack/mc", tags=["Test Pack MC"])
app.include_router(test_pack_ma.router, prefix="/api/test-pack/ma", tags=["Test Pack MA"])
app.include_router(test_pack_hot_text_routes.router, prefix="/api/test-pack/hot-text", tags=["Test Pack Hot Text"])
app.include_router(test_pack_table_grid_routes.router, prefix="/api/test-pack/table-grid", tags=["Test Pack Table Grid"])
app.include_router(test_pack_ray_selector_routes.router, prefix="/api/test-pack/ray-selector", tags=["Test Pack Ray Selector"])
app.include_router(test_pack_graph_selector_routes.router, prefix="/api/test-pack/graph-selector", tags=["Test Pack Graph Selector"])
app.include_router(test_pack_passages.router, prefix="/api/test-pack/passages", tags=["Test Pack Passages"])
app.include_router(test_pack_dnd_routes.router)
app.include_router(test_pack_blank_routes.router, prefix="/api/test-pack/blank", tags=["Test Pack Blank"])
app.include_router(category_routes.router, prefix="/api/test-pack/categories", tags=["Categories"])
app.include_router(image_routes.router, prefix="/api/images", tags=["Images"])
app.include_router(equation_calculator_routes.router, prefix="/api/pre-shsat", tags=["Equation Calculator"])
app.include_router(test_pack_equation_calculator_routes.router, prefix="/api/test-pack", tags=["Test Pack Equation Calculator"])
app.include_router(pdf_routes.router,prefix="/api",tags=["Parent Guide Pdf"])
app.include_router(schedule_call.router,prefix="/api",tags=["Schedule a call"])
app.include_router(WhiteLableApplication.router,prefix="/api",tags=["application"])


@app.get("/")
def read_root():
    return {
        "message": "Welcome to the Stripe Checkout API",
        "endpoints": {
            "checkout": "/api/checkout/create-checkout-session",
            "webhook": "/api/webhooks/stripe",
            "user": "/api/users/{user_id}",
            "transaction": "/api/transactions/{transaction_id}",
            "content": {
                "questions": "/api/content/questions",
                "answers": "/api/content/answers",
                "packs": "/api/content/packs",
                "errors": "/api/content/errors"
            }
        }
    }

@app.get("/health")
def health_check():
    # Verify that Stripe is accessible
    try:
        stripe.Account.retrieve()
        stripe_status = "connected"
    except Exception as e:
        stripe_status = f"error: {str(e)}"
    
    return {
        "status": "healthy",
        "environment": settings.environment,
        "stripe": stripe_status
    }

# Create handler for AWS Lambda
handler = Mangum(app) 