# SPDX-License-Identifier: AGPL-3.0-or-later
# Payslips, the company signing key, signed income certificates and the check against the chain.
import json
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import get_settings
from src.features.auth.service import CurrentAuth
from src.features.documents import utils
from src.features.documents.config import document_settings
from src.features.documents.constants import (
    CERTIFICATE_SCHEMA_VERSION,
    CERTIFICATE_TYPE,
    SIGNATURE_ALGORITHM,
    ChainCheckStatus,
)
from src.features.documents.exceptions import (
    CertificateNotFoundError,
    PayoutNotConfirmedError,
    PayslipNotFoundError,
)
from src.features.documents.models import CompanySigningKey, IncomeCertificate
from src.features.journal import service as journal_service
from src.features.payouts.constants import PayoutKind, PayoutStatus
from src.features.payouts.models import Payout
from src.features.payroll.models import PayrollPeriod
from src.features.payroll.payslip import (
    PayslipDocument,
    PayslipProof,
    build_payslip_proof,
    parse_payslip_memo,
    payslip_id_for,
)
from src.features.team.models import Company, Employee
from src.wallet.client import WalletClient
from src.wallet.exceptions import WalletError

logger = logging.getLogger(__name__)

CENT = Decimal("0.01")


@dataclass(frozen=True)
class Payslip:
    payout: Payout
    period: PayrollPeriod
    proof: PayslipProof

    @property
    def memo_consistent(self) -> bool:
        """The memo saved with the payout is the one this payslip gives."""
        return self.payout.memo == self.proof.memo


@dataclass(frozen=True)
class ChainCheck:
    status: ChainCheckStatus
    txid: str | None
    expected_sha256: str
    memo_sha256: str | None = None


# Payslips


def payslip_document_for(payout: Payout, period: PayrollPeriod) -> PayslipDocument:
    """Rebuild the payslip from the frozen payout, the result hashes to the memo of the payout."""
    return PayslipDocument(
        payslip_id=payslip_id_for(period.id, payout.employee_id),
        employee_id=payout.employee_id,
        period_start=period.period_start,
        period_end=period.period_end,
        salary_amount=payout.fiat_amount,
        currency=payout.currency,
        zec_amount_zatoshi=payout.amount_zat,
        rate_fiat_per_zec=payout.rate,
        rate_observed_at=payout.rate_observed_at,
        rate_source=payout.rate_source,
    )


async def list_payslips(
    db: AsyncSession,
    company_id: uuid.UUID,
    *,
    employee_id: uuid.UUID | None = None,
    period_id: uuid.UUID | None = None,
) -> list[Payslip]:
    query = (
        select(Payout, PayrollPeriod)
        .join(PayrollPeriod, PayrollPeriod.id == Payout.period_id)
        .where(Payout.company_id == company_id, Payout.kind == PayoutKind.SALARY)
        .order_by(PayrollPeriod.period_start.desc(), Payout.priority, Payout.id)
    )
    if employee_id is not None:
        query = query.where(Payout.employee_id == employee_id)
    if period_id is not None:
        query = query.where(Payout.period_id == period_id)
    rows = await db.execute(query)
    return [_make_payslip(payout, period) for payout, period in rows if payout.rate_observed_at]


async def get_payslip(
    db: AsyncSession,
    company_id: uuid.UUID,
    payout_id: uuid.UUID,
    *,
    employee_id: uuid.UUID | None = None,
) -> Payslip:
    """With `employee_id` a payslip of somebody else looks the same as a missing one."""
    query = (
        select(Payout, PayrollPeriod)
        .join(PayrollPeriod, PayrollPeriod.id == Payout.period_id)
        .where(
            Payout.id == payout_id,
            Payout.company_id == company_id,
            Payout.kind == PayoutKind.SALARY,
        )
    )
    if employee_id is not None:
        query = query.where(Payout.employee_id == employee_id)
    row = (await db.execute(query)).first()
    if row is None or row[0].rate_observed_at is None:
        raise PayslipNotFoundError
    return _make_payslip(row[0], row[1])


