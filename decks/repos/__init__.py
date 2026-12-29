import asyncio
import copy
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass

from decks import limits
from decks.db.database import Database
from decks.models.memory import ProjectMemory
from decks.models.plan import Plan
from decks.models.slides import Deck
from decks.models.usage import ProjectUsage
from decks.repos.assets import AssetRepository
from decks.repos.base import ModelRepository
from decks.repos.conversation import ConversationRepository
from decks.repos.deck import DeckRepository
from decks.repos.documents import DocumentRepository
from decks.repos.exceptions import ProjectNotFoundError
from decks.repos.memory import MemoryRepository
from decks.repos.plan import PlanRepository
from decks.repos.project import ProjectDirectory, ProjectRepository
from decks.repos.research import ResearchRepository
from decks.repos.tables import DeckRow, MemoryRow, PlanRow, UsageRow
from decks.repos.usage import UsageRepository
from decks.storages.interface import FileStorage

RESEARCH_FILE = "research.md"


@dataclass(frozen=True)
class Repos:
    project_id: str

    project: ProjectRepository
    plan: PlanRepository
    deck: DeckRepository
    conversation: ConversationRepository
    assets: AssetRepository
    usage: UsageRepository
    memory: MemoryRepository
    research: ResearchRepository


class ProjectRepositories:
    """Project data is in the database. Pictures and the research file are in file storage.

    Call ``owned_by`` first: without an owner there are no projects.
    """

    def __init__(
        self,
        database: Database,
        files: FileStorage,
        open_storage: Callable[[str], FileStorage],
        *,
        token_budget: int = limits.TOKEN_BUDGET.value,
    ) -> None:
        self._database = database
        self._directory = ProjectDirectory(database)
        self._files = files
        self._open_storage = open_storage
        self._token_budget = token_budget
        self._usage_locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._deck_locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    def owned_by(self, owner_id: str) -> "ProjectRepositories":
        """The same repositories, limited to the projects of one owner. The locks are shared."""
        scoped = copy.copy(self)
        scoped._directory = ProjectDirectory(self._database, owner_id)
        return scoped

    async def for_project(self, project_id: str, *, must_exist: bool = True) -> Repos:
        # The id is also a folder name in the file storage.
        if not project_id or project_id.startswith(".") or {"/", "\\", "\x00"} & set(project_id):
            raise ProjectNotFoundError(project_id)
        if must_exist and await self._directory.find(project_id) is None:
            raise ProjectNotFoundError(project_id)
        database = self._database
        storage = self._open_storage(project_id)
        project = ProjectRepository(project_id, database, self._directory)
        return Repos(
            project_id=project_id,
            project=project,
            plan=PlanRepository(DocumentRepository(Plan, database, PlanRow, project_id)),
            deck=DeckRepository(
                DocumentRepository(Deck, database, DeckRow, project_id),
                self._deck_locks[project_id],
            ),
            conversation=ConversationRepository(database, project_id),
            assets=AssetRepository(storage),
            usage=UsageRepository(
                project_id,
                DocumentRepository(ProjectUsage, database, UsageRow, project_id),
                self._token_budget,
                self._usage_locks[project_id],
            ),
            memory=MemoryRepository(
                DocumentRepository(ProjectMemory, database, MemoryRow, project_id)
            ),
            research=ResearchRepository(storage, RESEARCH_FILE, project),
        )

    async def create(self, project_id: str, name: str) -> Repos:
        repos = await self.for_project(project_id, must_exist=False)
        await repos.project.create(name)
        return repos

    async def page(self, *, limit: int, offset: int) -> tuple[list[str], int]:
        return await self._directory.page(limit=limit, offset=offset)

    async def delete(self, project_id: str) -> None:
        await self.for_project(project_id)
        # The files first: when one fails, the project stays and the user can delete it again.
        keys = [info.key async for info in self._files.list_objects(f"{project_id}/")]
        for key in keys:
            await self._files.delete(key)
        await self._directory.delete(project_id)


__all__ = [
    "AssetRepository",
    "ConversationRepository",
    "DeckRepository",
    "MemoryRepository",
    "ModelRepository",
    "PlanRepository",
    "ProjectRepositories",
    "ProjectRepository",
    "Repos",
    "ResearchRepository",
]
