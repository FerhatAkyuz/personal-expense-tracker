"""Expense modeli ve doğrulama kuralları."""
from datetime import date, timedelta

import pytest

from src.models import Expense, ValidationError, parse_amount, parse_date


@pytest.mark.parametrize("text,expected", [
    ("145.50", 145.5), ("1.250,75", 1250.75), ("1250,75", 1250.75),
    ("99 ₺", 99.0), (42, 42.0), (3.14159, 3.14),
])
def test_parse_amount(text, expected):
    assert parse_amount(text) == expected


def test_parse_amount_invalid():
    with pytest.raises(ValidationError):
        parse_amount("on lira")


def test_parse_date_formats():
    assert parse_date("2026-03-15") == date(2026, 3, 15)
    assert parse_date(date(2026, 3, 15)) == date(2026, 3, 15)
    with pytest.raises(ValidationError):
        parse_date("15/03/2026")


def test_valid_expense():
    e = Expense(date="2026-05-01", amount="250", category="Market",
                description="  Migros  ").validate()
    assert e.amount == 250.0 and e.description == "Migros"


@pytest.mark.parametrize("kwargs,message", [
    ({"amount": 0}, "sıfırdan büyük"),
    ({"amount": -10}, "sıfırdan büyük"),
    ({"amount": 2_000_000}, "1.000.000"),
    ({"category": "Uzay"}, "Bilinmeyen kategori"),
    ({"payment_method": "Bitcoin"}, "Bilinmeyen ödeme"),
    ({"date": date.today() + timedelta(days=1)}, "Gelecek tarihli"),
    ({"description": "x" * 201}, "200 karakter"),
])
def test_invalid_expense(kwargs, message):
    base = {"date": "2026-05-01", "amount": 100, "category": "Market"}
    base.update(kwargs)
    with pytest.raises(ValidationError, match=message):
        Expense(**base).validate()


def test_to_dict_roundtrip():
    e = Expense(date="2026-05-01", amount=10, category="Diğer", description="a")
    assert Expense(**e.to_dict()) == e
