"""
SQLite tabanlı veri erişim katmanı.

`ExpenseRepository` harcamalar ve bütçeler için CRUD işlemlerini yapar.
SQL sorguları sadece bu dosyada bulunur; uygulamanın geri kalanı
`Expense` nesneleri ve pandas DataFrame'leri ile çalışır.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Iterable, Iterator, Optional

import pandas as pd

from src import config
from src.models import Expense, ValidationError, parse_date

SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    date            TEXT    NOT NULL,
    amount          REAL    NOT NULL CHECK (amount > 0),
    category        TEXT    NOT NULL,
    description     TEXT    NOT NULL DEFAULT '',
    payment_method  TEXT    NOT NULL,
    created_at      TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(date);
CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses(category);

CREATE TABLE IF NOT EXISTS budgets (
    category        TEXT PRIMARY KEY,
    monthly_limit   REAL NOT NULL CHECK (monthly_limit >= 0)
);
"""


class ExpenseRepository:
    """Harcama ve bütçe kayıtlarını SQLite veritabanında yönetir.

    `db_path=":memory:"` verilirse veritabanı bellekte tutulur (testler için).
    """

    def __init__(self, db_path: str | Path = config.DB_PATH) -> None:
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)
        self._seed_default_budgets()

    # ------------------------------------------------------------------ yardımcı
    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Cursor]:
        cur = self._conn.cursor()
        try:
            yield cur
            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise
        finally:
            cur.close()

    def _seed_default_budgets(self) -> None:
        with self._transaction() as cur:
            cur.executemany(
                "INSERT OR IGNORE INTO budgets(category, monthly_limit) VALUES (?, ?)",
                config.DEFAULT_BUDGETS.items(),
            )

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "ExpenseRepository":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # ------------------------------------------------------------------ ekleme
    def add(self, expense: Expense) -> int:
        """Harcamayı doğrular, ekler ve yeni kaydın id'sini döndürür."""
        expense.validate()
        with self._transaction() as cur:
            cur.execute(
                "INSERT INTO expenses(date, amount, category, description, payment_method) "
                "VALUES (?, ?, ?, ?, ?)",
                (expense.date.isoformat(), expense.amount, expense.category,
                 expense.description, expense.payment_method),
            )
            expense.id = cur.lastrowid
        return expense.id

    def add_many(self, expenses: Iterable[Expense]) -> int:
        """Birden fazla harcamayı tek işlemde ekler. Eklenen kayıt sayısını döndürür."""
        rows = [
            (e.date.isoformat(), e.amount, e.category, e.description, e.payment_method)
            for e in (exp.validate() for exp in expenses)
        ]
        with self._transaction() as cur:
            cur.executemany(
                "INSERT INTO expenses(date, amount, category, description, payment_method) "
                "VALUES (?, ?, ?, ?, ?)",
                rows,
            )
        return len(rows)

    # ------------------------------------------------------------------ okuma
    def get(self, expense_id: int) -> Optional[Expense]:
        row = self._conn.execute(
            "SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
        return Expense.from_row(row) if row else None

    def list(
        self,
        start: Optional[str | date] = None,
        end: Optional[str | date] = None,
        category: Optional[str] = None,
        payment_method: Optional[str] = None,
        min_amount: Optional[float] = None,
        max_amount: Optional[float] = None,
        search: Optional[str] = None,
        limit: Optional[int] = None,
        order_by: str = "date",
        descending: bool = True,
    ) -> list[Expense]:
        """Filtrelere uyan harcamaları döndürür. Tüm filtreler isteğe bağlıdır."""
        allowed_order = {"date", "amount", "category", "id"}
        if order_by not in allowed_order:
            raise ValidationError(f"Sıralama alanı şunlardan biri olmalı: {allowed_order}")

        clauses, params = [], []
        if start is not None:
            clauses.append("date >= ?")
            params.append(parse_date(start).isoformat())
        if end is not None:
            clauses.append("date <= ?")
            params.append(parse_date(end).isoformat())
        if category:
            clauses.append("category = ?")
            params.append(category)
        if payment_method:
            clauses.append("payment_method = ?")
            params.append(payment_method)
        if min_amount is not None:
            clauses.append("amount >= ?")
            params.append(min_amount)
        if max_amount is not None:
            clauses.append("amount <= ?")
            params.append(max_amount)
        if search:
            clauses.append("LOWER(description) LIKE ?")
            params.append(f"%{search.lower()}%")

        sql = "SELECT * FROM expenses"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += f" ORDER BY {order_by} {'DESC' if descending else 'ASC'}, id DESC"
        if limit:
            sql += " LIMIT ?"
            params.append(int(limit))
        return [Expense.from_row(r) for r in self._conn.execute(sql, params)]

    def count(self) -> int:
        return self._conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]

    def total(self, start: Optional[str | date] = None,
              end: Optional[str | date] = None) -> float:
        return round(sum(e.amount for e in self.list(start=start, end=end)), 2)

    def to_dataframe(self) -> pd.DataFrame:
        """Tüm harcamaları analiz için DataFrame olarak döndürür."""
        df = pd.read_sql_query(
            "SELECT id, date, amount, category, description, payment_method "
            "FROM expenses ORDER BY date, id",
            self._conn,
        )
        df["date"] = pd.to_datetime(df["date"])
        return df

    # ------------------------------------------------------------------ güncelleme
    def update(self, expense_id: int, **changes) -> Expense:
        """Bir harcamanın verilen alanlarını günceller ve güncel kaydı döndürür."""
        current = self.get(expense_id)
        if current is None:
            raise KeyError(f"#{expense_id} numaralı harcama bulunamadı.")
        allowed = {"date", "amount", "category", "description", "payment_method"}
        unknown = set(changes) - allowed
        if unknown:
            raise ValidationError(f"Güncellenemeyen alan(lar): {unknown}")

        data = current.to_dict()
        data.update({k: v for k, v in changes.items() if v is not None})
        updated = Expense(**data).validate()
        with self._transaction() as cur:
            cur.execute(
                "UPDATE expenses SET date=?, amount=?, category=?, description=?, "
                "payment_method=? WHERE id=?",
                (updated.date.isoformat(), updated.amount, updated.category,
                 updated.description, updated.payment_method, expense_id),
            )
        return updated

    # ------------------------------------------------------------------ silme
    def delete(self, expense_id: int) -> bool:
        """Harcamayı siler. Kayıt bulunduysa True döndürür."""
        with self._transaction() as cur:
            cur.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
            return cur.rowcount > 0

    def clear(self) -> int:
        """Tüm harcamaları siler (bütçeler korunur)."""
        with self._transaction() as cur:
            cur.execute("DELETE FROM expenses")
            return cur.rowcount

    # ------------------------------------------------------------------ bütçe
    def set_budget(self, category: str, monthly_limit: float) -> None:
        if category not in config.CATEGORIES:
            raise ValidationError(f"Bilinmeyen kategori: '{category}'")
        if monthly_limit < 0:
            raise ValidationError("Bütçe negatif olamaz.")
        with self._transaction() as cur:
            cur.execute(
                "INSERT INTO budgets(category, monthly_limit) VALUES (?, ?) "
                "ON CONFLICT(category) DO UPDATE SET monthly_limit = excluded.monthly_limit",
                (category, float(monthly_limit)),
            )

    def get_budgets(self) -> dict[str, float]:
        rows = self._conn.execute("SELECT category, monthly_limit FROM budgets")
        budgets = {r["category"]: r["monthly_limit"] for r in rows}
        # config sırasını koru
        return {c: budgets[c] for c in config.CATEGORIES if c in budgets}
