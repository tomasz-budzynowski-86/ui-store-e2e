from decimal import Decimal

import pytest

from utils import parse_price


@pytest.mark.parametrize(
    "text, expected",
    [
        ("1.827,78\xa0€ VAT & Surcharge incl.", "1827.78"),
        ("1827,78 €", "1827.78"),
        ("From 25,00 €", "25.00"),
    ],
)
def test_parse_price_reads_the_whole_amount(text, expected):
    assert parse_price(text) == Decimal(expected)


@pytest.mark.parametrize("text", ["1 827,78 €", "1\xa0827,78 €", "1,827.78 €"])
def test_parse_price_rejects_unknown_formats_instead_of_truncating(text):
    with pytest.raises(ValueError):
        parse_price(text)
