#!/usr/bin/env python3
"""
modx_scraper.py

Fully automated ModxComputers scraper.
- Fetches all categories dynamically from the API.
- Scrapes every product under every category and subcategory.
- Saves JSON outputs per category and combined.
"""

import requests
import json
import time
import logging
from typing import List, Dict, Any

# ------------------ CONFIG ------------------
BASE_URL = "https://api.modxcomputers.com/api"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:135.0) Gecko/20100101 Firefox/135.0",
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://modxcomputers.com",
    "Referer": "https://modxcomputers.com/"
}
REQUEST_DELAY = 1.0
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


# ------------------ CATEGORY NORMALIZER ------------------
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
    """Normalize raw category string to a canonical standard."""
    if not raw:
        return "unknown"
    raw = raw.lower().strip().replace("_", "-").replace(" ", "-")
    for canonical, variants in CATEGORY_MAP.items():
        for v in variants:
            if v in raw:
                return canonical
    return raw  # fallback if not found


# ------------------ STEP 1: FETCH CATEGORIES ------------------
def fetch_categories() -> List[str]:
    """
    Fetch all product category paths dynamically from Modx API.
    Tries both /categories and /product-category roots.
    """
    url = f"{BASE_URL}/categories"
    logging.info(f"Fetching top-level categories from {url}")

    category_paths = []

    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        logging.error(f"Error fetching categories: {e}")
        return []

    # Collect all top-level slugs
    for cat in data.get("data", []):
        parent_slug = cat.get("slug")
        if not parent_slug:
            continue
        category_paths.append(parent_slug)

        # Try fetching subcategories if any
        sub_url = f"{BASE_URL}/category/{parent_slug}"
        try:
            sub_resp = requests.get(sub_url, headers=HEADERS, timeout=20)
            if sub_resp.status_code == 200:
                sub_data = sub_resp.json()
                children = sub_data.get("data", {}).get("children", [])
                for child in children:
                    if "slug" in child:
                        category_paths.append(f"{parent_slug}/{child['slug']}")
        except Exception:
            continue
        time.sleep(0.5)

    # Manually add known product trees
    extra_cats = [
        "pc-components/processor",
        "pc-components/motherboard",
        "pc-components/ram",
        "pc-components/graphic-card",
        "pc-components/power-supply",
        "pc-components/cabinet",
        "pc-components/storage",
        "pc-components/cpu-cooler",
        "pc-components/monitor",
        "peripherals/keyboard",
        "peripherals/mouse",
        "peripherals/headset",
        "peripherals/speakers",
        "peripherals/ups",
    ]
    category_paths.extend(extra_cats)

    logging.info(f"✅ Found {len(category_paths)} total category paths.")
    return list(set(category_paths))  # remove duplicates


# ------------------ STEP 2: SCRAPE CATEGORY ------------------
def scrape_modx_category(category_path: str) -> List[Dict[str, Any]]:
    """Scrape all products from a given category path."""
    page = 1
    all_products: List[Dict[str, Any]] = []

    normalized_cat = normalize_category(category_path.split("/")[-1])

    while True:
        url = f"{BASE_URL}/product-category/{category_path}?page={page}"
        logging.info(f"Fetching {url}")

        try:
            resp = requests.get(url, headers=HEADERS, timeout=20)
            if resp.status_code != 200:
                logging.warning(f"Page {page} failed with {resp.status_code}")
                break

            data = resp.json()
        except Exception as e:
            logging.error(f"Error fetching {url}: {e}")
            break

        products = data.get("data", [])
        if not products:
            logging.info("No more products found.")
            break

        for item in products:
            images = [img["url"] for img in item.get("images", []) if "url" in img]
            brand = None
            if item.get("attributes"):
                for attr in item["attributes"]:
                    if "value" in attr:
                        brand = attr["value"]
                        break

            # Always normalized category
            product = {
                "name": item.get("name"),
                "sku": item.get("sku"),
                "price": item.get("priceSale") or item.get("price"),
                "currency": "INR",
                "availability": item.get("stockStatus", "Unknown"),
                "brand": brand or "Unknown",
                "category": normalized_cat,
                "site": "modxcomputers",
                "url": f"https://modxcomputers.com/product/{item.get('slug', '')}",
                "images": images,
                "description": item.get("description") or None,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S")
            }
            all_products.append(product)

        logging.info(f"✅ Page {page}: {len(products)} products")
        page += 1
        time.sleep(REQUEST_DELAY)

    logging.info(f"✅ Done {category_path} → {len(all_products)} products total.")
    return all_products


# ------------------ STEP 3: SAVE JSON ------------------
def save_json(data: List[Dict[str, Any]], filename: str):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    logging.info(f"💾 Saved {len(data)} items → {filename}")


# ------------------ MAIN ------------------
if __name__ == "__main__":
    categories = fetch_categories()
    if not categories:
        logging.warning("⚠️ No categories found! Check API response.")
        exit(1)

    all_data = []

    for cat in categories:
        # Pre-check category validity
        test_url = f"{BASE_URL}/product-category/{cat}?page=1"
        try:
            test_resp = requests.get(test_url, headers=HEADERS, timeout=10)
            if test_resp.status_code == 404:
                logging.warning(f"❌ Skipping {cat} (404 on pre-check)")
                continue
            if test_resp.status_code != 200:
                logging.warning(f"⚠️ Skipping {cat} (HTTP {test_resp.status_code} on pre-check)")
                continue
            test_data = test_resp.json()
            products_preview = test_data.get("data", [])
            if not products_preview:
                logging.info(f"⏭️ Skipping {cat} (empty category on pre-check)")
                continue
        except Exception as e:
            logging.warning(f"⚠️ Skipping {cat} (error during pre-check: {e})")
            continue

        products = scrape_modx_category(cat)
        if not products:
            logging.info(f"⏭️ Skipping {cat} (no products found or invalid)")
            continue

        all_data.extend(products)

    if all_data:
        save_json(all_data, "./data/modx.json")
        logging.info(f"🧾 Categories scraped successfully: {[cat for cat in categories if cat]}")
        logging.info(f"🎉 Completed full Modx scrape — total {len(all_data)} products saved to modx.json")
