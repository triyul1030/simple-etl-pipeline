"""
test_load.py — Unit test untuk modul utils/load.py
Mencakup pengujian untuk:
- save_to_csv()
- save_to_google_sheets()
- save_to_postgresql()
"""

import pytest
import pandas as pd
import os
import tempfile
from unittest.mock import patch, MagicMock
from utils.load import save_to_csv, save_to_google_sheets, save_to_postgresql


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def sample_df():
    """DataFrame valid untuk keperluan testing."""
    return pd.DataFrame({
        "Title": ["T-shirt 1", "Hoodie 2"],
        "Price": [239840.0, 479840.0],
        "Rating": [4.5, 3.8],
        "Colors": [3, 5],
        "Size": ["M", "L"],
        "Gender": ["Men", "Women"],
        "timestamp": ["2024-01-01T00:00:00", "2024-01-01T00:00:00"]
    })


@pytest.fixture
def empty_df():
    """DataFrame kosong untuk testing error handling."""
    return pd.DataFrame()


# ══════════════════════════════════════════════════════════════════════════════
# TEST save_to_csv
# ══════════════════════════════════════════════════════════════════════════════

class TestSaveToCsv:

    def test_creates_csv_file(self, sample_df):
        """save_to_csv membuat file CSV di path yang diberikan."""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "output.csv")
            save_to_csv(sample_df, filepath)
            assert os.path.exists(filepath)

    def test_csv_has_correct_row_count(self, sample_df):
        """File CSV yang dibuat memiliki jumlah baris yang benar."""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "output.csv")
            save_to_csv(sample_df, filepath)
            loaded = pd.read_csv(filepath)
            assert len(loaded) == len(sample_df)

    def test_csv_has_correct_columns(self, sample_df):
        """File CSV memiliki kolom yang sama dengan DataFrame input."""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "output.csv")
            save_to_csv(sample_df, filepath)
            loaded = pd.read_csv(filepath)
            assert list(loaded.columns) == list(sample_df.columns)

    def test_csv_data_is_correct(self, sample_df):
        """Data yang tersimpan di CSV sama dengan data input."""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "output.csv")
            save_to_csv(sample_df, filepath)
            loaded = pd.read_csv(filepath)
            assert loaded["Title"].iloc[0] == "T-shirt 1"
            assert loaded["Price"].iloc[0] == pytest.approx(239840.0)

    def test_creates_directory_if_not_exists(self, sample_df):
        """save_to_csv membuat direktori jika belum ada."""
        with tempfile.TemporaryDirectory() as tmpdir:
            nested_path = os.path.join(tmpdir, "subdir", "output.csv")
            save_to_csv(sample_df, nested_path)
            assert os.path.exists(nested_path)

    def test_raises_on_empty_dataframe(self, empty_df):
        """save_to_csv raise ValueError jika DataFrame kosong."""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "empty.csv")
            with pytest.raises(ValueError, match="kosong"):
                save_to_csv(empty_df, filepath)

    def test_raises_on_non_dataframe_input(self):
        """save_to_csv raise TypeError jika input bukan DataFrame."""
        with pytest.raises(TypeError, match="DataFrame"):
            save_to_csv([{"Title": "test"}], "output.csv")

    def test_raises_on_none_input(self):
        """save_to_csv raise TypeError jika input None."""
        with pytest.raises(TypeError):
            save_to_csv(None, "output.csv")

    def test_csv_encoding_utf8(self, sample_df):
        """File CSV disimpan dengan encoding UTF-8."""
        df_with_unicode = sample_df.copy()
        df_with_unicode.loc[0, "Title"] = "Kaos Üñicode"
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "output.csv")
            save_to_csv(df_with_unicode, filepath)
            loaded = pd.read_csv(filepath, encoding="utf-8")
            assert loaded["Title"].iloc[0] == "Kaos Üñicode"

    def test_overwrites_existing_file(self, sample_df):
        """save_to_csv bisa menimpa file yang sudah ada."""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "output.csv")
            save_to_csv(sample_df, filepath)
            single_row_df = sample_df.head(1)
            save_to_csv(single_row_df, filepath)
            loaded = pd.read_csv(filepath)
            assert len(loaded) == 1

    def test_raises_ioerror_on_permission_denied(self, sample_df):
        """save_to_csv raise IOError jika permission denied."""
        with patch("utils.load.pd.DataFrame.to_csv",
                   side_effect=PermissionError("Permission denied")):
            with pytest.raises(IOError, match="Permission denied"):
                save_to_csv(sample_df, "output.csv")

    def test_raises_ioerror_on_os_error(self, sample_df):
        """save_to_csv raise IOError jika OS error."""
        with patch("utils.load.pd.DataFrame.to_csv",
                   side_effect=OSError("OS error")):
            with pytest.raises(IOError, match="Gagal menulis"):
                save_to_csv(sample_df, "output.csv")


