import json
import re
import os
import glob

def normalize_name_words(name):
    """
    Convert name to lowercase, remove punctuation, split into words,
    and remove stopwords like 'processor', 'series', etc.
    """
    name = re.sub(r'[^a-z0-9 ]', '', name.lower())
    words = set(name.split())
    stopwords = {'cpu', 'processor', 'series', 'edition', 'graphics', 'ram', 'ssd', 'hdd', 'gpu'}
    return words - stopwords

def is_same_product(words1, words2, threshold=0.8):
    """
    Return True if the overlap between two word sets is >= threshold.
    """
    overlap = words1 & words2
    total_words = words1 | words2
    if not total_words:
        return False
    return len(overlap) / len(total_words) >= threshold

def merge_products(all_products):
    merged_products = []

    for product in all_products:
        product_words = normalize_name_words(product.get("name", ""))
        matched = False

        for merged in merged_products:
            merged_words = normalize_name_words(merged['name'])
            if is_same_product(product_words, merged_words):
                price_entry = {
                    "price": product.get("price"),
                    "website": product.get("site", "Unknown"),
                    "product_url": product.get("url") or product.get("link") or "",
                    "image_url": product.get("image") or (product.get("images")[0] if product.get("images") else "/static/images/placeholder.jpg")
                }
                merged['prices'].append(price_entry)
                matched = True
                break

        if not matched:
            # Add new product
            merged_products.append({
                "name": product.get("name"),
                "brand": product.get("brand", "Unknown"),
                "category": product.get("category", "Unknown"),
                "prices": [{
                    "price": product.get("price"),
                    "website": product.get("site", "Unknown"),
                    "product_url": product.get("url") or product.get("link") or "",
                    "image_url": product.get("image") or (product.get("images")[0] if product.get("images") else "/static/images/placeholder.jpg")
                }]
            })

    return merged_products

def load_json_files(file_paths):
    all_products = []
    for path in file_paths:
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    all_products.extend(data)
                elif isinstance(data, dict) and "products" in data:
                    all_products.extend(data["products"])
                else:
                    print(f"Warning: {path} has unexpected format.")
        else:
            print(f"Warning: File {path} does not exist.")
    return all_products

def save_merged_json(merged_products, output_file):
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(merged_products, f, indent=4, ensure_ascii=False)
    print(f"Merged JSON saved to {output_file}")

if __name__ == "__main__":
    # List your 4 JSON files here
    json_files = ["mdcom","","",""]
    print("Found JSON files:", json_files)
    all_products = load_json_files(json_files)
    merged_products = merge_products(all_products)
    save_merged_json(merged_products, "merged_products.json")
