"""Small shared helpers."""

import re
from decimal import Decimal

# European format used by the EU store: "1.827,78 €" ("\s" also matches the non-breaking space).
_PRICE = re.compile(r"(\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?)\s*€")


def parse_price(text: str) -> Decimal:
    """Return the first euro amount found in ``text``."""
    match = _PRICE.search(text)
    if not match:
        raise ValueError(f"No euro price found in {text!r}")
    return Decimal(match.group(1).replace(".", "").replace(",", "."))
