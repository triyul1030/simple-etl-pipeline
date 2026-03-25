"""
test_extract.py — Unit test untuk modul utils/extract.py
"""

import pytest
from unittest.mock import patch, MagicMock
from utils.extract import scrape_page, scrape_all_pages


# ── HTML fixture untuk mock response ─────────────────────────────────────────

MOCK_HTML = """
<html><body>
  <div class="collection-card">
    <div class="product-details">
      <h3 class="product-title">T-shirt 1</h3>
      <div class="price-container"><span class="price">$14.99</span></div>
      <p style="font-size: 14px; color: #777;">Rating: ⭐ 4.5 / 5</p>
      <p style="font-size: 14px; color: #777;">3 Colors</p>
      <p style="font-size: 14px; color: #777;">Size: M</p>
      <p style="font-size: 14px; color: #777;">Gender: Men</p>
    </div>
  </div>
  <div class="collection-card">
    <div class="product-details">
      <h3 class="product-title">Hoodie 2</h3>
      <div class="price-container"><span class="price">$29.99</span></div>
      <p style="font-size: 14px; color: #777;">Rating: ⭐ 3.8 / 5</p>
      <p style="font-size: 14px; color: #777;">5 Colors</p>
      <p style="font-size: 14px; color: #777;">Size: L</p>
      <p style="font-size: 14px; color: #777;">Gender: Women</p>
    </div>
  </div>
</body></html>
"""

EMPTY_HTML = """
<html><body>
  <h2>Fashion Products</h2>
</body></html>
"""


# ── Test scrape_page ──────────────────────────────────────────────────────────

class TestScrapePage:

    @patch("utils.extract.requests.get")
    def test_scrape_page_returns_list(self, mock_get):
        """scrape_page mengembalikan list."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = MOCK_HTML
        mock_get.return_value = mock_resp

        result = scrape_page("https://fashion-studio.dicoding.dev/")
        assert isinstance(result, list)

    @patch("utils.extract.requests.get")
    def test_scrape_page_correct_count(self, mock_get):
        """scrape_page mengambil semua product card di halaman."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = MOCK_HTML
        mock_get.return_value = mock_resp

        result = scrape_page("https://fashion-studio.dicoding.dev/")
        assert len(result) == 2

    @patch("utils.extract.requests.get")
    def test_scrape_page_field_title(self, mock_get):
        """Setiap produk memiliki field 'Title'."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = MOCK_HTML
        mock_get.return_value = mock_resp

        result = scrape_page("https://fashion-studio.dicoding.dev/")
        assert result[0]["Title"] == "T-shirt 1"
        assert result[1]["Title"] == "Hoodie 2"

    @patch("utils.extract.requests.get")
    def test_scrape_page_field_price(self, mock_get):
        """Setiap produk memiliki field 'Price'."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = MOCK_HTML
        mock_get.return_value = mock_resp

        result = scrape_page("https://fashion-studio.dicoding.dev/")
        assert result[0]["Price"] == "$14.99"

    @patch("utils.extract.requests.get")
    def test_scrape_page_field_rating(self, mock_get):
        """Setiap produk memiliki field 'Rating'."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = MOCK_HTML
        mock_get.return_value = mock_resp

        result = scrape_page("https://fashion-studio.dicoding.dev/")
        assert result[0]["Rating"] is not None

    @patch("utils.extract.requests.get")
    def test_scrape_page_field_colors(self, mock_get):
        """Setiap produk memiliki field 'Colors'."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = MOCK_HTML
        mock_get.return_value = mock_resp

        result = scrape_page("https://fashion-studio.dicoding.dev/")
        assert "Colors" in result[0]["Colors"]

    @patch("utils.extract.requests.get")
    def test_scrape_page_field_size(self, mock_get):
        """Setiap produk memiliki field 'Size' dengan prefix 'Size:'."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = MOCK_HTML
        mock_get.return_value = mock_resp

        result = scrape_page("https://fashion-studio.dicoding.dev/")
        assert result[0]["Size"].startswith("Size:")

    @patch("utils.extract.requests.get")
    def test_scrape_page_field_gender(self, mock_get):
        """Setiap produk memiliki field 'Gender' dengan prefix 'Gender:'."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = MOCK_HTML
        mock_get.return_value = mock_resp

        result = scrape_page("https://fashion-studio.dicoding.dev/")
        assert result[0]["Gender"].startswith("Gender:")

    @patch("utils.extract.requests.get")
    def test_scrape_page_has_timestamp(self, mock_get):
        """Setiap produk memiliki field 'timestamp'."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = MOCK_HTML
        mock_get.return_value = mock_resp

        result = scrape_page("https://fashion-studio.dicoding.dev/")
        assert "timestamp" in result[0]
        assert result[0]["timestamp"] is not None

    @patch("utils.extract.requests.get")
    def test_scrape_page_empty_page_returns_empty_list(self, mock_get):
        """Halaman tanpa product card mengembalikan list kosong."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = EMPTY_HTML
        mock_get.return_value = mock_resp

        result = scrape_page("https://fashion-studio.dicoding.dev/")
        assert result == []

    @patch("utils.extract.requests.get")
    def test_scrape_page_raises_on_non_200(self, mock_get):
        """scrape_page raise ValueError saat status bukan 200."""
        mock_resp = MagicMock()
        mock_resp.status_code = 404
        mock_get.return_value = mock_resp

        with pytest.raises(ValueError, match="HTTP Status"):
            scrape_page("https://fashion-studio.dicoding.dev/notfound")

    @patch("utils.extract.requests.get")
    def test_scrape_page_raises_on_connection_error(self, mock_get):
        """scrape_page raise saat koneksi gagal."""
        import requests as req
        mock_get.side_effect = req.exceptions.ConnectionError("Koneksi gagal")

        with pytest.raises(req.exceptions.ConnectionError):
            scrape_page("https://fashion-studio.dicoding.dev/")

    @patch("utils.extract.requests.get")
    def test_scrape_page_raises_on_timeout(self, mock_get):
        """scrape_page raise saat terjadi timeout."""
        import requests as req
        mock_get.side_effect = req.exceptions.Timeout("Timeout")

        with pytest.raises(req.exceptions.Timeout):
            scrape_page("https://fashion-studio.dicoding.dev/")


