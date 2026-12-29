from typing import Annotated

from fastapi import Depends

from decks.api.deps import ContainerDep, RepositoriesDep
from decks.api.runs.services import RunService


async def get_run_service(container: ContainerDep, repositories: RepositoriesDep) -> RunService:
    return RunService(repositories, container.writer_tasks)


RunServiceDep = Annotated[RunService, Depends(get_run_service)]
