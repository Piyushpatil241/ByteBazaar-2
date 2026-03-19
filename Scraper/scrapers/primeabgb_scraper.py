#!/usr/bin/env python3
"""
primeabgb_scraper.py

Scraper for https://www.primeabgb.com
- Crawls all defined categories
- Handles pagination (/page/N/)
- Extracts name, price, URL, image, availability
- Normalizes category names
- Saves results into ./data/primeabgb.json
"""

import requests
import time
import json
import logging
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from random import uniform

# ------------------ CONFIG ------------------
BASE_URL = "https://www.primeabgb.com"
CATEGORIES = [
    "https://www.primeabgb.com/buy-online-price-india/cpu-processor/",
    "https://www.primeabgb.com/buy-online-price-india/motherboards/",
    "https://www.primeabgb.com/buy-online-price-india/graphic-cards-gpu/",
    "https://www.primeabgb.com/buy-online-price-india/ram-memory/",
    "https://www.primeabgb.com/buy-online-price-india/internal-hard-drive/",
    "https://www.primeabgb.com/buy-online-price-india/ssd/",
    "https://www.primeabgb.com/buy-online-price-india/led-monitors/",
    "https://www.primeabgb.com/buy-online-price-india/power-supplies-smps/",
    "https://www.primeabgb.com/buy-online-price-india/gaming-headset/",
    "https://www.primeabgb.com/buy-online-price-india/gaming-wireless-routers/",
    "https://www.primeabgb.com/buy-online-price-india/pc-cases-cabinet/",
    "https://www.primeabgb.com/buy-online-price-india/cpu-cooler/",
    "https://www.primeabgb.com/buy-online-price-india/keyboard/",
    "https://www.primeabgb.com/buy-online-price-india/mouse-mice/",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:135.0) Gecko/20100101 Firefox/135.0",
    "Accept-Language": "en-US,en;q=0.5",
    "DNT": "1",
}
REQUEST_DELAY = (0.8, 1.6)  # random delay range in seconds

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

# ------------------ CATEGORY NORMALIZATION ------------------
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
    """Normalize raw category name or slug."""
    if not raw:
        return "unknown"
    raw = raw.lower().strip().replace("_", "-").replace(" ", "-")
    for canonical, variants in CATEGORY_MAP.items():
        for v in variants:
            if v in raw:
                return canonical
    return raw


# ------------------ HELPERS ------------------
def get_soup(url: str):
    """Fetch page and return BeautifulSoup object"""
    for attempt in range(3):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=20)
            if resp.status_code == 200:
                return BeautifulSoup(resp.text, "html.parser")
            else:
                logging.warning(f"⚠️ {resp.status_code} on {url}")
                return None
        except Exception as e:
            logging.warning(f"Retry {attempt+1}/3 for {url} due to {e}")
            time.sleep(2)
    return None


def parse_price(text: str):
    """Clean price string"""
    if not text:
        return None
    cleaned = (
        text.replace("₹", "")
        .replace(",", "")
        .replace("Rs.", "")
        .replace("Call for Price", "")
        .strip()
    )
    try:
        return f"₹{float(cleaned):,.0f}"
    except ValueError:
        return text.strip()


def extract_products(soup, category_url: str):
    """Parse all products on a page"""
    products = []
    product_cards = soup.select("div.product.type-product")

    # derive normalized category from URL
    category_slug = urlparse(category_url).path.strip("/").split("/")[-1]
    normalized_cat = normalize_category(category_slug)

    for card in product_cards:
        # Title and URL
        name_tag = card.select_one("h3.product-title a")
        name = name_tag.get_text(strip=True) if name_tag else None
        url = name_tag["href"] if name_tag and name_tag.has_attr("href") else None

        # Image
        img_tag = card.select_one(".product-image img")
        image = img_tag.get("data-src") or img_tag.get("src") if img_tag else None

        # Price
        price_new = card.select_one(".price ins bdi")
        price_old = card.select_one(".price del bdi")
        price_call = card.select_one(".price strong")

        if price_call and "Call" in price_call.text:
            price = "Call for Price"
            original_price = None
        else:
            price = parse_price(price_new.get_text()) if price_new else "Call for Price"
            original_price = parse_price(price_old.get_text()) if price_old else None

        # Availability
        availability = "In Stock" if "instock" in card.get("class", []) else "Out of Stock"

        if not name or not url:
            continue

        products.append({
            "category": normalized_cat,
            "name": name,
            "price": price,
            "old_price": original_price,
            "image": image,
            "url": url,
            "availability": availability,
            "brand": "Unknown",
            "currency": "INR",
            "site": "primeabgb",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        })

    return products


def scrape_category(category_url: str):
    """Scrape all pages in a category"""
    all_products = []
    page = 1
    category_slug = category_url.strip("/").split("/")[-1]
    normalized_cat = normalize_category(category_slug)

    logging.info(f"🔍 Scraping category: {normalized_cat}")

    while True:
        url = category_url if page == 1 else f"{category_url}page/{page}/"
        soup = get_soup(url)
        if not soup:
            logging.warning(f"🛑 Failed to load page {page} ({normalized_cat})")
            break

        products = extract_products(soup, category_url)
        if not products:
            logging.info(f"🛑 No products found on page {page} ({normalized_cat})")
            break

        # Deduplication
        urls = {p["url"] for p in all_products}
        new_products = [p for p in products if p["url"] not in urls]
        if not new_products:
            logging.info(f"🔁 Duplicate page detected at page {page} ({normalized_cat}), stopping pagination.")
            break

        all_products.extend(new_products)
        logging.info(f"✅ Page {page}: Found {len(new_products)} products (total: {len(all_products)})")

        page += 1
        time.sleep(uniform(*REQUEST_DELAY))

    logging.info(f"🏁 Done {normalized_cat}: {len(all_products)} unique products total.")
    return all_products


def save_json(data, filename):
    """Save data to JSON"""
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    logging.info(f"💾 Saved {len(data)} items → {filename}")


# ------------------ MAIN ------------------
if __name__ == "__main__":
    all_data = []

    for cat_url in CATEGORIES:
        products = scrape_category(cat_url)
        if not products:
            logging.info(f"⏭️ Skipping {cat_url} (no products found)")
            continue
        all_data.extend(products)

    save_json(all_data, "./data/primeabgb.json")
    logging.info(f"🎉 Completed full PrimeABGB scrape — {len(all_data)} products total.")
