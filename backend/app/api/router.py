from fastapi import APIRouter

from app.modules.conversations.router import router as conversations_router
from app.modules.documents.router import router as documents_router
from app.modules.projects.router import router as projects_router
from app.modules.rag.router import router as rag_router
from app.modules.search.router import router as search_router
from app.modules.users.router import router as users_router

api_router = APIRouter(
    prefix="/api/v1",
)

api_router.include_router(users_router)
api_router.include_router(projects_router)
api_router.include_router(documents_router)
api_router.include_router(search_router)
api_router.include_router(rag_router)
api_router.include_router(conversations_router)

# Alias for standard router naming convention
router = api_router

__all__ = ["api_router", "router"]
