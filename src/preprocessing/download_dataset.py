
import json
import logging
import re
from pathlib import Path

import numpy as np
import pandas as pd
from datasets import load_dataset


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

RAW_FILE = RAW_DIR / "amazon_products_raw.jsonl"
PROCESSED_FILE = PROCESSED_DIR / "amazon_products.csv"

DATASET_NAME = "gatech-scheller-ai-in-business/amazon-products"
DATASET_CONFIG = "default"
DATASET_SPLIT = "train"

# Illustrative conversion rate. Not a live exchange rate.
USD_TO_INR = 95.0

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("amazon_dataset")


# ============================================================
# CREATE DIRECTORIES
# ============================================================

def create_directories():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# SAFE VALUE CONVERSION
# ============================================================

def is_missing(value):
    if value is None:
        return True

    if isinstance(value, (list, tuple, dict, np.ndarray)):
        return False

    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def safe_text(value):
    """
    Convert strings, lists, dictionaries and arrays into text.
    """

    if is_missing(value):
        return ""

    if isinstance(value, np.ndarray):
        value = value.tolist()

    if isinstance(value, (list, tuple)):
        parts = [safe_text(item) for item in value]
        return " ".join(part for part in parts if part).strip()

    if isinstance(value, dict):
        parts = []

        for key, item in value.items():
            if isinstance(item, (str, int, float)):
                parts.append(safe_text(item))

        return " ".join(parts).strip()

    return str(value).strip()


# ============================================================
# PRICE EXTRACTION
# ============================================================

def extract_price(value):
    """
    Extract numeric price from values such as:
    '$109.99', '109.99', 'USD 79.90'
    """

    if is_missing(value):
        return np.nan

    if isinstance(value, (int, float, np.number)):
        return float(value)

    text = str(value).strip()

    if not text:
        return np.nan

    cleaned = text.replace(",", "")

    match = re.search(r"-?\d+(?:\.\d+)?", cleaned)

    if not match:
        return np.nan

    try:
        return float(match.group())
    except ValueError:
        return np.nan


# ============================================================
# IMAGE URL EXTRACTION
# ============================================================

def extract_image_url(value):
    """
    Extract the best available image URL from nested
    Amazon dataset image structures.
    """

    if is_missing(value):
        return ""

    if isinstance(value, np.ndarray):
        value = value.tolist()

    if isinstance(value, str):
        if value.startswith(("http://", "https://")):
            return value
        return ""

    if isinstance(value, dict):

        # Common image URL keys
        preferred_keys = [
            "large",
            "hi_res",
            "high_res",
            "thumb",
            "thumbnail",
            "url",
            "src",
        ]

        for key in preferred_keys:
            if key in value:
                result = extract_image_url(value[key])

                if result:
                    return result

        # Check remaining nested values
        for item in value.values():
            result = extract_image_url(item)

            if result:
                return result

    elif isinstance(value, (list, tuple)):

        for item in value:
            result = extract_image_url(item)

            if result:
                return result

    return ""


# ============================================================
# BRAND EXTRACTION
# ============================================================

def extract_brand(product):
    """
    Extract brand from store or brand fields.
    """

    brand = safe_text(product.get("brand", ""))

    if not brand:
        brand = safe_text(product.get("store", ""))

    return brand


# ============================================================
# DATASET DOWNLOAD
# ============================================================

def download_amazon_dataset():

    logger.info("Downloading Amazon products dataset...")

    dataset = load_dataset(
        DATASET_NAME,
        DATASET_CONFIG,
        split=DATASET_SPLIT
    )

    logger.info("Dataset downloaded successfully.")
    logger.info("Total records: %s", len(dataset))
    logger.info("Dataset columns: %s", dataset.column_names)

    return dataset


# ============================================================
# SAVE RAW DATA
# ============================================================

def save_raw_dataset(dataset):

    logger.info("Saving original raw dataset...")

    with open(RAW_FILE, "w", encoding="utf-8") as file:

        for product in dataset:

            file.write(
                json.dumps(
                    product,
                    ensure_ascii=False,
                    default=str
                ) + "\n"
            )

    logger.info("Raw dataset saved: %s", RAW_FILE)


# ============================================================
# PRODUCT PREPROCESSING
# ============================================================

