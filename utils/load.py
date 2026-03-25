import pandas as pd
import os
import logging
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import gspread
from google.oauth2.service_account import Credentials

load_dotenv()
logger = logging.getLogger(__name__)

# ── Google Sheets scopes ──────────────────────────────────────────────────────
GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


# ══════════════════════════════════════════════════════════════════════════════
# 1. SAVE TO CSV
# ══════════════════════════════════════════════════════════════════════════════

def save_to_csv(df: pd.DataFrame, filepath: str = "products.csv") -> None:
    """
    Menyimpan DataFrame hasil transformasi ke file CSV.

    Args:
        df (pd.DataFrame): DataFrame bersih yang akan disimpan.
        filepath (str): Path file CSV tujuan.

    Raises:
        TypeError: Jika df bukan pandas DataFrame.
        ValueError: Jika DataFrame kosong.
        IOError: Jika terjadi kesalahan penulisan file.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(
            f"Argument 'df' harus berupa pandas DataFrame, "
            f"bukan {type(df).__name__}."
        )

    if df.empty:
        raise ValueError(
            "DataFrame kosong. Tidak ada data yang disimpan ke CSV."
        )

    try:
        dir_path = os.path.dirname(filepath)
        if dir_path and not os.path.exists(dir_path):
            os.makedirs(dir_path, exist_ok=True)
            logger.info(f"Direktori '{dir_path}' dibuat.")

        df.to_csv(filepath, index=False, encoding="utf-8")
        file_size = os.path.getsize(filepath)
        logger.info(
            f"Data berhasil disimpan ke '{filepath}' "
            f"({len(df)} baris, {file_size} bytes)."
        )

    except PermissionError as e:
        logger.error(f"Tidak ada izin menulis ke '{filepath}': {e}")
        raise IOError(f"Permission denied saat menulis ke '{filepath}'.") from e
    except OSError as e:
        logger.error(f"OS error saat menulis ke '{filepath}': {e}")
        raise IOError(f"Gagal menulis file '{filepath}': {e}") from e
    except Exception as e:
        logger.error(f"Kesalahan tidak terduga saat menyimpan CSV: {e}")
        raise


# ══════════════════════════════════════════════════════════════════════════════
# 2. SAVE TO GOOGLE SHEETS
# ══════════════════════════════════════════════════════════════════════════════

def save_to_google_sheets(
    df: pd.DataFrame,
    spreadsheet_name: str = "Fashion Studio ETL",
    credentials_path: str = "google-sheets-api.json",
    worksheet_name: str = "Products",
) -> None:
    """
    Menyimpan DataFrame ke Google Sheets menggunakan Service Account.

    Spreadsheet dibagikan secara publik sebagai EDITOR agar dapat direview.
    Jika spreadsheet belum ada, akan dibuat secara otomatis.

    Args:
        df (pd.DataFrame): DataFrame bersih yang akan disimpan.
        spreadsheet_name (str): Nama file Google Sheets.
        credentials_path (str): Path ke file JSON service account.
        worksheet_name (str): Nama worksheet/tab tujuan.

    Raises:
        TypeError: Jika df bukan pandas DataFrame.
        ValueError: Jika DataFrame kosong.
        FileNotFoundError: Jika file credentials tidak ditemukan.
        Exception: Jika terjadi kesalahan koneksi ke Google API.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(
            f"Argument 'df' harus berupa pandas DataFrame, "
            f"bukan {type(df).__name__}."
        )

    if df.empty:
        raise ValueError(
            "DataFrame kosong. Tidak ada data yang disimpan ke Google Sheets."
        )

    if not os.path.exists(credentials_path):
        raise FileNotFoundError(
            f"File credentials Google Sheets tidak ditemukan: '{credentials_path}'. "
            "Pastikan file google-sheets-api.json tersedia di direktori proyek."
        )

    spreadsheet_id = os.getenv("SPREADSHEET_ID")
    if not spreadsheet_id:
        raise ValueError(
            "SPREADSHEET_ID belum diset di file .env. "
            "Buat Google Sheet secara manual, share ke service account sebagai Editor, "
            "lalu tambahkan ID sheet ke .env: SPREADSHEET_ID=<id>."
        )

    try:
        creds = Credentials.from_service_account_file(
            credentials_path, scopes=GOOGLE_SCOPES
        )
        client = gspread.authorize(creds)

        # Buka spreadsheet yang sudah ada via ID
        try:
            spreadsheet = client.open_by_key(spreadsheet_id)
            logger.info(f"Spreadsheet '{spreadsheet.title}' berhasil dibuka via ID.")
        except gspread.SpreadsheetNotFound:
            raise FileNotFoundError(
                f"Spreadsheet dengan ID '{spreadsheet_id}' tidak ditemukan. "
                "Pastikan sudah di-share ke service account sebagai Editor."
            )

        # Buka atau buat worksheet
        try:
            worksheet = spreadsheet.worksheet(worksheet_name)
            worksheet.clear()
            logger.info(f"Worksheet '{worksheet_name}' dibersihkan.")
        except gspread.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(
                title=worksheet_name, rows=len(df) + 10, cols=len(df.columns)
            )
            logger.info(f"Worksheet '{worksheet_name}' dibuat baru.")

        # Tulis header + data
        data_to_write = [df.columns.tolist()] + df.astype(str).values.tolist()
        worksheet.update(data_to_write, value_input_option="USER_ENTERED")

        logger.info(
            f"Data berhasil disimpan ke Google Sheets '{spreadsheet.title}' "
            f"worksheet '{worksheet_name}' ({len(df)} baris)."
        )
        logger.info(f"URL Spreadsheet: {spreadsheet.url}")

    except FileNotFoundError:
        raise
    except gspread.exceptions.APIError as e:
        logger.error(f"Google Sheets API error: {e}")
        raise Exception(f"Gagal menyimpan ke Google Sheets: {e}") from e
    except Exception as e:
        logger.error(f"Kesalahan tidak terduga saat menyimpan ke Google Sheets: {e}")
        raise