# ── Test scrape_all_pages ─────────────────────────────────────────────────────

class TestScrapeAllPages:

    @patch("utils.extract.scrape_page")
    def test_scrape_all_pages_returns_list(self, mock_scrape_page):
        """scrape_all_pages mengembalikan list."""
        mock_scrape_page.return_value = [
            {"Title": "T-shirt 1", "Price": "$10.00",
             "Rating": "4.5 / 5", "Colors": "3 Colors",
             "Size": "Size: M", "Gender": "Gender: Men",
             "timestamp": "2024-01-01"}
        ]
        result = scrape_all_pages(total_pages=2)
        assert isinstance(result, list)

    @patch("utils.extract.scrape_page")
    def test_scrape_all_pages_aggregates_correctly(self, mock_scrape_page):
        """scrape_all_pages mengumpulkan data dari semua halaman."""
        mock_scrape_page.return_value = [
            {"Title": "T-shirt 1", "Price": "$10.00",
             "Rating": "4.5 / 5", "Colors": "3 Colors",
             "Size": "Size: M", "Gender": "Gender: Men",
             "timestamp": "2024-01-01"}
        ]
        result = scrape_all_pages(total_pages=3)
        # 3 halaman × 1 produk per halaman = 3 total
        assert len(result) == 3

    @patch("utils.extract.scrape_page")
    def test_scrape_all_pages_continues_on_error(self, mock_scrape_page):
        """scrape_all_pages tidak boleh berhenti total jika satu halaman error."""
        import requests as req
        mock_scrape_page.side_effect = [
            req.exceptions.ConnectionError("error"),
            [{"Title": "T-shirt 1", "Price": "$10.00",
              "Rating": "4.5 / 5", "Colors": "3 Colors",
              "Size": "Size: M", "Gender": "Gender: Men",
              "timestamp": "2024-01-01"}]
        ]
        result = scrape_all_pages(total_pages=2)
        assert len(result) == 1
