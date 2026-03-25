"""
test_transform.py — Unit test untuk modul utils/transform.py
"""

import pytest
import pandas as pd
from utils.transform import (
    transform_data,
    _convert_price,
    _clean_rating,
    _clean_colors,
    _clean_size,
    _clean_gender,
)


# ── Fixture data ──────────────────────────────────────────────────────────────

def make_valid_data(n=5):
    """n baris data valid untuk keperluan testing."""
    return [
        {
            "Title": f"T-shirt {i}",
            "Price": "$14.99",
            "Rating": "⭐ 4.5 / 5",
            "Colors": "3 Colors",
            "Size": "Size: M",
            "Gender": "Gender: Men",
            "timestamp": "2024-01-01T00:00:00"
        }
        for i in range(1, n + 1)
    ]


# ── Test transform_data (main function) ───────────────────────────────────────

class TestTransformData:

    def test_output_is_dataframe(self):
        """transform_data mengembalikan DataFrame."""
        result = transform_data(make_valid_data())
        assert isinstance(result, pd.DataFrame)

    def test_removes_unknown_product(self):
        """Baris dengan Title 'Unknown Product' dihapus."""
        data = make_valid_data()
        data.append({
            "Title": "Unknown Product",
            "Price": "$10.00",
            "Rating": "⭐ 3.0 / 5",
            "Colors": "5 Colors",
            "Size": "Size: M",
            "Gender": "Gender: Men",
            "timestamp": "2024-01-01T00:00:00"
        })
        result = transform_data(data)
        assert "Unknown Product" not in result["Title"].values

    def test_removes_invalid_rating(self):
        """Baris dengan Rating 'Invalid Rating' dihapus."""
        data = make_valid_data()
        data.append({
            "Title": "Hoodie X",
            "Price": "$20.00",
            "Rating": "⭐ Invalid Rating / 5",
            "Colors": "3 Colors",
            "Size": "Size: L",
            "Gender": "Gender: Women",
            "timestamp": "2024-01-01T00:00:00"
        })
        result = transform_data(data)
        # Tidak boleh ada nilai 'Invalid Rating' di kolom Rating
        assert not result["Rating"].astype(str).str.contains("Invalid Rating").any()

    def test_removes_not_rated(self):
        """Baris dengan Rating 'Not Rated' dihapus."""
        data = make_valid_data()
        data.append({
            "Title": "Pants Y",
            "Price": "$18.00",
            "Rating": "Not Rated",
            "Colors": "3 Colors",
            "Size": "Size: XL",
            "Gender": "Gender: Unisex",
            "timestamp": "2024-01-01T00:00:00"
        })
        result = transform_data(data)
        # Rating harus berupa angka float, tidak ada "Not Rated"
        assert result["Rating"].dtype == float

    def test_removes_price_unavailable(self):
        """Baris dengan Price 'Price Unavailable' dihapus."""
        data = make_valid_data()
        data.append({
            "Title": "Jacket Z",
            "Price": "Price Unavailable",
            "Rating": "⭐ 4.0 / 5",
            "Colors": "3 Colors",
            "Size": "Size: S",
            "Gender": "Gender: Men",
            "timestamp": "2024-01-01T00:00:00"
        })
        result = transform_data(data)
        assert "Price Unavailable" not in result["Price"].astype(str).values

    def test_removes_duplicates(self):
        """Baris duplikat dihapus."""
        data = make_valid_data(3)
        data_with_dup = data + [data[0]]  # tambah duplikat
        result = transform_data(data_with_dup)
        assert len(result) == len(transform_data(data))

    def test_price_converted_to_idr(self):
        """Price dikonversi ke Rupiah (×16.000)."""
        data = [{
            "Title": "T-shirt 1",
            "Price": "$10.00",
            "Rating": "⭐ 4.0 / 5",
            "Colors": "3 Colors",
            "Size": "Size: M",
            "Gender": "Gender: Men",
            "timestamp": "2024-01-01T00:00:00"
        }]
        result = transform_data(data)
        assert result["Price"].iloc[0] == 10.00 * 16000

    def test_column_price_type_float(self):
        """Kolom Price bertipe float."""
        result = transform_data(make_valid_data())
        assert result["Price"].dtype == float

    def test_column_rating_type_float(self):
        """Kolom Rating bertipe float."""
        result = transform_data(make_valid_data())
        assert result["Rating"].dtype == float

    def test_column_colors_type_int(self):
        """Kolom Colors bertipe int."""
        result = transform_data(make_valid_data())
        assert result["Colors"].dtype in [int, "int64", "int32"]

    def test_column_size_no_prefix(self):
        """Kolom Size tidak mengandung prefix 'Size: '."""
        result = transform_data(make_valid_data())
        assert not result["Size"].str.startswith("Size:").any()

    def test_column_gender_no_prefix(self):
        """Kolom Gender tidak mengandung prefix 'Gender: '."""
        result = transform_data(make_valid_data())
        assert not result["Gender"].str.startswith("Gender:").any()

    def test_has_timestamp_column(self):
        """DataFrame hasil transformasi memiliki kolom 'timestamp'."""
        result = transform_data(make_valid_data())
        assert "timestamp" in result.columns

    def test_no_null_values(self):
        """DataFrame hasil tidak memiliki nilai null."""
        result = transform_data(make_valid_data())
        assert result.isnull().sum().sum() == 0

    def test_raises_on_non_list_input(self):
        """transform_data raise TypeError jika input bukan list."""
        with pytest.raises(TypeError):
            transform_data("bukan list")

    def test_raises_on_empty_list(self):
        """transform_data raise ValueError jika input list kosong."""
        with pytest.raises(ValueError):
            transform_data([])


