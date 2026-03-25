# 🛍️ Simple ETL Pipeline — Fashion Studio Dicoding

ETL Pipeline modular untuk mengambil data produk fashion dari [fashion-studio.dicoding.dev](https://fashion-studio.dicoding.dev/), membersihkan data, lalu menyimpannya ke **CSV**, **Google Sheets**, dan **PostgreSQL**.

---

## 📁 Struktur Proyek

```
Simple-ETL-Pipeline/
├── tests/
│   ├── __init__.py
│   ├── test_extract.py       # Unit test tahap Extract
│   ├── test_transform.py     # Unit test tahap Transform
│   └── test_load.py          # Unit test tahap Load
├── utils/
│   ├── __init__.py
│   ├── extract.py            # Scraping 50 halaman website
│   ├── transform.py          # Pembersihan & konversi data
│   └── load.py               # Simpan ke CSV / Google Sheets / PostgreSQL
├── main.py                   # Orchestrator pipeline E → T → L
├── requirements.txt          # Dependencies proyek
├── submission.txt            # Deskripsi submission
├── google-sheets-api.json    # Service account credentials (Google Sheets)
├── .env                      # Konfigurasi PostgreSQL (tidak di-commit)
└── .env.example              # Template konfigurasi
```

---

## ⚙️ Cara Instalasi

### 1. Clone Repositori

```bash
git clone <repo-url>
cd Simple-ETL-Pipeline
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Konfigurasi Environment

Salin `.env.example` menjadi `.env` dan isi sesuai konfigurasi database:

```bash
cp .env.example .env
```

Isi file `.env`:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=nama_database
DB_USER=username
DB_PASSWORD=password

SPREADSHEET_ID=<id-google-spreadsheet-anda>
```

### 4. Setup Google Sheets (Opsional)

1. Buka [Google Cloud Console](https://console.cloud.google.com/)
2. Aktifkan **Google Sheets API** dan **Google Drive API**
3. Buat **Service Account** → download key sebagai `google-sheets-api.json`
4. Buat Google Spreadsheet baru secara manual
5. Share spreadsheet ke email service account sebagai **Editor**
6. Salin ID spreadsheet (dari URL) ke `.env` sebagai `SPREADSHEET_ID`

---

## 🚀 Menjalankan Pipeline

```bash
python main.py
```

Pipeline akan berjalan dalam 3 tahap:

| Tahap | Keterangan |
|-------|------------|
| **Extract** | Scraping 50 halaman (~1000 produk) dari fashion-studio.dicoding.dev |
| **Transform** | Bersihkan data, konversi harga USD → IDR, perbaiki tipe data |
| **Load** | Simpan data bersih ke CSV, Google Sheets, dan PostgreSQL |

---

## 🔄 Detail Tahapan ETL

### Extract (`utils/extract.py`)

Mengambil data dari seluruh 50 halaman website menggunakan `requests` dan `BeautifulSoup`.

**Data yang diambil per produk:**

| Kolom | Deskripsi |
|-------|-----------|
| `Title` | Nama produk |
| `Price` | Harga (format `$xx.xx` atau `Price Unavailable`) |
| `Rating` | Rating produk (`Rating: ⭐ 4.5 / 5`) |
| `Colors` | Jumlah warna (`3 Colors`) |
| `Size` | Ukuran pakaian (`Size: M`) |
| `Gender` | Jenis kelamin target (`Gender: Men`) |
| `timestamp` | Waktu scraping dilakukan (ISO 8601) |

> **Catatan:** `Price Unavailable` menggunakan tag HTML berbeda (`<p>` biasa) dibanding harga normal (`<span class="price">`). Kedua kasus ditangani secara eksplisit.

### Transform (`utils/transform.py`)

Data mentah dibersihkan melalui langkah-langkah berikut:

1. ❌ Hapus baris dengan `Title == "Unknown Product"`
2. ❌ Hapus baris dengan `Rating` berisi `"Invalid Rating"` atau `"Not Rated"`
3. ❌ Hapus baris dengan `Price == "Price Unavailable"`
4. 💱 Konversi `Price` dari USD → IDR (× Rp16.000)
5. 🔢 Parse `Rating` → `float` (ekstrak angka dari `"Rating: ⭐ 4.5 / 5"`)
6. 🔢 Parse `Colors` → `int` (ekstrak angka dari `"3 Colors"`)
7. ✂️ Bersihkan `Size` (hapus prefix `"Size: "`)
8. ✂️ Bersihkan `Gender` (hapus prefix `"Gender: "`)
9. 🗑️ Hapus baris dengan nilai `null`
10. 🗑️ Hapus baris duplikat

**Tipe data output:**

| Kolom | Tipe |
|-------|------|
| `Title` | `object` (string) |
| `Price` | `float64` (Rupiah) |
| `Rating` | `float64` |
| `Colors` | `int64` |
| `Size` | `object` (string) |
| `Gender` | `object` (string) |
| `timestamp` | `object` (string ISO 8601) |

### Load (`utils/load.py`)

Data bersih disimpan ke **3 repositori** secara bersamaan:

| Repositori | Fungsi | Keterangan |
|------------|--------|------------|
| **CSV** | `save_to_csv()` | Disimpan sebagai `products.csv` |
| **Google Sheets** | `save_to_google_sheets()` | Memerlukan `google-sheets-api.json` dan `SPREADSHEET_ID` |
| **PostgreSQL** | `save_to_postgresql()` | Memerlukan konfigurasi `.env` |

---

## 🧪 Menjalankan Unit Test

```bash
# Jalankan semua test
python -m pytest tests/ -v

# Jalankan dengan laporan coverage
python -m pytest tests/ --cov=utils --cov-report=term-missing
```

### Hasil Coverage

```
Name                  Stmts   Miss  Cover
-----------------------------------------
utils/__init__.py         0      0   100%
utils/extract.py         80      9    89%
utils/load.py            94      6    94%
utils/transform.py      100     16    84%
-----------------------------------------
TOTAL                   274     31    89%
```

✅ **88 tests passed — Coverage 89% (Advanced Level)**

---

## 📦 Dependencies

| Package | Versi | Kegunaan |
|---------|-------|----------|
| `requests` | ~2.32 | HTTP request untuk scraping |
| `beautifulsoup4` | ~4.12 | Parsing HTML |
| `pandas` | ~2.2 | Manipulasi data |
| `sqlalchemy` | ~2.0 | Koneksi PostgreSQL |
| `psycopg2-binary` | ~2.9 | Driver PostgreSQL |
| `google-auth` | ~2.36 | Autentikasi Google API |
| `google-api-python-client` | ~2.152 | Google API Client |
| `gspread` | ~6.0 | Google Sheets API |
| `python-dotenv` | ~1.0 | Baca file `.env` |
| `pytest` | ~8.0 | Framework unit test |
| `pytest-cov` | ~6.0 | Laporan coverage test |

---

## 🛡️ Error Handling

Setiap fungsi di `extract.py`, `transform.py`, dan `load.py` dilengkapi penanganan error:

- **Extract**: `ConnectionError`, `Timeout`, `RequestException`, HTTP non-200
- **Transform**: `TypeError` untuk input bukan list, `ValueError` untuk data kosong, `KeyError` untuk kolom tidak ada
- **Load CSV**: `PermissionError`, `OSError`
- **Load Google Sheets**: `FileNotFoundError` (credentials tidak ada), `ValueError` (SPREADSHEET_ID tidak diset), `SpreadsheetNotFound`, `APIError`
- **Load PostgreSQL**: `ValueError` (konfigurasi DB tidak lengkap), `Exception` (koneksi gagal)

---

## 📊 Contoh Output

```
 Title      Price   Rating  Colors  Size   Gender   timestamp
 T-shirt 2  1634400.0  3.9    3      M      Women   2026-03-25T11:13:07
 Hoodie 3   7950080.0  4.8    3      L      Unisex  2026-03-25T11:13:07
 Pants 4    7476960.0  3.3    3      XL     Men     2026-03-25T11:13:07
```

> 1000 data mentah → **867 data bersih** setelah transformasi

---

## 📝 Catatan

- File `.env` dan `google-sheets-api.json` tidak di-commit ke repositori publik
- Jika Google Sheets atau PostgreSQL tidak dikonfigurasi, pipeline tetap berjalan dan menyimpan ke CSV
- Delay 0.3 detik antar halaman scraping untuk menghindari rate limiting
