# Routes package 
from fastapi import APIRouter
from .chapters import router as chapters_router
from .sections import router as sections_router
from .lessons import router as lessons_router
from .examples import router as examples_router
from .practice import router as practice_router
from .drills import router as drills_router
from .users import router as users_router
from .quiz import router as quiz_router
from .question_routes import router as question_router
from .pack_routes import router as pack_router
from .question_type_routes import router as question_type_router
from .category_routes import router as category_router
from .checkout import router as checkout_router
from .error_routes import router as error_router
from .answer_routes import router as answer_router
from .transactions import router as transactions_router
from .webhooks import router as webhooks_router
from .hot_text_routes import router as hot_text_router
from .table_grid_questions import router as table_grid_questions_router
from . import ray_selector_questions
from .graph_selector_questions import router as graph_selector_questions_router
from .pre_shsat_passages import router as passages_router
from .test_pack_routes import router as test_pack_router
from .test_pack_mc import router as test_pack_mc_router
from .test_pack_ma import router as test_pack_ma_router
from .test_pack_dnd_routes import router as test_pack_dnd_router
from .test_pack_blank_routes import router as test_pack_blank_router
from .test_pack_hot_text_routes import router as test_pack_hot_text_router
from .test_pack_ray_selector_routes import router as test_pack_ray_selector_router
from .test_pack_graph_selector_routes import router as test_pack_graph_selector_router
from .test_pack_table_grid_routes import router as test_pack_table_grid_router
from .test_pack_passages import router as test_pack_passages_router
from .question_renumbering_routes import router as question_renumbering_router

# Create a combined router for content-related routes
api_router = APIRouter()

# SHSAT Content Routes
api_router.include_router(chapters_router, tags=["Chapters"])
api_router.include_router(sections_router, tags=["Sections"])
api_router.include_router(lessons_router, tags=["Lessons"])
api_router.include_router(examples_router, tags=["Examples"])
api_router.include_router(practice_router, tags=["Practice"])
api_router.include_router(drills_router, tags=["Drills"])

# Existing Routes
api_router.include_router(users_router, tags=["Users"])
api_router.include_router(quiz_router, tags=["Quiz"])
api_router.include_router(question_router, prefix="/questions", tags=["Questions"])
api_router.include_router(pack_router, tags=["Packs"])
api_router.include_router(question_type_router, tags=["Question Types"])
api_router.include_router(category_router, tags=["Categories"])
api_router.include_router(checkout_router, tags=["Checkout"])
api_router.include_router(error_router, tags=["Errors"])
api_router.include_router(answer_router, tags=["Answers"])
api_router.include_router(transactions_router, tags=["Transactions"])
api_router.include_router(webhooks_router, tags=["Webhooks"])
api_router.include_router(hot_text_router, tags=["Hot Text"])
api_router.include_router(table_grid_questions_router, tags=["Table Grid Questions"])
api_router.include_router(ray_selector_questions.router, prefix="/ray-selector", tags=["Ray Selector Questions"])
api_router.include_router(graph_selector_questions_router, prefix="/graph-selector", tags=["Graph Selector Questions"])
api_router.include_router(passages_router, tags=["Passages"])
api_router.include_router(test_pack_router, prefix="/test-pack", tags=["Test Pack"])
api_router.include_router(test_pack_mc_router, prefix="/test-pack/mc", tags=["Test Pack MC"])
api_router.include_router(test_pack_ma_router, prefix="/test-pack/ma", tags=["Test Pack MA"])
api_router.include_router(test_pack_dnd_router, prefix="/test-pack/questions/dnd", tags=["Test Pack DND"])
api_router.include_router(test_pack_blank_router, prefix="/test-pack/questions/blank", tags=["Test Pack Blank"])
# api_router.include_router(test_pack_hot_text_router, prefix="/test-pack/questions/hot-text", tags=["Test Pack Hot Text"])
# api_router.include_router(test_pack_ray_selector_router, prefix="/test-pack/questions/ray-selector", tags=["Test Pack Ray Selector"])
# api_router.include_router(test_pack_graph_selector_router, prefix="/test-pack/questions/graph-selector", tags=["Test Pack Graph Selector"])
# api_router.include_router(test_pack_table_grid_router, prefix="/test-pack/questions/table-grid", tags=["Test Pack Table Grid"])
# api_router.include_router(test_pack_passages_router, prefix="/test-pack/passages", tags=["Test Pack Passages"])
api_router.include_router(question_renumbering_router, prefix="/question-renumbering", tags=["Question Renumbering"])

def register_routes(app):
    # ... existing code ...
    app.include_router(ray_selector_questions.router, prefix="/ray-selector", tags=["Ray Selector Questions"])  
    # ... existing code ... 