# ── Test helper functions ─────────────────────────────────────────────────────

class TestConvertPrice:

    def test_valid_price(self):
        assert _convert_price("$14.99") == pytest.approx(14.99 * 16000)

    def test_price_unavailable_returns_none(self):
        assert _convert_price("Price Unavailable") is None

    def test_none_input_returns_none(self):
        assert _convert_price(None) is None

    def test_zero_price(self):
        assert _convert_price("$0.00") == 0.0


class TestCleanRating:

    def test_valid_rating(self):
        assert _clean_rating("⭐ 4.5 / 5") == pytest.approx(4.5)

    def test_invalid_rating_returns_none(self):
        assert _clean_rating("Invalid Rating") is None

    def test_none_returns_none(self):
        assert _clean_rating(None) is None

    def test_integer_rating(self):
        assert _clean_rating("5 / 5") == 5.0


class TestCleanColors:

    def test_valid_colors(self):
        assert _clean_colors("3 Colors") == 3

    def test_five_colors(self):
        assert _clean_colors("5 Colors") == 5

    def test_none_returns_none(self):
        assert _clean_colors(None) is None


class TestCleanSize:

    def test_removes_prefix(self):
        assert _clean_size("Size: M") == "M"

    def test_xl_size(self):
        assert _clean_size("Size: XL") == "XL"

    def test_none_returns_none(self):
        assert _clean_size(None) is None


class TestCleanGender:

    def test_removes_prefix_men(self):
        assert _clean_gender("Gender: Men") == "Men"

    def test_removes_prefix_women(self):
        assert _clean_gender("Gender: Women") == "Women"

    def test_removes_prefix_unisex(self):
        assert _clean_gender("Gender: Unisex") == "Unisex"

    def test_none_returns_none(self):
        assert _clean_gender(None) is None


# ── Test error handler branches (untuk meningkatkan coverage) ─────────────────

class TestConvertPriceErrorHandler:

    def test_non_numeric_string_returns_none(self):
        """String non-numerik yang tidak bisa dikonversi return None."""
        assert _convert_price("not-a-price") is None

    def test_empty_string_returns_none(self):
        """String kosong return None."""
        assert _convert_price("") is None


class TestCleanRatingErrorHandler:

    def test_empty_string_returns_none(self):
        """String kosong return None (tidak ada angka yang bisa diekstrak)."""
        assert _clean_rating("") is None

    def test_text_only_returns_none(self):
        """String tanpa angka return None."""
        assert _clean_rating("no digits here") is None


class TestCleanColorsErrorHandler:

    def test_text_only_returns_none(self):
        """String tanpa angka return None."""
        assert _clean_colors("no digits") is None

    def test_empty_string_returns_none(self):
        """String kosong return None."""
        assert _clean_colors("") is None


class TestCleanSizeErrorHandler:

    def test_size_without_prefix(self):
        """String tanpa prefix 'Size: ' tetap dikembalikan apa adanya."""
        assert _clean_size("XL") == "XL"

    def test_empty_string_returns_empty(self):
        """String kosong return string kosong."""
        assert _clean_size("") == ""


class TestCleanGenderErrorHandler:

    def test_gender_without_prefix(self):
        """String tanpa prefix 'Gender: ' tetap dikembalikan apa adanya."""
        assert _clean_gender("Men") == "Men"

    def test_empty_string_returns_empty(self):
        """String kosong return string kosong."""
        assert _clean_gender("") == ""


class TestTransformDataKeyError:

    def test_raises_on_missing_column(self):
        """transform_data raise error jika kolom wajib tidak ada."""
        incomplete_data = [{"Title": "T-shirt 1", "Price": "$10.00"}]
        with pytest.raises(Exception):
            transform_data(incomplete_data)

