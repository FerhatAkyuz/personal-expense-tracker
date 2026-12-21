"""
Gerçekçi örnek harcama verisi üretimi.

İstanbul'da yaşayan, ilk işinde çalışan genç bir profesyonelin 12 aylık
harcamaları simüle edilir. Veri sentetiktir ama gerçek hayattaki örüntüleri
taşır:

- Sabit giderler (kira, faturalar, abonelikler) her ay belirli günlerde gelir.
- Market alışverişi haftada 1-3 kez yapılır, hafta sonu daha olasıdır.
- Yeme-içme ve eğlence hafta sonu ve maaş gününden sonra artar.
- Faturalar kışın (doğalgaz) yükselir; giyim harcaması sezon geçişlerinde artar.
- Kira Ocak ayından itibaren yıllık artışla yükselir.
- Birkaç büyük, tek seferlik harcama (telefon tamiri, kurs, bayram alışverişi) vardır.
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from src import config

# Kategorilere göre örnek açıklamalar
MARKET_STORES = ["Migros", "A101", "BİM", "Şok", "CarrefourSA", "Pazar alışverişi"]
FOOD_PLACES = ["Kahve", "Öğle yemeği", "Döner", "Pizza siparişi", "Burger",
               "Akşam yemeği - arkadaşlar", "Simit & çay", "Yemeksepeti siparişi"]
TRANSPORT = ["İstanbulkart dolum", "Taksi", "Martı scooter", "Dolmuş", "Otobüs bileti"]
FUN = ["Sinema", "Konser bileti", "Bowling", "Steam oyun", "Kitap", "Müze girişi",
       "Halı saha", "Tiyatro"]
HEALTH = ["Eczane", "Diş kontrolü", "Vitamin", "Göz muayenesi"]
CLOTHING = ["Tişört", "Mont", "Ayakkabı", "Pantolon", "Kazak", "Spor kıyafeti"]
EDUCATION = ["Udemy kursu", "Kitap (teknik)", "İngilizce kursu taksiti", "Sertifika sınavı"]
OTHER = ["Hediye", "Kırtasiye", "Ev eşyası", "Kuaför", "Bağış", "Telefon tamiri"]

SUBSCRIPTIONS = [  # (açıklama, gün, tutar)
    ("Netflix", 5, 149.99),
    ("Spotify", 12, 99.99),
    ("iCloud 200GB", 18, 39.99),
]
GYM_FEE = 1200  # Spor salonu üyeliği "Sağlık" kategorisinde tutulur


def _payment(rng: np.random.Generator, category: str) -> str:
    if category == "Kira":
        return "Havale/EFT"
    if category in ("Faturalar", "Abonelikler"):
        return "Kredi Kartı"
    if category == "Ulaşım":
        return str(rng.choice(["Banka Kartı", "Nakit", "Kredi Kartı"], p=[0.5, 0.3, 0.2]))
    return str(rng.choice(["Kredi Kartı", "Banka Kartı", "Nakit"], p=[0.5, 0.35, 0.15]))


def _month_starts(start: date, end: date) -> list[date]:
    months, current = [], date(start.year, start.month, 1)
    while current <= end:
        months.append(current)
        current = date(current.year + (current.month == 12), current.month % 12 + 1, 1)
    return months


def generate_expenses(start: date = config.DEMO_START, end: date = config.DEMO_END,
                      seed: int = config.RANDOM_SEED) -> pd.DataFrame:
    """Verilen tarih aralığı için gerçekçi harcama kayıtları üretir."""
    rng = np.random.default_rng(seed)
    rows: list[dict] = []

    def add(day: date, amount: float, category: str, description: str) -> None:
        if start <= day <= end:
            rows.append({
                "date": day.isoformat(),
                "amount": round(float(amount), 2),
                "category": category,
                "description": description,
                "payment_method": _payment(rng, category),
            })

    # ---------------------------------------------------------------- sabit giderler
    for m in _month_starts(start, end):
        winter = m.month in (12, 1, 2)
        cold = m.month in (3, 11)
        # Kira: Ocak 2026'dan itibaren %25 artış
        rent = 11000 if m < date(2026, 1, 1) else 13750
        add(m + timedelta(days=0), rent, "Kira", "Aylık kira")

        gas = rng.normal(1400, 150) if winter else rng.normal(750, 80) if cold else rng.normal(250, 40)
        add(m + timedelta(days=9), max(gas, 120), "Faturalar", "Doğalgaz faturası")
        elec = rng.normal(620, 60) * (1.25 if m.month in (7, 8) else 1.0)
        add(m + timedelta(days=11), elec, "Faturalar", "Elektrik faturası")
        add(m + timedelta(days=14), rng.normal(230, 25), "Faturalar", "Su faturası")
        add(m + timedelta(days=19), 399.90, "Faturalar", "İnternet faturası")
        add(m + timedelta(days=21), 349.00, "Faturalar", "Telefon faturası")

        for desc, day, amount in SUBSCRIPTIONS:
            add(m + timedelta(days=day - 1), amount, "Abonelikler", desc)
        add(m, GYM_FEE, "Sağlık", "Spor salonu üyeliği")
        # YouTube Premium Mart 2026'da başlıyor
        if m >= date(2026, 3, 1):
            add(m + timedelta(days=24), 79.99, "Abonelikler", "YouTube Premium")

    # ---------------------------------------------------------------- günlük harcamalar
    day = start
    while day <= end:
        weekend = day.weekday() >= 5
        payday_boost = 1.25 if 15 <= day.day <= 20 else 1.0  # maaş 15'inde yatar

        # Market: hafta içi %22, hafta sonu %45 olasılık
        if rng.random() < (0.45 if weekend else 0.22):
            store = str(rng.choice(MARKET_STORES))
            amount = rng.lognormal(np.log(520 if weekend else 260), 0.45)
            add(day, amount, "Market", store)

        # Ulaşım: hafta içi neredeyse her gün küçük tutar, haftalık kart dolumu
        if day.weekday() == 0:
            add(day, 400, "Ulaşım", "İstanbulkart dolum")
        if rng.random() < (0.12 if weekend else 0.07):
            desc = str(rng.choice(["Taksi", "Martı scooter", "Dolmuş"], p=[0.5, 0.3, 0.2]))
            base = {"Taksi": 260, "Martı scooter": 75, "Dolmuş": 40}[desc]
            add(day, rng.lognormal(np.log(base), 0.35), "Ulaşım", desc)

        # Yeme-içme
        p_food = (0.55 if weekend else 0.35) * payday_boost
        if rng.random() < p_food:
            desc = str(rng.choice(FOOD_PLACES))
            base = 650 if "arkadaşlar" in desc else 140 if desc in ("Kahve", "Simit & çay") else 320
            add(day, rng.lognormal(np.log(base), 0.35), "Yeme-İçme", desc)

        # Eğlence
        if rng.random() < (0.16 if weekend else 0.04) * payday_boost:
            add(day, rng.lognormal(np.log(380), 0.5), "Eğlence", str(rng.choice(FUN)))

        # Sağlık (spor salonu dışı)
        if rng.random() < 0.035:
            add(day, rng.lognormal(np.log(260), 0.6), "Sağlık", str(rng.choice(HEALTH)))

        # Giyim: sezon geçişlerinde (Mart-Nisan, Eylül-Ekim) ve kasım indirimlerinde daha olası
        p_cloth = 0.06 if day.month in (3, 4, 9, 10, 11) else 0.02
        if rng.random() < p_cloth:
            add(day, rng.lognormal(np.log(700), 0.5), "Giyim", str(rng.choice(CLOTHING)))

        # Eğitim
        if rng.random() < 0.025:
            add(day, rng.lognormal(np.log(450), 0.5), "Eğitim", str(rng.choice(EDUCATION)))

        # Diğer
        if rng.random() < 0.05:
            add(day, rng.lognormal(np.log(300), 0.7), "Diğer", str(rng.choice(OTHER)))

        day += timedelta(days=1)

    # ---------------------------------------------------------------- tek seferlik büyük harcamalar
    add(date(2026, 2, 14), 1850, "Diğer", "Sevgililer günü hediyesi")
    add(date(2026, 3, 18), 2400, "Giyim", "Bayram alışverişi")
    add(date(2026, 5, 8), 3200, "Diğer", "Telefon ekran değişimi")
    add(date(2026, 7, 20), 5800, "Eğlence", "Tatil - otel (Kaş)")
    add(date(2026, 7, 21), 1650, "Ulaşım", "Tatil - otobüs bileti")
    add(date(2026, 9, 2), 4500, "Eğitim", "Veri analizi bootcamp kaydı")
    add(date(2026, 11, 27), 3100, "Giyim", "Efsane Cuma - mont & bot")

    df = pd.DataFrame(rows).sort_values(["date", "category"]).reset_index(drop=True)
    return df
