#!/usr/bin/env python3
"""
md_scraper_fast.py — Normalized & Consistent JSON Output
"""

import requests
import time
import json
import logging
from bs4 import BeautifulSoup
from typing import List, Dict, Any, Optional
import hashlib

BASE_URL = "https://mdcomputers.in"
CATEGORIES = [
    "custom-liquid-cooling",
    "processor",
    "cpu-cooler",
    "motherboard",
    "graphics-card",
    "ram",
    "storage",
    "smps",
    "cabinet",
    "monitor",
    "peripherals",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:135.0) Gecko/20100101 Firefox/135.0",
    "Accept-Language": "en-US,en;q=0.5",
    "DNT": "1",
}

REQUEST_DELAY = 0.8
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

# ---------------- CATEGORY NORMALIZATION ----------------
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
    """Normalize category slug to a consistent canonical form."""
    if not raw:
        return "unknown"
    raw = raw.lower().strip().replace("_", "-").replace(" ", "-")
    for canonical, variants in CATEGORY_MAP.items():
        for v in variants:
            if v in raw:
                return canonical
    return raw


# ---------------- SCRAPER HELPERS ----------------
def get_soup(url: str) -> Optional[BeautifulSoup]:
    """Fetch URL and return BeautifulSoup object"""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        if resp.status_code != 200:
            logging.warning(f"⚠️ Failed {resp.status_code}: {url}")
            return None
        return BeautifulSoup(resp.text, "html.parser")
    except Exception as e:
        logging.error(f"❌ Error fetching {url}: {e}")
        return None


def parse_price(text: Optional[str]) -> Optional[float]:
    """Clean and convert price string to float"""
    if not text:
        return None
    cleaned = text.replace("₹", "").replace(",", "").replace("Rs.", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return None


def scrape_category(category_slug: str) -> List[Dict[str, Any]]:
    """Scrape all products in a category (paged) — de-duplicates correctly."""
    normalized_cat = normalize_category(category_slug)
    logging.info(f"🔍 Scraping category: {normalized_cat}")

    all_products: List[Dict[str, Any]] = []
    seen_urls: set[str] = set()
    page = 1
    last_page_hash: Optional[str] = None

    while True:
        url = f"{BASE_URL}/catalog/{category_slug}?page={page}"
        soup = get_soup(url)
        if not soup:
            break

        cards = soup.select(".retrinapro-productlist-all_products_design")
        if not cards:
            logging.info(f"🛑 No products found on page {page} ({normalized_cat})")
            break

        # Detect duplicate pages
        product_names: list[str] = []
        for c in cards:
            name_el = c.select_one("h3.product-entities-title a")
            if name_el:
                product_names.append(name_el.get_text(strip=True))
                
        current_hash = hashlib.md5("".join(product_names).encode()).hexdigest()
        if current_hash == last_page_hash:
            logging.info(f"🔁 Duplicate page detected at page {page} ({normalized_cat}), stopping pagination.")
            break
        last_page_hash = current_hash

        logging.info(f"✅ Page {page}: Found {len(cards)} products")

        for card in cards:
            name_tag = card.select_one("h3.product-entities-title a")
            if not name_tag:
                continue

            raw_href = name_tag.get("href")
            if not raw_href:
                continue
            href_str = str(raw_href)
            product_url = href_str if href_str.startswith("http") else f"{BASE_URL}/{href_str.lstrip('/')}"

            # Skip duplicates
            if product_url in seen_urls:
                continue
            seen_urls.add(product_url)

            img_tag = card.select_one("img")
            image_url = img_tag.get("src") if img_tag and img_tag.has_attr("src") else None

            price_new = card.select_one(".price .ins .amount")
            price_old = card.select_one(".price .del .amount")

            price_discounted = parse_price(price_new.get_text(strip=True) if price_new else "")
            price_original = parse_price(price_old.get_text(strip=True) if price_old else "")


            product = {
                "name": name_tag.get_text(strip=True),
                "url": product_url,
                "price": price_discounted or price_original,
                "old_price": price_original,
                "currency": "INR",
                "category": normalized_cat,
                "availability": "Unknown",
                "brand": "Unknown",
                "image": image_url,
                "site": "mdcomputers",
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
            }
            all_products.append(product)

        page += 1
        time.sleep(REQUEST_DELAY)

    logging.info(f"🏁 Done {normalized_cat}: {len(all_products)} unique products total")
    return all_products


def save_json(data: List[Dict[str, Any]], filename: str):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    logging.info(f"💾 Saved {len(data)} items → {filename}")


if __name__ == "__main__":
    all_data: List[Dict[str, Any]] = []

    for cat in CATEGORIES:
        products = scrape_category(cat)
        if not products:
            logging.info(f"⏭️ Skipping {cat} (no products found)")
            continue
        all_data.extend(products)

    save_json(all_data, "./data/mdcomputer.json")
    logging.info(f"🎉 Completed full MDComputers scrape — {len(all_data)} products total.")
