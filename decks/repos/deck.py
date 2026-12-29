import asyncio

from decks.models.slides import Deck
from decks.repos.documents import DocumentRepository
from decks.repos.exceptions import DeckMissingError


class DeckRepository:
    def __init__(self, decks: DocumentRepository[Deck], lock: asyncio.Lock | None = None) -> None:
        self._decks = decks
        # Writers and the editor read the deck before they write it: hold this around both.
        self.lock = lock or asyncio.Lock()

    async def get(self) -> Deck:
        deck = await self.find()
        if deck is None:
            raise DeckMissingError
        return deck

    async def find(self) -> Deck | None:
        return await self._decks.load()

    async def commit(self, deck: Deck) -> int:
        """Save the deck with the next revision number and return that number."""
        revision = deck.revision + 1
        await self.save(deck.model_copy(update={"revision": revision}))
        return revision

    async def save(self, deck: Deck) -> None:
        await self._decks.save(deck)
