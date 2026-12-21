# 💸 Personal Expense Tracker

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.x-150458?logo=pandas&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-3.x-11557C)
![Seaborn](https://img.shields.io/badge/Seaborn-0.13-4C72B0)
![Tests](https://github.com/FerhatAkyuz/personal-expense-tracker/actions/workflows/tests.yml/badge.svg)
![License](https://img.shields.io/badge/license-MIT-green)

## 👋 Merhaba, yolculuğumun bir sonraki durağına hoş geldin!

Önceki projelerimde hazır bir veri setini alıp analiz etmeyi öğrendim. Bu sefer bir adım öteye geçip **verinin nereden geldiğini de kendim kurmak** istedim: Harcamaların kaydedildiği bir veritabanı, onları ekleyip düzenleyebildiğim bir komut satırı uygulaması ve bu kayıtlardan rapor üreten bir analiz katmanı.

Konuyu seçmemin sebebi çok kişisel: Ay sonunu getirmeye çalışan herkes gibi ben de "bu ay param nereye gitti?" sorusunu kendime çok sordum. Banka uygulamaları bana sadece bir liste gösteriyordu; ben ise **bütçemi aşıp aşmadığımı, hangi alışkanlıklarımın bana pahalıya patladığını ve gelecek ay ne kadar harcayacağımı** görmek istedim.

Bu projede SQLite ile çalışmayı, katmanlı bir yapı kurmayı (model → veritabanı → analiz → görselleştirme → CLI), kullanıcı girdisini doğrulamayı ve her parçayı testlerle güvence altına almayı öğrendim.

Önerin ya da geri bildirimin varsa issue açman veya bana yazman beni çok mutlu eder. 🙌

---

## 📖 Proje Hakkında

Komut satırından kullanılan, **SQLite** tabanlı bir **kişisel harcama takip ve analiz uygulaması**. Harcama ekleme/düzenleme/silme, kategori bütçeleri, CSV içe/dışa aktarma, aylık özet, 9 grafik + dashboard ve otomatik analiz raporu içerir.

> **Ana soru:** Param nereye gidiyor, bütçeme uyuyor muyum ve en kolay nerede tasarruf edebilirim?

![Dashboard](reports/figures/00_dashboard.png)

---

## 📌 İçindekiler

- [Özellikler](#-özellikler)
- [Öne Çıkan Bulgular](#-öne-çıkan-bulgular)
- [Kurulum ve Çalıştırma](#-kurulum-ve-çalıştırma)
- [Komutlar](#-komutlar)
- [Proje Yapısı](#-proje-yapısı)
- [Veri Modeli](#-veri-modeli)
- [Yapılan Analizler](#-yapılan-analizler)
- [Grafikler](#-grafikler)
- [Testler](#-testler)
- [Kullanılan Teknikler](#-kullanılan-teknikler)
- [Geliştirme Fikirleri](#-geliştirme-fikirleri)

---

## ✨ Özellikler

| Özellik | Açıklama |
| --- | --- |
| ➕ Harcama yönetimi | Ekle, listele, düzenle, sil (onaylı) |
| 🔎 Filtreleme | Ay, tarih aralığı, kategori, ödeme yöntemi, tutar aralığı, açıklamada arama, sıralama |
| 🎯 Bütçe takibi | 11 kategori için aylık bütçe; her eklemede anlık 🟢 / 🟡 / 🔴 uyarı |
| 📅 Aylık özet | Kategori bazında ilerleme çubukları, toplam ve tasarruf oranı |
| 📥 CSV içe aktarma | Türkçe/İngilizce başlıklar, `1.250,50` gibi Türkçe tutarlar; hatalı satırları satır numarasıyla raporlar |
| 📤 CSV dışa aktarma | Ay ve kategori filtresiyle |
| 📊 Analiz raporu | 11 bölümlük Markdown rapor + 11 CSV tablo |
| 📈 Görselleştirme | 9 grafik + tek sayfalık dashboard |
| 🔮 Tahmin | Hareketli ortalama + doğrusal trend ile gelecek ay tahmini |
| 💡 Öneriler | Bütçe aşımı, abonelikler ve alışkanlıklardan otomatik tasarruf önerileri |

---

## 🔍 Öne Çıkan Bulgular

> Bulgular `python main.py demo` ile üretilen 12 aylık örnek veriye (Aralık 2025 – Kasım 2026, 570 işlem) aittir.

| Metrik | Değer |
| --- | --- |
| Toplam harcama | **383.383 ₺** |
| Aylık ortalama | **31.949 ₺** |
| Ortalama tasarruf oranı | **%15,9** (gelir: 38.000 ₺) |
| En yüksek ay | Temmuz 2026 (36.624 ₺ – tatil) |
| Bütçesi aşılan kategori | 5 / 11 |
| Aralık 2026 tahmini | **34.354 ₺** |

1. **Kira tek başına harcamaların %42'si.** Ocak'taki %25'lik kira artışı bütçeye yansıtılmamış; kira bütçesi 12 ayın 11'inde aşılmış.
2. **Harcamalar ayda ~417 ₺ artıyor.** Son 3 ayın ortalaması ilk 3 aydan %11 yüksek; giyim ve eğitim harcamaları en hızlı artan kalemler.
3. **Hafta sonu daha pahalı.** Sabit giderler hariç hafta sonu günlük harcaması hafta içinden **%48 fazla** (677 ₺ vs 458 ₺).
4. **Dışarıda yemek, marketi geçiyor.** Yeme-içme harcaması (46.141 ₺) market harcamasından (41.429 ₺) daha yüksek ve bütçenin 12 ayın 8'inde aşılmış.
5. **Görünmeyen sabit giderler:** 8 düzenli ödeme tespit edildi; sadece 4 dijital abonelik yılda **4.440 ₺** tutuyor.
6. **Tasarrufu öldüren aylar tek seferlik harcamalar:** Temmuz (tatil, %3,6), Kasım (Efsane Cuma, %7,0) ve Eylül (bootcamp, %7,4).

📄 Tüm tablolar ve bulgular: [`reports/analysis_report.md`](reports/analysis_report.md) · Adım adım analiz: [`notebooks/eda.ipynb`](notebooks/eda.ipynb)

---

## 🚀 Kurulum ve Çalıştırma

```bash
# 1. Repoyu klonla
git clone https://github.com/FerhatAkyuz/personal-expense-tracker.git
cd personal-expense-tracker

# 2. Sanal ortam oluştur ve etkinleştir
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Bağımlılıkları yükle
pip install -r requirements.txt

# 4. Örnek veriyi yükle ve raporu üret
python main.py demo
python main.py report
```

Kendi harcamalarını takip etmek için `demo` adımını atlayıp doğrudan `add` ile başlayabilirsin. Veriler `data/expenses.db` dosyasında saklanır (git'e eklenmez).

---

## 🧭 Komutlar

```bash
python main.py --help                          # Tüm komutlar
python main.py categories                      # Kategoriler ve ödeme yöntemleri
```

**Harcama ekleme**

```bash
python main.py add 145.50 Yeme-İçme -d "Öğle yemeği"
python main.py add "1.250,75" Market -d "Aylık alışveriş" -p "Kredi Kartı" --date 2026-12-01
```

```
✅ #571 eklendi: 1.250,75 ₺ · Market · 2026-12-01
   🟢 Market bu ay: 1.250,75 ₺ / 4.000,00 ₺ (%31) – Bütçe içinde
```

**Listeleme ve filtreleme**

```bash
python main.py list                                   # Son 20 harcama
python main.py list --month 2026-11 -c Market         # Kasım ayı market
python main.py list --min 1000 --sort amount          # 1000 ₺ üstü, tutara göre
python main.py list -s netflix                        # Açıklamada ara
```

**Düzenleme ve silme**

```bash
python main.py edit 571 --amount 1300 -d "Migros"
python main.py delete 571            # onay sorar
python main.py delete 571 -y         # onaysız
```

**Aylık özet**

```bash
python main.py summary --month 2026-11
```

```
📅 2026-11 Aylık Özet  (2026-11-01 – 2026-11-30)
==============================================================================
Kategori           Harcanan          Bütçe  Kullanım
------------------------------------------------------------------------------
Kira            13.750,00 ₺    12.000,00 ₺  ████████████████████ %115 🔴
Market           4.660,49 ₺     4.000,00 ₺  ████████████████████ %117 🔴
Yeme-İçme        4.634,78 ₺     3.500,00 ₺  ████████████████████ %132 🔴
Giyim            3.917,50 ₺     1.200,00 ₺  ████████████████████ %326 🔴
Faturalar        2.393,14 ₺     2.500,00 ₺  ███████████████████░ % 96 🟡
Ulaşım           2.033,66 ₺     2.200,00 ₺  ██████████████████░░ % 92 🟡
Sağlık           1.433,58 ₺     1.500,00 ₺  ███████████████████░ % 96 🟡
Diğer            1.417,95 ₺     1.000,00 ₺  ████████████████████ %142 🔴
Eğlence            741,49 ₺     1.500,00 ₺  ██████████░░░░░░░░░░ % 49 🟢
Abonelikler        369,96 ₺       400,00 ₺  ██████████████████░░ % 92 🟡
Eğitim               0,00 ₺     1.000,00 ₺  ░░░░░░░░░░░░░░░░░░░░ %  0 🟢
------------------------------------------------------------------------------
TOPLAM          35.352,55 ₺    30.800,00 ₺  ████████████████████ %115

💰 Gelir: 38.000,00 ₺ · Kalan: 2.647,45 ₺ (tasarruf oranı %7.0)
⚠️  Bütçesi aşılan kategoriler: Kira, Market, Yeme-İçme, Giyim, Diğer
```

**Bütçe**

```bash
python main.py budget show
python main.py budget set Kira 14000
```

**CSV içe / dışa aktarma**

```bash
python main.py import data/sample/ornek_banka_ekstresi.csv
python main.py export kasim.csv --month 2026-11
```

```
📥 7 kayıt içe aktarıldı, 3 satır atlandı.
   satır 7: Tutar sıfırdan büyük olmalı.
   satır 9: Geçersiz tarih: '06.12.2026'. Beklenen biçim: YYYY-AA-GG
   satır 10: Bilinmeyen kategori: 'Kitap'. Geçerli kategoriler: ...
```

**Örnek veri ve rapor**

```bash
python main.py demo [--seed 7]     # 12 aylık örnek veri (mevcut kayıtları siler!)
python main.py report              # reports/ altına grafikler + rapor + tablolar
python main.py --db test.db demo   # Farklı bir veritabanı dosyasıyla çalış
```

---

## 📁 Proje Yapısı

```
personal-expense-tracker/
│
├── data/
│   ├── raw/expenses.csv                  # Üretilen örnek veri (570 işlem)
│   ├── processed/expenses_processed.csv  # Türetilmiş sütunlarla zenginleştirilmiş veri
│   └── sample/ornek_banka_ekstresi.csv   # İçe aktarma örneği (3 hatalı satır içerir)
│
├── notebooks/
│   └── eda.ipynb                         # Adım adım keşifsel veri analizi
│
├── reports/
│   ├── analysis_report.md                # Otomatik üretilen analiz raporu
│   ├── figures/                          # Dashboard + 9 grafik (PNG)
│   └── tables/                           # 11 analiz tablosu (CSV)
│
├── src/
│   ├── config.py                         # Yollar, kategoriler, bütçeler, renkler
│   ├── models.py                         # Expense veri modeli + doğrulama
│   ├── database.py                       # SQLite repository (CRUD, filtre, bütçe)
│   ├── io_utils.py                       # CSV içe/dışa aktarma
│   ├── generate_dataset.py               # Gerçekçi örnek veri üretimi
│   ├── analysis.py                       # Analiz fonksiyonları
│   ├── visualization.py                  # Grafikler + dashboard
│   ├── report.py                         # Markdown rapor + CSV tablolar
│   └── cli.py                            # Komut satırı arayüzü
│
├── tests/                                # 60 birim / entegrasyon testi
├── .github/workflows/tests.yml           # GitHub Actions CI
├── main.py                               # Giriş noktası
├── requirements.txt
└── README.md
```

### Katmanlar

```
  CLI (cli.py)  ──►  Repository (database.py)  ──►  SQLite
       │                      ▲
       │                      │ Expense (models.py) – doğrulama
       ▼
  Analiz (analysis.py) ──► Grafik (visualization.py) ──► Rapor (report.py)
```

Her katman yalnızca bir alttakini bilir: SQL sadece `database.py`'de, iş kuralları sadece `models.py`'de, dosya yazma sadece `report.py` / `visualization.py`'de. `analysis.py` saf fonksiyonlardan oluşur; DataFrame alır, DataFrame döndürür — bu yüzden CLI, rapor ve notebook aynı fonksiyonları kullanır.

---

## 🗂 Veri Modeli

**`expenses` tablosu**

| Sütun | Tip | Kural |
| --- | --- | --- |
| `id` | INTEGER | Otomatik artan birincil anahtar |
| `date` | TEXT | `YYYY-AA-GG`, gelecek tarih olamaz |
| `amount` | REAL | 0 < tutar ≤ 1.000.000 (veritabanında `CHECK` kısıtı da var) |
| `category` | TEXT | 11 kategoriden biri |
| `description` | TEXT | En fazla 200 karakter |
| `payment_method` | TEXT | Kredi Kartı, Banka Kartı, Nakit, Havale/EFT |
| `created_at` | TEXT | Kayıt zamanı |

**`budgets` tablosu:** `category` (PK), `monthly_limit`

**Bütçe durumu:** `< %80` 🟢 Bütçe içinde · `%80 – %100` 🟡 Dikkat · `> %100` 🔴 Aşıldı

**Örnek veri nasıl üretildi?** Veri sentetiktir. İstanbul'da yaşayan, ilk işinde çalışan genç bir profesyonelin 12 ayı simüle edilir:
- Kira, faturalar, abonelikler ve spor salonu her ay sabit günlerde gelir; kira Ocak'ta %25 artar.
- Doğalgaz kışın, elektrik yazın yükselir.
- Market, yeme-içme ve eğlence hafta sonu ve maaş gününden (15'i) sonra daha olasıdır; tutarlar log-normal dağılımdan gelir.
- Giyim harcaması sezon geçişlerinde ve Kasım indirimlerinde artar.
- Birkaç gerçekçi tek seferlik büyük harcama eklenmiştir (tatil, telefon tamiri, bootcamp…).
- `seed` sayesinde her çalıştırmada aynı veri üretilir.

---

## 📊 Yapılan Analizler

| # | Analiz | Fonksiyon | Çıktı |
| --- | --- | --- | --- |
| 1 | Genel özet / KPI'lar | `summary_statistics` | Rapor §1 |
| 2 | Aylık trend, değişim, tasarruf | `monthly_totals` | `tables/aylik_ozet.csv` |
| 3 | Kategori dağılımı | `category_breakdown` | `tables/kategori_ozeti.csv` |
| 4 | Bütçe – gerçekleşen | `budget_vs_actual` | `tables/butce_karsilastirma.csv` |
| 5 | Bütçenin aşıldığı ay sayısı | `budget_breach_months` | `tables/butce_asim_aylari.csv` |
| 6 | Kategori × ay matrisi | `category_month_matrix` | `tables/kategori_ay_matrisi.csv` |
| 7 | Gün / hafta sonu alışkanlıkları | `weekday_analysis`, `weekend_vs_weekday` | `tables/gunlere_gore.csv` |
| 8 | Ödeme yöntemleri | `payment_method_analysis` | `tables/odeme_yontemleri.csv` |
| 9 | Düzenli ödeme tespiti | `detect_recurring` | `tables/duzenli_odemeler.csv` |
| 10 | Aykırı harcama tespiti (kategori içi IQR) | `detect_outliers` | `tables/aykiri_harcamalar.csv` |
| 11 | Kategori trendleri (ilk 3 ay vs son 3 ay) | `category_trends` | `tables/kategori_trendleri.csv` |
| 12 | Gelecek ay tahmini | `forecast_next_month` | Rapor §9 |
| 13 | Otomatik tasarruf önerileri | `savings_suggestions` | Rapor §10 |

---

## 📈 Grafikler

| Aylık trend | Kategori dağılımı |
| --- | --- |
| ![](reports/figures/01_aylik_trend.png) | ![](reports/figures/02_kategori_dagilimi.png) |

| Bütçe kullanımı | Günlere göre harcama |
| --- | --- |
| ![](reports/figures/03_butce_kullanimi.png) | ![](reports/figures/05_gunlere_gore_harcama.png) |

| Ay içi harcama temposu | En çok harcanan kalemler |
| --- | --- |
| ![](reports/figures/07_ay_ici_tempo.png) | ![](reports/figures/08_en_cok_harcanan_kalemler.png) |

| Ödeme yöntemleri | İşlem tutarı dağılımı |
| --- | --- |
| ![](reports/figures/06_odeme_yontemleri.png) | ![](reports/figures/09_islem_tutari_dagilimi.png) |

![Kategori × Ay ısı haritası](reports/figures/04_kategori_ay_isi_haritasi.png)

---

## 🧪 Testler

```bash
pytest -v
```

60 test; her test bellekte (`:memory:`) ya da geçici bir dosyada çalışan temiz bir veritabanı kullanır.

| Dosya | Kapsam |
| --- | --- |
| `test_models.py` | Tutar/tarih ayrıştırma (`1.250,75` gibi), tüm doğrulama kuralları |
| `test_database.py` | CRUD, filtreler, atomik toplu ekleme, SQL enjeksiyonuna karşı sıralama kontrolü, bütçeler, kalıcılık |
| `test_analysis.py` | Elle hesaplanabilen küçük veri setleriyle analiz fonksiyonları, tahmin, veri üretiminin tekrarlanabilirliği |
| `test_cli_io.py` | CLI komutları uçtan uca, CSV gidiş-dönüş, hatalı satır raporlama |

Her push'ta GitHub Actions testleri Python 3.10, 3.11 ve 3.12 üzerinde çalıştırır.

---

## 🛠 Kullanılan Teknikler

- **Veritabanı:** SQLite, şema + indeksler + `CHECK` kısıtları, parametreli sorgular, transaction (commit/rollback), upsert (`ON CONFLICT`)
- **Yazılım tasarımı:** Repository deseni, dataclass veri modeli, özel hata sınıfı, context manager, katmanlı mimari, tek merkezden konfigürasyon
- **CLI:** `argparse` alt komutları, Türkçe para biçimi, ilerleme çubukları, onaylı silme, anlamlı çıkış kodları
- **Veri işleme:** pandas `groupby`/`pivot_table`/`rolling`/`pct_change`, `Period` ile aylık gruplama, eksik günleri 0 ile doldurma (`reindex`)
- **İstatistik:** Betimsel istatistik, kategori içi IQR ile aykırı değer, değişim katsayısı ile düzenli ödeme tespiti, en küçük kareler trendi, hareketli ortalama
- **Görselleştirme:** Bar + çizgi kombinasyonu, donut, durum renkli yatay bar, ısı haritası, kümülatif alan grafiği, log ölçekli histogram + KDE, KPI kartlı dashboard
- **Kalite:** pytest (fixture, parametrize, `capsys`, `tmp_path`), GitHub Actions CI, type hint'ler, docstring'ler

---

## 💡 Geliştirme Fikirleri

- [ ] Streamlit ile web arayüzü
- [ ] Gelir kayıtları ve çoklu hesap desteği
- [ ] Banka ekstresi açıklamasından otomatik kategori tahmini (scikit-learn)
- [ ] Tekrarlayan harcamaları otomatik ekleme
- [ ] Mevsimsellik içeren daha iyi tahmin modeli (Prophet / ARIMA)
- [ ] Bütçe aşımında e-posta / bildirim

---

## 👤 Yazar

**Ferhat Akyüz** — Junior Data Analyst

[GitHub](https://github.com/FerhatAkyuz) · [E-posta](mailto:ferhatakyuz151@icloud.com)

---

## 📄 Lisans

Bu proje [MIT Lisansı](LICENSE) ile lisanslanmıştır.
