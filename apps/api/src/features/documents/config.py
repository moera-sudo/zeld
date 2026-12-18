# SPDX-License-Identifier: AGPL-3.0-or-later
# Settings of income certificates and audit packages. Every field can be changed in .env.
from pydantic import Field

from src.config.settings import EnvSettings


class DocumentSettings(EnvSettings):
    # A bank should not rely on an old certificate, the employee can always get a new one
    certificate_valid_days: int = Field(default=90, ge=1, le=3650)


document_settings = DocumentSettings()
