"""
main.py — Orchestrator untuk ETL Pipeline Fashion Studio

Urutan eksekusi:
1. Extract  : Scrape data dari https://fashion-studio.dicoding.dev/ (50 halaman)
2. Transform: Bersihkan dan konversi data
3. Load     : Simpan data ke CSV, Google Sheets, dan PostgreSQL
"""

import logging
from utils.extract import scrape_all_pages
from utils.transform import transform_data
from utils.load import save_to_csv, save_to_google_sheets, save_to_postgresql

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

OUTPUT_CSV = "products.csv"
SPREADSHEET_NAME = "Fashion Studio ETL"
CREDENTIALS_PATH = "google-sheets-api.json"
PG_TABLE_NAME = "products"


def main():
    logger.info("=" * 60)
    logger.info("ETL PIPELINE — Fashion Studio Dicoding")
    logger.info("=" * 60)

    # ── EXTRACT ────────────────────────────────────────────────────────────
    logger.info("[1/3] Memulai tahap EXTRACT...")
    try:
        raw_data = scrape_all_pages()
        logger.info(f"Extract selesai. {len(raw_data)} baris data terkumpul.")
    except Exception as e:
        logger.error(f"Tahap Extract gagal: {e}")
        return

    # ── TRANSFORM ──────────────────────────────────────────────────────────
    logger.info("[2/3] Memulai tahap TRANSFORM...")
    try:
        clean_df = transform_data(raw_data)
        logger.info(
            f"Transform selesai. "
            f"{len(raw_data)} baris → {len(clean_df)} baris bersih."
        )
        print("\nContoh 5 baris pertama hasil transformasi:")
        print(clean_df.head().to_string(index=False))
        print(f"\nTipe data kolom:\n{clean_df.dtypes.to_string()}\n")
    except Exception as e:
        logger.error(f"Tahap Transform gagal: {e}")
        return

    # ── LOAD ───────────────────────────────────────────────────────────────
    logger.info("[3/3] Memulai tahap LOAD...")

    # 3a. CSV
    try:
        save_to_csv(clean_df, OUTPUT_CSV)
        logger.info(f"[Load] ✓ CSV → '{OUTPUT_CSV}'")
    except Exception as e:
        logger.error(f"[Load] ✗ Gagal menyimpan ke CSV: {e}")

    # 3b. Google Sheets
    try:
        save_to_google_sheets(
            clean_df,
            spreadsheet_name=SPREADSHEET_NAME,
            credentials_path=CREDENTIALS_PATH,
        )
        logger.info(f"[Load] ✓ Google Sheets → '{SPREADSHEET_NAME}'")
    except FileNotFoundError as e:
        logger.warning(
            f"[Load] ⚠ Google Sheets dilewati: {e}"
        )
    except Exception as e:
        logger.error(f"[Load] ✗ Gagal menyimpan ke Google Sheets: {e}")

    # 3c. PostgreSQL
    try:
        save_to_postgresql(clean_df, table_name=PG_TABLE_NAME)
        logger.info(f"[Load] ✓ PostgreSQL → tabel '{PG_TABLE_NAME}'")
    except ValueError as e:
        logger.warning(
            f"[Load] ⚠ PostgreSQL dilewati: {e}"
        )
    except Exception as e:
        logger.error(f"[Load] ✗ Gagal menyimpan ke PostgreSQL: {e}")

    # ── SUMMARY ────────────────────────────────────────────────────────────
    logger.info("=" * 60)
    logger.info("ETL PIPELINE SELESAI")
    logger.info(f"  Total data scraped  : {len(raw_data)}")
    logger.info(f"  Total data bersih   : {len(clean_df)}")
    logger.info(f"  File output CSV     : {OUTPUT_CSV}")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
