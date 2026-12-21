"""SQLite veri erişim katmanı (CRUD, filtreleme, bütçeler)."""
import pytest

from src import config
from src.models import Expense, ValidationError


def _add(repo, d="2026-05-01", amount=100, category="Market", desc="", pay="Nakit"):
    return repo.add(Expense(date=d, amount=amount, category=category,
                            description=desc, payment_method=pay))


def test_add_and_get(repo):
    new_id = _add(repo, desc="Migros")
    e = repo.get(new_id)
    assert e.id == new_id and e.description == "Migros" and repo.count() == 1


def test_add_invalid_is_not_saved(repo):
    with pytest.raises(ValidationError):
        _add(repo, amount=-5)
    assert repo.count() == 0


def test_add_many_is_atomic(repo):
    """Bir kayıt hatalıysa hiçbiri eklenmemeli."""
    items = [Expense(date="2026-05-01", amount=10, category="Market"),
             Expense(date="2026-05-02", amount=10, category="YOK")]
    with pytest.raises(ValidationError):
        repo.add_many(items)
    assert repo.count() == 0


def test_list_filters(repo):
    _add(repo, "2026-04-30", 50, "Market", "BİM")
    _add(repo, "2026-05-10", 500, "Market", "Migros büyük alışveriş")
    _add(repo, "2026-05-15", 120, "Yeme-İçme", "Kahve", "Kredi Kartı")
    assert len(repo.list(start="2026-05-01")) == 2
    assert len(repo.list(category="Market")) == 2
    assert len(repo.list(min_amount=100, max_amount=200)) == 1
    assert repo.list(search="migros")[0].amount == 500
    assert len(repo.list(payment_method="Kredi Kartı")) == 1
    assert [e.amount for e in repo.list(order_by="amount", descending=False)] == [50, 120, 500]
    assert len(repo.list(limit=1)) == 1


def test_list_rejects_unsafe_order_by(repo):
    with pytest.raises(ValidationError):
        repo.list(order_by="amount; DROP TABLE expenses")


def test_update(repo):
    new_id = _add(repo)
    updated = repo.update(new_id, amount=250, description="Güncel")
    assert updated.amount == 250 and repo.get(new_id).description == "Güncel"


def test_update_validates_and_missing(repo):
    new_id = _add(repo)
    with pytest.raises(ValidationError):
        repo.update(new_id, category="Yok")
    assert repo.get(new_id).category == "Market"
    with pytest.raises(KeyError):
        repo.update(999, amount=1)


def test_delete(repo):
    new_id = _add(repo)
    assert repo.delete(new_id) is True
    assert repo.delete(new_id) is False
    assert repo.get(new_id) is None


def test_total_and_dataframe(repo):
    _add(repo, "2026-05-01", 100.25)
    _add(repo, "2026-05-02", 99.75)
    assert repo.total() == 200.0
    df = repo.to_dataframe()
    assert list(df.columns) == ["id", "date", "amount", "category", "description",
                                "payment_method"]
    assert str(df["date"].dtype).startswith("datetime64")


def test_default_budgets_seeded(repo):
    assert repo.get_budgets() == {k: float(v) for k, v in config.DEFAULT_BUDGETS.items()}


def test_set_budget(repo):
    repo.set_budget("Market", 4500)
    assert repo.get_budgets()["Market"] == 4500
    with pytest.raises(ValidationError):
        repo.set_budget("Yok", 100)
    with pytest.raises(ValidationError):
        repo.set_budget("Market", -1)


def test_file_database_persists(tmp_path):
    from src.database import ExpenseRepository
    path = tmp_path / "test.db"
    with ExpenseRepository(path) as r:
        _add(r)
    with ExpenseRepository(path) as r:
        assert r.count() == 1
