# SPDX-License-Identifier: AGPL-3.0-or-later
# Payslips, income certificates and audit packages. Employees see only their own documents.
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import (
    get_wallet,
    require_accountant,
    require_employee,
    require_recent_accountant,
)
from src.exceptions import UnauthorizedError, error_responses
from src.features.auth.exceptions import (
    AccountantOnlyError,
    EmployeeOnlyError,
    PasswordConfirmationRequiredError,
)
from src.features.auth.service import CurrentAuth
from src.features.documents import audit
from src.features.documents import service as documents_service
from src.features.documents.exceptions import (
    CertificateNotFoundError,
    PayoutNotConfirmedError,
    PayslipNotFoundError,
)
from src.features.documents.models import IncomeCertificate
from src.features.documents.schemas import (
    CertificateEnvelope,
    CertificateResponse,
    CertificateSummary,
    ChainCheckResponse,
    IssueCertificateRequest,
    PayslipResponse,
    PayslipSummary,
)
from src.features.employee.dependencies import get_current_employee
from src.features.payroll.exceptions import PayrollPeriodNotFoundError
from src.features.team.exceptions import EmployeeNotFoundError
from src.features.team.models import Employee
from src.wallet.client import WalletClient

router = APIRouter(prefix="/documents", tags=["Documents"])

employee_errors = (UnauthorizedError, EmployeeOnlyError, EmployeeNotFoundError)
accountant_errors = (UnauthorizedError, AccountantOnlyError)


def _summary(payslip: documents_service.Payslip) -> PayslipSummary:
    document = payslip.proof.document
    return PayslipSummary(
        payout_id=payslip.payout.id,
        payslip_id=document.payslip_id,
        employee_id=document.employee_id,
        period_start=document.period_start,
        period_end=document.period_end,
        salary_amount=document.salary_amount,
        currency=document.currency,
        zec_amount_zatoshi=document.zec_amount_zatoshi,
        payout_status=payslip.payout.status,
        txid=payslip.payout.txid,
        sha256=payslip.proof.sha256,
    )


def _payslip_response(payslip: documents_service.Payslip) -> PayslipResponse:
    return PayslipResponse(
        **_summary(payslip).model_dump(),
        canonical_json=payslip.proof.canonical_json.decode("utf-8"),
        memo=payslip.proof.memo,
        memo_consistent=payslip.memo_consistent,
    )


def _chain_response(check: documents_service.ChainCheck) -> ChainCheckResponse:
    return ChainCheckResponse(
        status=check.status,
        txid=check.txid,
        expected_sha256=check.expected_sha256,
        memo_sha256=check.memo_sha256,
    )


def _certificate_response(certificate: IncomeCertificate, public_key: str) -> CertificateResponse:
    envelope = documents_service.certificate_envelope(certificate, public_key)
    return CertificateResponse(
        **CertificateSummary.model_validate(certificate).model_dump(),
        document=CertificateEnvelope.model_validate(envelope),
    )


@router.get(
    "/my/payslips",
    response_model=list[PayslipSummary],
    summary="List my payslips",
    description="Employee only. One payslip for every salary payout of an approved period.",
    responses=error_responses(*employee_errors),
)
async def list_my_payslips(
    auth: CurrentAuth = Depends(require_employee),
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
) -> list[PayslipSummary]:
    payslips = await documents_service.list_payslips(db, auth.company.id, employee_id=employee.id)
    return [_summary(payslip) for payslip in payslips]


@router.get(
    "/my/payslips/{payout_id}",
    response_model=PayslipResponse,
    summary="Get my payslip",
    description=(
        "Employee only. `canonical_json` is the exact document whose SHA-256 is written into "
        "the memo of the payout transaction."
    ),
    responses=error_responses(*employee_errors, PayslipNotFoundError),
)
async def get_my_payslip(
    payout_id: UUID,
    auth: CurrentAuth = Depends(require_employee),
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
) -> PayslipResponse:
    payslip = await documents_service.get_payslip(
        db, auth.company.id, payout_id, employee_id=employee.id
    )
    return _payslip_response(payslip)


@router.get(
    "/my/payslips/{payout_id}/chain-check",
    response_model=ChainCheckResponse,
    summary="Check my payslip against the chain",
    description="Employee only. Reads the memo of the payout transaction through the wallet.",
    responses=error_responses(*employee_errors, PayslipNotFoundError),
)
async def check_my_payslip(
    payout_id: UUID,
    auth: CurrentAuth = Depends(require_employee),
    employee: Employee = Depends(get_current_employee),
    wallet: WalletClient = Depends(get_wallet),
    db: AsyncSession = Depends(get_db),
) -> ChainCheckResponse:
    payslip = await documents_service.get_payslip(
        db, auth.company.id, payout_id, employee_id=employee.id
    )
    return _chain_response(await documents_service.check_chain(wallet, payslip))


