# SPDX-License-Identifier: AGPL-3.0-or-later
import asyncio
import logging
import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.journal.models import JournalEntry
from src.features.team.constants import EmployeeStatus
from src.features.team.models import Company, Employee
from tests import factories
from tests.helpers import sign_in

URL = "/api/team/employees"


async def add_employee(client: AsyncClient, full_name: str = "Test Person", **fields: Any) -> dict:
    response = await client.post(URL, json={"full_name": full_name, **fields})
    assert response.status_code == 201, response.text
    return response.json()


async def set_status(session: AsyncSession, status: EmployeeStatus) -> None:
    await session.execute(update(Employee).values(status=status))
    await session.commit()


async def test_create_and_get(accountant: AsyncClient) -> None:
    employee = await add_employee(accountant, "  Aigerim Sadykova ", job_title="Designer")
    assert employee["full_name"] == "Aigerim Sadykova"
    assert (employee["job_title"], employee["nickname"]) == ("Designer", None)
    assert employee["status"] == "invited"
    assert (await accountant.get(f"{URL}/{employee['id']}")).json() == employee


async def test_list_is_sorted_and_filtered(accountant: AsyncClient, session: AsyncSession) -> None:
    assert (await accountant.get(URL)).json() == []
    await add_employee(accountant, "boris")
    await add_employee(accountant, "Anna")
    await set_status(session, EmployeeStatus.ACTIVE)
    await add_employee(accountant, "Clara")

    async def names(**params: str) -> list[str]:
        response = await accountant.get(URL, params=params)
        return [employee["full_name"] for employee in response.json()]

    assert await names() == ["Anna", "boris", "Clara"]
    assert await names(status="active") == ["Anna", "boris"]
    assert await names(status="paused") == []
    assert (await accountant.get(URL, params={"status": "fired"})).status_code == 422


async def test_update(accountant: AsyncClient) -> None:
    employee = await add_employee(accountant, nickname="Nick", job_title="Designer")
    url = f"{URL}/{employee['id']}"
    changes = {"full_name": "New Name", "nickname": None}
    expected = employee | changes
    assert (await accountant.patch(url, json=changes)).json() == expected
    assert (await accountant.patch(url, json={})).json() == expected
    assert (await accountant.get(url)).json() == expected

    # The status is changed only by pause and resume
    await accountant.patch(url, json={"status": "active"})
    assert (await accountant.get(url)).json()["status"] == "invited"


@pytest.mark.parametrize(
    "body", [{"full_name": "  "}, {"full_name": None}, {"full_name": "a" * 201}, {"nickname": ""}]
)
async def test_invalid_data(accountant: AsyncClient, body: dict[str, Any]) -> None:
    employee = await add_employee(accountant)
    url = f"{URL}/{employee['id']}"
    assert (await accountant.patch(url, json=body)).status_code == 422
    assert (await accountant.post(URL, json={"full_name": "Name"} | body)).status_code == 422


async def test_pause_and_resume(accountant: AsyncClient, session: AsyncSession) -> None:
    employee = await add_employee(accountant)
    url = f"{URL}/{employee['id']}"
    await factories.create_verified_address(session, uuid.UUID(employee["id"]))
    await set_status(session, EmployeeStatus.ACTIVE)

    paused = await accountant.post(f"{url}/pause")
    assert (paused.status_code, paused.json()["status"]) == (200, "paused")
    again = await accountant.post(f"{url}/pause")
    assert (again.status_code, again.json()["code"]) == (409, "employee_not_active")

    resumed = await accountant.post(f"{url}/resume")
    assert (resumed.status_code, resumed.json()["status"]) == (200, "active")
    again = await accountant.post(f"{url}/resume")
    assert (again.status_code, again.json()["code"]) == (409, "employee_not_paused")


