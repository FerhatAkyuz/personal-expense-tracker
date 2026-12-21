"""
Harcama analizleri.

Tüm fonksiyonlar bir DataFrame alır ve DataFrame / sözlük döndürür; dosya
yazmaz. Böylece hem CLI'da, hem raporda, hem de notebook'ta aynı fonksiyonlar
kullanılabilir.

Beklenen sütunlar: date (datetime64), amount, category, description,
payment_method.
"""
from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd

from src import config


# ---------------------------------------------------------------------------
# Hazırlık
# ---------------------------------------------------------------------------
def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Analizde kullanılan türetilmiş sütunları ekler (orijinal df değişmez)."""
    out = df.copy()
    out["date"] = pd.to_datetime(out["date"])
    out["amount"] = out["amount"].astype(float)
    out["month"] = out["date"].dt.to_period("M")
    out["weekday"] = out["date"].dt.weekday
    out["weekday_name"] = out["weekday"].map(dict(enumerate(config.WEEKDAY_NAMES)))
    out["is_weekend"] = out["weekday"] >= 5
    out["day_of_month"] = out["date"].dt.day
    out["category"] = pd.Categorical(out["category"], categories=config.CATEGORIES)
    return out


def month_label(period: pd.Period) -> str:
    """Period('2026-03') -> 'Mar 26'"""
    return f"{config.MONTH_NAMES[period.month - 1]} {str(period.year)[2:]}"


# ---------------------------------------------------------------------------
# Genel özet
# ---------------------------------------------------------------------------
def summary_statistics(df: pd.DataFrame,
                       monthly_income: float = config.MONTHLY_INCOME) -> dict:
    """KPI'lar: toplam, aylık ortalama, işlem sayısı, tasarruf oranı vb."""
    d = prepare(df)
    monthly = d.groupby("month")["amount"].sum()
    n_months = len(monthly)
    total = d["amount"].sum()
    avg_month = total / n_months if n_months else 0.0
    days = (d["date"].max() - d["date"].min()).days + 1 if len(d) else 0
    top_cat = d.groupby("category", observed=True)["amount"].sum().idxmax() if len(d) else None
    return {
        "islem_sayisi": int(len(d)),
        "ay_sayisi": int(n_months),
        "baslangic": d["date"].min().date().isoformat() if len(d) else None,
        "bitis": d["date"].max().date().isoformat() if len(d) else None,
        "toplam_harcama": round(float(total), 2),
        "aylik_ortalama": round(float(avg_month), 2),
        "gunluk_ortalama": round(float(total / days), 2) if days else 0.0,
        "ortalama_islem": round(float(d["amount"].mean()), 2) if len(d) else 0.0,
        "medyan_islem": round(float(d["amount"].median()), 2) if len(d) else 0.0,
        "en_yuksek_ay": month_label(monthly.idxmax()) if n_months else None,
        "en_yuksek_ay_tutar": round(float(monthly.max()), 2) if n_months else 0.0,
        "en_dusuk_ay": month_label(monthly.idxmin()) if n_months else None,
        "en_dusuk_ay_tutar": round(float(monthly.min()), 2) if n_months else 0.0,
        "en_buyuk_kategori": top_cat,
        "aylik_gelir": monthly_income,
        "tasarruf_orani": round(float((1 - avg_month / monthly_income) * 100), 1)
        if monthly_income else None,
    }


# ---------------------------------------------------------------------------
# Zaman analizleri
# ---------------------------------------------------------------------------
def monthly_totals(df: pd.DataFrame,
                   monthly_income: float = config.MONTHLY_INCOME) -> pd.DataFrame:
    """Aylık toplam, işlem sayısı, önceki aya göre değişim ve tasarruf."""
    d = prepare(df)
    out = d.groupby("month").agg(toplam=("amount", "sum"), islem=("amount", "size"))
    out["degisim_yuzde"] = (out["toplam"].pct_change() * 100).round(1)
    out["hareketli_ort_3"] = out["toplam"].rolling(3, min_periods=1).mean().round(2)
    out["tasarruf"] = (monthly_income - out["toplam"]).round(2)
    out["tasarruf_orani"] = (out["tasarruf"] / monthly_income * 100).round(1)
    out["toplam"] = out["toplam"].round(2)
    out.index = [month_label(p) for p in out.index]
    out.index.name = "ay"
    return out


