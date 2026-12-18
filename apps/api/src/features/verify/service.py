# SPDX-License-Identifier: AGPL-3.0-or-later
# Verification of income certificates for banks: public key, signature, hash and the chain.
import logging
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.features.documents import service as documents_service
from src.features.documents import utils
from src.features.documents.constants import CERTIFICATE_SCHEMA_VERSION, CERTIFICATE_TYPE
from src.features.documents.schemas import CertificateEnvelope, ChainCheckResponse
from src.features.team.models import Company
from src.features.verify.constants import VerificationStatus
from src.features.verify.schemas import PublicKeyResponse, VerificationChecks, VerificationResult
from src.wallet.client import WalletClient

logger = logging.getLogger(__name__)


async def list_public_keys(db: AsyncSession) -> list[PublicKeyResponse]:
    keys = await documents_service.get_signing_keys(db)
    result = []
    for key in keys:
        company = await db.get_one(Company, key.company_id)
        result.append(
            PublicKeyResponse(
                key_id=key.key_id,
                public_key=key.public_key,
                company_name=company.name,
                active=key.retired_at is None,
                created_at=key.created_at,
            )
        )
    return result


async def verify_certificate(
    db: AsyncSession, wallet: WalletClient, envelope: CertificateEnvelope, *, check_chain: bool
) -> VerificationResult:
    """No viewing key is needed: everything is in the document and the public key."""
    payload = envelope.payload
    try:
        canonical = utils.canonical_json(payload)
        public_key = utils.b64decode(envelope.public_key, utils.ED25519_KEY_BYTES)
        signature = utils.b64decode(envelope.signature, utils.ED25519_SIGNATURE_BYTES)
        expires_at = documents_service.parse_iso_utc(str(payload["expires_at"]))
        well_formed = (
            payload.get("type") == CERTIFICATE_TYPE
            and payload.get("schema_version") == CERTIFICATE_SCHEMA_VERSION
            and payload.get("issuer", {}).get("key_id") == envelope.key_id
        )
    except ValueError, KeyError, TypeError, AttributeError:
        logger.info("Certificate check: malformed document")
        return _result(
            VerificationStatus.INVALID,
            VerificationChecks(
                format=False, hash=False, signature=False, known_key=False, not_expired=False
            ),
        )

    key = await documents_service.get_key_by_id(db, envelope.key_id)
    checks = VerificationChecks(
        format=well_formed,
        hash=utils.sha256_hex(canonical) == envelope.sha256.lower(),
        signature=utils.is_valid_signature(public_key, signature, canonical),
        known_key=key is not None and key.public_key == envelope.public_key,
        not_expired=datetime.now(UTC) <= expires_at,
    )
    if not (checks.format and checks.hash and checks.signature):
        status = VerificationStatus.INVALID
    elif not checks.known_key:
        status = VerificationStatus.UNKNOWN_KEY
    elif not checks.not_expired:
        status = VerificationStatus.EXPIRED
    else:
        status = VerificationStatus.VALID
    logger.info("Certificate check: %s", status)
    if key is None or status in (VerificationStatus.INVALID, VerificationStatus.UNKNOWN_KEY):
        return _result(status, checks)

    company = await db.get_one(Company, key.company_id)
    chain = await _check_chain(wallet, payload) if check_chain else None
    return _result(status, checks, issuer=company.name, payload=payload, chain=chain)


async def _check_chain(wallet: WalletClient, payload: dict) -> ChainCheckResponse | None:
    payment = payload.get("payment") or {}
    txid, expected = payment.get("txid"), payment.get("payslip_sha256")
    if not isinstance(txid, str) or not isinstance(expected, str):
        return None
    check = await documents_service.check_memo(wallet, txid, expected)
    return ChainCheckResponse(
        status=check.status,
        txid=check.txid,
        expected_sha256=check.expected_sha256,
        memo_sha256=check.memo_sha256,
    )


def _result(
    status: VerificationStatus,
    checks: VerificationChecks,
    *,
    issuer: str | None = None,
    payload: dict | None = None,
    chain: ChainCheckResponse | None = None,
) -> VerificationResult:
    return VerificationResult(
        status=status, checks=checks, issuer=issuer, payload=payload, chain=chain
    )
