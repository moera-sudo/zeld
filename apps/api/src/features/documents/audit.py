# SPDX-License-Identifier: AGPL-3.0-or-later
# Audit package of one payroll period: the payroll sheet, payslips, certificates and their hashes.
import csv
import io
import json
import uuid
import zipfile
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.features.auth.service import CurrentAuth
from src.features.documents import service as documents_service
from src.features.documents import utils
from src.features.journal import service as journal_service
from src.features.payroll import period_service
from src.features.payroll.models import PayrollPeriod, PayrollPeriodRate
from src.features.team.models import Employee
from src.wallet.client import WalletClient

PAYROLL_COLUMNS = (
    "payout_id",
    "employee_id",
    "employee_name",
    "priority",
    "fiat_amount",
    "currency",
    "zec_amount_zatoshi",
    "rate_fiat_per_zec",
    "rate_observed_at",
    "rate_source",
    "network_fee_zatoshi",
    "status",
    "txid",
    "payslip_id",
    "payslip_sha256",
    "payslip_file",
    "chain_check",
)

README = """Zeld audit package

payroll.csv         the payroll sheet of the period, one row per payout
payslips/*.json     payslips as canonical JSON, the exact bytes behind payslip_sha256
certificates/*.json income certificates issued for these payouts, Ed25519 signed
signing_keys.json   public keys of the company that sign certificates
period.json         dates, status and the frozen exchange rates of the period
SHA256SUMS          SHA-256 of every other file, check it with: sha256sum -c SHA256SUMS

The memo of every payout transaction is zeld:payslip:v1:<payslip_id>:<payslip_sha256>.
chain_check in payroll.csv compares that memo, read by the company wallet, with the payslip.
"""


async def build_period_package(
    db: AsyncSession,
    wallet: WalletClient,
    auth: CurrentAuth,
    period_id: uuid.UUID,
    *,
    check_chain: bool = True,
) -> tuple[str, bytes]:
    """Return the file name and the ZIP bytes. Commits only the journal entry."""
    period = await period_service.get_period(db, auth.company.id, period_id)
    payslips = await documents_service.list_payslips(db, auth.company.id, period_id=period.id)
    payslips.sort(key=lambda item: (item.payout.priority, str(item.payout.id)))
    files: dict[str, bytes] = {}

    names = await _employee_names(db, [item.payout.employee_id for item in payslips])
    rows: list[dict[str, Any]] = []
    for payslip in payslips:
        payout = payslip.payout
        file_name = f"payslips/{payslip.proof.document.payslip_id}.json"
        files[file_name] = payslip.proof.canonical_json
        chain = (
            (await documents_service.check_chain(wallet, payslip)).status.value
            if check_chain
            else "not_checked"
        )
        rows.append(
            {
                "payout_id": payout.id,
                "employee_id": payout.employee_id,
                "employee_name": names.get(payout.employee_id, ""),
                "priority": payout.priority,
                "fiat_amount": payout.fiat_amount,
                "currency": payout.currency.value,
                "zec_amount_zatoshi": payout.amount_zat,
                "rate_fiat_per_zec": payout.rate,
                "rate_observed_at": payout.rate_observed_at.isoformat()
                if payout.rate_observed_at
                else "",
                "rate_source": payout.rate_source,
                "network_fee_zatoshi": payout.network_fee_zat or 0,
                "status": payout.status.value,
                "txid": payout.txid or "",
                "payslip_id": payslip.proof.document.payslip_id,
                "payslip_sha256": payslip.proof.sha256,
                "payslip_file": file_name,
                "chain_check": chain,
            }
        )
    files["payroll.csv"] = _csv(rows)

    payout_ids = [item.payout.id for item in payslips]
    certificates = await documents_service.list_certificates(
        db, auth.company.id, payout_ids=payout_ids
    )
    keys = {key.key_id: key for key in await documents_service.get_signing_keys(db)}
    for certificate in certificates:
        envelope = documents_service.certificate_envelope(
            certificate, keys[certificate.key_id].public_key
        )
        files[f"certificates/{certificate.id}.json"] = _pretty_json(envelope)
    files["signing_keys.json"] = _pretty_json(
        [
            {
                "key_id": key.key_id,
                "algorithm": "Ed25519",
                "public_key": key.public_key,
                "created_at": documents_service.iso_utc(key.created_at),
                "retired_at": documents_service.iso_utc(key.retired_at) if key.retired_at else None,
            }
            for key in keys.values()
            if key.company_id == auth.company.id
        ]
    )
    files["period.json"] = _pretty_json(await _period_summary(db, period, len(payslips)))
    files["README.txt"] = README.encode("utf-8")
    files["SHA256SUMS"] = _checksums(files)

    journal_service.add_entry(
        db,
        auth.company.id,
        "audit_package.exported",
        user_id=auth.user.id,
        entity="payroll_period",
        entity_id=period.id,
    )
    await db.commit()
    file_name = f"zeld-audit-{period.period_start.isoformat()}-{period.period_end.isoformat()}.zip"
    return file_name, _zip(files, period.approved_at or period.created_at)


async def _employee_names(db: AsyncSession, ids: list[uuid.UUID]) -> dict[uuid.UUID, str]:
    if not ids:
        return {}
    employees = await db.scalars(select(Employee).where(Employee.id.in_(ids)))
    return {employee.id: employee.full_name for employee in employees}


async def _period_summary(
    db: AsyncSession, period: PayrollPeriod, payout_count: int
) -> dict[str, Any]:
    rates = await db.scalars(
        select(PayrollPeriodRate)
        .where(PayrollPeriodRate.period_id == period.id)
        .order_by(PayrollPeriodRate.currency)
    )
    return {
        "period_id": str(period.id),
        "period_start": period.period_start.isoformat(),
        "period_end": period.period_end.isoformat(),
        "status": period.status.value,
        "approved_at": documents_service.iso_utc(period.approved_at)
        if period.approved_at
        else None,
        "completed_at": documents_service.iso_utc(period.completed_at)
        if period.completed_at
        else None,
        "payout_count": payout_count,
        "excluded_payee_count": period.excluded_payee_count,
        "rates": [
            {
                "currency": rate.currency.value,
                "fiat_per_zec": format(rate.fiat_per_zec, "f"),
                "observed_at": documents_service.iso_utc(rate.observed_at),
                "source": rate.source,
            }
            for rate in rates
        ],
    }


def _csv(rows: list[dict[str, Any]]) -> bytes:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=PAYROLL_COLUMNS, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: _csv_safe(value) for key, value in row.items()})
    return buffer.getvalue().encode("utf-8")


def _csv_safe(value: Any) -> str:
    text = str(value)
    # A spreadsheet must not run a name as a formula
    if text[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def _pretty_json(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def _checksums(files: dict[str, bytes]) -> bytes:
    lines = [f"{utils.sha256_hex(data)}  {name}" for name, data in sorted(files.items())]
    return ("\n".join(lines) + "\n").encode("utf-8")


def _zip(files: dict[str, bytes], stamp: datetime) -> bytes:
    """Same files give the same archive: names are sorted and every time is the same."""
    local = stamp.astimezone(UTC)
    date_time = (max(local.year, 1980), local.month, local.day, local.hour, local.minute, 0)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=date_time)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, files[name])
    return buffer.getvalue()
