# SPDX-License-Identifier: AGPL-3.0-or-later
import asyncio

from alembic import command
from alembic.config import Config


async def test_models_match_migrations(alembic_config: Config) -> None:
    # env.py starts its own event loop, so Alembic runs in a thread
    await asyncio.to_thread(command.check, alembic_config)


async def test_downgrade_and_upgrade(alembic_config: Config) -> None:
    await asyncio.to_thread(command.downgrade, alembic_config, "base")
    await asyncio.to_thread(command.upgrade, alembic_config, "head")
