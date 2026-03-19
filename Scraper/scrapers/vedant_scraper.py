#!/usr/bin/env python3
"""
vedant_scraper.py

Scraper for https://www.vedantcomputers.com
- Crawls all defined categories
- Normalizes category names
- Handles pagination
- Extracts product name, price, image, URL
- Saves into ./data/vedant.json
"""

import requests
from bs4 import BeautifulSoup
import json
import time
import logging
from urllib.parse import urljoin

# ==============================
# Setup
# ==============================
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s"
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:135.0) Gecko/20100101 Firefox/135.0",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
}

CATEGORIES = {
    "processor": "https://www.vedantcomputers.com/pc-components/processor",
    "motherboard": "https://www.vedantcomputers.com/pc-components/motherboard",
    "memory": "https://www.vedantcomputers.com/pc-components/memory",
    "graphics-cards": "https://www.vedantcomputers.com/pc-components/graphics-cards/gpu",
    "smps": "https://www.vedantcomputers.com/pc-components/power-supply-units/smps",
    "cpu-cooler": "https://www.vedantcomputers.com/pc-components/fans-and-cooling/cpu-cooler",
    "case-fan": "https://www.vedantcomputers.com/pc-components/fans-and-cooling/case-fan",
    "ssd": "https://www.vedantcomputers.com/pc-components/storage/solid-state-drive",
    "hdd": "https://www.vedantcomputers.com/pc-components/storage/hard-disk-drive",
    "cabinet": "https://www.vedantcomputers.com/pc-components/chassis/cabinet",
    "monitor": "https://www.vedantcomputers.com/pc-peripherals/output-devices/monitor",
    "keyboard": "https://www.vedantcomputers.com/pc-peripherals/input-devices/keyboard",
    "mouse": "https://www.vedantcomputers.com/pc-peripherals/input-devices/mouse",
    "headset": "https://www.vedantcomputers.com/pc-peripherals/output-devices/headset",
    "speaker": "https://www.vedantcomputers.com/pc-peripherals/output-devices/speaker",
}

OUTPUT_PATH = "./data/vedant.json"

# ==============================
# Category Normalization
# ==============================
CATEGORY_MAP = {
    "processor": ["cpu", "processor", "cpu-processor"],
    "motherboard": ["motherboard"],
    "memory": ["ram", "memory"],
    "graphics-card": ["gpu", "graphics", "graphic-card", "graphic-cards", "graphic-cards-gpu", "graphics-cards"],
    "power-supply": ["smps", "power-supply", "power-supply-units"],
    "cpu-cooler": ["cpu-cooler", "cooler"],
    "case-fan": ["case-fan", "fan"],
    "storage": ["ssd", "hdd", "storage", "hard-disk-drive", "solid-state-drive"],
    "cabinet": ["chassis", "cabinet", "pc-cases"],
    "monitor": ["monitor", "led-monitors"],
    "keyboard": ["keyboard"],
    "mouse": ["mouse", "mice"],
    "headset": ["headset"],
    "speaker": ["speaker", "speakers"],
    "ups": ["ups"],
}

def normalize_category(raw: str) -> str:
    """Normalize category name or URL slug into a canonical form."""
    if not raw:
        return "unknown"
    raw = raw.lower().strip().replace("_", "-").replace(" ", "-")
    for canonical, variants in CATEGORY_MAP.items():
        for v in variants:
            if v in raw:
                return canonical
    return raw  # fallback if not matched


# ==============================
# Helpers
# ==============================
def fetch_page(url):
    """Fetch a page with retries and headers."""
    for attempt in range(3):
        try:
            res = requests.get(url, headers=HEADERS, timeout=25)
            if res.status_code == 200:
                return res.text
            else:
                logging.warning(f"⚠️ {res.status_code} on {url}")
        except requests.RequestException as e:
            logging.warning(f"⚠️ Request failed ({e}), retrying...")
            time.sleep(2)
    return None


def get_total_pages(soup):
    """Find total number of pages."""
    pages = 1
    for a in soup.select("ul.pagination a[href*='?page=']"):
        try:
            n = int(a.text.strip())
            if n > pages:
                pages = n
        except:
            continue
    return pages


def extract_products(soup, category_name):
    """Extract all products from a single page."""
    products = []
    normalized_cat = normalize_category(category_name)

    for card in soup.select(".product-thumb, .product-layout"):
        name_el = card.select_one(".caption .name a")
        if not name_el:
            continue
        name = name_el.text.strip()
        url = name_el["href"]

        img_el = card.select_one(".image img")
        image = None
        if img_el:
            image = img_el.get("src") or img_el.get("data-src")
            if image and image.startswith("//"):
                image = "https:" + image

        price_new = card.select_one(".price .price-new")
        price_old = card.select_one(".price .price-old")
        price = price_new.text.strip() if price_new else None
        old_price = price_old.text.strip() if price_old else None

        products.append({
            "name": name,
            "url": url,
            "price": price,
            "old_price": old_price,
            "image": image,
            "category": normalized_cat,
            "currency": "INR",
            "availability": "Unknown",
            "brand": "Unknown",
            "site": "vedantcomputers",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        })
    return products


# ==============================
# Main Scraper
# ==============================
def scrape_category(name, url):
    logging.info(f"🔍 Scraping category: {name}")
    all_products = []
    normalized_cat = normalize_category(name)

    html = fetch_page(url)
    if not html:
        logging.warning(f"🛑 Failed to load {url}")
        return []

    soup = BeautifulSoup(html, "html.parser")
    total_pages = get_total_pages(soup)
    logging.info(f"📄 Found {total_pages} pages for {name}")

    for page in range(1, total_pages + 1):
        page_url = f"{url}?page={page}" if page > 1 else url
        html = fetch_page(page_url)
        if not html:
            logging.warning(f"⚠️ Skipping page {page} ({name})")
            continue

        soup = BeautifulSoup(html, "html.parser")
        products = extract_products(soup, normalized_cat)
        logging.info(f"✅ Page {page}: Found {len(products)} products (total: {len(all_products) + len(products)})")
        all_products.extend(products)

        time.sleep(1.2)

    logging.info(f"🏁 Done {name}: {len(all_products)} unique products total.")
    return all_products


def main():
    all_data = []
    for cat_name, cat_url in CATEGORIES.items():
        items = scrape_category(cat_name, cat_url)
        if items:
            all_data.extend(items)
        else:
            logging.info(f"⏭️ Skipping {cat_name} (no products found)")

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)

    logging.info(f"💾 Saved {len(all_data)} items → {OUTPUT_PATH}")
    logging.info(f"🎉 Completed full VedantComputers scrape — {len(all_data)} products total.")


if __name__ == "__main__":
    main()
