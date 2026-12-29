from typing import Annotated

from fastapi import Depends

from decks.api.deps import ContainerDep, RepositoriesDep
from decks.api.plan.services import PlanService


async def get_plan_service(container: ContainerDep, repositories: RepositoriesDep) -> PlanService:
    return PlanService(repositories, container.writer_tasks)


PlanServiceDep = Annotated[PlanService, Depends(get_plan_service)]
