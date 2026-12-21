"""
CSV içe/dışa aktarma.

Banka ekstresi veya başka bir uygulamadan alınan CSV dosyaları içe aktarılabilir,
veritabanındaki kayıtlar CSV olarak dışa aktarılabilir. İçe aktarmada hatalı
satırlar atlanır ve satır numarasıyla birlikte raporlanır.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from src.database import ExpenseRepository
from src.models import Expense, ValidationError

REQUIRED_COLUMNS = ["date", "amount", "category"]
OPTIONAL_COLUMNS = {"description": "", "payment_method": "Banka Kartı"}

# Türkçe başlıklı dosyaları da kabul et
COLUMN_ALIASES = {
    "tarih": "date",
    "tutar": "amount",
    "kategori": "category",
    "aciklama": "description",
    "açıklama": "description",
    "odeme_yontemi": "payment_method",
    "ödeme_yöntemi": "payment_method",
}


@dataclass
class ImportResult:
    imported: int = 0
    errors: list[tuple[int, str]] = field(default_factory=list)

    @property
    def skipped(self) -> int:
        return len(self.errors)


def read_expenses_csv(path: str | Path) -> pd.DataFrame:
    """CSV'yi okur, sütun adlarını standartlaştırır ve eksik isteğe bağlı sütunları ekler."""
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df.columns = [COLUMN_ALIASES.get(c.strip().lower(), c.strip().lower()) for c in df.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValidationError(f"CSV'de zorunlu sütun(lar) eksik: {missing}")
    for col, default in OPTIONAL_COLUMNS.items():
        if col not in df.columns:
            df[col] = default
        df[col] = df[col].replace("", default)
    return df


def import_csv(repo: ExpenseRepository, path: str | Path) -> ImportResult:
    """CSV dosyasındaki geçerli satırları veritabanına ekler."""
    df = read_expenses_csv(path)
    result = ImportResult()
    valid: list[Expense] = []
    for i, row in enumerate(df.to_dict("records"), start=2):  # 1. satır başlık
        try:
            valid.append(Expense(
                date=row["date"], amount=row["amount"], category=row["category"],
                description=row["description"], payment_method=row["payment_method"],
            ).validate())
        except ValidationError as exc:
            result.errors.append((i, str(exc)))
    result.imported = repo.add_many(valid)
    return result


def export_csv(repo: ExpenseRepository, path: str | Path, **filters) -> int:
    """Harcamaları (isteğe bağlı filtrelerle) CSV'ye yazar. Yazılan satır sayısını döndürür."""
    expenses = repo.list(descending=False, **filters)
    df = pd.DataFrame([e.to_dict() for e in expenses],
                      columns=["id", "date", "amount", "category",
                               "description", "payment_method"])
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8")
    return len(df)