def process_products(dataset):

    logger.info("Processing product records...")

    products = []

    for index, product in enumerate(dataset):

        product_id = safe_text(
            product.get("parent_asin", "")
        )

        if not product_id:
            product_id = f"product_{index + 1}"

        title = safe_text(
            product.get("title", "")
        )

        description = safe_text(
            product.get("description", "")
        )

        features = safe_text(
            product.get("features", "")
        )

        categories = safe_text(
            product.get("categories", "")
        )

        category = safe_text(
            product.get("category", "")
        )

        main_category = safe_text(
            product.get("main_category", "")
        )

        category_path = " > ".join(
            item for item in [
                main_category,
                category,
                categories
            ] if item
        )

        brand = extract_brand(product)

        image_url = extract_image_url(
            product.get("images", "")
        )

        # Preserve original USD price
        price_value = product.get("price_numeric")

        if is_missing(price_value):
            price_value = product.get("price")

        price_usd = extract_price(price_value)

        # INR conversion
        if pd.notna(price_usd):
            price_inr = round(
                price_usd * USD_TO_INR,
                2
            )
        else:
            price_inr = np.nan

        rating = extract_price(
            product.get("average_rating")
        )

        rating_count = extract_price(
            product.get("rating_number")
        )

        # Combined searchable text
        search_text = " ".join(
            item for item in [
                title,
                description,
                features,
                brand,
                category_path
            ] if item
        )

        products.append({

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

        if (index + 1) % 500 == 0:
            logger.info(
                "Processed %s products...",
                index + 1
            )

    return pd.DataFrame(products)


# ============================================================
# DATA CLEANING
# ============================================================

def clean_products(products):

    logger.info("Cleaning product data...")

    # Remove empty titles
    products = products[
        products["title"].notna()
        & (products["title"].str.strip() != "")
    ].copy()

    # Remove duplicate product IDs
    products = products.drop_duplicates(
        subset=["product_id"],
        keep="first"
    )

    # Clean price values
    products["price"] = pd.to_numeric(
        products["price"],
        errors="coerce"
    )

    products["price_inr"] = pd.to_numeric(
        products["price_inr"],
        errors="coerce"
    )

    products["rating"] = pd.to_numeric(
        products["rating"],
        errors="coerce"
    )

    products["rating_count"] = pd.to_numeric(
        products["rating_count"],
        errors="coerce"
    )

    # Remove negative or invalid prices
    products.loc[
        products["price"] < 0,
        ["price", "price_inr"]
    ] = np.nan

    # Rating validation
    products.loc[
        ~products["rating"].between(0, 5),
        "rating"
    ] = np.nan

    # Search text fallback
    products["search_text"] = (
        products["search_text"]
        .fillna("")
        .str.strip()
    )

    products = products.reset_index(drop=True)

    return products


# ============================================================
# SAVE PROCESSED DATA
# ============================================================

def save_processed_dataset(products):

    logger.info("Saving processed CSV...")

    products.to_csv(
        PROCESSED_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    logger.info("Processed CSV saved: %s", PROCESSED_FILE)


# ============================================================
# DATASET REPORT
# ============================================================

def show_dataset_report(products):

    print("\n" + "=" * 65)
    print("       AMAZON PRODUCT DATASET REPORT")
    print("=" * 65)

    print(f"\nTotal products       : {len(products)}")

    print(
        f"Products with images : "
        f"{products['image_url'].ne('').sum()}"
    )

    print(
        f"Products with prices : "
        f"{products['price'].notna().sum()}"
    )

    print(
        f"Products with ratings: "
        f"{products['rating'].notna().sum()}"
    )

    print("\nPRICE STATISTICS (USD)")

    print(
        products["price"].describe().round(2)
    )

    print("\nPRICE STATISTICS (INR - ESTIMATED)")

    print(
        products["price_inr"].describe().round(2)
    )

    print("\nSAMPLE PRODUCTS")

    columns = [
        "title",
        "price",
        "price_inr",
        "rating"
    ]

    print(
        products[columns]
        .head(10)
        .to_string(index=False)
    )

    print("\nOUTPUT FILES")

    print(f"Raw JSONL : {RAW_FILE}")
    print(f"CSV       : {PROCESSED_FILE}")

    print("\n" + "=" * 65)


# ============================================================
# MAIN
# ============================================================

def main():

    try:

        create_directories()

        dataset = download_amazon_dataset()

        save_raw_dataset(dataset)

        products = process_products(dataset)

        products = clean_products(products)

        save_processed_dataset(products)

        show_dataset_report(products)

        logger.info(
            "Amazon dataset preprocessing completed successfully!"
        )

    except Exception:

        logger.exception(
            "Dataset preprocessing failed."
        )

        raise


if __name__ == "__main__":
    main()
