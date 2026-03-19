#!/usr/bin/env python3
"""
Scraper/utils/cleanup_json.py

Flatten and normalize all per-site listings into Combined_data/combined.json
Each site listing becomes one product record (no merging). Records are enriched
with tokens, numbers, brand detection and normalized name fields to aid searching.
"""

import re
import json
import logging
from pathlib import Path
from datetime import datetime
try:
    from rapidfuzz import fuzz
    _HAS_RF = True
except Exception:
    _HAS_RF = False

ROOT = Path(__file__).resolve().parents[2]  # adjust if placed under Scraper/utils/
COMBINED_DATA_DIR = ROOT / "Combined_data"
OUTPUT_FILE = COMBINED_DATA_DIR / "combined.json"
LOG_FILE = ROOT / "Scraper" / "logs" / "cleanup_logs.txt"
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ],
)

# Brand / noise lists (kept small-ish here, reuse from your other script if needed)
BRAND_CANDIDATES = [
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

def parse_price(val):
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val)
    s = s.replace(",", "")
    s = re.sub(r"[^\d.]", "", s)
    try:
        return float(s) if s != "" else None
    except Exception:
        return None

def normalize_name(s: str) -> str:
    if not s:
        return ""
    s = str(s).lower()
    s = re.sub(r"[^\w\s\-]", " ", s)   # keep alnum, underscores, dashes
    s = re.sub(r"[_\-]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def tokenize(s: str):
    """Return filtered tokens, preserving model-like tokens with digits."""
    if not s:
        return []
    s = normalize_name(s)
    raw = [t for t in s.split() if len(t) > 1]
    filtered = [t for t in raw if t not in NOISE_WORDS]
    return filtered

def extract_numbers(s: str):
    """Extract tokens that contain digits (model ids, capacities). Lowercased."""
    if not s:
        return []
    s = normalize_name(s)
    toks = [t for t in s.split() if re.search(r"\d", t)]
    # unique preserve order
    seen = set()
    out = []
    for t in toks:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out

def detect_brand(s: str):
    if not s:
        return "unknown"
    s_l = s.lower()
    best = "unknown"
    best_score = 0
    for b in BRAND_CANDIDATES:
        # fuzzy partial if available else substring
        if _HAS_RF:
            score = fuzz.partial_ratio(b, s_l)
        else:
            score = 100 if b in s_l else 0
        if score > best_score and score >= 80:
            best = b
            best_score = score
    return best

def load_json_file(path: Path):
    try:
        txt = path.read_text(encoding="utf-8")
        return json.loads(txt)
    except Exception as e:
        logging.warning(f"Failed to load {path}: {e}")
        return None

def flatten_sources(data_dir=COMBINED_DATA_DIR):
    """
    Read all JSON files in Combined_data (except combined.json), flatten entries,
    and return a list of normalized listing dicts (one entry per site listing).
    """
    out = []
    idx = 1
    if not data_dir.exists():
        logging.error("Data dir does not exist: %s", data_dir)
        return out

    for f in sorted(data_dir.glob("*.json")):
        if f.name.lower().startswith("combined"):
            continue
        raw = load_json_file(f)
        if raw is None:
            continue

        # try to find list of items
        items = []
        if isinstance(raw, list):
            items = raw
        elif isinstance(raw, dict) and "products" in raw and isinstance(raw["products"], list):
            items = raw["products"]
        elif isinstance(raw, dict):
            # find the largest list value if any
            lists = [v for v in raw.values() if isinstance(v, list)]
            items = lists[0] if lists else []

        site_hint = f.stem.lower()

        for it in items:
            if not isinstance(it, dict):
                continue

            # If record already has a 'sites' list (merged format), expand each
            if "sites" in it and isinstance(it["sites"], list):
                base_name = it.get("name") or it.get("title") or ""
                base_brand = it.get("brand") or detect_brand(base_name)
                base_cat = (it.get("category") or "").lower()
                image_url = it.get("image_url") or it.get("image") or None

                for s in it["sites"]:
                    price = parse_price(s.get("price"))
                    entry = {
                        "id": idx,
                        "name": base_name.strip(),
                        "name_norm": normalize_name(base_name),
                        "brand": s.get("brand") or base_brand or detect_brand(base_name),
                        "category": base_cat,
                        "price": price,
                        "website": s.get("site") or site_hint,
                        "product_url": s.get("url") or None,
                        "image_url": image_url,
                        "availability": s.get("availability") or None,
                        "tokens": it.get("tokens") or tokenize(base_name),
                        "numbers": it.get("numbers") or extract_numbers(base_name),
                        "_source_file": f.name
                    }
                    out.append(entry)
                    idx += 1
            else:
                # Single listing object - try to find name, price, url, site keys robustly
                name = it.get("name") or it.get("title") or it.get("product_name") or ""
                brand = it.get("brand") or detect_brand(name)
                category = (it.get("category") or "").lower()
                price = parse_price(it.get("price"))
                product_url = it.get("url") or it.get("product_url") or it.get("link")
                website = it.get("site") or it.get("website") or site_hint
                image = it.get("image_url") or it.get("image") or it.get("img")
                availability = it.get("availability") or it.get("stock") or it.get("availability_text")

                entry = {
                    "id": idx,
                    "name": name.strip(),
                    "name_norm": normalize_name(name),
                    "brand": brand,
                    "category": category,
                    "price": price,
                    "website": website,
                    "product_url": product_url,
                    "image_url": image,
                    "availability": availability,
                    "tokens": it.get("tokens") or tokenize(name),
                    "numbers": it.get("numbers") or extract_numbers(name),
                    "_raw": it,
                    "_source_file": f.name
                }
                out.append(entry)
                idx += 1

    logging.info("Flattened %d total listings from %s", len(out), data_dir)
    return out

def write_combined(out_list, output_file=OUTPUT_FILE):
    out = {
        "metadata": {
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "total_products": len(out_list)
        },
        "products": out_list
    }
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    logging.info("Wrote combined file: %s (items=%d)", output_file, len(out_list))

def main():
    logging.info("Starting flatten + normalize -> combined.json")
    listings = flatten_sources()
    write_combined(listings)
    logging.info("Done. Total flattened listings: %d", len(listings))

if __name__ == "__main__":
    main()
