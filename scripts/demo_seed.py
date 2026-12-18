# SPDX-License-Identifier: AGPL-3.0-or-later
# Fills a fresh Zeld on the mock wallet with demo data through its API: team, history, drafts.
# Run it with make demo, it needs ENVIRONMENT=development and WALLET_BACKEND=mock.
import argparse
import os
import sys
from dataclasses import dataclass

import httpx

ACCOUNTANT_LOGIN = "accountant"
# Demo installations only, they are printed at the end for whoever shows the demo
ACCOUNTANT_PASSWORD = "demo-accountant-password"  # noqa: S105
WALLET_PASSWORD = "demo-wallet-password"  # noqa: S105
EMPLOYEE_PASSWORD = "demo-employee-password"  # noqa: S105
# The mock wallet starts empty, this pays several months of the demo team
TOP_UP_ZAT = 50 * 100_000_000


@dataclass(frozen=True)
class Person:
    login: str
    full_name: str
    job_title: str
    salary: str
    currency: str
    priority: int
    # The mock recognizes an address by its prefix, the rest only has to be unique
    address: str


TEAM = [
    Person("aigerim", "Aigerim Sadykova", "Designer", "1200.00", "USD", 1, "utest1" + "a" * 141),
    Person("daniyar", "Daniyar Omarov", "Backend dev", "1800.00", "USD", 1, "utest1" + "c" * 141),
    Person(
        "madina", "Madina Akhmetova", "Office manager", "450000.00", "KZT", 2, "utest1" + "d" * 141
    ),
    Person("timur", "Timur Bekov", "Support", "700.00", "USD", 3, "utest1" + "e" * 141),
]
# Invited, but has not registered yet: shows the invite in the team list
INVITED = ("Alina Serikova", "QA engineer")
PAID_PERIOD = ("2026-10-01", "2026-10-31")
DRAFT_PERIOD = ("2026-11-01", "2026-11-30")


class DemoError(Exception):
    pass


class Api:
    def __init__(self, base_url: str) -> None:
        self.http = httpx.Client(base_url=base_url.rstrip("/") + "/api", timeout=60)

    def call(self, method: str, path: str, token: str | None = None, **kwargs: object) -> dict:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        response = self.http.request(method, path, headers=headers, **kwargs)  # type: ignore[arg-type]
        if response.status_code >= 400:
            raise DemoError(f"{method} {path}: {response.status_code} {response.text}")
        return response.json() if response.content else {}


def set_up_company(api: Api, setup_code: str, public_url: str) -> str:
    token = api.call(
        "POST",
        "/setup/company",
        json={
            "setup_code": setup_code,
            "company_name": "Demo Studio",
            "currency": "USD",
            "timezone": "Asia/Almaty",
            "login": ACCOUNTANT_LOGIN,
            "password": ACCOUNTANT_PASSWORD,
        },
    )["access_token"]
    words = api.call("POST", "/setup/wallet", token, json={"password": WALLET_PASSWORD})[
        "seed_phrase"
    ]
    api.call(
        "POST",
        "/setup/wallet/confirm",
        token,
        json={"words": {"1": words[0], "12": words[11], "24": words[23]}},
    )
    api.call("POST", "/setup/complete", token, json={"public_url": public_url, "payout_day": 5})
    print("Company, accountant and wallet are ready")
    return token


def top_up(api: Api) -> None:
    api.call("POST", "/dev/wallet/deposit", json={"amount_zat": TOP_UP_ZAT, "memo": "Demo top-up"})
    api.call("POST", "/dev/wallet/mine", json={"blocks": 10})
    print(f"Company wallet got {TOP_UP_ZAT // 100_000_000} TAZ")


