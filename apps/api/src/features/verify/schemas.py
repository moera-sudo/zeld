# SPDX-License-Identifier: AGPL-3.0-or-later
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from src.features.documents.schemas import ChainCheckResponse
from src.features.verify.constants import VerificationStatus


class PublicKeyResponse(BaseModel):
    key_id: str
    algorithm: str = "Ed25519"
    public_key: str = Field(description="Raw Ed25519 public key in base64")
    company_name: str
    active: bool = Field(description="False for a retired key, it still verifies old documents")
    created_at: datetime


class VerificationChecks(BaseModel):
    format: bool = Field(description="The document is a Zeld income certificate")
    hash: bool = Field(description="`sha256` is the hash of the canonical JSON of `payload`")
    signature: bool = Field(description="The Ed25519 signature of the payload is correct")
    known_key: bool = Field(description="The public key belongs to this Zeld installation")
    not_expired: bool


class VerificationResult(BaseModel):
    status: VerificationStatus = Field(
        description="`valid`: trust it, `expired`: ask for a new one, `unknown_key`: signed by "
        "somebody else, `invalid`: changed or forged"
    )
    checks: VerificationChecks
    issuer: str | None = Field(description="Company of the signing key, from this installation")
    payload: dict[str, Any] | None = Field(description="The certificate data, only when valid")
    chain: ChainCheckResponse | None = Field(
        description="Memo of the payment compared with the payslip hash of the certificate. "
        "Only for a correctly signed certificate of this installation"
    )
