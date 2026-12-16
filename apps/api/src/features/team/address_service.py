# SPDX-License-Identifier: AGPL-3.0-or-later
# Check of a payout address: a test transfer with a code in the memo proves who owns it.
import logging
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import get_settings
from src.features.auth.service import CurrentAuth
from src.features.journal import service as journal_service
from src.features.team import service as team_service
from src.features.team.config import team_settings
from src.features.team.constants import AddressStatus, EmployeeStatus
from src.features.team.exceptions import (
    AddressAlreadyVerifiedError,
    AddressNotFoundError,
    AddressNotShieldedError,
    InvalidAddressError,
    NoPendingCodeError,
    TestTransferDelayedError,
    TestTransferFailedError,
    TooManyTransfersError,
    WrongCodeError,
    WrongNetworkError,
)
from src.features.team.models import EmployeeAddress
from src.utils.security import hash_password, verify_password
from src.wallet.client import WalletClient
from src.wallet.exceptions import FundsPendingError, InvalidRecipientError, WalletError
from src.wallet.schemas import SendRequest

logger = logging.getLogger(__name__)


async def get_last_address(db: AsyncSession, employee_id: uuid.UUID) -> EmployeeAddress:
    addresses = await _get_recent_addresses(db, employee_id, limit=1)
    if not addresses:
        raise AddressNotFoundError
    return addresses[0]


async def request_check(
    db: AsyncSession, wallet: WalletClient, auth: CurrentAuth, employee_id: uuid.UUID, address: str
) -> EmployeeAddress:
    """Send a test transfer. When it is refused, the previous address keeps working."""
    await _validate_address(wallet, address)
    # The lock is held during the transfer, so a double click cannot send two of them
    employee = await team_service.get_employee(db, auth.company.id, employee_id, lock=True)
    verified = await team_service.get_verified_address(db, employee.id)
    if verified and verified.address == address:
        raise AddressAlreadyVerifiedError
    await _check_transfer_limits(db, employee.id)

    await _replace_addresses(db, employee.id)
    code = f"{secrets.randbelow(1_000_000):06}"
    expire_time = timedelta(minutes=team_settings.address_code_expire_minutes)
    new_address = EmployeeAddress(
        employee_id=employee.id,
        address=address,
        code_hash=await hash_password(SecretStr(code)),
        code_expires_at=datetime.now(UTC) + expire_time,
        attempts_left=team_settings.address_code_max_attempts,
    )
    db.add(new_address)
    # A pause made by the accountant stays until the accountant ends it
    if employee.status is EmployeeStatus.ACTIVE:
        employee.status = EmployeeStatus.PENDING_VERIFICATION
    _add_journal_entry(db, auth, employee.id, "address.check_requested")
    await db.flush()

    await _send_code(wallet, auth.company.wallet_account_id, new_address, code)
    await db.commit()
    return new_address


async def confirm_address(
    db: AsyncSession, auth: CurrentAuth, employee_id: uuid.UUID, code: SecretStr
) -> EmployeeAddress:
    # The lock makes parallel guesses wait, so each of them is counted
    employee = await team_service.get_employee(db, auth.company.id, employee_id, lock=True)
    pending = await db.scalar(
        select(EmployeeAddress).where(
            EmployeeAddress.employee_id == employee.id,
            EmployeeAddress.status == AddressStatus.PENDING,
            EmployeeAddress.code_expires_at > datetime.now(UTC),
        )
    )
    if pending is None:
        raise NoPendingCodeError

    if not await verify_password(code, pending.code_hash):
        pending.attempts_left -= 1
        if pending.attempts_left <= 0:
            pending.status = AddressStatus.FAILED
            _add_journal_entry(db, auth, employee.id, "address.check_failed")
        await db.commit()
        raise WrongCodeError

    pending.status = AddressStatus.VERIFIED
    pending.verified_at = datetime.now(UTC)
    if employee.status is EmployeeStatus.PENDING_VERIFICATION:
        employee.status = EmployeeStatus.ACTIVE
    _add_journal_entry(db, auth, employee.id, "address.verified")
    await db.commit()
    return pending


async def _validate_address(wallet: WalletClient, address: str) -> None:
    info = await wallet.validate_address(address)
    if not info.valid:
        raise InvalidAddressError
    if info.network != get_settings().zcash_network:
        raise WrongNetworkError
    if not info.has_orchard:
        raise AddressNotShieldedError


async def _check_transfer_limits(db: AsyncSession, employee_id: uuid.UUID) -> None:
    per_day = team_settings.address_transfers_per_day
    addresses = await _get_recent_addresses(db, employee_id, limit=per_day)
    if not addresses:
        return
    cooldown = timedelta(seconds=team_settings.address_transfer_cooldown_seconds)
    allowed_at = addresses[0].created_at + cooldown
    if len(addresses) == per_day:
        allowed_at = max(allowed_at, addresses[-1].created_at + timedelta(days=1))
    now = datetime.now(UTC)
    if allowed_at > now:
        raise TooManyTransfersError(allowed_at - now)


async def _get_recent_addresses(
    db: AsyncSession, employee_id: uuid.UUID, limit: int
) -> list[EmployeeAddress]:
    addresses = await db.scalars(
        select(EmployeeAddress)
        .where(EmployeeAddress.employee_id == employee_id)
        .order_by(EmployeeAddress.created_at.desc())
        .limit(limit)
    )
    return list(addresses)


async def _replace_addresses(db: AsyncSession, employee_id: uuid.UUID) -> None:
    current = await db.scalars(
        select(EmployeeAddress).where(
            EmployeeAddress.employee_id == employee_id,
            EmployeeAddress.status.in_([AddressStatus.PENDING, AddressStatus.VERIFIED]),
        )
    )
    for address in current:
        address.status = AddressStatus.REPLACED


async def _send_code(
    wallet: WalletClient, account_id: str | None, address: EmployeeAddress, code: str
) -> None:
    if account_id is None:
        raise TestTransferFailedError
    request = SendRequest(
        to=address.address,
        amount_zat=team_settings.address_transfer_zat,
        memo=code,
        idempotency_key=f"verify:{address.id}",
    )
    try:
        await wallet.send(account_id, request)
    except InvalidRecipientError as exc:
        raise InvalidAddressError from exc
    except FundsPendingError as exc:
        raise TestTransferDelayedError from exc
    except WalletError as exc:
        if not exc.outcome_unknown:
            logger.warning("Test transfer was refused: %s", exc.code)
            raise TestTransferFailedError from exc
        # The code may still arrive. If it does not, the employee requests a new one
        logger.warning("Test transfer has an unknown outcome: check %s", address.id)
    if not get_settings().is_production:
        logger.debug("Address check %s: verification code %s", address.id, code)


def _add_journal_entry(
    db: AsyncSession, auth: CurrentAuth, employee_id: uuid.UUID, action: str
) -> None:
    journal_service.add_entry(
        db,
        auth.company.id,
        action,
        user_id=auth.user.id,
        entity="employee",
        entity_id=employee_id,
    )
