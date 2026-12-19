# SPDX-License-Identifier: AGPL-3.0-or-later
import copy
import hashlib
import io
import json
import uuid
import zipfile
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from httpx import AsyncClient
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.documents import utils
from src.features.documents.models import CompanySigningKey
from src.features.journal.models import JournalEntry
from src.features.payouts.models import Payout
from src.features.team.models import Company
from tests.payroll_helpers import (
    FixedRates,
    add_paid_employee,
    approve_period,
    as_accountant,
    as_employee,
    pay_period,
    process,
)
from tests.xlsx_reader import read_cells, read_table


async def first_payslip(client: AsyncClient) -> dict:
    payslips = await client.get("/api/documents/my/payslips")
    assert payslips.status_code == 200, payslips.text
    assert len(payslips.json()) == 1
    return payslips.json()[0]


async def issue(client: AsyncClient, payout_id: str) -> dict:
    response = await client.post("/api/documents/my/certificates", json={"payout_id": payout_id})
    assert response.status_code == 201, response.text
    return response.json()


async def verify(client: AsyncClient, document: dict) -> dict:
    # A bank is not signed in
    headers = {"Authorization": ""}
    response = await client.post("/api/verify/certificate", json=document, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


async def test_payslip_hash_is_in_the_memo(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    person = await add_paid_employee(session, company, "alice")
    await pay_period(accountant)
    await as_employee(accountant, person)

    summary = await first_payslip(accountant)
    payslip = await accountant.get(f"/api/documents/my/payslips/{summary['payout_id']}")
    assert payslip.status_code == 200, payslip.text
    body = payslip.json()
    canonical = body["canonical_json"].encode()
    assert hashlib.sha256(canonical).hexdigest() == body["sha256"] == summary["sha256"]
    assert body["memo"] == f"zeld:payslip:v1:{body['payslip_id']}:{body['sha256']}"
    assert body["memo_consistent"] is True
    assert json.loads(canonical)["zec_amount_zatoshi"] == 20_000_000

    check = await accountant.get(f"/api/documents/my/payslips/{summary['payout_id']}/chain-check")
    assert check.json() == {
        "status": "match",
        "txid": summary["txid"],
        "expected_sha256": body["sha256"],
        "memo_sha256": body["sha256"],
        "problem": None,
    }


async def test_changed_database_is_caught_by_the_chain_check(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    await add_paid_employee(session, company, "alice")
    await pay_period(accountant)
    payout = (await session.scalars(select(Payout))).one()
    # Somebody with database access raises the salary after the payment
    await session.execute(update(Payout).values(fiat_amount=Decimal("999.00")))
    await session.commit()

    payslip = (await accountant.get(f"/api/documents/payslips/{payout.id}")).json()
    assert payslip["memo_consistent"] is False
    check = (await accountant.get(f"/api/documents/payslips/{payout.id}/chain-check")).json()
    assert check["status"] == "mismatch"
    assert (check["problem"]["code"], check["problem"]["resolution"]) == (
        "mismatch",
        "check_server",
    )
    assert check["memo_sha256"] != check["expected_sha256"]


async def test_certificate_is_verified_without_viewing_key(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    person = await add_paid_employee(session, company, "alice")
    await pay_period(accountant, "2026-11-01", "2026-11-30")
    await as_employee(accountant, person)
    summary = await first_payslip(accountant)

    certificate = await issue(accountant, summary["payout_id"])
    document = certificate["document"]
    payload = document["payload"]
    assert payload["employee"] == {
        "employee_id": str(person.employee.id),
        "full_name": "Person alice",
    }
    assert payload["period"] == {"start": "2026-11-01", "end": "2026-11-30"}
    assert payload["amount"] == {"fiat": "100.00", "currency": "USD", "zec_zatoshi": 20_000_000}
    assert payload["payment"]["txid"] == summary["txid"]
    assert payload["payment"]["payslip_sha256"] == summary["sha256"]
    issued = datetime.fromisoformat(payload["issued_at"])
    assert datetime.fromisoformat(payload["expires_at"]) - issued == timedelta(days=90)

    # Offline check with nothing but the public key
    keys = (await accountant.get("/api/verify/keys", headers={"Authorization": ""})).json()
    assert [key["key_id"] for key in keys] == [document["key_id"]]
    public_key = utils.b64decode(keys[0]["public_key"], utils.ED25519_KEY_BYTES)
    signed = utils.canonical_json(payload)
    signature = utils.b64decode(document["signature"], utils.ED25519_SIGNATURE_BYTES)
    assert utils.is_valid_signature(public_key, signature, signed)
    assert hashlib.sha256(signed).hexdigest() == document["sha256"]

    result = await verify(accountant, document)
    assert result["status"] == "valid"
    assert all(result["checks"].values())
    assert result["issuer"] == "Acme"
    assert result["payload"] == payload
    assert result["chain"]["status"] == "match"

    again = await accountant.get(f"/api/documents/my/certificates/{certificate['id']}")
    assert again.json()["document"] == document
    listed = await accountant.get("/api/documents/my/certificates")
    assert [item["id"] for item in listed.json()] == [certificate["id"]]


async def test_changed_or_forged_certificate_is_invalid(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    person = await add_paid_employee(session, company, "alice")
    await pay_period(accountant)
    await as_employee(accountant, person)
    document = (await issue(accountant, (await first_payslip(accountant))["payout_id"]))["document"]

    richer = copy.deepcopy(document)
    richer["payload"]["amount"]["fiat"] = "10000.00"
    result = await verify(accountant, richer)
    assert result["status"] == "invalid"
    assert result["checks"]["hash"] is False and result["checks"]["signature"] is False
    assert result["payload"] is None and result["chain"] is None

    # The hash is recalculated, but the signature cannot be
    rehashed = copy.deepcopy(richer)
    rehashed["sha256"] = hashlib.sha256(utils.canonical_json(richer["payload"])).hexdigest()
    result = await verify(accountant, rehashed)
    assert (result["status"], result["checks"]["hash"], result["checks"]["signature"]) == (
        "invalid",
        True,
        False,
    )

    garbage = copy.deepcopy(document) | {"signature": "not base64!"}
    assert (await verify(accountant, garbage))["status"] == "invalid"
    floats = copy.deepcopy(document)
    floats["payload"]["amount"]["zec_zatoshi"] = 0.2
    assert (await verify(accountant, floats))["status"] == "invalid"


async def test_certificate_signed_by_another_key(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    person = await add_paid_employee(session, company, "alice")
    await pay_period(accountant)
    await as_employee(accountant, person)
    document = (await issue(accountant, (await first_payslip(accountant))["payout_id"]))["document"]

    # A forger signs a changed payload with an own key and puts it into the document
    private_key = utils.generate_private_key()
    public_key = utils.public_key_of(private_key)
    forged = copy.deepcopy(document)
    forged["payload"]["amount"]["fiat"] = "10000.00"
    signed = utils.canonical_json(forged["payload"])
    forged |= {
        "public_key": utils.b64encode(public_key),
        "signature": utils.b64encode(utils.sign(private_key, signed)),
        "sha256": hashlib.sha256(signed).hexdigest(),
    }
    result = await verify(accountant, forged)
    assert result["status"] == "unknown_key"
    assert result["checks"]["signature"] is True and result["checks"]["known_key"] is False
    assert result["payload"] is None


async def test_expired_certificate(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    person = await add_paid_employee(session, company, "alice")
    await pay_period(accountant)
    await as_employee(accountant, person)
    document = (await issue(accountant, (await first_payslip(accountant))["payout_id"]))["document"]

    # Signed by the company key itself, but with an expiry date in the past
    key = (await session.scalars(select(CompanySigningKey))).one()
    private_key = utils.b64decode(key.private_key, utils.ED25519_KEY_BYTES)
    old = copy.deepcopy(document)
    old["payload"]["expires_at"] = "2026-01-01T00:00:00Z"
    signed = utils.canonical_json(old["payload"])
    old |= {
        "signature": utils.b64encode(utils.sign(private_key, signed)),
        "sha256": hashlib.sha256(signed).hexdigest(),
    }
    result = await verify(accountant, old)
    assert result["status"] == "expired"
    assert result["checks"]["not_expired"] is False and result["checks"]["signature"] is True


async def test_certificate_needs_a_confirmed_payout(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    person = await add_paid_employee(session, company, "alice")
    period_id = await approve_period(accountant, "2026-11-01", "2026-11-30")
    await as_employee(accountant, person)
    payout_id = (await first_payslip(accountant))["payout_id"]

    refused = await accountant.post("/api/documents/my/certificates", json={"payout_id": payout_id})
    assert (refused.status_code, refused.json()["code"]) == (409, "payout_not_confirmed")
    check = await accountant.get(f"/api/documents/my/payslips/{payout_id}/chain-check")
    assert check.json()["status"] == "not_sent"
    assert check.json()["problem"]["resolution"] == "wait"

    await as_accountant(accountant)
    await process(accountant, period_id)
    await as_employee(accountant, person)
    # Sent, but without enough confirmations
    refused = await accountant.post("/api/documents/my/certificates", json={"payout_id": payout_id})
    assert refused.status_code == 409


async def test_documents_belong_to_their_owner(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    alice = await add_paid_employee(session, company, "alice")
    bob = await add_paid_employee(session, company, "bob")
    period_id = await pay_period(accountant)
    alice_payout = await session.scalar(
        select(Payout.id).where(Payout.employee_id == alice.employee.id)
    )

    # The accountant has no cabinet of an employee
    assert (await accountant.get("/api/documents/my/payslips")).status_code == 403

    await as_employee(accountant, bob)
    for url in (
        f"/api/documents/my/payslips/{alice_payout}",
        f"/api/documents/my/payslips/{alice_payout}/chain-check",
    ):
        response = await accountant.get(url)
        assert (response.status_code, response.json()["code"]) == (404, "payslip_not_found")
    stolen = await accountant.post(
        "/api/documents/my/certificates", json={"payout_id": str(alice_payout)}
    )
    assert stolen.status_code == 404
    assert [
        item["employee_id"] for item in (await accountant.get("/api/documents/my/payslips")).json()
    ] == [str(bob.employee.id)]
    for url in (
        f"/api/documents/payslips/{alice_payout}",
        f"/api/documents/periods/{period_id}/audit-package",
    ):
        assert (await accountant.get(url)).status_code == 403

    await as_employee(accountant, alice)
    certificate = await issue(accountant, str(alice_payout))
    await as_employee(accountant, bob)
    response = await accountant.get(f"/api/documents/my/certificates/{certificate['id']}")
    assert response.status_code == 404


async def test_audit_package(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    alice = await add_paid_employee(session, company, "alice", priority=2)
    bob = await add_paid_employee(session, company, "bob", priority=1)
    period_id = await pay_period(accountant, "2026-11-01", "2026-11-30")
    await as_employee(accountant, alice)
    certificate = await issue(accountant, (await first_payslip(accountant))["payout_id"])
    await as_accountant(accountant)

    response = await accountant.get(f"/api/documents/periods/{period_id}/audit-package")
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/zip"
    assert "zeld-audit-2026-11-01-2026-11-30.zip" in response.headers["content-disposition"]
    archive = zipfile.ZipFile(io.BytesIO(response.content))
    files = {name: archive.read(name) for name in archive.namelist()}

    sums = dict(
        reversed(line.split("  ", 1)) for line in files.pop("SHA256SUMS").decode().splitlines()
    )
    assert set(sums) == set(files)
    for name, data in files.items():
        assert hashlib.sha256(data).hexdigest() == sums[name], name

    sheet = files["payroll.xlsx"]
    assert read_cells(sheet)["A1"].value == "Payroll Nov 01, 2026 to Nov 30, 2026"
    rows = read_table(sheet, first_header="Priority")
    assert [row["Employee ID"].value for row in rows] == [
        str(bob.employee.id),
        str(alice.employee.id),
    ]
    for row in rows:
        assert row["Status"].value == "Confirmed" and row["Chain check"].value == "Match"
        payslip = files[row["Payslip file"].value]
        assert hashlib.sha256(payslip).hexdigest() == row["Payslip SHA-256"].value
        # Amounts are numbers, so a spreadsheet can sum them; ZEC is the exact zatoshi amount
        assert row["Amount, ZEC"].kind == ""
        zatoshi = Decimal(row["Amount, zatoshi"].value)
        assert Decimal(row["Amount, ZEC"].value) * 100_000_000 == zatoshi
    assert {row["Employee"].value for row in rows} == {"Person alice", "Person bob"}
    totals = [cell for cell in read_cells(sheet).values() if cell.formula]
    assert any(cell.formula.startswith("SUBTOTAL(109,F") for cell in totals)

    stored = json.loads(files[f"certificates/{certificate['id']}.json"])
    assert stored == certificate["document"]
    keys = json.loads(files["signing_keys.json"])
    assert keys[0]["public_key"] == certificate["document"]["public_key"]
    period = json.loads(files["period.json"])
    assert period["rates"] == [
        {
            "currency": "USD",
            "fiat_per_zec": "500.000000000000",
            "observed_at": period["rates"][0]["observed_at"],
            "source": "test-provider",
        }
    ]

    # The same period gives the same archive
    again = await accountant.get(
        f"/api/documents/periods/{period_id}/audit-package", params={"check_chain": "true"}
    )
    assert again.content == response.content
    actions = await session.scalars(
        select(JournalEntry.action).where(JournalEntry.action == "audit_package.exported")
    )
    assert len(list(actions)) == 2
    missing = await accountant.get(f"/api/documents/periods/{uuid.uuid4()}/audit-package")
    assert missing.status_code == 404


async def test_signing_key_and_certificates_are_encrypted(
    accountant: AsyncClient, session: AsyncSession, company: Company, rates: FixedRates
) -> None:
    person = await add_paid_employee(session, company, "alice")
    await pay_period(accountant)
    await as_employee(accountant, person)
    await issue(accountant, (await first_payslip(accountant))["payout_id"])

    key = (await session.scalars(select(CompanySigningKey))).one()
    keys_raw = str((await session.execute(text("SELECT * FROM company_signing_key"))).all())
    certificates_raw = str((await session.execute(text("SELECT * FROM income_certificate"))).all())
    journal = str((await session.execute(text("SELECT * FROM journal_entry"))).all())
    assert key.private_key not in keys_raw
    for secret in ("Person alice", "100.00", "20000000"):
        assert secret not in certificates_raw
        assert secret not in journal
    assert key.private_key not in journal
    # Created on the first certificate, the same key signs the next one
    await issue(accountant, (await first_payslip(accountant))["payout_id"])
    assert len(list(await session.scalars(select(CompanySigningKey)))) == 1
    assert datetime.now(UTC) - key.created_at < timedelta(minutes=5)
