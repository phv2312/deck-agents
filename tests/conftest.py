import runpy
from collections.abc import Generator

import pytest
from testcontainers.community.postgres import PostgresContainer


@pytest.fixture(scope="session")
def postgres_url() -> Generator[str]:
    """A real PostgreSQL with the migrations of the app, one for the whole test session."""
    with PostgresContainer("postgres:18.7-trixie", driver="asyncpg") as postgres:
        url = postgres.get_connection_url()
        with pytest.MonkeyPatch.context() as patch:
            patch.setenv("DECKS_DATABASE_URL", url)
            runpy.run_module("decks.migrations", run_name="__main__")
        yield url


@pytest.fixture(autouse=True)
def dev_login(monkeypatch: pytest.MonkeyPatch) -> None:
    """The app under test trusts its caller: a test has no load balancer."""
    monkeypatch.setenv("DECKS_ENVIRONMENT", "local")
    monkeypatch.setenv("DECKS_AUTH_MODE", "dev")


@pytest.fixture
def database_url(postgres_url: str, monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setenv("DECKS_DATABASE_URL", postgres_url)
    return postgres_url