# ══════════════════════════════════════════════════════════════════════════════
# 3. SAVE TO POSTGRESQL
# ══════════════════════════════════════════════════════════════════════════════

def save_to_postgresql(
    df: pd.DataFrame,
    table_name: str = "products",
    if_exists: str = "replace",
) -> None:
    """
    Menyimpan DataFrame ke tabel PostgreSQL.

    Konfigurasi koneksi dibaca dari environment variables (.env):
        DB_HOST     - Host database (default: localhost)
        DB_PORT     - Port database (default: 5432)
        DB_NAME     - Nama database
        DB_USER     - Username
        DB_PASSWORD - Password

    Args:
        df (pd.DataFrame): DataFrame bersih yang akan disimpan.
        table_name (str): Nama tabel tujuan di PostgreSQL.
        if_exists (str): Aksi jika tabel sudah ada ('replace' / 'append' / 'fail').

    Raises:
        TypeError: Jika df bukan pandas DataFrame.
        ValueError: Jika DataFrame kosong atau konfigurasi DB tidak lengkap.
        Exception: Jika terjadi kesalahan koneksi atau penulisan ke database.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(
            f"Argument 'df' berupa pandas DataFrame, "
            f"bukan {type(df).__name__}."
        )

    if df.empty:
        raise ValueError(
            "DataFrame kosong. Tidak ada data yang disimpan ke PostgreSQL."
        )

    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "5432")
    db_name = os.getenv("DB_NAME")
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")

    missing = [k for k, v in {
        "DB_NAME": db_name,
        "DB_USER": db_user,
        "DB_PASSWORD": db_password
    }.items() if not v]

    if missing:
        raise ValueError(
            f"Konfigurasi database tidak lengkap. "
            f"Variabel yang belum diset: {', '.join(missing)}. "
            "Pastikan file .env sudah dikonfigurasi dengan benar."
        )

    connection_string = (
        f"postgresql+psycopg2://{db_user}:{db_password}"
        f"@{db_host}:{db_port}/{db_name}"
    )

    try:
        engine = create_engine(connection_string)

        # Test koneksi sebelum menulis data
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        df.to_sql(
            name=table_name,
            con=engine,
            if_exists=if_exists,
            index=False,
            method="multi",
        )

        logger.info(
            f"Data berhasil disimpan ke PostgreSQL tabel '{table_name}' "
            f"({len(df)} baris) di {db_host}:{db_port}/{db_name}."
        )

    except ValueError:
        raise
    except Exception as e:
        logger.error(f"Gagal menyimpan ke PostgreSQL: {e}")
        raise Exception(
            f"Gagal menyimpan ke PostgreSQL ({db_host}:{db_port}/{db_name}): {e}"
        ) from e
