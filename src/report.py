"""
Analiz tablolarını CSV'ye aktarır ve bulguları içeren Markdown raporu yazar.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src import analysis, config


def _md_table(df: pd.DataFrame, index: bool = True, floatfmt: str = ",.2f") -> str:
    """tabulate bağımlılığı olmadan DataFrame -> Markdown tablo."""
    data = df.reset_index() if index else df.copy()
    header = "| " + " | ".join(str(c) for c in data.columns) + " |"
    sep = "| " + " | ".join("---" for _ in data.columns) + " |"
    lines = [header, sep]
    for row in data.itertuples(index=False):
        cells = []
        for v in row:
            if isinstance(v, float):
                cells.append("" if pd.isna(v) else format(v, floatfmt))
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def export_tables(df: pd.DataFrame, budgets: dict[str, float],
                  out_dir: Path = config.TABLES_DIR) -> dict[str, pd.DataFrame]:
    """Analiz tablolarını CSV olarak kaydeder ve sözlük olarak döndürür."""
    tables = {
        "aylik_ozet": analysis.monthly_totals(df),
        "kategori_ozeti": analysis.category_breakdown(df),
        "butce_karsilastirma": analysis.budget_vs_actual(df, budgets),
        "butce_asim_aylari": analysis.budget_breach_months(df, budgets),
        "kategori_ay_matrisi": analysis.category_month_matrix(df),
        "gunlere_gore": analysis.weekday_analysis(df),
        "odeme_yontemleri": analysis.payment_method_analysis(df),
        "duzenli_odemeler": analysis.detect_recurring(df),
        "aykiri_harcamalar": analysis.detect_outliers(df),
        "en_buyuk_10_harcama": analysis.top_expenses(df, 10),
        "kategori_trendleri": analysis.category_trends(df),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(out_dir / f"{name}.csv", encoding="utf-8")
    return tables


def build_report(df: pd.DataFrame, budgets: dict[str, float]) -> str:
    """Markdown rapor metnini üretir."""
    kpi = analysis.summary_statistics(df)
    monthly = analysis.monthly_totals(df)
    cats = analysis.category_breakdown(df)
    bva = analysis.budget_vs_actual(df, budgets)
    breach = analysis.budget_breach_months(df, budgets)
    wk = analysis.weekend_vs_weekday(df)
    rec = analysis.detect_recurring(df)
    outliers = analysis.detect_outliers(df)
    fc = analysis.forecast_next_month(df)
    trends = analysis.category_trends(df)
    tips = analysis.savings_suggestions(df, budgets)

    lines = [
        "# 💸 Kişisel Harcama Analiz Raporu",
        "",
        f"> Bu rapor `python main.py report` komutuyla otomatik üretilmiştir. "
        f"Dönem: **{kpi['baslangic']} – {kpi['bitis']}**",
        "",
        "## 1. Genel Özet",
        "",
        "| Metrik | Değer |",
        "| --- | --- |",
        f"| İşlem sayısı | {kpi['islem_sayisi']} |",
        f"| Toplam harcama | {kpi['toplam_harcama']:,.2f} ₺ |",
        f"| Aylık ortalama | {kpi['aylik_ortalama']:,.2f} ₺ |",
        f"| Günlük ortalama | {kpi['gunluk_ortalama']:,.2f} ₺ |",
        f"| Ortalama / medyan işlem | {kpi['ortalama_islem']:,.2f} ₺ / {kpi['medyan_islem']:,.2f} ₺ |",
        f"| En yüksek ay | {kpi['en_yuksek_ay']} ({kpi['en_yuksek_ay_tutar']:,.2f} ₺) |",
        f"| En düşük ay | {kpi['en_dusuk_ay']} ({kpi['en_dusuk_ay_tutar']:,.2f} ₺) |",
        f"| Aylık gelir (varsayım) | {kpi['aylik_gelir']:,.0f} ₺ |",
        f"| Ortalama tasarruf oranı | %{kpi['tasarruf_orani']} |",
        "",
        "## 2. Aylık Trend",
        "",
        _md_table(monthly),
        "",
        f"Harcamalar ayda ortalama **{fc['aylik_egim']:,.0f} ₺** artış eğiliminde. "
        f"Tasarruf oranının en düşük olduğu ay **{monthly['tasarruf_orani'].idxmin()}** "
        f"(%{monthly['tasarruf_orani'].min()}).",
        "",
        "## 3. Kategori Dağılımı",
        "",
        _md_table(cats),
        "",
        "## 4. Bütçe Karşılaştırması (aylık ortalama)",
        "",
        _md_table(bva),
        "",
        "### Bütçenin aşıldığı ay sayısı",
        "",
        _md_table(breach),
        "",
        "## 5. Harcama Alışkanlıkları",
        "",
        f"- Sabit giderler hariç **hafta içi** günlük ortalama: {wk['hafta_ici_gunluk']:,.2f} ₺",
        f"- Sabit giderler hariç **hafta sonu** günlük ortalama: {wk['hafta_sonu_gunluk']:,.2f} ₺ "
        f"(%{wk['fark_yuzde']} fazla)",
        "",
        _md_table(analysis.weekday_analysis(df)),
        "",
        "### Ödeme yöntemleri",
        "",
        _md_table(analysis.payment_method_analysis(df)),
        "",
        "## 6. Düzenli Ödemeler",
        "",
        f"Her ay aynı tutarda tekrarlanan **{len(rec)}** ödeme tespit edildi; "
        f"yıllık toplam maliyetleri **{rec['yillik_maliyet'].sum():,.2f} ₺**.",
        "",
        _md_table(rec),
        "",
        "## 7. Aykırı (Olağandışı) Harcamalar",
        "",
        f"Kategori içi IQR yöntemiyle (Q3 + {config.IQR_MULTIPLIER} × IQR) "
        f"**{len(outliers)}** olağandışı harcama bulundu. İlk 10:",
        "",
        _md_table(outliers.head(10), index=False),
        "",
        "## 8. Kategori Trendleri (ilk 3 ay vs son 3 ay)",
        "",
        _md_table(trends),
        "",
        "## 9. Gelecek Ay Tahmini",
        "",
        "| Yöntem | Tahmin |",
        "| --- | --- |",
        f"| Son {config.FORECAST_WINDOW} ayın hareketli ortalaması | {fc['hareketli_ortalama']:,.2f} ₺ |",
        f"| Doğrusal trend | {fc['dogrusal_trend']:,.2f} ₺ |",
        f"| **{fc['ay']} tahmini (ortalama)** | **{fc['tahmin']:,.2f} ₺** |",
        "",
        "## 10. Tasarruf Önerileri",
        "",
        *[f"{i}. {tip}" for i, tip in enumerate(tips, start=1)],
        "",
        "## 11. En Büyük 10 Harcama (sabit giderler hariç)",
        "",
        _md_table(analysis.top_expenses(df, 10)),
        "",
    ]
    return "\n".join(lines)


def write_report(df: pd.DataFrame, budgets: dict[str, float],
                 path: Path = config.REPORT_PATH) -> Path:
    export_tables(df, budgets)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_report(df, budgets), encoding="utf-8")
    return path
