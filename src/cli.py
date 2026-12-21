"""
Komut satırı arayüzü (CLI).

Örnekler:
    python main.py add 145.50 Yeme-İçme -d "Öğle yemeği"
    python main.py list --month 2026-11 --category Market
    python main.py summary --month 2026-11
    python main.py budget set Market 4500
    python main.py import banka_ekstresi.csv
    python main.py demo && python main.py report
"""
from __future__ import annotations

import argparse
import calendar
import sys
from datetime import date
from pathlib import Path
from typing import Optional, Sequence

import pandas as pd

from src import analysis, config
from src.database import ExpenseRepository
from src.generate_dataset import generate_expenses
from src.io_utils import export_csv, import_csv
from src.models import Expense, ValidationError

STATUS_ICON = {"Bütçe içinde": "🟢", "Dikkat": "🟡", "Aşıldı": "🔴", "Bütçe yok": "⚪"}


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------
def fmt_tl(value: float) -> str:
    """1234.5 -> '1.234,50 ₺' (Türkçe para biçimi)"""
    text = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{text} {config.CURRENCY}"


def month_range(month: str) -> tuple[date, date]:
    """'2026-11' -> (2026-11-01, 2026-11-30)"""
    try:
        year, mon = (int(p) for p in month.split("-"))
        last = calendar.monthrange(year, mon)[1]
        return date(year, mon, 1), date(year, mon, last)
    except (ValueError, calendar.IllegalMonthError) as exc:
        raise ValidationError(f"Geçersiz ay: '{month}'. Beklenen biçim: YYYY-AA") from exc


def progress_bar(ratio: float, width: int = 20) -> str:
    filled = min(int(round(ratio * width)), width)
    return "█" * filled + "░" * (width - filled)


def print_expenses(expenses: list[Expense]) -> None:
    if not expenses:
        print("Kayıt bulunamadı.")
        return
    print(f"{'ID':>5}  {'Tarih':<10}  {'Tutar':>14}  {'Kategori':<12}  "
          f"{'Ödeme':<12}  Açıklama")
    print("-" * 80)
    for e in expenses:
        print(f"{e.id:>5}  {e.date.isoformat():<10}  {fmt_tl(e.amount):>14}  "
              f"{e.category:<12}  {e.payment_method:<12}  {e.description}")
    print("-" * 80)
    print(f"{len(expenses)} kayıt · Toplam: {fmt_tl(sum(e.amount for e in expenses))}")


# ---------------------------------------------------------------------------
# Komutlar
# ---------------------------------------------------------------------------
def cmd_add(repo: ExpenseRepository, args: argparse.Namespace) -> int:
    expense = Expense(date=args.date or date.today(), amount=args.amount,
                      category=args.category, description=args.description,
                      payment_method=args.payment)
    new_id = repo.add(expense)
    print(f"✅ #{new_id} eklendi: {fmt_tl(expense.amount)} · {expense.category} · "
          f"{expense.date.isoformat()}")

    # Bu ayın kategori bütçesini kontrol et
    start, end = month_range(expense.date.strftime("%Y-%m"))
    spent = sum(e.amount for e in repo.list(start=start, end=end, category=expense.category))
    limit = repo.get_budgets().get(expense.category)
    if limit:
        ratio = spent / limit
        status = analysis.budget_status(ratio)
        print(f"   {STATUS_ICON[status]} {expense.category} bu ay: {fmt_tl(spent)} / "
              f"{fmt_tl(limit)} (%{ratio * 100:.0f}) – {status}")
    return 0


def cmd_list(repo: ExpenseRepository, args: argparse.Namespace) -> int:
    start, end = (month_range(args.month) if args.month else (args.start, args.end))
    expenses = repo.list(start=start, end=end, category=args.category,
                         payment_method=args.payment, min_amount=args.min,
                         max_amount=args.max, search=args.search, limit=args.limit,
                         order_by=args.sort, descending=not args.asc)
    print_expenses(expenses)
    return 0


