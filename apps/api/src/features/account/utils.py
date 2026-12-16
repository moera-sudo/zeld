# SPDX-License-Identifier: AGPL-3.0-or-later
import base64
from urllib.parse import quote

ZAT_PER_ZEC = 100_000_000


def format_zec(amount_zat: int) -> str:
    """Write zatoshi as decimal ZEC without floats and without extra zeros."""
    whole, fraction = divmod(amount_zat, ZAT_PER_ZEC)
    return f"{whole}.{fraction:08d}".rstrip("0").rstrip(".")


def build_payment_uri(
    address: str, amount_zat: int | None = None, memo: str = "", label: str = "", message: str = ""
) -> str:
    """Build a ZIP 321 URI with a single recipient, some wallets pay only the first one."""
    params = []
    if amount_zat is not None:
        params.append(("amount", format_zec(amount_zat)))
    if memo:
        encoded = base64.urlsafe_b64encode(memo.encode()).rstrip(b"=").decode()
        params.append(("memo", encoded))
    if label:
        params.append(("label", quote(label, safe="")))
    if message:
        params.append(("message", quote(message, safe="")))
    query = "&".join(f"{name}={value}" for name, value in params)
    return f"zcash:{address}" + (f"?{query}" if query else "")