def _make_payslip(payout: Payout, period: PayrollPeriod) -> Payslip:
    return Payslip(payout, period, build_payslip_proof(payslip_document_for(payout, period)))


# Check against the chain


async def check_chain(wallet: WalletClient, payslip: Payslip) -> ChainCheck:
    """Compare the payslip hash with the memo of the transaction that paid it."""
    txid = payslip.payout.txid
    expected = payslip.proof.sha256
    if not txid:
        return ChainCheck(ChainCheckStatus.NOT_SENT, None, expected)
    return await check_memo(wallet, txid, expected, payslip.proof.document.payslip_id)


async def check_memo(
    wallet: WalletClient, txid: str, expected_sha256: str, payslip_id: uuid.UUID | None = None
) -> ChainCheck:
    try:
        memo = await wallet.get_sent_memo(txid)
    except WalletError as exc:
        logger.warning("Memo of a transaction could not be read: %s", exc.code)
        return ChainCheck(ChainCheckStatus.WALLET_UNAVAILABLE, txid, expected_sha256)
    if memo is None:
        return ChainCheck(ChainCheckStatus.TRANSACTION_UNKNOWN, txid, expected_sha256)
    parsed = parse_payslip_memo(memo)
    if parsed is None:
        return ChainCheck(ChainCheckStatus.NOT_A_PAYSLIP, txid, expected_sha256)
    same_payslip = payslip_id is None or parsed.payslip_id == payslip_id
    status = (
        ChainCheckStatus.MATCH
        if same_payslip and parsed.sha256 == expected_sha256.lower()
        else ChainCheckStatus.MISMATCH
    )
    if status is ChainCheckStatus.MISMATCH:
        logger.error("Memo of transaction %s does not match its payslip", txid)
    return ChainCheck(status, txid, expected_sha256, parsed.sha256)


# Signing key


async def get_signing_keys(db: AsyncSession) -> list[CompanySigningKey]:
    """Every key of this installation, the active ones first."""
    result = await db.scalars(
        select(CompanySigningKey).order_by(
            CompanySigningKey.retired_at.is_not(None), CompanySigningKey.created_at
        )
    )
    return list(result)


async def get_key_by_id(db: AsyncSession, key_id: str) -> CompanySigningKey | None:
    return await db.scalar(select(CompanySigningKey).where(CompanySigningKey.key_id == key_id))


async def get_or_create_active_key(db: AsyncSession, company_id: uuid.UUID) -> CompanySigningKey:
    """The key that signs now. Created on first use. Does not commit."""
    # The company lock makes two first certificates wait for one key
    await db.scalar(select(Company.id).where(Company.id == company_id).with_for_update())
    key = await db.scalar(
        select(CompanySigningKey).where(
            CompanySigningKey.company_id == company_id, CompanySigningKey.retired_at.is_(None)
        )
    )
    if key is not None:
        return key
    private_key = utils.generate_private_key()
    public_key = utils.public_key_of(private_key)
    key = CompanySigningKey(
        company_id=company_id,
        key_id=utils.key_id_of(public_key),
        public_key=utils.b64encode(public_key),
        private_key=utils.b64encode(private_key),
    )
    db.add(key)
    await db.flush()
    journal_service.add_entry(
        db, company_id, "signing_key.created", entity="signing_key", entity_id=key.id
    )
    logger.info("Signing key %s was created", key.key_id)
    return key


# Income certificates