def cmd_edit(repo: ExpenseRepository, args: argparse.Namespace) -> int:
    updated = repo.update(args.id, date=args.date, amount=args.amount,
                          category=args.category, description=args.description,
                          payment_method=args.payment)
    print(f"✏️  #{args.id} güncellendi:")
    print_expenses([updated])
    return 0


def cmd_delete(repo: ExpenseRepository, args: argparse.Namespace) -> int:
    expense = repo.get(args.id)
    if expense is None:
        print(f"❌ #{args.id} numaralı harcama bulunamadı.")
        return 1
    if not args.yes:
        answer = input(f"#{args.id} ({fmt_tl(expense.amount)} · {expense.description}) "
                       f"silinsin mi? [e/H] ").strip().lower()
        if answer not in ("e", "evet", "y", "yes"):
            print("İptal edildi.")
            return 0
    repo.delete(args.id)
    print(f"🗑️  #{args.id} silindi.")
    return 0


def cmd_summary(repo: ExpenseRepository, args: argparse.Namespace) -> int:
    df = repo.to_dataframe()
    if df.empty:
        print("Henüz harcama yok. 'python main.py add' ile ekleyebilir veya "
              "'python main.py demo' ile örnek veri yükleyebilirsiniz.")
        return 0
    month = args.month or df["date"].max().strftime("%Y-%m")
    budgets = repo.get_budgets()
    bva = analysis.budget_vs_actual(df, budgets, month=month)
    start, end = month_range(month)
    total = bva["gerceklesen"].sum()
    total_budget = bva["butce"].sum()

    print(f"\n📅 {month} Aylık Özet  ({start} – {end})")
    print("=" * 78)
    print(f"{'Kategori':<12}  {'Harcanan':>13}  {'Bütçe':>13}  {'Kullanım':<28}")
    print("-" * 78)
    for cat, row in bva.sort_values("gerceklesen", ascending=False).iterrows():
        ratio = row["gerceklesen"] / row["butce"] if row["butce"] else 0
        print(f"{cat:<12}  {fmt_tl(row['gerceklesen']):>13}  {fmt_tl(row['butce']):>13}  "
              f"{progress_bar(ratio)} %{ratio * 100:>3.0f} {STATUS_ICON[row['durum']]}")
    print("-" * 78)
    print(f"{'TOPLAM':<12}  {fmt_tl(total):>13}  {fmt_tl(total_budget):>13}  "
          f"{progress_bar(total / total_budget)} %{total / total_budget * 100:>3.0f}")
    saving = config.MONTHLY_INCOME - total
    print(f"\n💰 Gelir: {fmt_tl(config.MONTHLY_INCOME)} · Kalan: {fmt_tl(saving)} "
          f"(tasarruf oranı %{saving / config.MONTHLY_INCOME * 100:.1f})")

    exceeded = bva[bva["durum"] == "Aşıldı"]
    if len(exceeded):
        print(f"⚠️  Bütçesi aşılan kategoriler: {', '.join(exceeded.index)}")
    return 0


def cmd_budget(repo: ExpenseRepository, args: argparse.Namespace) -> int:
    if args.budget_cmd == "set":
        repo.set_budget(args.category, args.amount)
        print(f"✅ {args.category} aylık bütçesi {fmt_tl(args.amount)} olarak ayarlandı.")
    budgets = repo.get_budgets()
    print(f"\n{'Kategori':<12}  {'Aylık bütçe':>14}")
    print("-" * 28)
    for cat, limit in budgets.items():
        print(f"{cat:<12}  {fmt_tl(limit):>14}")
    print("-" * 28)
    print(f"{'TOPLAM':<12}  {fmt_tl(sum(budgets.values())):>14}")
    return 0


def cmd_categories(repo: ExpenseRepository, args: argparse.Namespace) -> int:
    print("Kategoriler     :", ", ".join(config.CATEGORIES))
    print("Ödeme yöntemleri:", ", ".join(config.PAYMENT_METHODS))
    return 0


