from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.exc import InterfaceError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from decks import limits
from decks.db.exceptions import DatabaseUnavailableError


class Database:
    """The engine and the session factory of the app."""

    def __init__(self, url: str) -> None:
        statement_ms = limits.DATABASE_STATEMENT_SECONDS.value * 1000
        self._engine = create_async_engine(
            url,
            pool_pre_ping=True,
            hide_parameters=True,  # they hold chats and slides, and an error goes into the log
            connect_args={
                "timeout": limits.DATABASE_CONNECT_SECONDS.value,
                "command_timeout": limits.DATABASE_COMMAND_SECONDS.value,
                "server_settings": {"statement_timeout": str(statement_ms)},
            },
        )
        self._sessions = async_sessionmaker(self._engine, expire_on_commit=False)

    # Differs from the SQL rule, where the entry point opens one session: a chat turn and a
    # writer live through many model calls, and no transaction may stay open during one. So
    # each repository operation is its own unit of work.
    @asynccontextmanager
    async def transaction(self) -> AsyncGenerator[AsyncSession]:
        """Commit when the block succeeds. Roll back when it raises."""
        try:
            async with self._sessions() as session, session.begin():
                yield session
        except (OSError, TimeoutError, OperationalError, InterfaceError, PoolTimeoutError) as error:
            raise DatabaseUnavailableError from error

    async def dispose(self) -> None:
        await self._engine.dispose()
