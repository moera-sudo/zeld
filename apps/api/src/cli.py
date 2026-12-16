# SPDX-License-Identifier: AGPL-3.0-or-later
# Commands for the server administrator: python -m src.cli <command>.
import argparse
import asyncio
import getpass
import sys

from pydantic import SecretStr, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import src.models  # noqa: F401
from src.config.database import AsyncSessionLocal, engine
from src.features.auth import service as auth_service
from src.features.auth.constants import Role
from src.features.auth.models import CompanyMember, User
from src.features.auth.schemas import NewPassword
from src.features.journal import service as journal_service
from src.features.setup.service import issue_setup_code


async def reset_accountant_password(db: AsyncSession, password: SecretStr) -> str | None:
    """Set a new login password and sign out every device. The wallet password stays the same."""
    result = await db.execute(
        select(User, CompanyMember.company_id)
        .join(CompanyMember, CompanyMember.user_id == User.id)
        .where(CompanyMember.role == Role.ACCOUNTANT)
        .order_by(CompanyMember.created_at)
        .limit(1)
    )
    row = result.one_or_none()
    if row is None:
        return None
    user, company_id = row
    await auth_service.change_password(db, user, password)
    journal_service.add_entry(
        db,
        company_id,
        "auth.password_reset",
        entity="user",
        entity_id=user.id,
        details={"source": "server console"},
    )
    await db.commit()
    return user.login


def ask_password() -> SecretStr:
    first = getpass.getpass("New login password: ")
    if first != getpass.getpass("Repeat the password: "):
        sys.exit("Passwords do not match")
    try:
        return TypeAdapter(NewPassword).validate_python(first)
    except ValidationError:
        sys.exit("The password must have 10 to 128 characters")


async def run_setup_code() -> None:
    async with AsyncSessionLocal() as db:
        code = await issue_setup_code(db)
    print(f"Setup code: {code}" if code else "The company already exists")
    await engine.dispose()


async def run_reset_password(password: SecretStr) -> None:
    async with AsyncSessionLocal() as db:
        login = await reset_accountant_password(db, password)
    print(f"Password changed for {login}" if login else "There is no accountant yet")
    await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m src.cli")
    parser.add_argument("command", choices=["setup-code", "reset-accountant-password"])
    command = parser.parse_args().command
    if command == "setup-code":
        asyncio.run(run_setup_code())
    else:
        asyncio.run(run_reset_password(ask_password()))


if __name__ == "__main__":
    main()