def cmd_import(repo: ExpenseRepository, args: argparse.Namespace) -> int:
    result = import_csv(repo, args.file)
    print(f"📥 {result.imported} kayıt içe aktarıldı, {result.skipped} satır atlandı.")
    for line_no, msg in result.errors[:10]:
        print(f"   satır {line_no}: {msg}")
    if result.skipped > 10:
        print(f"   ... ve {result.skipped - 10} hata daha")
    return 0


def cmd_export(repo: ExpenseRepository, args: argparse.Namespace) -> int:
    filters = {}
    if args.month:
        filters["start"], filters["end"] = month_range(args.month)
    if args.category:
        filters["category"] = args.category
    n = export_csv(repo, args.file, **filters)
    print(f"📤 {n} kayıt '{args.file}' dosyasına yazıldı.")
    return 0


def cmd_demo(repo: ExpenseRepository, args: argparse.Namespace) -> int:
    df = generate_expenses(seed=args.seed)
    config.RAW_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(config.RAW_DATA_PATH, index=False, encoding="utf-8")
    removed = repo.clear()
    for cat, limit in config.DEFAULT_BUDGETS.items():
        repo.set_budget(cat, limit)
    n = repo.add_many(Expense(**row) for row in df.to_dict("records"))
    print(f"🎲 {n} örnek harcama üretildi ve veritabanına yüklendi "
          f"({removed} eski kayıt silindi).")
    print(f"   Ham veri: {config.RAW_DATA_PATH.relative_to(config.ROOT_DIR)}")
    return 0


def cmd_report(repo: ExpenseRepository, args: argparse.Namespace) -> int:
    # Ağır bağımlılıkları (matplotlib) sadece gerektiğinde yükle
    from src.report import write_report
    from src.visualization import create_all_figures

    df = repo.to_dataframe()
    if df.empty:
        print("Rapor için veri yok. Önce 'python main.py demo' çalıştırın.")
        return 1
    budgets = repo.get_budgets()
    processed = analysis.prepare(df)
    config.PROCESSED_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    processed.assign(month=processed["month"].astype(str)).to_csv(
        config.PROCESSED_DATA_PATH, index=False, encoding="utf-8")
    print("📊 Grafikler oluşturuluyor...")
    paths = create_all_figures(df, budgets)
    print(f"   {len(paths)} grafik -> reports/figures/")
    print("📝 Rapor yazılıyor...")
    write_report(df, budgets)
    print("   reports/analysis_report.md + reports/tables/*.csv")
    print_console_summary(df, budgets)
    return 0


def print_console_summary(df: pd.DataFrame, budgets: dict[str, float]) -> None:
    kpi = analysis.summary_statistics(df)
    fc = analysis.forecast_next_month(df)
    print("\n" + "=" * 60)
    print(" KİŞİSEL HARCAMA ÖZETİ")
    print("=" * 60)
    print(f" Dönem               : {kpi['baslangic']} – {kpi['bitis']}")
    print(f" İşlem sayısı        : {kpi['islem_sayisi']}")
    print(f" Toplam harcama      : {fmt_tl(kpi['toplam_harcama'])}")
    print(f" Aylık ortalama      : {fmt_tl(kpi['aylik_ortalama'])}")
    print(f" Tasarruf oranı      : %{kpi['tasarruf_orani']}")
    print(f" En büyük kategori   : {kpi['en_buyuk_kategori']}")
    print(f" {fc['ay'] + ' tahmini':<20}: {fmt_tl(fc['tahmin'])}")
    print("=" * 60 + "\n")


