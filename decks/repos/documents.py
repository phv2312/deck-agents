from pydantic import BaseModel, ValidationError
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from decks.db.database import Database
from decks.repos.exceptions import ArtifactCorruptError
from decks.repos.project import touch_project
from decks.repos.tables import ProjectDocumentRow


class DocumentRepository[T: BaseModel]:
    """One pydantic model of a project, kept as a JSON document."""

    def __init__(
        self,
        model: type[T],
        database: Database,
        table: type[ProjectDocumentRow],
        project_id: str,
    ) -> None:
        self._model = model
        self._database = database
        self._table = table
        self._project_id = project_id

    async def load(self) -> T | None:
        stmt = select(self._table.data).where(self._table.project_id == self._project_id)
        async with self._database.transaction() as session:
            data = await session.scalar(stmt)
        if data is None:
            return None
        try:
            return self._model.model_validate(data)
        except ValidationError as error:
            path = f"{self._table.__tablename__}/{self._project_id}"
            raise ArtifactCorruptError(path) from error

    async def save(self, value: T) -> None:
        stmt = insert(self._table).values(
            project_id=self._project_id, data=value.model_dump(mode="json")
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=[self._table.project_id], set_={"data": stmt.excluded.data}
        )
        async with self._database.transaction() as session:
            await touch_project(session, self._project_id)
            await session.execute(stmt)
