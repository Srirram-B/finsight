"""Pytest setup, loaded before any test (D21): tests use their OWN database, finsight_test.

So running the tests never touches the reports you loaded into the real database.
The test database lives in the same Postgres container; it is created and migrated automatically.
"""

import asyncio
import os
from concurrent.futures import ThreadPoolExecutor

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+asyncpg://finsight:finsight@localhost:5433/finsight_test"
)
# Must happen before any app module is imported: the app reads DATABASE_URL when it starts.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

import asyncpg  # noqa: E402
import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402


async def _create_test_database_if_missing() -> bool:
    server, name = TEST_DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://").rsplit("/", 1)
    try:
        connection = await asyncpg.connect(f"{server}/postgres")
    except (OSError, asyncpg.PostgresError):
        return False  # database server not running: the database tests will report it themselves
    try:
        if not await connection.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", name):
            await connection.execute(f'CREATE DATABASE "{name}"')
    finally:
        await connection.close()
    return True


def _prepare_test_database() -> None:
    if asyncio.run(_create_test_database_if_missing()):
        command.upgrade(Config("alembic.ini"), "head")  # same tables as the real database (migration 0001)


@pytest.fixture(scope="session", autouse=True)
def test_database():
    # Run in a separate thread so its event loops never mix with pytest-asyncio's loop.
    with ThreadPoolExecutor(max_workers=1) as pool:
        pool.submit(_prepare_test_database).result()
    yield
