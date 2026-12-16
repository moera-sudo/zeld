# SPDX-License-Identifier: AGPL-3.0-or-later
"""Commands for the server administrator: python -m src.cli <command>."""

import argparse
import asyncio
import getpass
import sys

from pydantic import SecretStr, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import src.models  # noqa: F401
from src.config import get_settings
from src.core.db import create_engine, create_session_factory
from src.features.auth import service as auth_service
from src.features.auth.constants import Role
from src.features.auth.models import CompanyMember, User
from src.features.auth.schemas import NewPassword
from src.features.journal import service as journal
from src.features.setup.service import issue_setup_code


async def reset_accountant_password(session: AsyncSession, password: SecretStr) -> str | None:
    """Set a new login password and sign out every device. The wallet password is not affected."""
    row = (
        await session.execute(
            select(User, CompanyMember.company_id)
            .join(CompanyMember, CompanyMember.user_id == User.id)
            .where(CompanyMember.role == Role.ACCOUNTANT)
            .order_by(CompanyMember.created_at)
            .limit(1)
        )
    ).one_or_none()
    if row is None:
        return None
    user, company_id = row
    await auth_service.set_password(session, user, password)
    journal.record(
        session,
        company_id=company_id,
        action="auth.password_reset",
        entity="user",
        entity_id=user.id,
        details={"source": "server console"},
    )
    await session.commit()
    return user.login


def _ask_password() -> SecretStr:
    first = getpass.getpass("New login password: ")
    if first != getpass.getpass("Repeat the password: "):
        sys.exit("Passwords do not match")
    try:
        return TypeAdapter(NewPassword).validate_python(first)
    except ValidationError:
        sys.exit("The password must have 10 to 128 characters")


async def _run(command: str, password: SecretStr | None) -> None:
    engine = create_engine(get_settings())
    try:
        async with create_session_factory(engine)() as session:
            if command == "setup-code":
                code = await issue_setup_code(session)
                print(f"Setup code: {code}" if code else "The company already exists")
            elif password is not None:
                login = await reset_accountant_password(session, password)
                print(f"Password changed for {login}" if login else "There is no accountant yet")
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m src.cli")
    parser.add_argument("command", choices=["setup-code", "reset-accountant-password"])
    command = parser.parse_args().command
    password = _ask_password() if command == "reset-accountant-password" else None
    asyncio.run(_run(command, password))


if __name__ == "__main__":
    main()
