"""
Grafikler ve tek sayfalık dashboard.

Her grafik fonksiyonu kendisine verilen bir matplotlib `Axes`'e çizer.
Böylece aynı fonksiyon hem tekil PNG için hem de dashboard'daki bir panel
için kullanılır.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Ekransız ortamlarda (CI, sunucu) da çalışsın

import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

from src import analysis, config  # noqa: E402

CAT_COLORS = dict(zip(config.CATEGORIES, config.CATEGORICAL_PALETTE))


def _style() -> None:
    sns.set_theme(style="whitegrid")
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": config.GRID_COLOR,
        "axes.labelcolor": config.TEXT_SECONDARY,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlecolor": config.TEXT_PRIMARY,
        "axes.titlelocation": "left",
        "xtick.color": config.TEXT_SECONDARY,
        "ytick.color": config.TEXT_SECONDARY,
        "grid.color": config.GRID_COLOR,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })


def _num(x: float) -> str:
    """Türkçe binlik ayırıcı: 13520.8 -> '13.521'"""
    return f"{x:,.0f}".replace(",", ".")


def _tl(x, _pos=None) -> str:
    """Eksen etiketi: 12500 -> '12,5K ₺'"""
    if abs(x) >= 1000:
        return f"{x / 1000:,.1f}K ₺".replace(".", ",")
    return f"{x:,.0f} ₺"


# ---------------------------------------------------------------------------
# Tekil grafikler
# ---------------------------------------------------------------------------
def plot_monthly_trend(df: pd.DataFrame, ax: plt.Axes) -> None:
    """Aylık toplam harcama (bar) + 3 aylık hareketli ortalama + gelir çizgisi."""
    m = analysis.monthly_totals(df)
    x = np.arange(len(m))
    bars = ax.bar(x, m["toplam"], color=config.COLOR_PRIMARY, width=0.65, label="Aylık harcama")
    ax.plot(x, m["hareketli_ort_3"], color=config.COLOR_ACCENT, lw=2.2, marker="o",
            ms=4, label="3 aylık hareketli ort.")
    ax.axhline(config.MONTHLY_INCOME, color=config.COLOR_GOOD, ls="--", lw=1.5,
               label=f"Aylık gelir ({_tl(config.MONTHLY_INCOME)})")
    for b, v in zip(bars, m["toplam"]):
        ax.text(b.get_x() + b.get_width() / 2, v + 300, f"{v / 1000:.1f}K",
                ha="center", va="bottom", fontsize=8, color=config.TEXT_SECONDARY)
    ax.set_xticks(x, m.index, rotation=0, fontsize=9)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_tl))
    ax.set_ylim(0, config.MONTHLY_INCOME * 1.28)
    ax.set_title("Aylık Harcama Trendi")
    ax.legend(loc="upper left", fontsize=8, frameon=False, ncol=3)


def plot_category_donut(df: pd.DataFrame, ax: plt.Axes) -> None:
    """Kategorilerin toplam harcamadaki payı (donut)."""
    cb = analysis.category_breakdown(df)
    # Küçük dilimleri "Diğer kalemler" altında topla
    main = cb[cb["pay_yuzde"] >= 4]
    rest = cb[cb["pay_yuzde"] < 4]
    values = list(main["toplam"]) + ([rest["toplam"].sum()] if len(rest) else [])
    labels = list(main.index) + (["Küçük kalemler"] if len(rest) else [])
    colors = [CAT_COLORS.get(lbl, "#bdbdbd") for lbl in labels]
    wedges, *_ = ax.pie(values, colors=colors, startangle=90, counterclock=False,
                        wedgeprops={"width": 0.38, "edgecolor": "white", "linewidth": 2})
    total = sum(values)
    ax.text(0, 0.08, _tl(total), ha="center", va="center", fontsize=14, weight="bold",
            color=config.TEXT_PRIMARY)
    ax.text(0, -0.14, "toplam harcama", ha="center", va="center", fontsize=9,
            color=config.TEXT_SECONDARY)
    ax.legend(wedges, [f"{lbl}  %{v / total * 100:.1f}" for lbl, v in zip(labels, values)],
              loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8.5, frameon=False)
    ax.set_title("Kategori Dağılımı")
    ax.set_aspect("equal")


def plot_budget_vs_actual(df: pd.DataFrame, budgets: dict[str, float], ax: plt.Axes) -> None:
    """Kategori bazında aylık ortalama harcamanın bütçeye oranı."""
    bva = analysis.budget_vs_actual(df, budgets).sort_values("kullanim_yuzde")
    status_colors = {"Bütçe içinde": config.COLOR_GOOD, "Dikkat": config.COLOR_WARN,
                     "Aşıldı": config.COLOR_BAD, "Bütçe yok": "#bdbdbd"}
    colors = [status_colors[s] for s in bva["durum"]]
    y = np.arange(len(bva))
    ax.barh(y, bva["kullanim_yuzde"], color=colors, height=0.65)
    ax.axvline(100, color=config.TEXT_PRIMARY, lw=1.2, ls="--")
    for yi, (pct, act, bud) in enumerate(zip(bva["kullanim_yuzde"], bva["gerceklesen"],
                                             bva["butce"])):
        ax.text(pct + 1.5, yi, f"%{pct:.0f}  ({_num(act)} / {_num(bud)} ₺)", va="center",
                fontsize=8, color=config.TEXT_SECONDARY, zorder=5,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6})
    ax.set_yticks(y, bva.index, fontsize=9)
    ax.set_xlim(0, max(150, bva["kullanim_yuzde"].max()) + 75)
    ax.xaxis.set_major_formatter(mticker.PercentFormatter())
    ax.set_xlabel("Aylık ortalama harcama / aylık bütçe")
    ax.set_title("Bütçe Kullanımı")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for k, c in status_colors.items()
               if k != "Bütçe yok"]
    ax.legend(handles, ["Bütçe içinde (<%80)", "Dikkat (%80-100)", "Aşıldı (>%100)"],
              loc="lower right", fontsize=7.5, framealpha=1)


def plot_category_heatmap(df: pd.DataFrame, ax: plt.Axes) -> None:
    """Kategori x ay harcama ısı haritası (kira hariç, ölçeği bozmasın diye)."""
    matrix = analysis.category_month_matrix(df).drop(index="Kira", errors="ignore")
    sns.heatmap(matrix / 1000, ax=ax, cmap="Blues", annot=True, fmt=".1f",
                annot_kws={"fontsize": 7.5}, linewidths=0.5, linecolor="white",
                cbar_kws={"label": "Bin ₺", "shrink": 0.8})
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.tick_params(axis="x", rotation=0, labelsize=8.5)
    ax.tick_params(axis="y", rotation=0, labelsize=9)
    ax.set_title("Kategori × Ay Harcama Haritası (bin ₺, kira hariç)")


def plot_weekday(df: pd.DataFrame, ax: plt.Axes) -> None:
    """Haftanın günlerine göre ortalama günlük değişken harcama."""
    wd = analysis.weekday_analysis(df)
    colors = [config.COLOR_ACCENT if i >= 5 else config.COLOR_PRIMARY for i in range(7)]
    bars = ax.bar(wd.index, wd["gunluk_ortalama"], color=colors, width=0.65)
    ax.bar_label(bars, labels=[_num(v) for v in wd["gunluk_ortalama"]], fontsize=8,
                 color=config.TEXT_SECONDARY, padding=2)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_tl))
    ax.tick_params(axis="x", labelsize=8.5)
    ax.set_title("Günlere Göre Ortalama Değişken Harcama")
    ax.set_ylabel("Günlük ort. (sabit gider hariç)", fontsize=9)


def plot_payment_methods(df: pd.DataFrame, ax: plt.Axes) -> None:
    """Ödeme yöntemlerine göre işlem sayısı ve tutar payı."""
    pm = analysis.payment_method_analysis(df).sort_values("toplam")
    y = np.arange(len(pm))
    bars = ax.barh(y, pm["toplam"], color=config.CATEGORICAL_PALETTE[:len(pm)][::-1],
                   height=0.6)
    for b, (total, cnt, pct) in zip(bars, pm[["toplam", "islem", "pay_yuzde"]].values):
        ax.text(b.get_width() + pm["toplam"].max() * 0.01, b.get_y() + b.get_height() / 2,
                f"%{pct:.0f} · {int(cnt)} işlem", va="center", fontsize=8.5,
                color=config.TEXT_SECONDARY)
    ax.set_yticks(y, pm.index)
    ax.set_xlim(0, pm["toplam"].max() * 1.45)
    ax.xaxis.set_major_locator(mticker.MaxNLocator(3))
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(_tl))
    ax.set_title("Ödeme Yöntemleri")


def plot_cumulative_month(df: pd.DataFrame, budgets: dict[str, float], ax: plt.Axes,
                          month: str | None = None) -> None:
    """Seçilen ayda (varsayılan: son ay) kümülatif harcama vs. toplam bütçe."""
    d = analysis.prepare(df)
    period = pd.Period(month, freq="M") if month else d["month"].max()
    md = d[d["month"] == period]
    daily = md.groupby("day_of_month")["amount"].sum().reindex(
        range(1, period.days_in_month + 1), fill_value=0).cumsum()
    total_budget = sum(budgets.values())
    ideal = np.linspace(total_budget / period.days_in_month, total_budget,
                        period.days_in_month)
    ax.fill_between(daily.index, daily.values, color=config.COLOR_PRIMARY, alpha=0.15)
    ax.plot(daily.index, daily.values, color=config.COLOR_PRIMARY, lw=2.2,
            label="Kümülatif harcama")
    ax.plot(daily.index, ideal, color=config.TEXT_SECONDARY, ls="--", lw=1.3,
            label="Bütçeye göre ideal tempo")
    ax.axhline(total_budget, color=config.COLOR_BAD, lw=1.2, ls=":",
               label=f"Toplam bütçe ({_tl(total_budget)})")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_tl))
    ax.set_xlim(1, period.days_in_month)
    ax.set_xlabel("Ayın günü")
    ax.set_title(f"{analysis.month_label(period)} – Ay İçi Harcama Temposu")
    ax.legend(fontsize=8, loc="upper left")


def plot_top_descriptions(df: pd.DataFrame, ax: plt.Axes, n: int = 10) -> None:
    """Toplam tutara göre en çok para harcanan 10 kalem (kira hariç)."""
    d = df[df["category"] != "Kira"]
    top = d.groupby("description")["amount"].sum().nlargest(n).sort_values()
    cats = d.groupby("description")["category"].first().reindex(top.index)
    ax.barh(top.index, top.values, color=[CAT_COLORS.get(c, "#bdbdbd") for c in cats],
            height=0.65)
    for i, v in enumerate(top.values):
        ax.text(v + top.max() * 0.01, i, f"{_num(v)} ₺", va="center", fontsize=8,
                color=config.TEXT_SECONDARY)
    ax.set_xlim(0, top.max() * 1.2)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(_tl))
    ax.tick_params(axis="y", labelsize=8.5)
    ax.set_title(f"En Çok Harcanan {n} Kalem (kira hariç)")


def plot_amount_distribution(df: pd.DataFrame, ax: plt.Axes) -> None:
    """İşlem tutarlarının dağılımı (log ölçek, kira hariç)."""
    d = df[df["category"] != "Kira"]
    sns.histplot(d["amount"], bins=40, log_scale=True, ax=ax, color=config.COLOR_PRIMARY,
                 edgecolor="white", kde=True, line_kws={"color": config.COLOR_ACCENT})
    med = d["amount"].median()
    ax.axvline(med, color=config.COLOR_ACCENT, ls="--", lw=1.5)
    ax.text(med * 1.08, ax.get_ylim()[1] * 0.9, f"Medyan: {_num(med)} ₺", fontsize=9,
            color=config.COLOR_ACCENT)
    ax.set_xlabel("İşlem tutarı (₺, log ölçek)")
    ax.set_ylabel("İşlem sayısı")
    ax.set_title("İşlem Tutarı Dağılımı")


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
def _kpi(ax: plt.Axes, title: str, value: str, sub: str, color: str) -> None:
    ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax.transAxes, color="#f6f8fb",
                               zorder=0))
    ax.add_patch(plt.Rectangle((0, 0), 0.025, 1, transform=ax.transAxes, color=color))
    ax.text(0.08, 0.72, title, fontsize=10, color=config.TEXT_SECONDARY, transform=ax.transAxes)
    ax.text(0.08, 0.36, value, fontsize=19, weight="bold", color=config.TEXT_PRIMARY,
            transform=ax.transAxes)
    ax.text(0.08, 0.12, sub, fontsize=8.5, color=config.TEXT_SECONDARY, transform=ax.transAxes)


def create_dashboard(df: pd.DataFrame, budgets: dict[str, float], path: Path) -> Path:
    kpi = analysis.summary_statistics(df)
    fc = analysis.forecast_next_month(df)
    bva = analysis.budget_vs_actual(df, budgets)
    n_exceeded = int((bva["durum"] == "Aşıldı").sum())

    fig = plt.figure(figsize=(18, 13.5))
    gs = fig.add_gridspec(4, 4, height_ratios=[0.38, 1, 1, 1], hspace=0.42, wspace=0.35,
                          top=0.90, left=0.07, right=0.97)
    fig.suptitle("Kişisel Harcama Dashboard'u", x=0.07, y=0.965, ha="left",
                 fontsize=22, weight="bold", color=config.TEXT_PRIMARY)
    fig.text(0.07, 0.935, f"{kpi['baslangic']} – {kpi['bitis']}  ·  {kpi['islem_sayisi']} işlem"
             f"  ·  {kpi['ay_sayisi']} ay", fontsize=11, color=config.TEXT_SECONDARY)

    _kpi(fig.add_subplot(gs[0, 0]), "Toplam harcama", _tl(kpi["toplam_harcama"]),
         f"{kpi['ay_sayisi']} ayda", config.COLOR_PRIMARY)
    _kpi(fig.add_subplot(gs[0, 1]), "Aylık ortalama", _tl(kpi["aylik_ortalama"]),
         f"Günlük ~{_num(kpi['gunluk_ortalama'])} ₺", config.COLOR_ACCENT)
    _kpi(fig.add_subplot(gs[0, 2]), "Tasarruf oranı", f"%{kpi['tasarruf_orani']}",
         f"Gelir: {_tl(kpi['aylik_gelir'])} / ay", config.COLOR_GOOD)
    _kpi(fig.add_subplot(gs[0, 3]), f"{fc['ay']} tahmini", _tl(fc["tahmin"]),
         f"{n_exceeded} kategoride bütçe aşımı", config.COLOR_BAD)

    plot_monthly_trend(df, fig.add_subplot(gs[1, :2]))
    plot_category_donut(df, fig.add_subplot(gs[1, 2:]))
    plot_budget_vs_actual(df, budgets, fig.add_subplot(gs[2, :2]))
    plot_weekday(df, fig.add_subplot(gs[2, 2:]))
    plot_category_heatmap(df, fig.add_subplot(gs[3, :3]))
    plot_payment_methods(df, fig.add_subplot(gs[3, 3]))

    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def create_all_figures(df: pd.DataFrame, budgets: dict[str, float],
                       out_dir: Path = config.FIGURES_DIR) -> list[Path]:
    """Tüm grafikleri ayrı PNG dosyaları olarak ve dashboard olarak kaydeder."""
    _style()
    out_dir.mkdir(parents=True, exist_ok=True)
    specs = [
        ("01_aylik_trend.png", (11, 5.5), lambda ax: plot_monthly_trend(df, ax)),
        ("02_kategori_dagilimi.png", (9, 6), lambda ax: plot_category_donut(df, ax)),
        ("03_butce_kullanimi.png", (11, 6), lambda ax: plot_budget_vs_actual(df, budgets, ax)),
        ("04_kategori_ay_isi_haritasi.png", (13, 6.5), lambda ax: plot_category_heatmap(df, ax)),
        ("05_gunlere_gore_harcama.png", (10, 5.5), lambda ax: plot_weekday(df, ax)),
        ("06_odeme_yontemleri.png", (10, 5), lambda ax: plot_payment_methods(df, ax)),
        ("07_ay_ici_tempo.png", (10, 5.5), lambda ax: plot_cumulative_month(df, budgets, ax)),
        ("08_en_cok_harcanan_kalemler.png", (10, 6),
         lambda ax: plot_top_descriptions(df, ax)),
        ("09_islem_tutari_dagilimi.png", (10, 5.5), lambda ax: plot_amount_distribution(df, ax)),
    ]
    paths = [create_dashboard(df, budgets, out_dir / "00_dashboard.png")]
    for name, size, draw in specs:
        fig, ax = plt.subplots(figsize=size)
        draw(ax)
        fig.tight_layout()
        path = out_dir / name
        fig.savefig(path, dpi=config.FIGURE_DPI, facecolor="white")
        plt.close(fig)
        paths.append(path)
    return paths
