# SPDX-License-Identifier: AGPL-3.0-or-later
# Runs the payroll demo on a set-up Zeld with the real testnet wallet: hire, verify, pay, bonus.
# Needs real employee wallets (Zingo, Zkool): the verification code arrives in their memo.
import argparse
import getpass
import os
import re
import secrets
import sys
import time
from dataclasses import dataclass
from datetime import date, timedelta

import httpx

# Testnet blocks come every ~25 s, 10 confirmations take about 4 minutes
POLL_SECONDS = int(os.environ.get("DEMO_POLL_SECONDS", "20"))
CONFIRM_TIMEOUT_SECONDS = 20 * 60
FINISHED_PERIOD = {"completed", "partial"}
FINISHED_PAYOUT = {"confirmed", "failed"}
# The change of the previous transfer is not spendable yet, the API asks to try later
RETRY_LATER = {"test_transfer_delayed", "too_many_transfers", "funds_pending"}


@dataclass(frozen=True)
class Hire:
    full_name: str
    address: str


class DemoError(Exception):
    pass


class ApiError(DemoError):
    def __init__(self, status: int, code: str, text: str) -> None:
        super().__init__(f"{status} {code or text}")
        self.status = status
        self.code = code


class Api:
    """Calls the Zeld API as the accountant and logs in again when the access token expires."""

    def __init__(self, base_url: str, verify_tls: bool) -> None:
        self.http = httpx.Client(
            base_url=base_url.rstrip("/") + "/api", timeout=120, verify=verify_tls
        )
        self.credentials: tuple[str, str] | None = None
        self.token: str | None = None

    def login(self, login: str, password: str) -> None:
        self.credentials = (login, password)
        self.token = self.call(
            "POST", "/auth/login", auth=False, json={"login": login, "password": password}
        )["access_token"]

    def call(
        self, method: str, path: str, token: str | None = None, auth: bool = True, **kwargs: object
    ):
        bearer = token or (self.token if auth else None)
        headers = {"Authorization": f"Bearer {bearer}"} if bearer else {}
        response = self.http.request(method, path, headers=headers, **kwargs)  # type: ignore[arg-type]
        if response.status_code == 401 and auth and token is None and self.credentials:
            self.login(*self.credentials)
            return self.call(method, path, **kwargs)
        if response.status_code >= 400:
            try:
                code = response.json().get("code", "")
            except ValueError:
                code = ""
            raise ApiError(response.status_code, code, response.text[:300])
        return response.json() if response.content else {}


def ask(prompt: str) -> str:
    value = input(prompt).strip()
    if not value:
        raise DemoError("Empty answer, stopped")
    return value


def tz(value: int) -> str:
    return f"{value / 100_000_000:.8f} TAZ"


def check_wallet(api: Api) -> None:
    account = api.call("GET", "/account")
    if not account["connected"]:
        raise DemoError("The wallet is not connected to lightwalletd")
    if account["locked"]:
        api.call("POST", "/account/unlock", json={"password": getpass.getpass("Wallet password: ")})
        print("Wallet unlocked")
    while not api.call("GET", "/account")["synced"]:
        print("Waiting for the wallet to sync...")
        time.sleep(POLL_SECONDS)
    account = api.call("GET", "/account")
    print(
        f"Balance: spendable {tz(account['spendable_zat'])}, pending {tz(account['pending_zat'])}"
    )


def retry_later(action, what: str):
    """Repeats an action while the API answers that the wallet change is not ready yet."""
    deadline = time.monotonic() + CONFIRM_TIMEOUT_SECONDS
    while True:
        try:
            return action()
        except ApiError as error:
            if error.code not in RETRY_LATER or time.monotonic() > deadline:
                raise
            print(f"  {what}: {error.code}, trying again in {POLL_SECONDS} s")
            time.sleep(POLL_SECONDS)


