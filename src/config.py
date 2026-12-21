"""
Proje genelinde kullanılan sabitler ve ayarlar.

Dosya yolları, kategoriler, aylık bütçeler ve grafik ayarları tek bir yerde
tutulur. Bir bütçe ya da kategori değiştiğinde sadece bu dosya güncellenir.
"""
from datetime import date
from pathlib import Path

# ---------------------------------------------------------------------------
# Dosya yolları
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
DB_PATH = DATA_DIR / "expenses.db"
RAW_DATA_PATH = DATA_DIR / "raw" / "expenses.csv"
PROCESSED_DATA_PATH = DATA_DIR / "processed" / "expenses_processed.csv"
REPORTS_DIR = ROOT_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
TABLES_DIR = REPORTS_DIR / "tables"
REPORT_PATH = REPORTS_DIR / "analysis_report.md"

# ---------------------------------------------------------------------------
# Para birimi ve tarih biçimi
# ---------------------------------------------------------------------------
CURRENCY = "₺"
DATE_FORMAT = "%Y-%m-%d"

# ---------------------------------------------------------------------------
# Kategoriler ve varsayılan aylık bütçeler (TL)
# ---------------------------------------------------------------------------
# Kategori adı -> aylık bütçe limiti
DEFAULT_BUDGETS = {
    "Kira": 12000,
    "Market": 4000,
    "Faturalar": 2500,
    "Ulaşım": 2200,
    "Yeme-İçme": 3500,
    "Eğlence": 1500,
    "Abonelikler": 400,
    "Sağlık": 1500,
    "Giyim": 1200,
    "Eğitim": 1000,
    "Diğer": 1000,
}
CATEGORIES = list(DEFAULT_BUDGETS.keys())

# Sabit giderler: gün/hafta analizlerinde davranışı bozmamak için hariç tutulur
FIXED_CATEGORIES = ("Kira", "Faturalar", "Abonelikler")

PAYMENT_METHODS = ["Kredi Kartı", "Banka Kartı", "Nakit", "Havale/EFT"]

# Tasarruf oranı analizinde kullanılan aylık net gelir
MONTHLY_INCOME = 38000

# Bütçe kullanım uyarı eşikleri (oran)
BUDGET_WARNING_RATIO = 0.80   # %80'i geçince "Dikkat"
BUDGET_EXCEEDED_RATIO = 1.00  # %100'ü geçince "Aşıldı"

# ---------------------------------------------------------------------------
# Örnek veri üretim ayarları
# ---------------------------------------------------------------------------
RANDOM_SEED = 42
DEMO_START = date(2025, 12, 1)   # 12 tam ay: Aralık 2025 - Kasım 2026
DEMO_END = date(2026, 11, 30)

# ---------------------------------------------------------------------------
# Analiz ayarları
# ---------------------------------------------------------------------------
IQR_MULTIPLIER = 1.5         # Aykırı harcama tespiti
FORECAST_WINDOW = 3          # Tahminde kullanılan son ay sayısı
WEEKDAY_NAMES = ["Pazartesi", "Salı", "Çarşamba", "Perşembe",
                 "Cuma", "Cumartesi", "Pazar"]
MONTH_NAMES = ["Oca", "Şub", "Mar", "Nis", "May", "Haz",
               "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]

# ---------------------------------------------------------------------------
# Grafik ayarları (renk körlüğüne uygun palet)
# ---------------------------------------------------------------------------
COLOR_PRIMARY = "#257de0"
COLOR_ACCENT = "#f47230"
COLOR_GOOD = "#00b894"
COLOR_WARN = "#f2a600"
COLOR_BAD = "#ec4647"
CATEGORICAL_PALETTE = [
    "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17",
    "#6a4ce2", "#ec4647", "#4fb3d9", "#a0785a", "#8c8c8c",
]
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID_COLOR = "#e6e6e6"
FIGURE_DPI = 150
