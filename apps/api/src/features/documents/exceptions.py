# SPDX-License-Identifier: AGPL-3.0-or-later
from src.exceptions import ConflictError, NotFoundError


class PayslipNotFoundError(NotFoundError):
    code = "payslip_not_found"
    message = "Payslip not found"


class CertificateNotFoundError(NotFoundError):
    code = "certificate_not_found"
    message = "Income certificate not found"


class PayoutNotConfirmedError(ConflictError):
    code = "payout_not_confirmed"
    message = "A certificate can be issued only for a confirmed salary payout"


class SigningKeyMissingError(NotFoundError):
    code = "signing_key_missing"
    message = "The company has not signed any document yet"
