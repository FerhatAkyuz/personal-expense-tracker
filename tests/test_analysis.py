"""Analiz fonksiyonları ve örnek veri üretimi."""
import pandas as pd
import pytest

from src import analysis, config
from src.generate_dataset import generate_expenses


def _df(rows):
    df = pd.DataFrame(rows, columns=["date", "amount", "category", "description",
                                     "payment_method"])
    df["date"] = pd.to_datetime(df["date"])
    return df


# --- Veri üretimi ------------------------------------------------------------
def test_generator_is_reproducible():
    pd.testing.assert_frame_equal(generate_expenses(seed=1), generate_expenses(seed=1))
    assert not generate_expenses(seed=1).equals(generate_expenses(seed=2))


def test_generator_values_are_valid(demo_df):
    assert demo_df["amount"].gt(0).all()
    assert set(demo_df["category"]) <= set(config.CATEGORIES)
    assert set(demo_df["payment_method"]) <= set(config.PAYMENT_METHODS)
    assert demo_df["date"].min().date() >= config.DEMO_START
    assert demo_df["date"].max().date() <= config.DEMO_END


def test_generator_has_rent_every_month(demo_df):
    rent = demo_df[demo_df["category"] == "Kira"]
    assert rent["date"].dt.to_period("M").nunique() == 12


# --- Özet ve zaman analizleri -------------------------------------------------
def test_summary_statistics_small():
    df = _df([("2026-01-05", 100, "Market", "a", "Nakit"),
              ("2026-02-05", 300, "Market", "b", "Nakit")])
    kpi = analysis.summary_statistics(df, monthly_income=1000)
    assert kpi["toplam_harcama"] == 400
    assert kpi["aylik_ortalama"] == 200
    assert kpi["tasarruf_orani"] == 80.0
    assert kpi["en_yuksek_ay"] == "Şub 26"


def test_monthly_totals_change():
    df = _df([("2026-01-05", 100, "Market", "a", "Nakit"),
              ("2026-02-05", 150, "Market", "b", "Nakit")])
    m = analysis.monthly_totals(df, monthly_income=1000)
    assert m["toplam"].tolist() == [100, 150]
    assert m["degisim_yuzde"].iloc[1] == 50.0
    assert m["tasarruf_orani"].tolist() == [90.0, 85.0]


def test_monthly_totals_sum_matches(demo_df):
    assert analysis.monthly_totals(demo_df)["toplam"].sum() == pytest.approx(
        demo_df["amount"].sum(), abs=0.1)


def test_weekday_analysis_counts_zero_days():
    # Pazartesi 100, Salı harcama yok -> Salı ortalaması 0 olmalı
    df = _df([("2026-01-05", 100, "Market", "a", "Nakit"),
              ("2026-01-07", 50, "Market", "b", "Nakit")])
    wd = analysis.weekday_analysis(df)
    assert wd.loc["Pazartesi", "gunluk_ortalama"] == 100
    assert wd.loc["Salı", "gunluk_ortalama"] == 0


def test_weekday_analysis_excludes_fixed():
    df = _df([("2026-01-05", 10000, "Kira", "kira", "Havale/EFT"),
              ("2026-01-06", 50, "Market", "b", "Nakit")])
    assert analysis.weekday_analysis(df).loc["Pazartesi", "toplam"] == 0


# --- Kategori ve bütçe --------------------------------------------------------
def test_category_breakdown_shares(demo_df):
    cb = analysis.category_breakdown(demo_df)
    assert cb["pay_yuzde"].sum() == pytest.approx(100, abs=0.1)
    assert cb.index[0] == "Kira"


@pytest.mark.parametrize("ratio,status", [
    (0.5, "Bütçe içinde"), (0.8, "Dikkat"), (1.0, "Dikkat"), (1.01, "Aşıldı"),
])
def test_budget_status(ratio, status):
    assert analysis.budget_status(ratio) == status


def test_budget_vs_actual_single_month():
    df = _df([("2026-03-01", 900, "Market", "a", "Nakit"),
              ("2026-03-02", 300, "Market", "b", "Nakit"),
              ("2026-04-01", 5000, "Market", "c", "Nakit")])
    bva = analysis.budget_vs_actual(df, {"Market": 1000, "Giyim": 500}, month="2026-03")
    assert bva.loc["Market", "gerceklesen"] == 1200
    assert bva.loc["Market", "durum"] == "Aşıldı"
    assert bva.loc["Giyim", "gerceklesen"] == 0
    assert bva.loc["Giyim", "durum"] == "Bütçe içinde"


def test_budget_breach_months():
    df = _df([("2026-03-01", 1500, "Market", "a", "Nakit"),
              ("2026-04-01", 500, "Market", "b", "Nakit")])
    out = analysis.budget_breach_months(df, {"Market": 1000})
    assert out.loc["Market", "asilan_ay"] == 1


# --- İşlem bazlı --------------------------------------------------------------
def test_detect_recurring(demo_df):
    rec = analysis.detect_recurring(demo_df)
    assert {"Netflix", "Spotify", "Aylık kira"} <= set(rec.index)
    # Değişken tutarlı market alışverişleri düzenli ödeme sayılmamalı
    assert "Migros" not in rec.index


def test_detect_outliers_finds_planted_values(demo_df):
    out = analysis.detect_outliers(demo_df)
    assert "Tatil - otel (Kaş)" in out["description"].values
    assert (out["amount"] > out["ust_sinir"]).all()


def test_top_expenses_sorted(demo_df):
    top = analysis.top_expenses(demo_df, 5)
    assert len(top) == 5 and top["amount"].is_monotonic_decreasing


def test_payment_method_shares(demo_df):
    assert analysis.payment_method_analysis(demo_df)["pay_yuzde"].sum() == pytest.approx(100, abs=0.1)


# --- Tahmin -------------------------------------------------------------------
def test_forecast_linear_trend():
    rows = [(f"2026-0{m}-10", 1000 * m, "Market", "x", "Nakit") for m in range(1, 5)]
    fc = analysis.forecast_next_month(_df(rows), window=3)
    assert fc["ay"] == "May 26"
    assert fc["dogrusal_trend"] == pytest.approx(5000)
    assert fc["hareketli_ortalama"] == pytest.approx(3000)
    assert fc["tahmin"] == pytest.approx(4000)


def test_forecast_needs_two_months():
    with pytest.raises(ValueError):
        analysis.forecast_next_month(_df([("2026-01-01", 10, "Market", "x", "Nakit")]))


def test_savings_suggestions_not_empty(demo_df):
    tips = analysis.savings_suggestions(demo_df, config.DEFAULT_BUDGETS)
    assert tips and all(isinstance(t, str) for t in tips)
