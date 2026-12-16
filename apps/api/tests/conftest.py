# SPDX-License-Identifier: AGPL-3.0-or-later
import asyncio
import os
from collections.abc import AsyncIterator, Iterator

import asyncpg
import pytest
from cryptography.fernet import Fernet
from sqlalchemy.engine import make_url

TEST_DATABASE_URL = os.environ["TEST_DATABASE_URL"]
# !Critically dangerous: tests truncate every table, never point them at a real database
if not (make_url(TEST_DATABASE_URL).database or "").endswith("_test"):
    raise RuntimeError("TEST_DATABASE_URL must point to a database ending with _test")

os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["FIELD_ENCRYPTION_KEYS"] = Fernet.generate_key().decode()
os.environ["JWT_SECRET"] = "test-secret-" * 4
os.environ["LOG_LEVEL"] = "DEBUG"
# Blocks appear only when a test asks for them
os.environ["WALLET_MOCK_BLOCK_SECONDS"] = "86400"

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
)

from src.config import get_settings  # noqa: E402
from src.core.db import create_engine, create_session_factory  # noqa: E402
from src.main import app, lifespan  # noqa: E402
from src.models import Base  # noqa: E402
from tests.helpers import create_company, finish_setup, new_setup_code  # noqa: E402


async def _create_database() -> None:
    url = make_url(TEST_DATABASE_URL)
    connection = await asyncpg.connect(
        user=url.username,
        password=url.password,
        host=url.host,
        port=url.port,
        database="postgres",
    )
    try:
        exists = await connection.fetchval(
            "SELECT 1 FROM pg_database WHERE datname = $1", url.database
        )
        if not exists:
            await connection.execute(f'CREATE DATABASE "{url.database}"')
    finally:
        await connection.close()


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config(toml_file="pyproject.toml")


@pytest.fixture(scope="session", autouse=True)
def database(alembic_config: Config) -> Iterator[None]:
    asyncio.run(_create_database())
    command.upgrade(alembic_config, "head")
    yield


@pytest.fixture(scope="session")
async def engine(database: None) -> AsyncIterator[AsyncEngine]:
    engine = create_engine(get_settings())
    yield engine
    await engine.dispose()


@pytest.fixture
async def session_factory(
    engine: AsyncEngine,
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    yield create_session_factory(engine)
    # Real commits plus cleanup, so tests may use several parallel sessions
    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    async with engine.begin() as connection:
        await connection.execute(text(f"TRUNCATE {tables} CASCADE"))


@pytest.fixture
async def session(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    async with session_factory() as session:
        yield session


@pytest.fixture
async def client(session_factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncClient]:
    async with lifespan(app) as state:

        async def app_with_state(scope, receive, send):  # type: ignore[no-untyped-def]
            # ASGITransport does not run lifespan, so its state is injected here
            scope["state"] = dict(state)
            await app(scope, receive, send)

        transport = ASGITransport(app=app_with_state, raise_app_exceptions=False)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client


@pytest.fixture
async def new_company(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> AsyncClient:
    """Signed-in accountant right after the first wizard step."""
    await create_company(client, await new_setup_code(session_factory))
    return client


@pytest.fixture
async def accountant(new_company: AsyncClient) -> AsyncClient:
    """Signed-in accountant of a completely configured company."""
    await finish_setup(new_company)
    return new_company
