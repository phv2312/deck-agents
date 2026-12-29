import asyncio

from alembic import context
from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from decks.db.base import Base
from decks.repos import tables  # noqa: F401 - the import registers the tables on Base
from decks.settings import DatabaseSettings


class OnlineMigrations:
    def __init__(self, url: str) -> None:
        self._url = url

    async def run(self) -> None:
        engine = create_async_engine(self._url, poolclass=NullPool)
        async with engine.connect() as connection:
            await connection.run_sync(self._apply)
        await engine.dispose()

    def _apply(self, connection: Connection) -> None:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()


asyncio.run(OnlineMigrations(DatabaseSettings().url.get_secret_value()).run())
