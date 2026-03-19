#!/usr/bin/env python3
"""
utils/cleanup_json.py
Advanced normalization and fuzzy merging for scraped e-commerce data.
Includes logging to file for review and debugging.
"""

import os
import re
import json
import logging
from pathlib import Path
from rapidfuzz import fuzz, process
from datetime import datetime
from typing import Optional

# -----------------------------
# 0. Logging Setup
# -----------------------------
LOG_DIR = Path("./logs")
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "logs.txt"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, mode="a", encoding="utf-8"),
        logging.StreamHandler()  # prints to console too
    ]
)

logging.info("🟢 Log session started.")

# -----------------------------
# 1. Core Helpers
# -----------------------------
def parse_price(val):
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        val = val.replace(",", "")
        val = re.sub(r"[^\d.]", "", val)
        try:
            return float(val)
        except ValueError:
            return None
    return None


def extract_numbers(name: str) -> list:
    """
    Extract tokens that include digits (model codes, capacities).
    Examples: '3400G', 'yd3400c5fhbox', '8GB', '3200MHz', '3rd'
    Returns lowercased unique tokens in order.
    """
    if not name:
        return []
    name_l = str(name).lower()
    # find alnum tokens at least 2 chars long (captures yd3400c5fhbox) and tokens with digits
    tokens = re.findall(r"\b[a-z0-9]{2,}\b", name_l)
    num_tokens = [t for t in tokens if re.search(r"\d", t)]
    # preserve order, dedupe
    seen = set()
    out = []
    for t in num_tokens:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out

BRAND_LIST = [
    # CPUs & GPUs
    "amd", "intel", "nvidia", "qualcomm", "mediatek", "apple", "snapdragon", "arm", "asahi",
    # Motherboards
    "asus", "gigabyte", "msi", "asrock", "biostar", "evga", "colorful", "nzxt", "supermicro", "foxconn",
    # RAM & Storage
    "corsair", "gskill", "kingston", "adata", "crucial", "patriot", "teamgroup", "pny", "apacer",
    "lexar", "silicon power", "transcend", "samsung", "western digital", "seagate", "toshiba",
    "sandisk", "verbatim", "micron", "intel optane", "ocz", "xpg",
    # Power & Cooling
    "coolermaster", "deepcool", "noctua", "be quiet", "silverstone", "lian li", "fractal design",
    "thermaltake", "antec", "cougar", "aerocool", "seasonic", "fsp", "evga", "corsair", "nzxt",
    "enermax", "xigmatek", "id-cooling", "inwin", "vortex", "alphacool", "ekwb",
    # Graphics Partners
    "zotac", "sapphire", "powercolor", "xfx", "palit", "gainward", "asus tuf", "msi gaming",
    "gigabyte aorus", "inno3d", "pny", "colorful igame", "evga ftw", "galax", "kfa2", "leadtek",
    # Cases & Accessories
    "coolermaster", "corsair", "nzxt", "lian li", "thermaltake", "fractal", "deepcool",
    "phanteks", "be quiet", "cougar", "silverstone", "montech", "kolink", "inwin", "aigo", "xigmatek",
    "bitfenix", "riotoro", "sharkoon", "darkflash", "sama", "zalman",
    # Peripherals
    "logitech", "razer", "steelseries", "hyperx", "redragon", "cooler master", "cosmic byte",
    "cosmicbyte", "zebronics", "ant esports", "cosmic byte", "aula", "marvo", "bloody", "roccat",
    "asus rog", "lenovo legion", "acer predator", "alienware", "hp omen", "msi clutch",
    # Networking & Sound
    "tplink", "dlink", "netgear", "asus", "belkin", "linksys", "ubiquiti", "edimax", "mercury",
    "audio technica", "sennheiser", "bose", "logitech g", "hyperx cloud", "corsair void",
    "creative", "razer kraken",
    # Miscellaneous Tech
    "gigabyte vision", "asus prime", "hp", "dell", "acer", "lenovo", "samsung", "lg", "benq",
    "aoc", "viewsonic", "philips", "sharp", "mi", "xiaomi", "oneplus", "realme", "oppo",
    "intex", "zebronics", "iball", "foxin", "enter", "artis", "quantum", "digisol", "esonic",
    "tag", "circle", "foxlink", "portronics", "astrum", "boat", "pTron", "firebolt", "noise",
    "ambrane", "stuffcool", "belkin", "anker", "spigen", "orico",
    # High-end & enterprise
    "nvidia quadro", "amd radeon pro", "intel xeon", "hp proliant", "dell poweredge",
    "supermicro", "synology", "qnap", "netapp", "adata industrial", "micron pro"
]

