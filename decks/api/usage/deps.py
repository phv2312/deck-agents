from typing import Annotated

from fastapi import Depends

from decks.api.deps import RepositoriesDep
from decks.api.usage.services import UsageService


async def get_usage_service(repositories: RepositoriesDep) -> UsageService:
    return UsageService(repositories)


UsageServiceDep = Annotated[UsageService, Depends(get_usage_service)]
