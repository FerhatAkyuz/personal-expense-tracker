"""
Harcama veri modeli ve doğrulama kuralları.

`Expense` tek bir harcama kaydını temsil eder. Veritabanına yazılmadan önce
`validate()` ile kontrol edilir; hatalı kayıt `ValidationError` fırlatır.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Optional

from src import config


class ValidationError(ValueError):
    """Harcama kaydı iş kurallarına uymadığında fırlatılır."""


def parse_date(value: str | date | datetime) -> date:
    """'YYYY-MM-DD' metnini, date ya da datetime nesnesini `date`e çevirir."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value).strip(), config.DATE_FORMAT).date()
    except ValueError as exc:
        raise ValidationError(
            f"Geçersiz tarih: '{value}'. Beklenen biçim: YYYY-AA-GG") from exc


def parse_amount(value: str | float | int) -> float:
    """'1.250,50', '1250.5' veya sayı girdisini float'a çevirir."""
    if isinstance(value, (int, float)):
        return round(float(value), 2)
    text = str(value).strip().replace(config.CURRENCY, "").replace(" ", "")
    # Türkçe biçim: binlik ayırıcı nokta, ondalık virgül
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    try:
        return round(float(text), 2)
    except ValueError as exc:
        raise ValidationError(f"Geçersiz tutar: '{value}'") from exc


@dataclass
class Expense:
    """Tek bir harcama kaydı."""

    date: date
    amount: float
    category: str
    description: str = ""
    payment_method: str = "Banka Kartı"
    id: Optional[int] = field(default=None)

    def __post_init__(self) -> None:
        self.date = parse_date(self.date)
        self.amount = parse_amount(self.amount)
        self.category = str(self.category).strip()
        self.description = str(self.description or "").strip()
        self.payment_method = str(self.payment_method).strip()

    def validate(self) -> "Expense":
        """İş kurallarını kontrol eder, geçerliyse kendini döndürür."""
        if self.amount <= 0:
            raise ValidationError("Tutar sıfırdan büyük olmalı.")
        if self.amount > 1_000_000:
            raise ValidationError("Tutar 1.000.000 TL'yi geçemez.")
        if self.category not in config.CATEGORIES:
            raise ValidationError(
                f"Bilinmeyen kategori: '{self.category}'. "
                f"Geçerli kategoriler: {', '.join(config.CATEGORIES)}")
        if self.payment_method not in config.PAYMENT_METHODS:
            raise ValidationError(
                f"Bilinmeyen ödeme yöntemi: '{self.payment_method}'. "
                f"Geçerli yöntemler: {', '.join(config.PAYMENT_METHODS)}")
        if self.date > date.today():
            raise ValidationError("Gelecek tarihli harcama eklenemez.")
        if len(self.description) > 200:
            raise ValidationError("Açıklama en fazla 200 karakter olabilir.")
        return self

    def to_dict(self) -> dict:
        data = asdict(self)
        data["date"] = self.date.strftime(config.DATE_FORMAT)
        return data

    @classmethod
    def from_row(cls, row) -> "Expense":
        """sqlite3.Row veya sözlükten Expense oluşturur."""
        return cls(
            id=row["id"] if "id" in row.keys() else None,
            date=row["date"],
            amount=row["amount"],
            category=row["category"],
            description=row["description"],
            payment_method=row["payment_method"],
        )