async def issue_certificate(
    db: AsyncSession, auth: CurrentAuth, employee: Employee, payout_id: uuid.UUID
) -> tuple[IncomeCertificate, CompanySigningKey]:
    """Sign a certificate for one confirmed salary payout of the employee. Commits."""
    payslip = await get_payslip(db, auth.company.id, payout_id, employee_id=employee.id)
    payout = payslip.payout
    if payout.status is not PayoutStatus.CONFIRMED or not payout.txid:
        raise PayoutNotConfirmedError
    key = await get_or_create_active_key(db, auth.company.id)

    issued_at = datetime.now(UTC).replace(microsecond=0)
    expires_at = issued_at + timedelta(days=document_settings.certificate_valid_days)
    certificate_id = uuid.uuid4()
    payload = _certificate_payload(
        certificate_id, auth.company, key, employee, payslip, issued_at, expires_at
    )
    canonical = utils.canonical_json(payload)
    signature = utils.sign(utils.b64decode(key.private_key, utils.ED25519_KEY_BYTES), canonical)
    certificate = IncomeCertificate(
        id=certificate_id,
        company_id=auth.company.id,
        employee_id=employee.id,
        payout_id=payout.id,
        key_id=key.key_id,
        payload=canonical.decode("utf-8"),
        sha256=utils.sha256_hex(canonical),
        signature=utils.b64encode(signature),
        issued_at=issued_at,
        expires_at=expires_at,
    )
    db.add(certificate)
    journal_service.add_entry(
        db,
        auth.company.id,
        "certificate.issued",
        user_id=auth.user.id,
        entity="income_certificate",
        entity_id=certificate_id,
    )
    await db.commit()
    logger.info("Income certificate %s was issued with key %s", certificate_id, key.key_id)
    return certificate, key


async def list_certificates(
    db: AsyncSession,
    company_id: uuid.UUID,
    *,
    employee_id: uuid.UUID | None = None,
    payout_ids: list[uuid.UUID] | None = None,
) -> list[IncomeCertificate]:
    query = select(IncomeCertificate).where(IncomeCertificate.company_id == company_id)
    if employee_id is not None:
        query = query.where(IncomeCertificate.employee_id == employee_id)
    if payout_ids is not None:
        query = query.where(IncomeCertificate.payout_id.in_(payout_ids))
    return list(await db.scalars(query.order_by(IncomeCertificate.issued_at.desc())))


async def get_certificate(
    db: AsyncSession, company_id: uuid.UUID, certificate_id: uuid.UUID, employee_id: uuid.UUID
) -> IncomeCertificate:
    certificate = await db.scalar(
        select(IncomeCertificate).where(
            IncomeCertificate.id == certificate_id,
            IncomeCertificate.company_id == company_id,
            IncomeCertificate.employee_id == employee_id,
        )
    )
    if certificate is None:
        raise CertificateNotFoundError
    return certificate


def certificate_envelope(certificate: IncomeCertificate, public_key: str) -> dict[str, Any]:
    """The document handed to a bank: the payload, its hash and the signature."""
    return {
        "payload": json.loads(certificate.payload),
        "algorithm": SIGNATURE_ALGORITHM,
        "key_id": certificate.key_id,
        "public_key": public_key,
        "sha256": certificate.sha256,
        "signature": certificate.signature,
    }


def _certificate_payload(
    certificate_id: uuid.UUID,
    company: Company,
    key: CompanySigningKey,
    employee: Employee,
    payslip: Payslip,
    issued_at: datetime,
    expires_at: datetime,
) -> dict[str, Any]:
    # **Important: any change of this format needs a new schema_version
    document = payslip.proof.document
    payout = payslip.payout
    return {
        "type": CERTIFICATE_TYPE,
        "schema_version": CERTIFICATE_SCHEMA_VERSION,
        "certificate_id": str(certificate_id),
        "issuer": {
            "company_id": str(company.id),
            "company_name": company.name,
            "key_id": key.key_id,
        },
        "employee": {"employee_id": str(employee.id), "full_name": employee.full_name},
        "period": {
            "start": document.period_start.isoformat(),
            "end": document.period_end.isoformat(),
        },
        "amount": {
            "fiat": format(document.salary_amount.quantize(CENT), "f"),
            "currency": document.currency.value,
            "zec_zatoshi": document.zec_amount_zatoshi,
        },
        "payment": {
            "network": get_settings().zcash_network,
            "txid": payout.txid,
            "payslip_id": str(document.payslip_id),
            "payslip_sha256": payslip.proof.sha256,
            "paid_at": iso_utc(payout.sent_at) if payout.sent_at else None,
        },
        "issued_at": iso_utc(issued_at),
        "expires_at": iso_utc(expires_at),
    }


def iso_utc(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_iso_utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("time without a timezone")
    return parsed.astimezone(UTC)
