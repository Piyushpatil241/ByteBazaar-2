# api/json_manager.py
from pathlib import Path
import json
import re
from typing import List, Dict, Optional
try:
    from rapidfuzz import fuzz
    _HAS_RF = True
except Exception:
    _HAS_RF = False

PROJECT_ROOT = Path(__file__).resolve().parents[1]  
DATA_DIR = PROJECT_ROOT / "Combined_data"
COMBINED_FILE = DATA_DIR / "combined.json"

NOISE = {"with","and","for","in","the","of","series","edition","processor","graphics","memory","kit","module","desktop","pack","product","brand"}

def normalize_name(s: str) -> str:
    if not s:
        return ""
    s = str(s).lower()
    s = re.sub(r"[^\w\s\-]", " ", s)
    s = re.sub(r"[_\-]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def tokenize(s: str) -> List[str]:
    if not s:
        return []
    s = normalize_name(s)
    parts = [t for t in s.split() if len(t) > 1]
    return [t for t in parts if t not in NOISE]

def extract_numbers(s: str) -> List[str]:
    if not s:
        return []
    s = normalize_name(s)
    return [t for t in s.split() if re.search(r"\d", t)]

def fuzzy_score(a: str, b: str) -> float:
    if _HAS_RF:
        return fuzz.token_set_ratio(a, b)
    # fallback: token overlap * 100
    ta, tb = set(tokenize(a)), set(tokenize(b))
    if not ta or not tb:
        return 0.0
    return (len(ta & tb) / len(ta | tb)) * 100.0

# ---------------------
# JSONDataManager Class
# ---------------------
class JSONDataManager:
    """
    Loads Combined_data/combined.json (preferred) or flattens source JSONs.
    Each listing is one product entry (no merging). Provides deep search.
    """

    def __init__(self, data_dir: Optional[str] = None):
        self.data_dir = Path(data_dir) if data_dir else DATA_DIR
        self.products: List[Dict] = []
        self._by_id = {}
        self._load()

    def _load(self):
        self.products = []
        self._by_id = {}
        idx = 1

        # Try combined.json first
        if COMBINED_FILE.exists():
            try:
                raw = json.loads(COMBINED_FILE.read_text(encoding="utf-8"))
                items = raw.get("products") if isinstance(raw, dict) and "products" in raw else raw
                if isinstance(items, list):
                    for it in items:
                        if not isinstance(it, dict):
                            continue
                        # Ensure canonical keys
                        name = it.get("name") or it.get("title") or ""
                        brand = (it.get("brand") or "").strip()
                        category = (it.get("category") or "").strip().lower()
                        price = it.get("price")
                        website = it.get("website") or it.get("site") or it.get("_source_file", "")
                        product_url = it.get("product_url") or it.get("url") or None
                        image_url = it.get("image_url") or it.get("image") or None
                        availability = it.get("availability")
                        tokens = it.get("tokens") or tokenize(name)
                        numbers = it.get("numbers") or extract_numbers(name)

                        rec = {
                            "id": idx,
                            "name": name,
                            "name_norm": normalize_name(name),
                            "brand": brand,
                            "category": category,
                            "price": price,
                            "website": website,
                            "product_url": product_url,
                            "image_url": image_url,
                            "availability": availability,
                            "tokens": tokens,
                            "numbers": numbers,
                            "_raw": it
                        }
                        self.products.append(rec)
                        self._by_id[idx] = rec
                        idx += 1
            except Exception:
                # fallback to per-file loading
                pass

        # If not loaded or combined.json missing, flatten individual files
        if not self.products:
            for f in sorted(self.data_dir.glob("*.json")):
                if f.name.lower().startswith("combined"):
                    continue
                try:
                    raw = json.loads(f.read_text(encoding="utf-8"))
                except Exception:
                    continue

                items = []
                if isinstance(raw, list):
                    items = raw
                elif isinstance(raw, dict) and "products" in raw and isinstance(raw["products"], list):
                    items = raw["products"]
                elif isinstance(raw, dict):
                    # pick first list value
                    lists = [v for v in raw.values() if isinstance(v, list)]
                    items = lists[0] if lists else []

                site_hint = f.stem.lower()
                for it in items:
                    if not isinstance(it, dict):
                        continue
                    # expand merged 'sites' if present
                    if "sites" in it and isinstance(it["sites"], list):
                        base_name = it.get("name") or ""
                        base_brand = it.get("brand") or ""
                        base_cat = (it.get("category") or "").lower()
                        image = it.get("image_url") or it.get("image")
                        for s in it["sites"]:
                            name = base_name
                            brand = s.get("brand") or base_brand
                            category = base_cat
                            price = s.get("price")
                            website = s.get("site") or site_hint
                            url = s.get("url")
                            availability = s.get("availability")
                            tokens = it.get("tokens") or tokenize(name)
                            numbers = it.get("numbers") or extract_numbers(name)
                            rec = {
                                "id": idx,
                                "name": name,
                                "name_norm": normalize_name(name),
                                "brand": brand,
                                "category": category,
                                "price": price,
                                "website": website,
                                "product_url": url,
                                "image_url": image,
                                "availability": availability,
                                "tokens": tokens,
                                "numbers": numbers,
                                "_raw": it,
                                "_source_file": f.name
                            }
                            self.products.append(rec)
                            self._by_id[idx] = rec
                            idx += 1
                    else:
                        name = it.get("name") or it.get("title") or it.get("product_name") or ""
                        brand = it.get("brand") or ""
                        category = (it.get("category") or "").lower()
                        price = it.get("price")
                        website = it.get("site") or it.get("website") or site_hint
                        url = it.get("url") or it.get("product_url") or it.get("link")
                        image = it.get("image_url") or it.get("image")
                        availability = it.get("availability") or it.get("stock")
                        tokens = it.get("tokens") or tokenize(name)
                        numbers = it.get("numbers") or extract_numbers(name)
                        rec = {
                            "id": idx,
                            "name": name,
                            "name_norm": normalize_name(name),
                            "brand": brand,
                            "category": category,
                            "price": price,
                            "website": website,
                            "product_url": url,
                            "image_url": image,
                            "availability": availability,
                            "tokens": tokens,
                            "numbers": numbers,
                            "_raw": it,
                            "_source_file": f.name
                        }
                        self.products.append(rec)
                        self._by_id[idx] = rec
                        idx += 1

    # ---------------------
    # getters
    # ---------------------
    def get_categories(self) -> List[str]:
        cats = sorted({(p.get("category") or "").strip().lower() for p in self.products if p.get("category")})
        return [c for c in cats if c]

    def get_brands(self) -> List[str]:
        brands = sorted({(p.get("brand") or "").strip().lower() for p in self.products if p.get("brand")})
        return [b for b in brands if b]

    def get_sites(self) -> List[str]:
        sites = sorted({(p.get("website") or "").strip().lower() for p in self.products if p.get("website")})
        return [s for s in sites if s]

    def get_price_range(self):
        vals = []
        for p in self.products:
            try:
                if p.get("price") is not None:
                    vals.append(float(p["price"]))
            except Exception:
                continue
        if not vals:
            return {"min": None, "max": None}
        return {"min": min(vals), "max": max(vals)}

    def get_product_by_id(self, product_id: int) -> Optional[Dict]:
        return self._by_id.get(int(product_id))

    # ---------------------
    # SEARCH
    # ---------------------
    def search_products(self,
                        query: str = "",
                        category: str = "",
                        brand: str = "",
                        min_price: Optional[float] = None,
                        max_price: Optional[float] = None,
                        site: str = "") -> List[Dict]:
        """
        Deep search scoring:
         - exact token subset match yields high score
         - numeric token matches (model/capacity) strongly boost score
         - fuzzy token_set_ratio is used as fallback
         - results are filtered by category/brand/site/price
        Returns sorted list (best first)
        """
        q = (query or "").strip()
        q_norm = normalize_name(q)
        q_tokens = tokenize(q_norm)
        q_numbers = [t for t in q_tokens if re.search(r"\d", t)]

        candidates = []
        for p in self.products:
            # category/brand/site filters
            if category and (p.get("category") or "").strip().lower() != category.strip().lower():
                continue
            if brand and (p.get("brand") or "").strip().lower() != brand.strip().lower():
                continue
            if site and (p.get("website") or "").strip().lower() != site.strip().lower():
                continue

            # price filters
            try:
                if min_price is not None and p.get("price") is not None and float(p["price"]) < float(min_price):
                    continue
                if max_price is not None and p.get("price") is not None and float(p["price"]) > float(max_price):
                    continue
            except Exception:
                pass

            # If no query tokens -> include
            if not q_tokens:
                score = 50.0
                candidates.append((score, p))
                continue

            # Build token sets for comparison
            p_tokens = set([t.lower() for t in (p.get("tokens") or [])])
            name_brand = f"{p.get('name','')} {p.get('brand','')}"
            name_brand_norm = normalize_name(name_brand)

            # token match counts
            matched_tokens = len([t for t in q_tokens if t in p_tokens or t in (p.get("brand") or "").lower()])
            token_match_ratio = matched_tokens / max(1, len(q_tokens))

            # numeric token match
            p_numbers = set([n.lower() for n in (p.get("numbers") or [])])
            matched_nums = len([n for n in q_numbers if n in p_numbers])
            num_match_ratio = matched_nums / max(1, len(q_numbers)) if q_numbers else 0.0

            # fuzzy fallback
            fuzz_score = fuzzy_score(q_norm, name_brand_norm)

            # Heuristic scoring
            # Give big weight to token subset (exact tokens presence), medium to numeric match, fallback to fuzzy
            score = 0.0
            score += token_match_ratio * 70.0     # tokens found (most important)
            score += num_match_ratio * 20.0       # numeric tokens (model/capacity)
            score += (fuzz_score / 100.0) * 30.0  # fuzzy similarity scaled

            # If all tokens matched (perfect subset), give a guaranteed boost
            if token_match_ratio == 1.0:
                score += 40.0

            # If query had numeric tokens and they didn't match, penalize strongly
            if q_numbers and matched_nums == 0:
                score -= 30.0

            # Small length sanity / exact brand match bonus
            if (p.get("brand") or "").strip().lower() and (p.get("brand") or "").strip().lower() in q_norm:
                score += 8.0

            # Clip
            if score < 0:
                score = 0.0
            if score > 100:
                score = 100.0

            # Decide threshold to include: include if score >= 30 OR all query tokens found
            if score >= 30.0 or token_match_ratio == 1.0:
                candidates.append((score, p))

        # sort by score desc then price asc then name
        candidates.sort(key=lambda sp: (-sp[0], (float(sp[1]["price"]) if sp[1].get("price") not in (None,"") else float("inf")), sp[1].get("name","").lower()))
        # Return list of product dicts (with score attached)
        results = []
        for sc, p in candidates:
            r = dict(p)  # shallow copy
            r["_score"] = round(float(sc), 2)
            results.append(r)
        return results
    
    # ---------------------
    # Compatibility helpers (used by views.py)
    # ---------------------
    def get_products_by_name(self, name: str):
        """
        Return all listings whose normalized name contains the given name tokens.
        """
        name_norm = normalize_name(name)
        tokens = set(tokenize(name_norm))
        if not tokens:
            return []
        results = []
        for p in self.products:
            p_tokens = set(p.get("tokens") or [])
            if tokens.issubset(p_tokens) or name_norm in p.get("name_norm", ""):
                results.append(p)
        return results

    @property
    def products_data(self):
        """
        Backward-compatibility alias for self.products (used in load_sample_data).
        """
        return self.products

