"""CLI komutları ve CSV içe/dışa aktarma (uçtan uca)."""
import pandas as pd
import pytest

from src.cli import fmt_tl, main, month_range
from src.database import ExpenseRepository
from src.io_utils import export_csv, import_csv
from src.models import Expense, ValidationError


@pytest.fixture
def db(tmp_path):
    return str(tmp_path / "cli.db")


def test_fmt_tl():
    assert fmt_tl(1234.5) == "1.234,50 ₺"
    assert fmt_tl(0) == "0,00 ₺"


def test_month_range():
    assert str(month_range("2026-02")[1]) == "2026-02-28"
    with pytest.raises(ValidationError):
        month_range("2026-13")


def test_cli_add_list_delete(db, capsys):
    assert main(["--db", db, "add", "1.250,75", "Market", "-d", "Migros",
                 "--date", "2026-05-03"]) == 0
    assert "eklendi" in capsys.readouterr().out
    main(["--db", db, "list", "--month", "2026-05"])
    out = capsys.readouterr().out
    assert "Migros" in out and "1.250,75 ₺" in out
    assert main(["--db", db, "delete", "1", "-y"]) == 0
    with ExpenseRepository(db) as r:
        assert r.count() == 0


def test_cli_invalid_input_returns_error(db, capsys):
    assert main(["--db", db, "add", "-5", "Market", "--date", "2026-05-03"]) == 2
    assert "Hata" in capsys.readouterr().err


def test_cli_summary_and_budget(db, capsys):
    main(["--db", db, "budget", "set", "Market", "1000"])
    main(["--db", db, "add", "1200", "Market", "--date", "2026-05-03"])
    capsys.readouterr()
    main(["--db", db, "summary", "--month", "2026-05"])
    out = capsys.readouterr().out
    assert "Aşıldı" in out or "🔴" in out


def test_cli_demo_loads_data(db, capsys):
    assert main(["--db", db, "demo", "--seed", "3"]) == 0
    with ExpenseRepository(db) as r:
        assert r.count() > 400


def test_csv_roundtrip(repo, tmp_path):
    repo.add(Expense(date="2026-05-01", amount=10, category="Market", description="a"))
    repo.add(Expense(date="2026-05-02", amount=20, category="Giyim", description="b"))
    path = tmp_path / "out.csv"
    assert export_csv(repo, path) == 2
    with ExpenseRepository(":memory:") as other:
        result = import_csv(other, path)
        assert result.imported == 2 and other.total() == 30


def test_import_skips_bad_rows_with_line_numbers(repo, tmp_path):
    path = tmp_path / "in.csv"
    path.write_text(
        "Tarih,Tutar,Kategori,Açıklama\n"
        "2026-05-01,100,Market,ok\n"
        "2026-05-02,-5,Market,negatif\n"
        "bozuk-tarih,50,Market,tarih\n"
        "2026-05-03,\"1.250,50\",Giyim,ok2\n",
        encoding="utf-8")
    result = import_csv(repo, path)
    assert result.imported == 2
    assert [line for line, _ in result.errors] == [3, 4]
    assert repo.total() == 1350.5


def test_import_missing_columns(repo, tmp_path):
    path = tmp_path / "bad.csv"
    pd.DataFrame({"date": ["2026-05-01"]}).to_csv(path, index=False)
    with pytest.raises(ValidationError, match="eksik"):
        import_csv(repo, path)