def login_for(full_name: str, taken: set[str]) -> str:
    base = re.sub(r"[^a-z0-9]+", ".", full_name.lower()).strip(".")[:40] or "employee"
    login, number = base if len(base) >= 3 else f"{base}.demo", 2
    while login in taken:
        login, number = f"{base}{number}", number + 1
    taken.add(login)
    return login


def hire(
    api: Api, person: Hire, login: str, password: str, salary: str, currency: str, priority: int
) -> str:
    """Card, invite, registration, verified address and salary of one employee."""
    employee = api.call("POST", "/team/employees", json={"full_name": person.full_name})
    invite = api.call("POST", f"/team/employees/{employee['id']}/invite")
    started = api.call(
        "POST", "/invites/start", auth=False, json={"token": invite["url"].split("#", 1)[1]}
    )
    employee_token = api.call(
        "POST",
        "/invites/register",
        auth=False,
        json={
            "registration_token": started["registration_token"],
            "login": login,
            "password": password,
        },
    )["access_token"]
    retry_later(
        lambda: api.call(
            "POST", "/employee/address", employee_token, json={"address": person.address}
        ),
        "test transfer",
    )
    print(f"  Test transfer sent to {person.full_name}, wait for the memo in the wallet (1-3 min)")
    while True:
        code = ask("  6-digit code from the memo: ")
        try:
            api.call("POST", "/employee/address/confirm", employee_token, json={"code": code})
            break
        except ApiError as error:
            if error.code != "wrong_code":
                raise
            print("  Wrong code, try again")
    api.call(
        "PUT",
        f"/payroll/employees/{employee['id']}/salary-settings",
        json={"amount": salary, "currency": currency, "priority": priority},
    )
    print(f"Hired {person.full_name}: address verified, salary {salary} {currency}")
    return employee["id"]


def wait_for_balance(api: Api, need_zat: int) -> None:
    while True:
        account = api.call("GET", "/account")
        if account["spendable_zat"] >= need_zat:
            return
        total = account["spendable_zat"] + account["pending_zat"]
        if total < need_zat:
            address = api.call("GET", "/account/address")["address"]
            raise DemoError(
                f"Need {tz(need_zat)}, the wallet has {tz(total)}. Top up {address} from a faucet"
            )
        print(f"  Waiting for change: spendable {tz(account['spendable_zat'])} of {tz(need_zat)}")
        time.sleep(POLL_SECONDS)


def pay_period(api: Api, password: str, start: str, end: str) -> list[dict]:
    period = api.call("POST", "/payroll/periods", json={"period_start": start, "period_end": end})
    preview = api.call("GET", f"/payroll/periods/{period['id']}/preview")
    print(
        f"Period {start}..{end}: {preview['payout_count']} payouts, "
        f"{tz(preview['total_with_fees_zat'])} with fees"
    )
    # Every active employee with a salary is in the period, not only the ones hired now
    if input("Approve and send these payouts? [y/N] ").strip().lower() != "y":
        raise DemoError(f"Not approved, the period {start}..{end} stays a draft")
    wait_for_balance(api, preview["total_with_fees_zat"])
    api.call("POST", "/auth/password/confirm", json={"password": password})
    api.call("POST", f"/payroll/periods/{period['id']}/approve")
    deadline = time.monotonic() + CONFIRM_TIMEOUT_SECONDS
    while True:
        body = api.call("POST", f"/payroll/periods/{period['id']}/process")
        states = ", ".join(sorted({payout["status"] for payout in body["payouts"]})) or "none"
        print(f"  Period {body['period']['status']}, payouts: {states}")
        if body["period"]["status"] in FINISHED_PERIOD or time.monotonic() > deadline:
            return body["payouts"]
        time.sleep(POLL_SECONDS)