# ══════════════════════════════════════════════════════════════════════════════
# TEST save_to_google_sheets
# ══════════════════════════════════════════════════════════════════════════════

class TestSaveToGoogleSheets:

    def test_raises_on_non_dataframe(self):
        """save_to_google_sheets raise TypeError jika bukan DataFrame."""
        with pytest.raises(TypeError):
            save_to_google_sheets("bukan dataframe")

    def test_raises_on_empty_dataframe(self, empty_df):
        """save_to_google_sheets raise ValueError jika DataFrame kosong."""
        with pytest.raises(ValueError, match="kosong"):
            save_to_google_sheets(empty_df)

    def test_raises_on_missing_credentials_file(self, sample_df):
        """save_to_google_sheets raise FileNotFoundError jika JSON tidak ada."""
        with pytest.raises(FileNotFoundError, match="google-sheets-api.json"):
            save_to_google_sheets(
                sample_df,
                credentials_path="non_existent_credentials.json"
            )

    def test_raises_on_missing_spreadsheet_id(self, sample_df, monkeypatch):
        """save_to_google_sheets raise ValueError jika SPREADSHEET_ID tidak diset."""
        monkeypatch.delenv("SPREADSHEET_ID", raising=False)
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            fake_creds_path = f.name
        try:
            with pytest.raises(ValueError, match="SPREADSHEET_ID"):
                save_to_google_sheets(sample_df, credentials_path=fake_creds_path)
        finally:
            os.unlink(fake_creds_path)

    @patch("utils.load.gspread.authorize")
    @patch("utils.load.Credentials.from_service_account_file")
    def test_opens_spreadsheet_by_key(
        self, mock_creds, mock_authorize, sample_df, monkeypatch
    ):
        """save_to_google_sheets membuka spreadsheet via open_by_key."""
        monkeypatch.setenv("SPREADSHEET_ID", "fake-sheet-id-123")

        mock_client = MagicMock()
        mock_authorize.return_value = mock_client

        mock_spreadsheet = MagicMock()
        mock_spreadsheet.title = "Test Sheet"
        mock_spreadsheet.url = "https://docs.google.com/spreadsheets/test"
        mock_client.open_by_key.return_value = mock_spreadsheet

        mock_worksheet = MagicMock()
        mock_spreadsheet.worksheet.return_value = mock_worksheet

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            fake_creds_path = f.name
        try:
            save_to_google_sheets(sample_df, credentials_path=fake_creds_path)
            mock_client.open_by_key.assert_called_once_with("fake-sheet-id-123")
        finally:
            os.unlink(fake_creds_path)

    @patch("utils.load.gspread.authorize")
    @patch("utils.load.Credentials.from_service_account_file")
    def test_raises_if_spreadsheet_id_not_found(
        self, mock_creds, mock_authorize, sample_df, monkeypatch
    ):
        """save_to_google_sheets raise FileNotFoundError jika ID tidak ditemukan."""
        import gspread
        monkeypatch.setenv("SPREADSHEET_ID", "invalid-id")

        mock_client = MagicMock()
        mock_authorize.return_value = mock_client
        mock_client.open_by_key.side_effect = gspread.SpreadsheetNotFound

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            fake_creds_path = f.name
        try:
            with pytest.raises(FileNotFoundError, match="invalid-id"):
                save_to_google_sheets(sample_df, credentials_path=fake_creds_path)
        finally:
            os.unlink(fake_creds_path)

    @patch("utils.load.gspread.authorize")
    @patch("utils.load.Credentials.from_service_account_file")
    def test_creates_worksheet_if_not_found(
        self, mock_creds, mock_authorize, sample_df, monkeypatch
    ):
        """Jika worksheet tidak ditemukan, worksheet baru dibuat."""
        import gspread
        monkeypatch.setenv("SPREADSHEET_ID", "fake-id")

        mock_client = MagicMock()
        mock_authorize.return_value = mock_client

        mock_spreadsheet = MagicMock()
        mock_spreadsheet.title = "Test Sheet"
        mock_spreadsheet.url = "https://docs.google.com/spreadsheets/test"
        mock_client.open_by_key.return_value = mock_spreadsheet

        mock_worksheet = MagicMock()
        mock_spreadsheet.worksheet.side_effect = gspread.WorksheetNotFound
        mock_spreadsheet.add_worksheet.return_value = mock_worksheet

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            fake_creds_path = f.name
        try:
            save_to_google_sheets(sample_df, credentials_path=fake_creds_path)
            mock_spreadsheet.add_worksheet.assert_called_once()
        finally:
            os.unlink(fake_creds_path)

    @patch("utils.load.gspread.authorize")
    @patch("utils.load.Credentials.from_service_account_file")
    def test_data_written_to_worksheet(
        self, mock_creds, mock_authorize, sample_df, monkeypatch
    ):
        """Data ditulis ke worksheet melalui update()."""
        monkeypatch.setenv("SPREADSHEET_ID", "fake-id")

        mock_client = MagicMock()
        mock_authorize.return_value = mock_client

        mock_spreadsheet = MagicMock()
        mock_spreadsheet.title = "Test Sheet"
        mock_spreadsheet.url = "https://docs.google.com/spreadsheets/test"
        mock_client.open_by_key.return_value = mock_spreadsheet

        mock_worksheet = MagicMock()
        mock_spreadsheet.worksheet.return_value = mock_worksheet

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            fake_creds_path = f.name
        try:
            save_to_google_sheets(sample_df, credentials_path=fake_creds_path)
            mock_worksheet.update.assert_called_once()
            # update() dipanggil dengan header + data rows
            args = mock_worksheet.update.call_args[0][0]
            assert args[0] == list(sample_df.columns)   # baris 1 = header
            assert len(args) == len(sample_df) + 1      # header + data
        finally:
            os.unlink(fake_creds_path)

    @patch("utils.load.gspread.authorize")
    @patch("utils.load.Credentials.from_service_account_file")
    def test_raises_on_api_error(
        self, mock_creds, mock_authorize, sample_df, monkeypatch
    ):
        """save_to_google_sheets raise Exception jika API/connection error."""
        monkeypatch.setenv("SPREADSHEET_ID", "fake-id")

        mock_client = MagicMock()
        mock_authorize.return_value = mock_client
        # Simulasi error umum yang bukan FileNotFoundError/ValueError
        mock_client.open_by_key.side_effect = Exception("Simulated API failure")

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            fake_creds_path = f.name
        try:
            with pytest.raises(Exception):
                save_to_google_sheets(sample_df, credentials_path=fake_creds_path)
        finally:
            os.unlink(fake_creds_path)


