import pandas as pd
import re
import logging

logger = logging.getLogger(__name__)

EXCHANGE_RATE = 16000


def transform_data(data: list[dict]) -> pd.DataFrame:
    """
    Melakukan transformasi data hasil scraping.

    Tahapan transformasi:
    - Hapus baris dengan Title 'Unknown Product'
    - Hapus baris dengan Rating 'Invalid Rating' atau 'Not Rated'
    - Hapus baris dengan Price 'Price Unavailable'
    - Bersihkan dan konversi kolom Price (USD → IDR)
    - Bersihkan dan konversi kolom Rating ke float
    - Bersihkan kolom Colors menjadi integer
    - Bersihkan kolom Size (hapus prefix 'Size: ')
    - Bersihkan kolom Gender (hapus prefix 'Gender: ')
    - Hapus baris duplikat
    - Hapus baris null

    Args:
        data (list[dict]): Data mentah hasil scraping.

    Returns:
        pd.DataFrame: DataFrame bersih siap di-load.

    Raises:
        TypeError: Jika input bukan list.
        ValueError: Jika data kosong setelah transformasi.
    """
    if not isinstance(data, list):
        raise TypeError(
            f"Input berupa list, bukan {type(data).__name__}."
        )

    if len(data) == 0:
        raise ValueError("Data input kosong, tidak ada yang bisa ditransformasi.")

    try:
        df = pd.DataFrame(data)
        logger.info(f"DataFrame awal: {len(df)} baris.")

        # ── Hapus invalid Title ───────────────────────────────────────────
        before = len(df)
        df = df[df["Title"] != "Unknown Product"]
        logger.info(f"Hapus 'Unknown Product': {before - len(df)} baris dihapus.")

        # ── Hapus invalid Rating ──────────────────────────────────────────
        before = len(df)
        invalid_ratings = ["Invalid Rating", "Not Rated"]
        df = df[~df["Rating"].str.contains(
            "|".join(invalid_ratings), na=False
        )]
        logger.info(f"Hapus invalid Rating: {before - len(df)} baris dihapus.")


        # ── Hapus invalid Price ───────────────────────────────────────────
        before = len(df)
        df = df[df["Price"] != "Price Unavailable"]
        logger.info(f"Hapus 'Price Unavailable': {before - len(df)} baris dihapus.")

        # ── Konversi Price USD → IDR ──────────────────────────────────────
        df["Price"] = df["Price"].apply(_convert_price)

        # ── Bersihkan Rating → float ──────────────────────────────────────
        df["Rating"] = df["Rating"].apply(_clean_rating)

        # ── Bersihkan Colors → int ────────────────────────────────────────
        df["Colors"] = df["Colors"].apply(_clean_colors)

        # ── Bersihkan Size ────────────────────────────────────────────────
        df["Size"] = df["Size"].apply(_clean_size)

        # ── Bersihkan Gender ──────────────────────────────────────────────
        df["Gender"] = df["Gender"].apply(_clean_gender)

        # ── Hapus null ────────────────────────────────────────────────────
        before = len(df)
        df = df.dropna()
        logger.info(f"Hapus baris null: {before - len(df)} baris dihapus.")

        # ── Hapus duplikat ────────────────────────────────────────────────
        before = len(df)
        df = df.drop_duplicates()
        logger.info(f"Hapus duplikat: {before - len(df)} baris dihapus.")

        # ── Pastikan tipe data sudah benar ────────────────────────────────
        df["Price"] = df["Price"].astype(float)
        df["Rating"] = df["Rating"].astype(float)
        df["Colors"] = df["Colors"].astype(int)
        df["Size"] = df["Size"].astype(str)
        df["Gender"] = df["Gender"].astype(str)
        df["Title"] = df["Title"].astype(str)
        df["timestamp"] = df["timestamp"].astype(str)

        # ── Reset index ───────────────────────────────────────────────────
        df = df.reset_index(drop=True)

        if len(df) == 0:
            raise ValueError(
                "Tidak ada data tersisa setelah proses transformasi."
            )

        logger.info(f"Transformasi selesai. Total baris bersih: {len(df)}.")
        return df

    except (KeyError, AttributeError) as e:
        logger.error(f"Kolom tidak ditemukan dalam data: {e}")
        raise
    except Exception as e:
        logger.error(f"Kesalahan saat transformasi: {e}")
        raise


# ── Helper private functions ──────────────────────────────────────────────────

def _convert_price(price_str) -> float | None:
    """Konversi string harga USD ke float IDR."""
    try:
        if pd.isna(price_str) or price_str == "Price Unavailable":
            return None
        cleaned = re.sub(r"[^\d.]", "", str(price_str))
        usd_value = float(cleaned)
        return round(usd_value * EXCHANGE_RATE, 2)
    except (ValueError, TypeError) as e:
        logger.warning(f"Gagal konversi harga '{price_str}': {e}")
        return None


def _clean_rating(rating_str) -> float | None:
    """Ekstrak nilai float dari string rating seperti '⭐ 4.8 / 5'."""
    try:
        if pd.isna(rating_str):
            return None
        match = re.search(r"(\d+\.\d+|\d+)", str(rating_str))
        if match:
            return float(match.group(1))
        return None
    except (ValueError, TypeError) as e:
        logger.warning(f"Gagal membersihkan rating '{rating_str}': {e}")
        return None


def _clean_colors(colors_str) -> int | None:
    """Ekstrak jumlah warna (int) dari string seperti '3 Colors'."""
    try:
        if pd.isna(colors_str):
            return None
        match = re.search(r"(\d+)", str(colors_str))
        if match:
            return int(match.group(1))
        return None
    except (ValueError, TypeError) as e:
        logger.warning(f"Gagal membersihkan colors '{colors_str}': {e}")
        return None


def _clean_size(size_str) -> str | None:
    """Hapus prefix 'Size: ' dari string size."""
    try:
        if pd.isna(size_str):
            return None
        return str(size_str).replace("Size: ", "").strip()
    except (ValueError, TypeError) as e:
        logger.warning(f"Gagal membersihkan size '{size_str}': {e}")
        return None


def _clean_gender(gender_str) -> str | None:
    """Hapus prefix 'Gender: ' dari string gender."""
    try:
        if pd.isna(gender_str):
            return None
        return str(gender_str).replace("Gender: ", "").strip()
    except (ValueError, TypeError) as e:
        logger.warning(f"Gagal membersihkan gender '{gender_str}': {e}")
        return None
