# SPDX-License-Identifier: AGPL-3.0-or-later
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.journal import service
from src.features.journal.exceptions import SensitiveDetailsError
from src.features.journal.models import JournalEntry
from tests.factories import create_company


async def test_entry_is_saved_with_the_callers_transaction(session: AsyncSession) -> None:
    company = await create_company(session)
    service.record(
        session,
        company_id=company.id,
        action="company.created",
        entity="company",
        entity_id=company.id,
        details={"currency": "USD"},
    )
    await session.commit()

    entry = (await session.scalars(select(JournalEntry))).one()
    assert entry.details == {"currency": "USD"}
    assert entry.created_at.tzinfo is not None


async def test_rollback_drops_the_entry(session: AsyncSession) -> None:
    company = await create_company(session)
    company_id = company.id
    service.record(session, company_id=company_id, action="x", entity="company")
    await session.rollback()
    assert await session.scalar(select(func.count()).select_from(JournalEntry)) == 0


@pytest.mark.parametrize("details", [{"amount": 1}, {"nested": [{"memo": "x"}]}])
async def test_sensitive_details_are_rejected(session: AsyncSession, details: dict) -> None:
    company = await create_company(session)
    with pytest.raises(SensitiveDetailsError):
        service.record(
            session, company_id=company.id, action="x", entity="company", details=details
        )
