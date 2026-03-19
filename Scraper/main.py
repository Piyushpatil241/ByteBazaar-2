#!/usr/bin/env python3
"""
main.py

Unified runner for all scrapers and post-scraping cleanup.

Features:
✅ Runs all scrapers sequentially
✅ Imports cleanup_json from utils
✅ Produces final cleaned combined.json
"""

import os
import logging
import importlib
from datetime import datetime
from utils import cleanup_json  # ✅ correct import for your folder structure

# Scraper module names (ensure these files exist in /scrapers/)
SCRAPER_MODULES = [
    "scrapers.vedant_scraper",
    "scrapers.md_scraper",
    "scrapers.primeabgb_scraper",
    "scrapers.modx_scraper",
]

OUTPUT_DIR = "./data"

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def run_scraper(module_name: str):
    """Run a scraper module dynamically."""
    logging.info(f"🚀 Running {module_name} ...")
    module = importlib.import_module(module_name)

    if hasattr(module, "main"):
        module.main()
        logging.info(f"✅ Completed {module_name}")
    else:
        logging.warning(f"⚠️ {module_name} has no main() function!")


def main(run_scrapers: bool = False):
    """Run all scrapers and merge normalized results."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if run_scrapers:
        for module in SCRAPER_MODULES:
            run_scraper(module)
    else:
        logging.info("⏭️ Skipping scraper execution (use --run to re-scrape).")

    # ✅ Automatically run cleanup_json after scrapers
    logging.info("🧹 Starting JSON normalization and merging...")
    cleanup_json.combine_and_clean(
        data_dir=OUTPUT_DIR,
        output_file=os.path.join(OUTPUT_DIR, "combined.json"),
        threshold=90
    )

    logging.info("🎉 All tasks completed successfully! Final file → data/combined.json")


if __name__ == "__main__":
    import sys

    run_flag = "--run" in sys.argv

    if run_flag:
        logging.info("🚀 Running all scrapers before combining...")
    else:
        logging.info("⏭️ Skipping scraper execution (use --run to re-scrape).")

    main(run_scrapers=run_flag)






























































































































































# #!/usr/bin/env python3
# """
# main.py

# Unified runner for all scrapers:
# - VedantComputers
# - MDComputers
# - PrimeABGB
# - ModxComputers

# Features:
# ✅ Runs all scrapers sequentially
# ✅ Deduplicates products across sites
# ✅ Combines results into ./data/combined.json
# ✅ Keeps per-site JSON files separate
# ✅ Uses normalized category names (from individual scrapers)
# """

# import os
# import json
# import logging
# import importlib
# import hashlib
# from datetime import datetime

# # Scraper module names (ensure these files exist in /scrapers/)
# SCRAPER_MODULES = [
#     "scrapers.vedant_scraper",
#     "scrapers.md_scraper",
#     "scrapers.primeabgb_scraper",
#     "scrapers.modx_scraper",
# ]

# OUTPUT_DIR = "./data"
# COMBINED_FILE = os.path.join(OUTPUT_DIR, "combined.json")

# logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


# def run_scraper(module_name: str):
#     """Run a scraper module dynamically."""
#     logging.info(f"🚀 Running {module_name} ...")
#     module = importlib.import_module(module_name)

#     if hasattr(module, "main"):
#         module.main()
#         logging.info(f"✅ Completed {module_name}")
#     else:
#         logging.warning(f"⚠️ {module_name} has no main() function!")


# def load_json(path: str):
#     """Load JSON safely."""
#     if not os.path.exists(path):
#         logging.warning(f"⚠️ Missing file: {path}")
#         return []
#     try:
#         with open(path, "r", encoding="utf-8") as f:
#             return json.load(f)
#     except Exception as e:
#         logging.error(f"❌ Error loading {path}: {e}")
#         return []


# def get_product_hash(product):
#     """Create a hash key based on product name + normalized category."""
#     base = f"{product.get('name', '').lower()}::{product.get('category', '').lower()}"
#     return hashlib.md5(base.encode()).hexdigest()


# def deduplicate_products(all_products):
#     """Remove duplicates across sites (same name + category)."""
#     unique = {}
#     for product in all_products:
#         key = get_product_hash(product)
#         if key not in unique:
#             unique[key] = product
#         else:
#             # Merge site listings under same product name/category
#             existing = unique[key]
#             if isinstance(existing, dict) and isinstance(product, dict):
#                 # Merge URLs and site info if available
#                 existing_sites = [existing.get("site")] if existing.get("site") else []
#                 new_sites = [product.get("site")] if product.get("site") else []
#                 merged_sites = list(set(existing_sites + new_sites))
#                 existing["site"] = ", ".join(str(s) for s in merged_sites if s)


#                 # If one price missing, fill from other
#                 if not existing.get("price") and product.get("price"):
#                     existing["price"] = product.get("price")

#                 if not existing.get("old_price") and product.get("old_price"):
#                     existing["old_price"] = product.get("old_price")

#                 # Keep all URLs in a list
#                 urls = set()
#                 for k in ["url", "urls"]:
#                     if k in existing and existing[k]:
#                         urls.add(existing[k] if isinstance(existing[k], str) else existing[k][0])
#                     if k in product and product[k]:
#                         urls.add(product[k] if isinstance(product[k], str) else product[k][0])
#                 existing["urls"] = list(urls)
#                 existing.pop("url", None)
#     return list(unique.values())


# def combine_results():
#     """Combine all scraper outputs into one deduplicated JSON."""
#     all_data = []
#     for fname in os.listdir(OUTPUT_DIR):
#         if not fname.endswith(".json"):
#             continue
#         if fname == "combined.json":
#             continue
#         path = os.path.join(OUTPUT_DIR, fname)
#         logging.info(f"📂 Loading {path}")
#         all_data.extend(load_json(path))

#     logging.info(f"📊 Total items before deduplication: {len(all_data)}")
#     unique_data = deduplicate_products(all_data)
#     logging.info(f"✅ After deduplication: {len(unique_data)}")

#     # Add generation metadata
#     output = {
#         "metadata": {
#             "source_sites": [m.split(".")[-1] for m in SCRAPER_MODULES],
#             "generated_at": datetime.utcnow().isoformat() + "Z",
#             "total_products": len(unique_data),
#         },
#         "products": unique_data,
#     }

#     with open(COMBINED_FILE, "w", encoding="utf-8") as f:
#         json.dump(output, f, indent=2, ensure_ascii=False)

#     logging.info(f"💾 Combined data saved → {COMBINED_FILE}")


# def main(run_scrapers: bool = False):
#     """Run all scrapers and merge results."""
#     os.makedirs(OUTPUT_DIR, exist_ok=True)

#     if run_scrapers:
#         for module in SCRAPER_MODULES:
#             run_scraper(module)
#     else:
#         logging.info("⏭️ Skipping scraper execution (use run_scrapers=True to re-scrape).")

#     combine_results()
#     logging.info("🎉 All tasks completed successfully!")


# if __name__ == "__main__":
#     import sys

#     # ✅ Check if user passed `--run` flag
#     run_flag = "--run" in sys.argv

#     if run_flag:
#         logging.info("🚀 Running all scrapers before combining...")
#     else:
#         logging.info("⏭️ Skipping scraper execution (use --run to re-scrape).")

#     main(run_scrapers=run_flag)