# ---------------------------------------------------------------------------
# Argüman ayrıştırıcı
# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="expense-tracker",
        description="💸 Kişisel Harcama Takipçisi – harcamalarını kaydet, bütçeni izle, analiz et.")
    parser.add_argument("--db", default=str(config.DB_PATH),
                        help="SQLite veritabanı yolu (varsayılan: data/expenses.db)")
    sub = parser.add_subparsers(dest="command", required=True, metavar="KOMUT")

    p = sub.add_parser("add", help="Yeni harcama ekle")
    p.add_argument("amount", help="Tutar (ör. 145.50 veya 1.250,75)")
    p.add_argument("category", choices=config.CATEGORIES, metavar="kategori")
    p.add_argument("-d", "--description", default="", help="Açıklama")
    p.add_argument("--date", help="Tarih YYYY-AA-GG (varsayılan: bugün)")
    p.add_argument("-p", "--payment", default="Banka Kartı", choices=config.PAYMENT_METHODS)
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("list", help="Harcamaları listele / filtrele")
    p.add_argument("--month", help="Ay (YYYY-AA)")
    p.add_argument("--start", help="Başlangıç tarihi")
    p.add_argument("--end", help="Bitiş tarihi")
    p.add_argument("-c", "--category", choices=config.CATEGORIES)
    p.add_argument("-p", "--payment", choices=config.PAYMENT_METHODS)
    p.add_argument("--min", type=float, help="En az tutar")
    p.add_argument("--max", type=float, help="En çok tutar")
    p.add_argument("-s", "--search", help="Açıklamada ara")
    p.add_argument("-n", "--limit", type=int, default=20, help="Gösterilecek kayıt (varsayılan 20)")
    p.add_argument("--sort", default="date", choices=["date", "amount", "category", "id"])
    p.add_argument("--asc", action="store_true", help="Artan sırala")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("edit", help="Harcamayı düzenle")
    p.add_argument("id", type=int)
    p.add_argument("--amount")
    p.add_argument("--category", choices=config.CATEGORIES)
    p.add_argument("-d", "--description")
    p.add_argument("--date")
    p.add_argument("-p", "--payment", choices=config.PAYMENT_METHODS)
    p.set_defaults(func=cmd_edit)

    p = sub.add_parser("delete", help="Harcamayı sil")
    p.add_argument("id", type=int)
    p.add_argument("-y", "--yes", action="store_true", help="Onay sormadan sil")
    p.set_defaults(func=cmd_delete)

    p = sub.add_parser("summary", help="Aylık özet ve bütçe durumu")
    p.add_argument("--month", help="Ay (YYYY-AA, varsayılan: son kayıtlı ay)")
    p.set_defaults(func=cmd_summary)

    p = sub.add_parser("budget", help="Bütçeleri göster / ayarla")
    bsub = p.add_subparsers(dest="budget_cmd")
    bsub.add_parser("show", help="Bütçeleri göster")
    bs = bsub.add_parser("set", help="Kategori bütçesi ayarla")
    bs.add_argument("category", choices=config.CATEGORIES, metavar="kategori")
    bs.add_argument("amount", type=float)
    p.set_defaults(func=cmd_budget)

    p = sub.add_parser("categories", help="Kategorileri ve ödeme yöntemlerini listele")
    p.set_defaults(func=cmd_categories)

    p = sub.add_parser("import", help="CSV'den harcama içe aktar")
    p.add_argument("file", type=Path)
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("export", help="Harcamaları CSV'ye aktar")
    p.add_argument("file", type=Path)
    p.add_argument("--month")
    p.add_argument("-c", "--category", choices=config.CATEGORIES)
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("demo", help="12 aylık örnek veri üret ve yükle (mevcut kayıtları siler)")
    p.add_argument("--seed", type=int, default=config.RANDOM_SEED)
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("report", help="Grafikleri ve analiz raporunu üret")
    p.set_defaults(func=cmd_report)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        with ExpenseRepository(args.db) as repo:
            return args.func(repo, args)
    except (ValidationError, KeyError) as exc:
        print(f"❌ Hata: {exc.args[0] if exc.args else exc}", file=sys.stderr)
        return 2