def category_month_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Satır: kategori, sütun: ay, değer: toplam harcama (pivot)."""
    d = prepare(df)
    pivot = d.pivot_table(index="category", columns="month", values="amount",
                          aggfunc="sum", fill_value=0, observed=False)
    pivot.columns = [month_label(p) for p in pivot.columns]
    return pivot.round(2)


def weekday_analysis(df: pd.DataFrame,
                     exclude: tuple[str, ...] = config.FIXED_CATEGORIES) -> pd.DataFrame:
    """Haftanın günlerine göre toplam ve ortalama günlük (değişken) harcama.

    Sabit giderler (kira, fatura, abonelik) takvime bağlı olduğu için
    varsayılan olarak hariç tutulur.
    """
    all_days = prepare(df)
    d = all_days[~all_days["category"].isin(exclude)]
    daily = d.groupby(d["date"].dt.normalize())["amount"].sum()
    # Harcama olmayan günleri de 0 olarak say
    full_range = pd.date_range(all_days["date"].min(), all_days["date"].max(), freq="D")
    daily = daily.reindex(full_range, fill_value=0)
    out = daily.groupby(daily.index.weekday).agg(["sum", "mean"])
    out.columns = ["toplam", "gunluk_ortalama"]
    out.index = [config.WEEKDAY_NAMES[i] for i in out.index]
    out.index.name = "gun"
    return out.round(2)


def weekend_vs_weekday(df: pd.DataFrame,
                       exclude: tuple[str, ...] = config.FIXED_CATEGORIES) -> dict:
    """Sabit giderler hariç hafta sonu / hafta içi günlük ortalama harcama."""
    wd = weekday_analysis(df, exclude)["gunluk_ortalama"]
    weekday = wd.iloc[:5].mean()
    weekend = wd.iloc[5:].mean()
    return {
        "hafta_ici_gunluk": round(float(weekday), 2),
        "hafta_sonu_gunluk": round(float(weekend), 2),
        "fark_yuzde": round(float((weekend / weekday - 1) * 100), 1) if weekday else None,
    }


# ---------------------------------------------------------------------------
# Kategori ve bütçe analizleri
# ---------------------------------------------------------------------------
def category_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Kategori bazında toplam, pay, işlem sayısı, ortalama ve aylık ortalama."""
    d = prepare(df)
    n_months = d["month"].nunique()
    out = d.groupby("category", observed=True).agg(
        toplam=("amount", "sum"), islem=("amount", "size"),
        ortalama_islem=("amount", "mean"), en_yuksek=("amount", "max"))
    out["pay_yuzde"] = out["toplam"] / out["toplam"].sum() * 100
    out["aylik_ortalama"] = out["toplam"] / n_months
    out = out.sort_values("toplam", ascending=False).round(2)
    out.index = out.index.astype(str)
    out.index.name = "kategori"
    return out


def budget_status(ratio: float) -> str:
    """Bütçe kullanım oranını durum etiketine çevirir."""
    if ratio > config.BUDGET_EXCEEDED_RATIO:
        return "Aşıldı"
    if ratio >= config.BUDGET_WARNING_RATIO:
        return "Dikkat"
    return "Bütçe içinde"


def budget_vs_actual(df: pd.DataFrame, budgets: dict[str, float],
                     month: Optional[str] = None) -> pd.DataFrame:
    """Kategori bazında bütçe - gerçekleşen karşılaştırması.

    month verilirse ('2026-11') sadece o ay; verilmezse aylık ortalama
    harcama, aylık bütçeyle karşılaştırılır.
    """
    d = prepare(df)
    if month is not None:
        d = d[d["month"] == pd.Period(month, freq="M")]
        actual = d.groupby("category", observed=False)["amount"].sum()
    else:
        n_months = max(d["month"].nunique(), 1)
        actual = d.groupby("category", observed=False)["amount"].sum() / n_months

    out = pd.DataFrame({"butce": pd.Series(budgets, dtype=float)})
    out["gerceklesen"] = actual.reindex(out.index).fillna(0).astype(float)
    out["kalan"] = out["butce"] - out["gerceklesen"]
    out["kullanim_yuzde"] = np.where(out["butce"] > 0,
                                     out["gerceklesen"] / out["butce"] * 100, np.nan)
    out["durum"] = [budget_status(r / 100) if pd.notna(r) else "Bütçe yok"
                    for r in out["kullanim_yuzde"]]
    out.index.name = "kategori"
    return out.round(2)