@pytest.mark.parametrize("status", [EmployeeStatus.INVITED, EmployeeStatus.PENDING_VERIFICATION])
async def test_pause_cannot_skip_the_address_check(
    accountant: AsyncClient, session: AsyncSession, status: EmployeeStatus
) -> None:
    employee = await add_employee(accountant)
    await set_status(session, status)
    for action in ("pause", "resume"):
        response = await accountant.post(f"{URL}/{employee['id']}/{action}")
        assert response.status_code == 409
    assert (await accountant.get(f"{URL}/{employee['id']}")).json()["status"] == status


async def test_parallel_pause_is_recorded_once(
    accountant: AsyncClient, session: AsyncSession
) -> None:
    employee = await add_employee(accountant)
    await set_status(session, EmployeeStatus.ACTIVE)
    url = f"{URL}/{employee['id']}/pause"
    responses = await asyncio.gather(*(accountant.post(url) for _ in range(3)))
    assert sorted(response.status_code for response in responses) == [200, 409, 409]
    actions = await session.scalars(select(JournalEntry.action))
    assert list(actions).count("employee.paused") == 1


async def test_employee_of_another_company_is_hidden(
    accountant: AsyncClient, session: AsyncSession
) -> None:
    other_company = await factories.create_company(session, "Other")
    stranger = await factories.create_employee(session, other_company)
    assert (await accountant.get(URL)).json() == []
    for employee_id in (stranger.id, uuid.uuid4()):
        url = f"{URL}/{employee_id}"
        responses = [
            await accountant.get(url),
            await accountant.patch(url, json={"full_name": "Hacked"}),
            await accountant.post(f"{url}/pause"),
            await accountant.post(f"{url}/resume"),
        ]
        for response in responses:
            assert (response.status_code, response.json()["code"]) == (404, "employee_not_found")


async def test_access(accountant: AsyncClient, session: AsyncSession) -> None:
    employee = await add_employee(accountant, "Own Name", nickname="Secret note")
    await add_employee(accountant, "Colleague")
    url = f"{URL}/{employee['id']}"
    accountant_requests = [
        ("GET", URL, None),
        ("POST", URL, {"full_name": "Name"}),
        ("GET", url, None),
        ("PATCH", url, {"full_name": "Name"}),
        ("POST", f"{url}/pause", None),
        ("POST", f"{url}/resume", None),
    ]
    denied = await accountant.get("/api/employee/me")
    assert (denied.status_code, denied.json()["code"]) == (403, "employee_only")

    user = await factories.create_employee_user(session, "employee", "employee-password")
    await sign_in(accountant, "employee", "employee-password")
    # A login without a card in the team sees nothing
    assert (await accountant.get("/api/employee/me")).status_code == 404

    await session.execute(
        update(Employee).where(Employee.id == uuid.UUID(employee["id"])).values(user_id=user.id)
    )
    await session.commit()
    profile = await accountant.get("/api/employee/me")
    assert profile.json() == {"full_name": "Own Name", "job_title": None, "status": "invited"}
    for method, path, body in accountant_requests:
        response = await accountant.request(method, path, json=body)
        assert (response.status_code, response.json()["code"]) == (403, "accountant_only"), path

    accountant.headers.pop("Authorization")
    for method, path, body in [*accountant_requests, ("GET", "/api/employee/me", None)]:
        assert (await accountant.request(method, path, json=body)).status_code == 401, path


async def test_names_stay_private(
    accountant: AsyncClient, session: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.DEBUG):
        employee = await add_employee(accountant, "Very Secret")
        await accountant.patch(f"{URL}/{employee['id']}", json={"full_name": "Also Secret"})
    assert "Secret" not in caplog.text
    for table in ("employee", "journal_entry"):
        rows = (await session.execute(text(f"SELECT * FROM {table}"))).all()  # noqa: S608
        assert "Secret" not in str(rows)

    company_id = await session.scalar(select(Company.id))
    entries = await session.scalars(
        select(JournalEntry)
        .where(JournalEntry.entity == "employee")
        .order_by(JournalEntry.created_at)
    )
    recorded = [(entry.action, str(entry.entity_id), entry.company_id) for entry in entries]
    assert recorded == [
        ("employee.created", employee["id"], company_id),
        ("employee.updated", employee["id"], company_id),
    ]
