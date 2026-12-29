from typing import Annotated

from fastapi import Depends

from decks.api.deck.services import DeckService
from decks.api.deps import ContainerDep, RepositoriesDep


async def get_deck_service(container: ContainerDep, repositories: RepositoriesDep) -> DeckService:
    return DeckService(
        repositories,
        element_ai=container.element_ai,
        pages=container.pages,
        tasks=container.writer_tasks,
    )


DeckServiceDep = Annotated[DeckService, Depends(get_deck_service)]