def budget_breach_months(df: pd.DataFrame, budgets: dict[str, float]) -> pd.DataFrame:
    """Her kategori için bütçenin kaç ayda aşıldığını hesaplar."""
    matrix = category_month_matrix(df)
    limits = pd.Series(budgets, dtype=float).reindex(matrix.index)
    breached = matrix.gt(limits, axis=0)
    out = pd.DataFrame({
        "asilan_ay": breached.sum(axis=1).astype(int),
        "toplam_ay": matrix.shape[1],
    })
    out["asim_orani_yuzde"] = (out["asilan_ay"] / out["toplam_ay"] * 100).round(1)
    out.index.name = "kategori"
    return out.sort_values("asilan_ay", ascending=False)


# ---------------------------------------------------------------------------
# İşlem bazlı analizler
# ---------------------------------------------------------------------------
def top_expenses(df: pd.DataFrame, n: int = 10,
                 exclude: tuple[str, ...] = config.FIXED_CATEGORIES) -> pd.DataFrame:
    """Sabit giderler (kira, fatura, abonelik) hariç en büyük n harcama."""
    cols = ["date", "amount", "category", "description", "payment_method"]
    out = df[~df["category"].isin(exclude)].nlargest(n, "amount")[cols].copy()
    out["date"] = pd.to_datetime(out["date"]).dt.date
    out.index = range(1, len(out) + 1)
    return out


