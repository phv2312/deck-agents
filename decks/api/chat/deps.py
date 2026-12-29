from typing import Annotated

from fastapi import Depends

from decks.agents import ProjectRunner
from decks.api.chat.services import ChatHistoryService, ChatTurnService
from decks.api.deps import ContainerDep, RepositoriesDep


async def get_chat_history_service(repositories: RepositoriesDep) -> ChatHistoryService:
    return ChatHistoryService(repositories)


ChatHistoryServiceDep = Annotated[ChatHistoryService, Depends(get_chat_history_service)]


async def get_runner(container: ContainerDep) -> ProjectRunner:
    return container.runner


RunnerDep = Annotated[ProjectRunner, Depends(get_runner)]


async def get_chat_turn_service(
    container: ContainerDep, repositories: RepositoriesDep, runner: RunnerDep
) -> ChatTurnService:
    return ChatTurnService(
        repositories,
        runner,
        container.checker,
    )


ChatTurnServiceDep = Annotated[ChatTurnService, Depends(get_chat_turn_service)]
