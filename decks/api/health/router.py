from fastapi import APIRouter

from decks.api.health.openapi.descriptions import HealthDocs
from decks.api.health.openapi.responses import HealthResponses
from decks.api.health.payloads import HealthResponse

router = APIRouter()


@router.get(
    "/health",
    summary=HealthDocs.READ.summary,
    description=HealthDocs.READ.description,
    response_model=HealthResponse,
    responses=HealthResponses.READ,
)
async def read_health() -> HealthResponse:
    return HealthResponse()
