import re
from decimal import Decimal
from urllib.parse import urlsplit

_PRICE = re.compile(r"(?<![\d.,])(?<!\d\s)((?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d{1,2})?)\s*€")


def parse_price(text: str) -> Decimal:
    match = _PRICE.search(text)
    if not match:
        raise ValueError(f"No euro price found in {text!r}")
    return Decimal(match.group(1).replace(".", "").replace(",", "."))


def product_slug(href: str) -> str:
    return urlsplit(href).path.rstrip("/").rsplit("/", 1)[-1]