def extract_brand(name):
    """Detect brand using fuzzy substring matching."""
    name_l = name.lower()
    best_brand, best_score = "unknown", 0

    for b in BRAND_LIST:
        score = fuzz.partial_ratio(b, name_l)
        if score > best_score and score >= 85:
            best_brand, best_score = b, score

    return best_brand

NOISE_WORDS = set([
    "processor", "graphics", "with", "upto", "ghz", "vega", "rx", "gen", "core", "desktop", "series",
    "gaming", "edition", "cpu", "box", "cooler", "socket", "lga", "am4", "intel", "amd", "chipset",
    "pcie", "module", "memory", "kit", "brand", "warranty", "led", "rgb", "sync", "controller",
    "cabinet", "tower", "sata", "nvme", "ssd", "hdd", "harddisk", "drive", "usb", "wifi", "bluetooth",
    "motherboard", "board", "fan", "liquid", "air", "aio", "dual", "triple", "fanless", "gpu", "ram",
    "storage", "power", "supply", "psu", "cable", "connector", "controller", "case", "chassis",
    "for", "of", "by", "in", "to", "and", "the", "at", "on", "kit", "unit", "v2", "v3", "v4",
    "edition", "mini", "micro", "max", "plus", "ultra", "super", "turbo", "pro", "elite", "extreme",
    "x", "ii", "iii", "iv", "v", "vii", "m", "g", "k", "t", "a", "b", "z", "f", "d", "l", "r"
])

