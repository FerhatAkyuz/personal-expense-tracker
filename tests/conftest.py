import pandas as pd
import pytest

from src.database import ExpenseRepository
from src.generate_dataset import generate_expenses


@pytest.fixture
def repo():
    """Her test için temiz, bellekte çalışan bir veritabanı."""
    r = ExpenseRepository(":memory:")
    yield r
    r.close()


@pytest.fixture(scope="session")
def demo_df() -> pd.DataFrame:
    df = generate_expenses(seed=7)
    df["date"] = pd.to_datetime(df["date"])
    return df
