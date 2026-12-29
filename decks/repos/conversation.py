import dataclasses
from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict
from pydantic_ai.conversation_store import (
    ConversationConflict,
    ConversationEntry,
    ConversationRecord,
    ConversationStore,
)
from sqlalchemy import delete, literal, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from decks.db.database import Database
from decks.repos.project import touch_project
from decks.repos.tables import ConversationEntryRow, ConversationRow


class StoredRecord(BaseModel):
    model_config = ConfigDict(ser_json_bytes="base64", val_json_bytes="base64")

    record: ConversationRecord


class StoredEntry(BaseModel):
    # Pictures in a message are bytes.
    model_config = ConfigDict(ser_json_bytes="base64", val_json_bytes="base64")

    entry: ConversationEntry


class ConversationRepository(ConversationStore):
    """The one conversation of a project. Its id is the id of the project.

    One transaction keeps the record and its entries together. The revision of the record is
    compared in the statement that writes it, so two writers cannot both win.
    """

    def __init__(self, database: Database, project_id: str) -> None:
        self._database = database
        self._project_id = project_id

    async def read_record(self, conversation_id: str) -> ConversationRecord | None:
        async with self._database.transaction() as session:
            record = await self._record(session)
        return record if record and record.conversation_id == conversation_id else None

    async def read_records(
        self, *, scope: str | None = None, limit: int | None = None
    ) -> Sequence[ConversationRecord]:
        async with self._database.transaction() as session:
            record = await self._record(session)
        found = [record] if record and (scope is None or record.scope == scope) else []
        return found[:limit]

    async def read_entry(self, entry_id: str) -> ConversationEntry:
        found = await self.read_history(entry_id, limit=1)
        return found[0]

    async def read_history(
        self, head_id: str | None, *, limit: int | None = None
    ) -> list[ConversationEntry]:
        if head_id is None or limit == 0:
            return []
        rows = ConversationEntryRow
        chain = (
            select(rows.parent_id, rows.entry, literal(1).label("depth"))
            .where(rows.project_id == self._project_id, rows.id == head_id)
            .cte(recursive=True)
        )
        older = select(rows.parent_id, rows.entry, chain.c.depth + 1).where(
            rows.project_id == self._project_id, rows.id == chain.c.parent_id
        )
        if limit is not None:
            older = older.where(chain.c.depth < limit)
        chain = chain.union_all(older)
        stmt = select(chain.c.entry).order_by(chain.c.depth.desc())
        async with self._database.transaction() as session:
            found = list(await session.scalars(stmt))
        if not found:
            raise KeyError(head_id)  # the base class expects a LookupError
        return [StoredEntry.model_validate({"entry": data}).entry for data in found]

    async def write_record(
        self,
        record: ConversationRecord,
        *,
        new_entries: Sequence[ConversationEntry] = (),
        expected_revision: str | None,
    ) -> None:
        async with self._database.transaction() as session:
            await touch_project(session, self._project_id)
            stored = await self._record(session)
            if stored:
                record = dataclasses.replace(record, title=stored.title, metadata=stored.metadata)
            values = {
                "revision": record.revision,
                "record": StoredRecord(record=record).model_dump(mode="json")["record"],
            }
            if expected_revision is None:
                stmt = (
                    insert(ConversationRow)
                    .values(project_id=self._project_id, **values)
                    .on_conflict_do_nothing()
                )
            else:
                stmt = (
                    update(ConversationRow)
                    .where(
                        ConversationRow.project_id == self._project_id,
                        ConversationRow.revision == expected_revision,
                    )
                    .values(**values)
                )
            if await session.scalar(stmt.returning(ConversationRow.project_id)) is None:
                raise ConversationConflict(record.conversation_id)
            if new_entries:
                await session.execute(
                    insert(ConversationEntryRow),
                    [
                        {
                            "project_id": self._project_id,
                            "id": entry.id,
                            "parent_id": entry.parent_id,
                            "entry": StoredEntry(entry=entry).model_dump(mode="json")["entry"],
                        }
                        for entry in new_entries
                    ],
                )

    async def delete_record(self, conversation_id: str, *, expected_revision: str) -> None:
        async with self._database.transaction() as session:
            await touch_project(session, self._project_id)
            record = await self._record(session)
            if record is None or record.conversation_id != conversation_id:
                raise ConversationConflict(conversation_id)
            deleted = await session.scalar(
                delete(ConversationRow)
                .where(
                    ConversationRow.project_id == self._project_id,
                    ConversationRow.revision == expected_revision,
                )
                .returning(ConversationRow.project_id)
            )
            if deleted is None:
                raise ConversationConflict(conversation_id)
            await session.execute(
                delete(ConversationEntryRow).where(
                    ConversationEntryRow.project_id == self._project_id
                )
            )

    async def _record(self, session: AsyncSession) -> ConversationRecord | None:
        stmt = select(ConversationRow.record).where(ConversationRow.project_id == self._project_id)
        data = await session.scalar(stmt)
        return None if data is None else StoredRecord.model_validate({"record": data}).record
