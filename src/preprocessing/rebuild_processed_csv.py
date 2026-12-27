
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd


# =====================================================
# PATHS AND CONFIGURATION
# =====================================================

ROOT = Path(__file__).resolve().parents[2]

RAW_FILE = ROOT / "data" / "raw" / "amazon_products_raw.jsonl"
OUTPUT_FILE = ROOT / "data" / "processed" / "amazon_products.csv"

USD_TO_INR = 95.0  # Temporary illustrative conversion rate


# =====================================================
# SAFE TEXT
# =====================================================

def safe_text(value):

    if value is None:
        return ""

    if isinstance(value, (list, tuple, np.ndarray)):
        return " ".join(
            text for text in
            (safe_text(item) for item in value)
            if text
        )

    if isinstance(value, dict):
        return " ".join(
            text for text in
            (safe_text(item) for item in value.values())
            if text
        )

    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass

    return str(value).strip()


# =====================================================
# PRICE EXTRACTION
# =====================================================

def extract_price(value):

    if value is None:
        return np.nan

    if isinstance(value, (int, float, np.number)):
        return float(value)

    text = safe_text(value).replace(",", "")

    match = re.search(r"-?\d+(?:\.\d+)?", text)

    if not match:
        return np.nan

    return float(match.group())


# =====================================================
# IMAGE URL EXTRACTION
# =====================================================

def extract_image(value):

    if isinstance(value, str):
        if value.startswith(("https://", "http://")):
            return value
        return ""

    if isinstance(value, dict):

        preferred = [
            "large", "hi_res", "high_res",
            "thumb", "thumbnail", "url", "src"
        ]

        for key in preferred:
            if key in value:
                result = extract_image(value[key])
                if result:
                    return result

        for item in value.values():
            result = extract_image(item)
            if result:
                return result

    elif isinstance(value, (list, tuple)):

        for item in value:
            result = extract_image(item)
            if result:
                return result

    return ""


# =====================================================
# READ RAW JSONL
# =====================================================

def load_raw_products():

    if not RAW_FILE.exists():
        raise FileNotFoundError(
            f"Raw dataset not found: {RAW_FILE}"
        )

    products = []

    with open(RAW_FILE, "r", encoding="utf-8") as file:

        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                products.append(json.loads(line))

            except json.JSONDecodeError:
                print(f"Skipping invalid JSON line: {line_number}")

    print(f"Raw products loaded: {len(products)}")

    return products


# =====================================================
# PROCESS PRODUCTS
# =====================================================

def process_products(raw_products):

    rows = []

    for index, product in enumerate(raw_products):

        title = safe_text(product.get("title"))

        if not title:
            continue

        product_id = safe_text(
            product.get("parent_asin")
        ) or f"product_{index + 1}"

        description = safe_text(
            product.get("description")
        )

        features = safe_text(
            product.get("features")
        )

        categories = safe_text(
            product.get("categories")
        )

        category = safe_text(
            product.get("category")
        )

        main_category = safe_text(
            product.get("main_category")
        )

        category_path = " > ".join(
            part for part in [
                main_category,
                category,
                categories
            ] if part
        )

        brand = safe_text(
            product.get("brand")
        )

        if not brand:
            brand = safe_text(product.get("store"))

        # Prefer numeric source price
        raw_price = product.get("price_numeric")

        if raw_price is None or safe_text(raw_price) == "":
            raw_price = product.get("price")

        price_usd = extract_price(raw_price)

        price_inr = (
            round(price_usd * USD_TO_INR, 2)
            if pd.notna(price_usd)
            else np.nan
        )

        rating = extract_price(
            product.get("average_rating")
        )

        rating_count = extract_price(
            product.get("rating_number")
        )

        image_url = extract_image(
            product.get("images")
        )

        search_text = " ".join(
            part for part in [
                title,
                description,
                features,
                brand,
                category_path
            ] if part
        )

        rows.append({

            "product_id": product_id,
            "title": title,
            "description": description,
            "features": features,
            "category_path": category_path,
            "brand": brand,
            "image_url": image_url,

            "price": price_usd,
            "currency": "USD",
            "price_inr": price_inr,
            "display_currency": "INR",

            "rating": rating,
            "rating_count": rating_count,

            "search_text": search_text
        })

    df = pd.DataFrame(rows)

    # Remove duplicate products
    df = df.drop_duplicates(
        subset=["product_id"],
        keep="first"
    )

    # Validate numeric columns
    for column in [
        "price",
        "price_inr",
        "rating",
        "rating_count"
    ]:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    df.loc[
        df["price"] < 0,
        ["price", "price_inr"]
    ] = np.nan

    df.loc[
        ~df["rating"].between(0, 5),
        "rating"
    ] = np.nan

    return df.reset_index(drop=True)


# =====================================================
# SAVE CSV
# =====================================================

def main():

    print("\nAmazon Dataset Recovery Started")
    print("=" * 50)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    raw_products = load_raw_products()

    df = process_products(raw_products)

    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    print("\nRecovery completed successfully!")
    print("=" * 50)

    print("Total products:", len(df))
    print("Products with images:", df["image_url"].ne("").sum())
    print("Products with prices:", df["price"].notna().sum())

    print("\nSample products:")

    print(
        df[
            ["title", "price", "price_inr", "rating"]
        ].head(10).to_string(index=False)
    )

    print("\nUSD price statistics:")
    print(df["price"].describe())

    print("\nINR price statistics:")
    print(df["price_inr"].describe())

    print("\nCSV saved at:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    main()
