from typing import Annotated

from fastapi import Depends

from decks.api.deps import RepositoriesDep
from decks.api.memory.services import MemoryService


async def get_memory_service(repositories: RepositoriesDep) -> MemoryService:
    return MemoryService(repositories)


MemoryServiceDep = Annotated[MemoryService, Depends(get_memory_service)]
