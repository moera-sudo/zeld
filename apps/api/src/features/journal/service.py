# SPDX-License-Identifier: AGPL-3.0-or-later
# Writes the operation journal.
import logging
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.features.journal.exceptions import SensitiveDetailsError
from src.features.journal.models import JournalEntry
from src.utils.redaction import is_sensitive_key

logger = logging.getLogger(__name__)


def add_entry(
    db: AsyncSession,
    company_id: uuid.UUID,
    action: str,
    *,
    user_id: uuid.UUID | None = None,
    entity: str = "company",
    entity_id: uuid.UUID | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """Does not commit, so the entry is saved only together with the action itself."""
    details = details or {}
    _reject_sensitive_details(details)
    if entity == "company":
        entity_id = company_id
    db.add(
        JournalEntry(
            company_id=company_id,
            # Empty for actions of the system, e.g. the scheduler
            actor_user_id=user_id,
            action=action,
            entity=entity,
            entity_id=entity_id,
            details=details,
        )
    )
    logger.info("Journal entry: %s, %s %s", action, entity, entity_id)


def _reject_sensitive_details(value: Any) -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            if is_sensitive_key(str(key)):
                raise SensitiveDetailsError(f"Journal details must not contain '{key}'")
            _reject_sensitive_details(nested)
    elif isinstance(value, list | tuple):
        for nested in value:
            _reject_sensitive_details(nested)