def hire(api: Api, token: str, person: Person) -> None:
    """Card, invite, registration, verified address and salary of one employee."""
    employee = api.call(
        "POST",
        "/team/employees",
        token,
        json={"full_name": person.full_name, "job_title": person.job_title},
    )
    invite = api.call("POST", f"/team/employees/{employee['id']}/invite", token)
    started = api.call("POST", "/invites/start", json={"token": invite["url"].split("#", 1)[1]})
    employee_token = api.call(
        "POST",
        "/invites/register",
        json={
            "registration_token": started["registration_token"],
            "login": person.login,
            "password": EMPLOYEE_PASSWORD,
        },
    )["access_token"]
    api.call("POST", "/employee/address", employee_token, json={"address": person.address})
    code = next(
        sent["memo"] for sent in api.call("GET", "/dev/wallet/sent") if sent["to"] == person.address
    )
    api.call("POST", "/employee/address/confirm", employee_token, json={"code": code})
    # The change of the test transfer must be confirmed before the next one
    api.call("POST", "/dev/wallet/mine", json={"blocks": 10})
    api.call(
        "PUT",
        f"/payroll/employees/{employee['id']}/salary-settings",
        token,
        json={"amount": person.salary, "currency": person.currency, "priority": person.priority},
    )
    print(f"Hired {person.full_name}: address verified, salary {person.salary} {person.currency}")


def invite_only(api: Api, token: str) -> None:
    full_name, job_title = INVITED
    employee = api.call(
        "POST", "/team/employees", token, json={"full_name": full_name, "job_title": job_title}
    )
    api.call("POST", f"/team/employees/{employee['id']}/invite", token)
    print(f"Invited {full_name}, the invite is not used")


def pay_period(api: Api, token: str, start: str, end: str) -> None:
    dates = {"period_start": start, "period_end": end}
    period = api.call("POST", "/payroll/periods", token, json=dates)
    api.call("POST", "/auth/password/confirm", token, json={"password": ACCOUNTANT_PASSWORD})
    api.call("POST", f"/payroll/periods/{period['id']}/approve", token)
    body = api.call("POST", f"/payroll/periods/{period['id']}/process", token)
    for _ in range(5):
        if body["period"]["status"] in {"completed", "partial"}:
            break
        api.call("POST", "/dev/wallet/mine", json={"blocks": 10})
        body = api.call("POST", f"/payroll/periods/{period['id']}/process", token)
    print(f"Period {start}..{end}: {body['period']['status']}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default=os.environ.get("ZELD_API", "http://127.0.0.1:8000"))
    parser.add_argument("--setup-code", default=os.environ.get("SETUP_CODE", ""))
    parser.add_argument(
        "--public-url", default=os.environ.get("ZELD_PUBLIC_URL", "http://localhost:3000")
    )
    args = parser.parse_args()

    api = Api(args.api)
    try:
        if api.call("GET", "/setup/status")["step"] != "company":
            raise DemoError("Zeld is already set up, demo data needs an empty one: make demo-reset")
        if not args.setup_code:
            raise DemoError("No setup code, run it with make demo")
        token = set_up_company(api, args.setup_code, args.public_url)
        top_up(api)
        for person in TEAM:
            hire(api, token, person)
        invite_only(api, token)
        pay_period(api, token, *PAID_PERIOD)
        draft = {"period_start": DRAFT_PERIOD[0], "period_end": DRAFT_PERIOD[1]}
        api.call("POST", "/payroll/periods", token, json=draft)
        print(f"Period {DRAFT_PERIOD[0]}..{DRAFT_PERIOD[1]}: draft, approve it in the demo")
        employees = api.call("GET", "/team/employees", token)
        designer = next(item for item in employees if item["full_name"] == TEAM[0].full_name)
        api.call(
            "POST",
            "/bonuses",
            token,
            json={
                "employee_id": designer["id"],
                "amount": "150.00",
                "currency": "USD",
                "reason": "New brand book",
            },
        )
        print("Bonus for the designer: draft, pay it in the demo")
    except (DemoError, httpx.HTTPError) as error:
        print(f"Demo data failed: {error}", file=sys.stderr)
        return 1

    print()
    print(f"Open {args.public_url}")
    print(f"  Accountant: {ACCOUNTANT_LOGIN} / {ACCOUNTANT_PASSWORD}")
    print(f"  Wallet password: {WALLET_PASSWORD}")
    print(f"  Employees:  {', '.join(person.login for person in TEAM)} / {EMPLOYEE_PASSWORD}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
