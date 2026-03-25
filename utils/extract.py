import requests
from bs4 import BeautifulSoup
from datetime import datetime
import logging
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

BASE_URL = "https://fashion-studio.dicoding.dev"


def scrape_page(url: str) -> list[dict]:
    """
    Scrape satu halaman dari fashion-studio.dicoding.dev.

    Args:
        url (str): URL halaman yang akan di-scrape.

    Returns:
        list[dict]: List berisi dict dengan field Title, Price, Rating,
                    Colors, Size, Gender, dan timestamp.

    Raises:
        requests.exceptions.RequestException: Jika terjadi kesalahan koneksi.
        ValueError: Jika response HTTP bukan 200.
    """
    try:
        response = requests.get(url, timeout=10)

        if response.status_code != 200:
            raise ValueError(
                f"Gagal mengakses {url}. "
                f"HTTP Status: {response.status_code}"
            )

        soup = BeautifulSoup(response.text, "html.parser")
        products = []
        timestamp = datetime.now().isoformat()

        product_cards = soup.select("div.collection-card")

        if not product_cards:
            logger.warning(f"Tidak ada product card ditemukan di: {url}")
            return products

        for card in product_cards:
            try:
                title_el = card.select_one("h3.product-title")
                title = title_el.get_text(strip=True) if title_el else None

                price_el = card.select_one("span.price")
                if price_el:
                    # Harga normal: <span class="price">$xx.xx</span>
                    price = price_el.get_text(strip=True)
                else:
                    # Harga tidak tersedia: plain <p> dengan teks "Price Unavailable"
                    price_container = card.select_one("div.price-container")
                    if price_container:
                        price = price_container.get_text(strip=True) or None
                    else:
                        price = "Price Unavailable"


                # Rating, Colors, Size, Gender are plain <p> tags inside
                # div.product-details — identified by text content, no class.
                details = card.select("div.product-details p")
                rating_text = None
                colors = None
                size = None
                gender = None

                for p in details:
                    text = p.get_text(strip=True)
                    if text.startswith("Rating:"):
                        rating_text = text
                    elif "Colors" in text:
                        colors = text
                    elif text.startswith("Size:"):
                        size = text
                    elif text.startswith("Gender:"):
                        gender = text

                products.append({
                    "Title": title,
                    "Price": price,
                    "Rating": rating_text,
                    "Colors": colors,
                    "Size": size,
                    "Gender": gender,
                    "timestamp": timestamp
                })

            except Exception as e:
                logger.error(f"Error parsing satu produk di {url}: {e}")
                continue

        return products

    except requests.exceptions.ConnectionError as e:
        logger.error(f"Koneksi gagal ke {url}: {e}")
        raise
    except requests.exceptions.Timeout as e:
        logger.error(f"Request timeout ke {url}: {e}")
        raise
    except requests.exceptions.RequestException as e:
        logger.error(f"Request error ke {url}: {e}")
        raise
    except ValueError as e:
        logger.error(str(e))
        raise


def scrape_all_pages(base_url: str = BASE_URL, total_pages: int = 50) -> list[dict]:
    """
    Scrape seluruh halaman fashion-studio.dicoding.dev.

    Args:
        base_url (str): URL dasar website.
        total_pages (int): Jumlah total halaman yang akan di-scrape.

    Returns:
        list[dict]: Semua data produk dari seluruh halaman.
    """
    all_products = []

    for page_num in range(1, total_pages + 1):
        if page_num == 1:
            url = base_url
        else:
            url = f"{base_url}/page{page_num}"

        logger.info(f"Scraping halaman {page_num}/{total_pages}: {url}")

        try:
            products = scrape_page(url)
            all_products.extend(products)
            logger.info(
                f"  → Berhasil mengambil {len(products)} produk "
                f"(total: {len(all_products)})"
            )
            time.sleep(0.3)

        except Exception as e:
            logger.error(
                f"Halaman {page_num} dilewati karena error: {e}"
            )
            continue

    logger.info(
        f"Scraping selesai. Total data terkumpul: {len(all_products)} baris."
    )
    return all_products
