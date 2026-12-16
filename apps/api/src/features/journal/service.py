# SPDX-License-Identifier: AGPL-3.0-or-later
import logging
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.logging import is_sensitive_key
from src.features.journal.exceptions import SensitiveDetailsError
from src.features.journal.models import JournalEntry

logger = logging.getLogger(__name__)


def _find_sensitive_key(value: Any) -> str | None:
    if isinstance(value, dict):
        for key, nested in value.items():
            if is_sensitive_key(str(key)):
                return str(key)
            if found := _find_sensitive_key(nested):
                return found
    elif isinstance(value, list | tuple):
        for nested in value:
            if found := _find_sensitive_key(nested):
                return found
    return None


def record(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    action: str,
    entity: str,
    entity_id: uuid.UUID | None = None,
    actor_user_id: uuid.UUID | None = None,
    details: dict[str, Any] | None = None,
) -> JournalEntry:
    """Add an entry to the caller's transaction, so it is saved only together with the action."""
    details = details or {}
    if key := _find_sensitive_key(details):
        raise SensitiveDetailsError(f"Journal details must not contain '{key}'")
    entry = JournalEntry(
        company_id=company_id,
        actor_user_id=actor_user_id,
        action=action,
        entity=entity,
        entity_id=entity_id,
        details=details,
    )
    session.add(entry)
    logger.info("Journal entry", extra={"action": action, "entity": entity, "entity_id": entity_id})
    return entry
