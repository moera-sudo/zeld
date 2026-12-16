# SPDX-License-Identifier: AGPL-3.0-or-later
class SensitiveDetailsError(ValueError):
    """Programming error: sensitive data was passed to the journal."""
