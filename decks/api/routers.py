from http import HTTPStatus
from typing import Final

from fastapi import APIRouter, Depends

from decks.api.chat import router as chat
from decks.api.deck import router as deck
from decks.api.deps import get_current_user, require_allowed_origin, require_project_owner
from decks.api.health import router as health
from decks.api.memory import router as memory
from decks.api.openapi import ErrorResponse, Responses
from decks.api.plan import router as plan
from decks.api.projects import router as projects
from decks.api.runs import router as runs
from decks.api.uploads import router as uploads
from decks.api.usage import router as usage
from decks.auth.exceptions import (
    AuthKeyUnavailableError,
    CrossSiteRequestError,
    NotAuthenticatedError,
)

# In this order: who calls, from which page, and whose project.
PROTECTED = [
    Depends(get_current_user),
    Depends(require_allowed_origin),
    Depends(require_project_owner),
]
AUTH_RESPONSES: Final[Responses] = {
    HTTPStatus.UNAUTHORIZED: ErrorResponse(NotAuthenticatedError).to_openapi(),
    HTTPStatus.FORBIDDEN: ErrorResponse(CrossSiteRequestError).to_openapi(),
    HTTPStatus.SERVICE_UNAVAILABLE: ErrorResponse(AuthKeyUnavailableError).to_openapi(),
}


def create_health_router() -> APIRouter:
    """Mount the health check at the root, outside the API versions."""
    router = APIRouter()
    router.include_router(health.router, tags=["Health"])
    return router


def create_api_router() -> APIRouter:
    router = APIRouter(prefix="/api")
    router.include_router(create_v1_router(), prefix="/v1")
    return router


def create_v1_router() -> APIRouter:
    router = APIRouter(dependencies=PROTECTED, responses=AUTH_RESPONSES)
    router.include_router(projects.router, prefix="/projects", tags=["Projects"])
    router.include_router(chat.router, prefix="/projects", tags=["Chat"])
    router.include_router(deck.router, prefix="/projects", tags=["Deck"])
    router.include_router(memory.router, prefix="/projects", tags=["Memory"])
    router.include_router(plan.router, prefix="/projects", tags=["Plan"])
    router.include_router(runs.router, prefix="/projects", tags=["Runs"])
    router.include_router(uploads.router, prefix="/projects", tags=["Uploads"])
    router.include_router(usage.router, prefix="/projects", tags=["Usage"])
    return router