@router.post(
    "/my/certificates",
    response_model=CertificateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Get a signed income certificate",
    description=(
        "Employee only. Signs a certificate for one confirmed salary payout: employee, period, "
        "amount, txid, payslip hash, issue date and expiry date. The company Ed25519 key signs "
        "the canonical JSON of `payload`. A bank checks it with the public key, no viewing key "
        "is needed."
    ),
    responses=error_responses(*employee_errors, PayslipNotFoundError, PayoutNotConfirmedError),
)
async def issue_my_certificate(
    payload: IssueCertificateRequest,
    auth: CurrentAuth = Depends(require_employee),
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
) -> CertificateResponse:
    certificate, key = await documents_service.issue_certificate(
        db, auth, employee, payload.payout_id
    )
    return _certificate_response(certificate, key.public_key)


@router.get(
    "/my/certificates",
    response_model=list[CertificateSummary],
    summary="List my income certificates",
    description="Employee only. Newest first.",
    responses=error_responses(*employee_errors),
)
async def list_my_certificates(
    auth: CurrentAuth = Depends(require_employee),
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
) -> list[CertificateSummary]:
    certificates = await documents_service.list_certificates(
        db, auth.company.id, employee_id=employee.id
    )
    return [CertificateSummary.model_validate(certificate) for certificate in certificates]


@router.get(
    "/my/certificates/{certificate_id}",
    response_model=CertificateResponse,
    summary="Get my income certificate",
    description="Employee only. Returns the signed document again, byte for byte the same.",
    responses=error_responses(*employee_errors, CertificateNotFoundError),
)
async def get_my_certificate(
    certificate_id: UUID,
    auth: CurrentAuth = Depends(require_employee),
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
) -> CertificateResponse:
    certificate = await documents_service.get_certificate(
        db, auth.company.id, certificate_id, employee.id
    )
    key = await documents_service.get_key_by_id(db, certificate.key_id)
    return _certificate_response(certificate, key.public_key if key else "")


@router.get(
    "/payslips/{payout_id}",
    response_model=PayslipResponse,
    summary="Get a payslip",
    description="Accountant only.",
    responses=error_responses(*accountant_errors, PayslipNotFoundError),
)
async def get_payslip(
    payout_id: UUID,
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> PayslipResponse:
    return _payslip_response(await documents_service.get_payslip(db, auth.company.id, payout_id))


@router.get(
    "/payslips/{payout_id}/chain-check",
    response_model=ChainCheckResponse,
    summary="Check a payslip against the chain",
    description=(
        "Accountant only. Reads the memo of the payout transaction through the wallet and "
        "compares its hash with the payslip. Wallet errors give `wallet_unavailable`, not an "
        "HTTP error."
    ),
    responses=error_responses(*accountant_errors, PayslipNotFoundError),
)
async def check_payslip(
    payout_id: UUID,
    auth: CurrentAuth = Depends(require_accountant),
    wallet: WalletClient = Depends(get_wallet),
    db: AsyncSession = Depends(get_db),
) -> ChainCheckResponse:
    payslip = await documents_service.get_payslip(db, auth.company.id, payout_id)
    return _chain_response(await documents_service.check_chain(wallet, payslip))


@router.get(
    "/periods/{period_id}/audit-package",
    summary="Download the audit package of a period",
    description=(
        "Accountant only, needs a recently confirmed password. A ZIP with payroll.csv, every "
        "payslip as canonical JSON, issued income certificates, public signing keys, the "
        "period with its frozen rates and SHA256SUMS of all files. With `check_chain` every "
        "payslip hash is compared with the memo on the chain."
    ),
    response_class=Response,
    responses={
        200: {"content": {"application/zip": {}}, "description": "ZIP archive"},
        **error_responses(
            *accountant_errors, PasswordConfirmationRequiredError, PayrollPeriodNotFoundError
        ),
    },
)
async def download_audit_package(
    period_id: UUID,
    check_chain: bool = Query(default=True, description="Compare payslips with memos"),
    auth: CurrentAuth = Depends(require_recent_accountant),
    wallet: WalletClient = Depends(get_wallet),
    db: AsyncSession = Depends(get_db),
) -> Response:
    file_name, content = await audit.build_period_package(
        db, wallet, auth, period_id, check_chain=check_chain
    )
    return Response(
        content,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )
