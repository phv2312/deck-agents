from datetime import UTC, datetime

from sqlalchemy import Select, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from decks.db.database import Database
from decks.models.build import ProjectInfo
from decks.repos.exceptions import ProjectNotFoundError
from decks.repos.tables import ProjectRow


async def touch_project(session: AsyncSession, project_id: str) -> None:
    """Set the update time of the project. Call it in the transaction of each write.

    It also locks the row, so a project cannot be deleted in the middle of the write.
    """
    found = await session.scalar(
        update(ProjectRow)
        .where(ProjectRow.id == project_id)
        .values(updated_at=datetime.now(tz=UTC))
        .returning(ProjectRow.id)
    )
    if found is None:
        raise ProjectNotFoundError(project_id)


class ProjectDirectory:
    """The projects of one owner. Without an owner it finds nothing and cannot create."""

    def __init__(self, database: Database, owner_id: str | None = None) -> None:
        self._database = database
        self._owner_id = owner_id

    async def create(self, info: ProjectInfo) -> None:
        async with self._database.transaction() as session:
            session.add(
                ProjectRow(
                    id=info.id,
                    owner_id=self._owner_id,
                    name=info.name.replace("\x00", ""),
                    created_at=info.created_at,
                    updated_at=info.created_at,
                )
            )

    async def find(self, project_id: str) -> ProjectRow | None:
        stmt = select(ProjectRow).where(ProjectRow.id == project_id)
        async with self._database.transaction() as session:
            return await session.scalar(self._restrain(stmt))

    async def page(self, *, limit: int, offset: int) -> tuple[list[str], int]:
        """The ids of one page, the last updated project first, and the count of all."""
        stmt = (
            self._restrain(select(ProjectRow.id))
            .order_by(ProjectRow.updated_at.desc(), ProjectRow.id.desc())
            .limit(limit)
            .offset(offset)
        )
        count = self._restrain(select(func.count()).select_from(ProjectRow))
        async with self._database.transaction() as session:
            return list(await session.scalars(stmt)), await session.scalar(count) or 0

    async def delete(self, project_id: str) -> None:
        """Delete the project and, by cascade, all of its rows."""
        stmt = delete(ProjectRow).where(
            ProjectRow.id == project_id, ProjectRow.owner_id == self._owner_id
        )
        async with self._database.transaction() as session:
            await session.execute(stmt)

    def _restrain[*Ts](self, stmt: Select[*Ts]) -> Select[*Ts]:
        return stmt.where(ProjectRow.owner_id == self._owner_id)


class ProjectRepository:
    def __init__(self, project_id: str, database: Database, directory: ProjectDirectory) -> None:
        self._project_id = project_id
        self._database = database
        self._directory = directory

    async def create(self, name: str) -> ProjectInfo:
        info = ProjectInfo(id=self._project_id, name=name)
        await self._directory.create(info)
        return info

    async def load_info(self) -> ProjectInfo:
        row = await self._row()
        return ProjectInfo(id=row.id, name=row.name, created_at=row.created_at)

    async def updated_at(self) -> datetime:
        return (await self._row()).updated_at

    async def touch(self) -> None:
        async with self._database.transaction() as session:
            await touch_project(session, self._project_id)

    async def _row(self) -> ProjectRow:
        row = await self._directory.find(self._project_id)
        if row is None:
            raise ProjectNotFoundError(self._project_id)
        return row