def normalize_name(name: str) -> str:
    """
    Lowercase, keep alphanumeric tokens intact, convert punctuation/delimiters
    to spaces, collapse whitespace. Do NOT strip model codes.
    """
    if not name:
        return ""
    s = str(name).lower()
    # replace punctuation (except alnum, dash/underscore) with space
    s = re.sub(r"[^\w\s\-]", " ", s)
    # normalize dashes/underscores to spaces
    s = re.sub(r"[_\-]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def tokenize(name: str) -> list:
    """
    Tokenize but remove extremely short/meaningless tokens and common noise.
    """
    if not name:
        return []
    s = normalize_name(name)
    raw = [t for t in s.split() if len(t) > 1]
    # drop tiny noisy tokens; keep model-like tokens (contain digits) intact
    noise = {
        "with", "and", "for", "in", "the", "of", "series", "edition", "processor",
        "graphics", "memory", "kit", "module", "desktop", "pack"
    }
    filtered = [t for t in raw if (t not in noise)]
    return filtered


def _extract_capacity(number_tokens: list) -> Optional[str]:
    """
    From number-like tokens, return normalized capacity (e.g. '8gb','16gb','1tb').
    Returns first discovered capacity or None.
    """
    if not number_tokens:
        return None
    for n in number_tokens:
        m = re.match(r"^(\d+)\s*(gb|g|tb|mb|kb)$", n)
        if m:
            qty, unit = m.groups()
            unit = unit if unit.endswith("b") else unit + "b"
            return f"{qty}{unit}"
    return None

# -----------------------------
# 2. Product Normalization
# -----------------------------
def normalize_record(p):
    """Normalize schema and enrich product metadata."""
    return {
        "name": str(p.get("name", "")).strip(),
        "category": str(p.get("category", "")).lower().strip(),
        "brand": extract_brand(p.get("name", "")),
        "price": parse_price(p.get("price")),
        "url": p.get("url"),
        "site": p.get("site"),
        "availability": p.get("availability", "Unknown"),
        "tokens": tokenize(p.get("name", "")),
        "numbers": extract_numbers(p.get("name", "")),
    }


# -----------------------------
# 3. Smart Matching Logic
# -----------------------------


def hybrid_similarity(a: str, b: str) -> float:
    """
    Composite similarity (0..100). Uses token_set_ratio, token_sort_ratio and partial ratio.
    Weighted to favor exact token matches and token set similarity.
    """
    fa = normalize_name(a)
    fb = normalize_name(b)
    # token set and token sort are good for SKU-like names
    token_set = fuzz.token_set_ratio(fa, fb)
    token_sort = fuzz.token_sort_ratio(fa, fb)
    partial = fuzz.partial_ratio(fa, fb)
    return 0.55 * token_set + 0.30 * token_sort + 0.15 * partial



def safe_match(prod: dict, existing: dict, threshold: int = 90) -> bool:
    """
    Conservative match check. Key ideas:
      - categories must match (normalized)
      - if both brands are known and different -> fail
      - do NOT merge different capacities (8gb vs 16gb)
      - if both have model/number tokens require intersection (or subset relation)
      - avoid merging open/refurbished variants with new listings
      - require hybrid_similarity >= threshold or high token overlap
      - require significant token overlap (>= 0.60)
      - guard length ratio (avoid merging short descriptive vs long descriptive)
    """
    # Guard keys exist
    prod_name = prod.get("name", "") or ""
    exist_name = existing.get("name", "") or ""

    # Category must match
    if (prod.get("category", "") or "").strip().lower() != (existing.get("category", "") or "").strip().lower():
        return False

    # Brand consistency if both present
    pa = (prod.get("brand") or "").strip().lower()
    ea = (existing.get("brand") or "").strip().lower()
    if pa and ea and pa != "unknown" and ea != "unknown" and pa != ea:
        return False

    # Ensure tokens/numbers keys exist (avoid KeyError)
    prod_tokens = [t.lower() for t in prod.get("tokens", [])]
    exist_tokens = [t.lower() for t in existing.get("tokens", [])]
    prod_nums = [n.lower() for n in prod.get("numbers", [])]
    exist_nums = [n.lower() for n in existing.get("numbers", [])]

    # Capacity mismatch check (e.g., 8gb vs 16gb)
    cap_a = _extract_capacity(prod_nums)
    cap_b = _extract_capacity(exist_nums)
    if cap_a and cap_b and cap_a != cap_b:
        return False

    # If both have numeric/model tokens, require intersection or subset semantics
    if prod_nums and exist_nums:
        set_a, set_b = set(prod_nums), set(exist_nums)
        inter = set_a & set_b
        if not inter:
            # allow if one is subset of the other (minor differences), else fail
            if not (set_a.issubset(set_b) or set_b.issubset(set_a)):
                return False

    # Prevent merging "open/refurbished/used/oem" vs "new"
    qualifiers = {"open", "open-box", "oem", "refurb", "refurbished", "used"}
    has_q_prod = any(q in prod_tokens for q in qualifiers)
    has_q_exist = any(q in exist_tokens for q in qualifiers)
    if has_q_prod != has_q_exist:
        return False

    # Hybrid similarity score
    score = hybrid_similarity(prod_name, exist_name)
    if score < threshold:
        # If score below threshold, allow only if tokens overlap extremely well
        tokens_a = set([t for t in prod_tokens if len(t) > 2])
        tokens_b = set([t for t in exist_tokens if len(t) > 2])
        if not tokens_a or not tokens_b:
            return False
        overlap = len(tokens_a & tokens_b) / max(1, len(tokens_a | tokens_b))
        if overlap < 0.75:   # require very high overlap if fuzzy score low
            return False

    # Token overlap guard (general)
    sig_a = set([t for t in prod_tokens if len(t) > 2 and not t.isdigit()])
    sig_b = set([t for t in exist_tokens if len(t) > 2 and not t.isdigit()])
    if not sig_a or not sig_b:
        # if either lacks significant tokens, be conservative and don't merge
        return False
    overlap_ratio = len(sig_a & sig_b) / max(1, len(sig_a | sig_b))
    if overlap_ratio < 0.60:
        return False

    # Name length sanity check
    len_ratio = min(len(prod_name), len(exist_name)) / max(1, max(len(prod_name), len(exist_name)))
    if len_ratio < 0.75:
        return False

    # Passed all checks — consider them same
    return True




# -----------------------------
# 4. Fuzzy Merge
# -----------------------------
def merge_products(products: list, threshold: int = 90) -> list:
    """
    Safer merge loop:
      - ensures tokens/numbers exist before comparing (prevents KeyError)
      - aggregates 'sites' list
      - deduplicates site entries by URL at the end
    """
    merged = []
    total = len(products)
    print(f"\n🔍 Starting intelligent merge for {total} products (threshold={threshold})...\n")

    for idx, prod in enumerate(products, start=1):
        matched = False

        # Ensure normalized metadata on input product
        prod.setdefault("tokens", tokenize(prod.get("name", "")))
        prod.setdefault("numbers", extract_numbers(prod.get("name", "")))
        prod.setdefault("brand", prod.get("brand", "unknown"))

        for existing in merged:
            # Ensure normalized metadata on existing aggregated entry
            existing.setdefault("tokens", existing.get("tokens", tokenize(existing.get("name", ""))))
            existing.setdefault("numbers", existing.get("numbers", extract_numbers(existing.get("name", ""))))
            existing.setdefault("brand", existing.get("brand", "unknown"))

            try:
                if safe_match(prod, existing, threshold):
                    existing_sites = existing.setdefault("sites", [])
                    existing_sites.append({
                        "site": prod.get("site"),
                        "price": prod.get("price"),
                        "url": prod.get("url"),
                        "availability": prod.get("availability")
                    })
                    matched = True
                    msg = f"🔁 [{idx}/{total}] Merged '{prod.get('name')}' → '{existing.get('name')}'"
                    print(msg)
                    logging.info(msg)
                    break
            except Exception as e:
                # don't crash the whole run for one bad compare; log and continue
                logging.warning(f"safe_match error for '{prod.get('name')}' vs '{existing.get('name')}': {e}")
                continue

        if not matched:
            # add canonical entry
            merged.append({
                "name": prod.get("name"),
                "category": prod.get("category"),
                "brand": prod.get("brand", "unknown"),
                "numbers": prod.get("numbers", []),
                "tokens": prod.get("tokens", []),
                "sites": [{
                    "site": prod.get("site"),
                    "price": prod.get("price"),
                    "url": prod.get("url"),
                    "availability": prod.get("availability")
                }]
            })
            msg = f"➕ [{idx}/{total}] Added new → '{prod.get('name')}'"
            print(msg)
            logging.info(msg)

        if idx % 100 == 0:
            msg = f"⏳ Progress: {idx}/{total} processed... {len(merged)} unique."
            print(msg)
            logging.info(msg)

    # Deduplicate identical site entries by URL (keep first)
    for m in merged:
        seen_urls = set()
        unique_sites = []
        for s in m.get("sites", []):
            u = s.get("url")
            if not u:
                # if no url, keep product site once using site+price combination to dedupe
                key = (s.get("site"), s.get("price"))
            else:
                key = u
            if key not in seen_urls:
                unique_sites.append(s)
                seen_urls.add(key)
        m["sites"] = unique_sites

    print(f"\n✅ Completed: {len(merged)} unique merged items.\n")
    logging.info(f"✅ Completed merging {len(merged)} unique products.")
    return merged


# -----------------------------
# 5. Main Combine Function
# -----------------------------
def combine_and_clean(data_dir="./data", output_file="./data/combined.json", threshold=90):
    all_products = []
    folder = Path(data_dir)

    print("📂 Loading source JSON files...")
    logging.info("📂 Loading source JSON files...")

    for file in folder.glob("*.json"):
        if file.name == "combined.json":
            continue
        try:
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)
                normalized = [normalize_record(p) for p in data if isinstance(p, dict)]
                all_products.extend(normalized)
                msg = f"✅ {file.name}: {len(normalized)} items normalized."
                print(msg)
                logging.info(msg)
        except Exception as e:

            msg = f"⚠️ Error loading {file.name}: {e}"
            print(msg)
            logging.warning(msg)

    msg = f"📊 Total products loaded: {len(all_products)}"
    print(msg)
    logging.info(msg)

    # Group by category for focused matching
    grouped = {}
    for p in all_products:
        grouped.setdefault(p["category"], []).append(p)

    merged_all = []
    for cat, items in grouped.items():
        msg = f"🧩 Processing category: '{cat}' ({len(items)} items)"
        print(msg)
        logging.info(msg)
        merged_all.extend(merge_products(items, threshold))

    output = {
        "metadata": {
            "generated_at": str(Path(output_file).parent),
            "total_products": len(merged_all),
        },
        "products": merged_all,
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    msg = f"💾 Saved final combined file → {output_file}"
    print(msg)
    logging.info(msg)
    logging.info(f"📊 Total merged products: {len(merged_all)}")
    logging.info("🔚 Cleanup and merging completed successfully.\n" + "-"*80 + "\n")

    return merged_all
