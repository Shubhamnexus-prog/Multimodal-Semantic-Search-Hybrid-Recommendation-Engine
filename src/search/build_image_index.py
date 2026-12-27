
import argparse
import json
import logging
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from PIL import Image
from fastembed import ImageEmbedding


# ==========================================
# CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT / "data" / "processed" / "amazon_products.csv"
)

IMAGE_DIR = (
    PROJECT_ROOT / "data" / "cache" / "product_images"
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

EMBEDDINGS_PATH = OUTPUT_DIR / "image_embeddings.npy"
METADATA_PATH = OUTPUT_DIR / "image_metadata.json"

MODEL_NAME = "Qdrant/clip-ViT-B-32-vision"

BATCH_SIZE = 16
REQUEST_TIMEOUT = 20

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("NovaFind.ImageIndex")


# ==========================================
# IMAGE DOWNLOADER
# ==========================================

def download_image(session, product_id, image_url):

    safe_id = re.sub(
        r"[^A-Za-z0-9_-]",
        "_",
        str(product_id),
    )

    image_path = IMAGE_DIR / f"{safe_id}.jpg"

    if image_path.exists():
        try:
            with Image.open(image_path) as image:
                image.verify()

            return image_path

        except Exception:
            image_path.unlink(missing_ok=True)

    try:
        response = session.get(
            image_url,
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        from io import BytesIO

        image = Image.open(
            BytesIO(response.content)
        ).convert("RGB")

        image.save(
            image_path,
            format="JPEG",
            quality=90,
        )

        return image_path

    except Exception as exc:

        logger.warning(
            "Image download failed: %s | %s",
            product_id,
            exc,
        )

        return None


# ==========================================
# VECTOR NORMALIZATION
# ==========================================

def normalize_vectors(vectors):

    norms = np.linalg.norm(
        vectors,
        axis=1,
        keepdims=True,
    )

    norms = np.maximum(norms, 1e-12)

    return vectors / norms


# ==========================================
# BUILD IMAGE INDEX
# ==========================================

def build_index(limit=10):

    IMAGE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not DATASET_PATH.exists():
        raise FileNotFoundError(DATASET_PATH)

    df = pd.read_csv(DATASET_PATH)

    required_columns = [
        "product_id",
        "title",
        "image_url",
    ]

    for column in required_columns:

        if column not in df.columns:
            raise ValueError(
                f"Missing dataset column: {column}"
            )

    df = df.dropna(
        subset=["product_id", "image_url"]
    ).copy()

    df["image_url"] = df["image_url"].astype(str)

    df = df[
        df["image_url"].str.startswith(
            "http",
            na=False,
        )
    ]

    if limit > 0:
        df = df.head(limit)

    logger.info(
        "Products selected: %s",
        len(df),
    )

    # ======================================
    # LOAD CLIP VISION MODEL
    # ======================================

    logger.info("Loading CLIP vision model...")

    model = ImageEmbedding(
        model_name=MODEL_NAME,
    )

    logger.info("CLIP vision model loaded.")

    session = requests.Session()

    session.headers.update({
        "User-Agent": "NovaFind/1.0"
    })

    valid_products = []
    valid_image_paths = []

    # ======================================
    # DOWNLOAD IMAGES
    # ======================================

    for index, row in enumerate(
        df.itertuples(index=False),
        start=1,
    ):

        product_id = str(row.product_id)
        image_url = str(row.image_url)

        image_path = download_image(
            session,
            product_id,
            image_url,
        )

        if image_path is None:
            continue

        valid_products.append({
            "product_id": product_id,
            "title": str(row.title),
            "image_url": image_url,
            "image_path": str(image_path),
        })

        valid_image_paths.append(
            str(image_path)
        )

        logger.info(
            "Downloaded %s/%s",
            index,
            len(df),
        )

    session.close()

    if not valid_image_paths:
        raise RuntimeError(
            "No valid product images downloaded."
        )

    # ======================================
    # GENERATE IMAGE EMBEDDINGS
    # ======================================

    logger.info(
        "Generating CLIP image embeddings..."
    )

    all_vectors = []

    for start in range(
        0,
        len(valid_image_paths),
        BATCH_SIZE,
    ):

        batch_paths = valid_image_paths[
            start:start + BATCH_SIZE
        ]

        vectors = list(
            model.embed(batch_paths)
        )

        if len(vectors) != len(batch_paths):
            raise RuntimeError(
                "Embedding batch size mismatch."
            )

        batch_vectors = np.asarray(
            vectors,
            dtype=np.float32,
        )

        all_vectors.extend(
            batch_vectors
        )

        logger.info(
            "Embedded %s/%s images",
            min(
                start + len(batch_paths),
                len(valid_image_paths),
            ),
            len(valid_image_paths),
        )

    # ======================================
    # SAVE INDEX
    # ======================================

    embeddings = np.asarray(
        all_vectors,
        dtype=np.float32,
    )

    embeddings = normalize_vectors(
        embeddings
    ).astype(np.float32)

    if embeddings.shape[1] != 512:
        raise ValueError(
            f"Expected 512 dimensions, got {embeddings.shape[1]}"
        )

    np.save(
        EMBEDDINGS_PATH,
        embeddings,
    )

    metadata = {
        "model": MODEL_NAME,
        "embedding_dimension": 512,
        "total_products": len(valid_products),
        "failed_images": (
            len(df) - len(valid_products)
        ),
        "created_at": time.strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "products": valid_products,
    }

    with open(
        METADATA_PATH,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            metadata,
            file,
            indent=2,
            ensure_ascii=False,
        )

    logger.info("=" * 55)
    logger.info("IMAGE INDEX BUILD COMPLETED")
    logger.info("=" * 55)

    logger.info(
        "Products indexed: %s",
        len(valid_products),
    )

    logger.info(
        "Failed images: %s",
        metadata["failed_images"],
    )

    logger.info(
        "Embedding shape: %s",
        embeddings.shape,
    )

    logger.info(
        "Saved embeddings: %s",
        EMBEDDINGS_PATH,
    )

    logger.info(
        "Saved metadata: %s",
        METADATA_PATH,
    )


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="NovaFind CLIP Image Index Builder"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Number of products. Use 0 for all products.",
    )

    args = parser.parse_args()

    build_index(
        limit=args.limit,
    )
