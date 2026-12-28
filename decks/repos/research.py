from decks.models.research import ResearchNotes
from decks.repos.exceptions import ArtifactCorruptError
from decks.storages.exceptions import ObjectNotFoundError
from decks.storages.interface import FileStorage


class ResearchRepository:
    """The research file of one project. A new research replaces it."""

    def __init__(self, storage: FileStorage, key: str) -> None:
        self._storage = storage
        self._key = key

    async def find(self) -> ResearchNotes | None:
        try:
            data = await self._storage.read(self._key)
        except ObjectNotFoundError:
            return None
        try:
            return ResearchNotes(data.decode())
        except UnicodeDecodeError as error:
            raise ArtifactCorruptError(self._key) from error

    async def save(self, notes: ResearchNotes) -> None:
        await self._storage.write(self._key, notes.text.encode(), content_type="text/markdown")