# ══════════════════════════════════════════════════════════════════════════════
# TEST save_to_postgresql
# ══════════════════════════════════════════════════════════════════════════════

class TestSaveToPostgreSQL:

    def test_raises_on_non_dataframe(self):
        """save_to_postgresql raise TypeError jika bukan DataFrame."""
        with pytest.raises(TypeError):
            save_to_postgresql("bukan dataframe")

    def test_raises_on_empty_dataframe(self, empty_df):
        """save_to_postgresql raise ValueError jika DataFrame kosong."""
        with pytest.raises(ValueError, match="kosong"):
            save_to_postgresql(empty_df)

    def test_raises_on_missing_db_config(self, sample_df, monkeypatch):
        """save_to_postgresql raise ValueError jika env DB tidak lengkap."""
        monkeypatch.delenv("DB_NAME", raising=False)
        monkeypatch.delenv("DB_USER", raising=False)
        monkeypatch.delenv("DB_PASSWORD", raising=False)
        with pytest.raises(ValueError, match="tidak lengkap"):
            save_to_postgresql(sample_df)

    @patch("utils.load.create_engine")
    def test_calls_to_sql_with_correct_args(self, mock_engine, sample_df, monkeypatch):
        """save_to_postgresql memanggil df.to_sql() dengan parameter yang benar."""
        monkeypatch.setenv("DB_HOST", "localhost")
        monkeypatch.setenv("DB_PORT", "5432")
        monkeypatch.setenv("DB_NAME", "test_db")
        monkeypatch.setenv("DB_USER", "test_user")
        monkeypatch.setenv("DB_PASSWORD", "test_pass")

        mock_engine_instance = MagicMock()
        mock_engine.return_value = mock_engine_instance
        mock_conn = MagicMock()
        mock_engine_instance.connect.return_value.__enter__ = MagicMock(
            return_value=mock_conn
        )
        mock_engine_instance.connect.return_value.__exit__ = MagicMock(
            return_value=False
        )

        with patch.object(sample_df.__class__, "to_sql") as mock_to_sql:
            save_to_postgresql(sample_df, table_name="test_table")
            mock_to_sql.assert_called_once_with(
                name="test_table",
                con=mock_engine_instance,
                if_exists="replace",
                index=False,
                method="multi",
            )

    @patch("utils.load.create_engine")
    def test_builds_correct_connection_string(
        self, mock_engine, sample_df, monkeypatch
    ):
        """save_to_postgresql membangun connection string yang benar."""
        monkeypatch.setenv("DB_HOST", "myhost")
        monkeypatch.setenv("DB_PORT", "5433")
        monkeypatch.setenv("DB_NAME", "mydb")
        monkeypatch.setenv("DB_USER", "myuser")
        monkeypatch.setenv("DB_PASSWORD", "mypass")

        mock_engine_instance = MagicMock()
        mock_engine.return_value = mock_engine_instance
        mock_conn = MagicMock()
        mock_engine_instance.connect.return_value.__enter__ = MagicMock(
            return_value=mock_conn
        )
        mock_engine_instance.connect.return_value.__exit__ = MagicMock(
            return_value=False
        )

        with patch.object(sample_df.__class__, "to_sql"):
            save_to_postgresql(sample_df)

        expected = "postgresql+psycopg2://myuser:mypass@myhost:5433/mydb"
        mock_engine.assert_called_once_with(expected)

    @patch("utils.load.create_engine")
    def test_raises_exception_on_connection_failure(
        self, mock_engine, sample_df, monkeypatch
    ):
        """save_to_postgresql raise Exception jika koneksi gagal."""
        monkeypatch.setenv("DB_HOST", "badhost")
        monkeypatch.setenv("DB_PORT", "5432")
        monkeypatch.setenv("DB_NAME", "db")
        monkeypatch.setenv("DB_USER", "user")
        monkeypatch.setenv("DB_PASSWORD", "pass")

        mock_engine_instance = MagicMock()
        mock_engine.return_value = mock_engine_instance
        mock_engine_instance.connect.side_effect = Exception("Connection refused")

        with pytest.raises(Exception, match="Gagal menyimpan ke PostgreSQL"):
            save_to_postgresql(sample_df)
