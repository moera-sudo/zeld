# SPDX-License-Identifier: AGPL-3.0-or-later
# Public verification of income certificates, no sign-in: a bank uses it.
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import get_wallet
from src.features.documents.schemas import CertificateEnvelope
from src.features.verify import service as verify_service
from src.features.verify.schemas import PublicKeyResponse, VerificationResult
from src.wallet.client import WalletClient

router = APIRouter(prefix="/verify", tags=["Verification"])


@router.get(
    "/keys",
    response_model=list[PublicKeyResponse],
    summary="Public keys that sign income certificates",
    description=(
        "No sign-in. A bank may save the key once and check certificates offline: the "
        "signature is Ed25519 over the canonical JSON of `payload` (sorted keys, no spaces, "
        "UTF-8), `sha256` is the SHA-256 of the same bytes."
    ),
)
async def list_keys(db: AsyncSession = Depends(get_db)) -> list[PublicKeyResponse]:
    return await verify_service.list_public_keys(db)


@router.post(
    "/certificate",
    response_model=VerificationResult,
    summary="Verify an income certificate",
    description=(
        "No sign-in, no viewing key. Checks the format, the hash, the Ed25519 signature, that "
        "the key belongs to this installation and the expiry date. For a correctly signed "
        "certificate it also compares the payslip hash with the memo of the payment "
        "transaction. A forged or changed document is a normal answer with `status: invalid`, "
        "not an HTTP error."
    ),
)
async def verify_certificate(
    envelope: CertificateEnvelope,
    check_chain: bool = Query(default=True, description="Compare with the memo on the chain"),
    wallet: WalletClient = Depends(get_wallet),
    db: AsyncSession = Depends(get_db),
) -> VerificationResult:
    return await verify_service.verify_certificate(db, wallet, envelope, check_chain=check_chain)
