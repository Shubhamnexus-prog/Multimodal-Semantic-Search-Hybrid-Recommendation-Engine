
import logging
from pathlib import Path

import faiss
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer


# ==========================================
# CONFIGURATION
# ==========================================

ROOT_DIR = Path(__file__).resolve().parents[2]

DATA_FILE = ROOT_DIR / "data" / "processed" / "amazon_products.csv"
MODEL_DIR = ROOT_DIR / "models"

INDEX_FILE = MODEL_DIR / "product_index.faiss"
METADATA_FILE = MODEL_DIR / "product_metadata.csv"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

BATCH_SIZE = 64

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s"
)

logger = logging.getLogger(__name__)


# ==========================================
# LOAD DATA
# ==========================================

def load_products():

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_FILE}\n"
            "Run download_dataset.py first."
        )

    df = pd.read_csv(DATA_FILE)

    if df.empty:
        raise ValueError("Product dataset is empty.")

    if "search_text" not in df.columns:
        raise ValueError("search_text column is missing.")

    df["search_text"] = (
        df["search_text"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    df = df[df["search_text"] != ""].copy()
    df = df.reset_index(drop=True)

    logger.info("Products loaded: %s", len(df))

    return df


# ==========================================
# LOAD EMBEDDING MODEL
# ==========================================

def load_embedding_model():

    logger.info("Loading Sentence Transformer model...")

    model = SentenceTransformer(MODEL_NAME)

    logger.info("Embedding model loaded.")

    return model


# ==========================================
# GENERATE EMBEDDINGS
# ==========================================

def generate_embeddings(model, texts):

    logger.info("Generating product embeddings...")

    embeddings = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    embeddings = np.asarray(
        embeddings,
        dtype=np.float32
    )

    logger.info(
        "Embedding shape: %s",
        embeddings.shape
    )

    return embeddings


# ==========================================
# BUILD FAISS INDEX
# ==========================================

def build_faiss_index(embeddings):

    dimension = embeddings.shape[1]

    logger.info(
        "Building FAISS index with dimension %s",
        dimension
    )

    # Inner product on normalized vectors = cosine similarity
    index = faiss.IndexFlatIP(dimension)

    index.add(embeddings)

    logger.info(
        "FAISS index created. Total vectors: %s",
        index.ntotal
    )

    return index


# ==========================================
# SAVE INDEX AND METADATA
# ==========================================

def save_artifacts(index, products):

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    faiss.write_index(
        index,
        str(INDEX_FILE)
    )

    products.to_csv(
        METADATA_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    logger.info("FAISS index saved: %s", INDEX_FILE)
    logger.info("Product metadata saved: %s", METADATA_FILE)


# ==========================================
# MAIN
# ==========================================

def main():

    products = load_products()

    model = load_embedding_model()

    embeddings = generate_embeddings(
        model,
        products["search_text"].tolist()
    )

    index = build_faiss_index(embeddings)

    save_artifacts(
        index,
        products
    )

    print("\n" + "=" * 50)
    print("SEMANTIC SEARCH INDEX CREATED")
    print("=" * 50)
    print(f"Products indexed : {index.ntotal}")
    print(f"Embedding size   : {embeddings.shape[1]}")
    print(f"Index file       : {INDEX_FILE}")
    print(f"Metadata file    : {METADATA_FILE}")
    print("=" * 50)


if __name__ == "__main__":
    main()