def pay_bonus(api: Api, employee_id: str, amount: str, currency: str) -> dict:
    bonus = api.call(
        "POST",
        "/bonuses",
        json={
            "employee_id": employee_id,
            "amount": amount,
            "currency": currency,
            "reason": "Testnet demo bonus",
        },
    )
    payout = retry_later(lambda: api.call("POST", f"/bonuses/{bonus['id']}/pay")["payout"], "bonus")
    deadline = time.monotonic() + CONFIRM_TIMEOUT_SECONDS
    while payout["status"] not in FINISHED_PAYOUT and time.monotonic() < deadline:
        print(f"  Bonus payout {payout['status']}")
        time.sleep(POLL_SECONDS)
        payout = api.call("GET", f"/payouts/{payout['id']}")
    print(f"Bonus {amount} {currency}: {payout['status']}")
    return payout


def previous_month() -> tuple[str, str]:
    end = date.today().replace(day=1) - timedelta(days=1)
    return end.replace(day=1).isoformat(), end.isoformat()


def parse_hire(value: str) -> Hire:
    name, _, address = value.partition("=")
    if not name.strip() or not address.strip():
        raise argparse.ArgumentTypeError("use 'Full Name=utest1...'")
    return Hire(name.strip(), address.strip())


def ask_hires() -> list[Hire]:
    print("Employees: a name and a Unified Address of your testnet wallet, empty name to finish")
    hires = []
    while name := input("  Full name: ").strip():
        hires.append(Hire(name, ask("  Address (utest1...): ")))
    if not hires:
        raise DemoError("No employees")
    return hires


def main() -> int:
    start, end = previous_month()
    parser = argparse.ArgumentParser(description="Payroll demo on the real testnet wallet")
    parser.add_argument("--url", default=os.environ.get("ZELD_URL", "http://localhost:3000"))
    parser.add_argument(
        "--insecure",
        action="store_true",
        help="accept the self-signed certificate of an IP install",
    )
    parser.add_argument("--login", default=os.environ.get("ZELD_LOGIN", ""))
    parser.add_argument(
        "--employee", action="append", type=parse_hire, default=[], help="'Full Name=utest1...'"
    )
    parser.add_argument(
        "--salary", default="1.00", help="salary of each employee, keep it small on testnet"
    )
    parser.add_argument("--bonus", default="0.50", help="bonus for the first employee, 0 to skip")
    parser.add_argument("--currency", default="USD")
    parser.add_argument("--period-start", default=start)
    parser.add_argument("--period-end", default=end)
    args = parser.parse_args()

    api = Api(args.url, verify_tls=not args.insecure)
    try:
        if api.call("GET", "/setup/status", auth=False)["step"] != "completed":
            raise DemoError(
                "Finish the setup wizard in the browser first, it shows the seed phrase"
            )
        accountant_password = getpass.getpass("Accountant password: ")
        api.login(args.login or ask("Accountant login: "), accountant_password)
        check_wallet(api)
        hires = args.employee or ask_hires()
        taken: set[str] = set()
        created = []
        for priority, person in enumerate(hires, start=1):
            login = login_for(person.full_name, taken)
            password = secrets.token_urlsafe(12)
            employee_id = hire(api, person, login, password, args.salary, args.currency, priority)
            created.append((person.full_name, login, password, employee_id))
        payouts = pay_period(api, accountant_password, args.period_start, args.period_end)
        if args.bonus not in {"0", "0.00"}:
            payouts.append(pay_bonus(api, created[0][3], args.bonus, args.currency))
    except (DemoError, httpx.HTTPError) as error:
        print(f"Testnet demo failed: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped, what is done stays in Zeld", file=sys.stderr)
        return 130

    print("\nTransactions, check them in a testnet explorer:")
    for payout in payouts:
        print(f"  {payout['kind']:<6} {payout['status']:<9} {payout.get('txid') or '-'}")
    print("\nEmployee logins, the passwords are shown once:")
    for full_name, login, password, _ in created:
        print(f"  {full_name}: {login} / {password}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