def payment_method_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Ödeme yöntemlerine göre toplam, pay ve işlem sayısı."""
    out = df.groupby("payment_method").agg(toplam=("amount", "sum"),
                                           islem=("amount", "size"))
    out["pay_yuzde"] = out["toplam"] / out["toplam"].sum() * 100
    out["ortalama_islem"] = out["toplam"] / out["islem"]
    out.index.name = "odeme_yontemi"
    return out.sort_values("toplam", ascending=False).round(2)


def detect_recurring(df: pd.DataFrame, min_months: int = 3,
                     amount_tolerance: float = 0.05) -> pd.DataFrame:
    """Düzenli (her ay tekrarlanan, tutarı sabit) ödemeleri tespit eder.

    Aynı açıklamaya sahip, en az `min_months` farklı ayda ve ayda en fazla bir
    kez görülen, son 3 ödemesinin değişim katsayısı `amount_tolerance`'ın
    altında kalan harcamalar 'düzenli ödeme' sayılır (abonelikler, kira,
    sabit faturalar). Son 3 ödemeye bakılması, yıl içinde zam gelen kira gibi
    kalemlerin de yakalanmasını sağlar.
    """
    d = prepare(df).sort_values("date")
    g = d.groupby("description").agg(
        kategori=("category", "first"), ay_sayisi=("month", "nunique"),
        islem=("amount", "size"), ortalama_tutar=("amount", "mean"),
        son_tutar=("amount", "last"))
    last3 = d.groupby("description")["amount"].apply(lambda s: s.tail(3))
    cv = last3.groupby(level=0).agg(lambda s: s.std(ddof=0) / s.mean())
    g["degisim_katsayisi"] = cv.reindex(g.index).fillna(0)
    mask = (g["ay_sayisi"] >= min_months) & (g["islem"] == g["ay_sayisi"]) \
        & (g["degisim_katsayisi"] <= amount_tolerance)
    out = g[mask].copy()
    out["yillik_maliyet"] = out["son_tutar"] * 12
    out = out.sort_values("yillik_maliyet", ascending=False)
    out["kategori"] = out["kategori"].astype(str)
    out.index.name = "aciklama"
    return out.round(2)


def detect_outliers(df: pd.DataFrame,
                    k: float = config.IQR_MULTIPLIER) -> pd.DataFrame:
    """Kategori içinde IQR yöntemiyle olağandışı yüksek harcamaları bulur.

    Her kategori kendi dağılımıyla değerlendirilir; böylece 3.000 TL'lik bir
    market alışverişi aykırı sayılırken, kira ödemesi sayılmaz.
    """
    d = prepare(df)
    records = []
    for cat, grp in d.groupby("category", observed=True):
        if len(grp) < 8:
            continue
        q1, q3 = grp["amount"].quantile([0.25, 0.75])
        upper = q3 + k * (q3 - q1)
        hits = grp[grp["amount"] > upper]
        for _, r in hits.iterrows():
            records.append({
                "date": r["date"].date(), "category": str(cat),
                "description": r["description"], "amount": r["amount"],
                "ust_sinir": round(float(upper), 2),
                "kat": round(float(r["amount"] / grp["amount"].median()), 1),
            })
    out = pd.DataFrame(records, columns=["date", "category", "description",
                                         "amount", "ust_sinir", "kat"])
    return out.sort_values("amount", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Tahmin
# ---------------------------------------------------------------------------
def forecast_next_month(df: pd.DataFrame,
                        window: int = config.FORECAST_WINDOW) -> dict:
    """Gelecek ay toplam harcamasını iki basit yöntemle tahmin eder.

    1. Hareketli ortalama: son `window` ayın ortalaması
    2. Doğrusal trend: tüm aylara en küçük kareler doğrusu
    Nihai tahmin iki yöntemin ortalamasıdır.
    """
    d = prepare(df)
    monthly = d.groupby("month")["amount"].sum()
    if len(monthly) < 2:
        raise ValueError("Tahmin için en az 2 aylık veri gerekir.")
    moving_avg = monthly.tail(window).mean()
    x = np.arange(len(monthly))
    slope, intercept = np.polyfit(x, monthly.values, 1)
    trend = slope * len(monthly) + intercept
    next_month = monthly.index[-1] + 1
    return {
        "ay": month_label(next_month),
        "hareketli_ortalama": round(float(moving_avg), 2),
        "dogrusal_trend": round(float(trend), 2),
        "aylik_egim": round(float(slope), 2),
        "tahmin": round(float((moving_avg + trend) / 2), 2),
    }


def category_trends(df: pd.DataFrame) -> pd.DataFrame:
    """Kategori bazında ilk 3 ay ile son 3 ayın ortalamasını karşılaştırır."""
    matrix = category_month_matrix(df)
    first = matrix.iloc[:, :3].mean(axis=1)
    last = matrix.iloc[:, -3:].mean(axis=1)
    out = pd.DataFrame({"ilk_3_ay_ort": first, "son_3_ay_ort": last})
    out["degisim_yuzde"] = np.where(first > 0, (last / first - 1) * 100, np.nan)
    out.index.name = "kategori"
    return out.sort_values("degisim_yuzde", ascending=False).round(1)


def savings_suggestions(df: pd.DataFrame, budgets: dict[str, float]) -> list[str]:
    """Analiz sonuçlarından otomatik tasarruf önerileri üretir."""
    tips: list[str] = []
    bva = budget_vs_actual(df, budgets)
    for cat, row in bva[bva["durum"] == "Aşıldı"].sort_values(
            "kullanim_yuzde", ascending=False).iterrows():
        tips.append(
            f"**{cat}** kategorisinde aylık ortalama {row['gerceklesen']:,.0f} TL harcanıyor; "
            f"bütçe {row['butce']:,.0f} TL (%{row['kullanim_yuzde']:.0f} kullanım). "
            f"Ya harcama azaltılmalı ya da bütçe gerçekçi bir seviyeye çekilmeli.")

    rec = detect_recurring(df)
    subs = rec[rec["kategori"] == "Abonelikler"]
    if len(subs):
        tips.append(
            f"{len(subs)} aktif abonelik yıllık **{subs['yillik_maliyet'].sum():,.0f} TL** "
            f"tutuyor ({', '.join(subs.index)}). Kullanılmayanlar iptal edilebilir.")

    wk = weekend_vs_weekday(df)
    if wk["fark_yuzde"] and wk["fark_yuzde"] > 30:
        tips.append(
            f"Hafta sonu günlük değişken harcama hafta içinden **%{wk['fark_yuzde']:.0f}** "
            f"fazla. Hafta sonu için ayrı bir harcama limiti belirlemek faydalı olabilir.")

    food = category_breakdown(df)
    if "Yeme-İçme" in food.index and "Market" in food.index:
        ratio = food.loc["Yeme-İçme", "toplam"] / food.loc["Market", "toplam"]
        if ratio > 0.8:
            tips.append(
                f"Dışarıda yeme-içme harcaması market harcamasının **{ratio:.1f} katı**. "
                f"Haftada birkaç öğün evde hazırlamak en kolay tasarruf kalemi.")
    return tips
