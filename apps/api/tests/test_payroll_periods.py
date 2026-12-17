# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.payouts import service as payouts_service
from src.features.payouts.constants import PayoutKind
from src.features.payouts.exceptions import PayoutFrozenError
from src.features.payouts.models import Payout
from src.features.payouts.schemas import PayoutData
from src.features.payroll.models import (
    PayrollPeriod,
    PayrollPeriodRate,
    PayrollPeriodStatus,
    SalarySetting,
)
from src.features.payroll.rates import RateQuote, get_exchange_rate_provider
from src.features.team.constants import Currency, EmployeeStatus
from src.features.team.models import Company
from src.main import app
from tests import factories


class FixedRates:
    def __init__(self, usd: Decimal) -> None:
        self.usd = usd

    async def get_rates(self, currencies: set[Currency]) -> dict[Currency, RateQuote]:
        return {
            currency: RateQuote(self.usd, datetime.now(UTC), "test-provider")
            for currency in currencies
        }


async def test_period_approval_freezes_rates_and_processes_payouts(
    accountant: AsyncClient, session: AsyncSession
) -> None:
    provider = FixedRates(Decimal("500.000000000000"))
    app.dependency_overrides[get_exchange_rate_provider] = lambda: provider
    try:
        company = (await session.scalars(select(Company))).one()
        employee = await factories.create_employee(session, company, "Period Employee")
        employee.status = EmployeeStatus.ACTIVE
        await factories.create_verified_address(session, employee.id)
        session.add(
            SalarySetting(
                employee_id=employee.id,
                amount=Decimal("100.00"),
                currency=Currency.USD,
                priority=10,
                payout_date=date(2027, 1, 1),
                payout_time=datetime.min.time(),
                timezone="UTC",
            )
        )
        await session.commit()

        created = await accountant.post(
            "/api/payroll/periods",
            json={"period_start": "2026-12-01", "period_end": "2026-12-31"},
        )
        assert created.status_code == 201, created.text
        period_id = created.json()["id"]
        preview = await accountant.get(f"/api/payroll/periods/{period_id}/preview")
        assert preview.status_code == 200, preview.text
        preview_body = preview.json()
        assert preview_body["total_zatoshi"] == 20_000_000
        assert preview_body["payout_count"] == 1
        assert preview_body["lines"][0]["rate_source"] == "test-provider"

        approved = await accountant.post(f"/api/payroll/periods/{period_id}/approve")
        assert approved.status_code == 200, approved.text
        assert approved.json()["period"]["status"] == "approved"
        assert approved.json()["lines"][0]["rate_fiat_per_zec"] == "500.000000000000"
        repeated_approval = await accountant.post(f"/api/payroll/periods/{period_id}/approve")
        assert (repeated_approval.status_code, repeated_approval.json()["code"]) == (
            409,
            "payroll_period_invalid_state",
        )

        provider.usd = Decimal("900.000000000000")
        frozen = await accountant.get(f"/api/payroll/periods/{period_id}/preview")
        assert frozen.json()["lines"][0]["rate_fiat_per_zec"] == "500.000000000000"
        async with session.begin():
            saved_quote = await session.scalar(
                select(PayrollPeriodRate).where(PayrollPeriodRate.period_id == uuid.UUID(period_id))
            )
            assert saved_quote is not None
            assert saved_quote.fiat_per_zec == Decimal("500.000000000000")
            payout = await session.scalar(
                select(Payout).where(Payout.period_id == uuid.UUID(period_id))
            )
            assert payout is not None
            with pytest.raises(PayoutFrozenError):
                await payouts_service.prepare(
                    session,
                    company.id,
                    PayoutData(
                        employee_id=employee.id,
                        kind=PayoutKind.SALARY,
                        source_id=uuid.UUID(period_id),
                        amount_zat=payout.amount_zat + 1,
                        fiat_amount=payout.fiat_amount,
                        currency=payout.currency,
                        rate=Decimal("900"),
                        memo="changed",
                        period_id=uuid.UUID(period_id),
                        rate_observed_at=datetime.now(UTC),
                        rate_source="test-provider",
                    ),
                )

        processed = await accountant.post(f"/api/payroll/periods/{period_id}/process")
        assert processed.status_code == 200, processed.text
        assert processed.json()["period"]["status"] == "processing"
        await accountant.post("/api/dev/wallet/mine", json={"blocks": 3})
        completed = await accountant.post(f"/api/payroll/periods/{period_id}/process")
        assert completed.status_code == 200, completed.text
        assert completed.json()["period"]["status"] == "completed"

        async with session.begin():
            saved_period = await session.get(PayrollPeriod, uuid.UUID(period_id))
            assert saved_period is not None
            assert saved_period.status is PayrollPeriodStatus.COMPLETED
    finally:
        app.dependency_overrides.pop(get_exchange_rate_provider, None)
