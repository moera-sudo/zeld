# SPDX-License-Identifier: AGPL-3.0-or-later
import uuid

from httpx import AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.journal import service as journal_service
from src.features.team.models import Employee
from src.utils.xlsx import XLSX_MEDIA_TYPE
from tests.helpers import add_employee
from tests.xlsx_reader import read_cells, read_table

URL = "/api/journal"


async def test_list_filters_by_employee_and_paginates(
    accountant: AsyncClient, session: AsyncSession
) -> None:
    employee_a = await add_employee(accountant, "Employee A")
    employee_b = await add_employee(accountant, "Employee B")
    async with session.begin():
        # Entries attach to their company and are committed by this fixture transaction.
        company_id = (
            await session.execute(
                text("SELECT company_id FROM employee WHERE id = :id"), {"id": employee_a}
            )
        ).scalar_one()
        journal_service.add_entry(
            session,
            company_id,
            "salary.updated",
            entity="employee",
            entity_id=uuid.UUID(employee_a),
        )
        journal_service.add_entry(
            session,
            company_id,
            "employee.paused",
            entity="employee",
            entity_id=uuid.UUID(employee_b),
        )

    response = await accountant.get(
        URL, params={"employee_id": employee_a, "page": 1, "page_size": 1}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["total"], body["page"], body["page_size"]) == (2, 1, 1)
    assert len(body["items"]) == 1
    assert body["items"][0]["entity_id"] == employee_a
    assert body["items"][0]["action"] in {"employee.created", "salary.updated"}

    outside_range = await accountant.get(URL, params={"date_from": "2999-01-01"})
    assert outside_range.status_code == 200, outside_range.text
    assert outside_range.json()["total"] == 0


async def test_journal_rejects_foreign_employee_and_reversed_dates(accountant: AsyncClient) -> None:
    missing = await accountant.get(URL, params={"employee_id": str(uuid.uuid4())})
    assert (missing.status_code, missing.json()["code"]) == (404, "employee_not_found")
    invalid = await accountant.get(URL, params={"date_from": "2026-12-02", "date_to": "2026-12-01"})
    assert (invalid.status_code, invalid.json()["code"]) == (422, "invalid_journal_filter")


async def test_excel_export_is_readable_and_never_runs_formulas(
    accountant: AsyncClient, session: AsyncSession
) -> None:
    employee_id = await add_employee(accountant, "Excel employee")
    async with session.begin():
        employee = await session.scalar(select(Employee).where(Employee.id == employee_id))
        assert employee is not None
        journal_service.add_entry(
            session,
            employee.company_id,
            '=HYPERLINK("x")',
            entity="employee",
            entity_id=employee.id,
            details={"fields": ["job_title", "full_name"]},
        )

    response = await accountant.get(f"{URL}/export.xlsx", params={"employee_id": employee_id})
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == XLSX_MEDIA_TYPE
    assert ".xlsx" in response.headers["content-disposition"]
    rows = read_table(response.content, first_header="Time (")
    assert read_cells(response.content)["A1"].value == "Zeld journal"

    injected = next(row for row in rows if row["Action code"].value == '=HYPERLINK("x")')
    # Text cells are inline strings without a formula, a spreadsheet shows them as they are
    assert injected["Action code"].kind == "inlineStr" and injected["Action code"].formula is None
    assert injected["Subject"].value == "Employee: Excel employee"
    assert injected["Details"].value == "fields: job_title, full_name"
    assert injected["Subject ID"].value == employee_id
    created = next(row for row in rows if row["Action code"].value == "employee.created")
    assert created["Action"].value == "Employee created"
    assert created["Performed by"].value.startswith("Accountant (")
    # A real date, so it sorts and filters as a date
    assert float(created[next(key for key in created if key.startswith("Time"))].value) > 46000


async def test_excel_export_needs_sign_in(client: AsyncClient) -> None:
    response = await client.get(f"{URL}/export.xlsx")
    assert response.status_code == 401
