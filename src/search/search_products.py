
from pathlib import Path

import faiss
import pandas as pd
from sentence_transformers import SentenceTransformer


# ==========================================
# CONFIGURATION
# ==========================================

ROOT_DIR = Path(__file__).resolve().parents[2]

MODEL_DIR = ROOT_DIR / "models"

INDEX_FILE = MODEL_DIR / "product_index.faiss"
METADATA_FILE = MODEL_DIR / "product_metadata.csv"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


# ==========================================
# LOAD SEARCH ENGINE
# ==========================================

def load_search_engine():

    if not INDEX_FILE.exists():
        raise FileNotFoundError(
            "FAISS index not found. "
            "Run src/embeddings/build_index.py first."
        )

    if not METADATA_FILE.exists():
        raise FileNotFoundError(
            "Product metadata not found. "
            "Build the index first."
        )

    print("Loading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    print("Loading FAISS index...")

    index = faiss.read_index(
        str(INDEX_FILE)
    )

    products = pd.read_csv(
        METADATA_FILE
    )

    if index.ntotal != len(products):
        raise ValueError(
            "Index and product metadata counts do not match."
        )

    print("Search engine ready!")

    return model, index, products


# ==========================================
# SEARCH PRODUCTS
# ==========================================

def search_products(
    query,
    model,
    index,
    products,
    top_k=10
):

    query = query.strip()

    if not query:
        print("Please enter a search query.")
        return pd.DataFrame()

    query_embedding = model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    scores, indices = index.search(
        query_embedding,
        min(top_k, index.ntotal)
    )

    results = []

    for score, idx in zip(scores[0], indices[0]):

        if idx < 0:
            continue

        product = products.iloc[int(idx)].to_dict()

        product["similarity_score"] = round(
            float(score),
            4
        )

        results.append(product)

    return pd.DataFrame(results)


# ==========================================
# DISPLAY RESULTS
# ==========================================

def display_results(results):

    if results.empty:
        print("No matching products found.")
        return

    print("\n" + "=" * 70)
    print("             SEMANTIC SEARCH RESULTS")
    print("=" * 70)

    for position, (_, product) in enumerate(
        results.iterrows(),
        start=1
    ):

        print(f"\n{position}. {product.get('title', 'Unknown')}")

        print(
            "Brand:",
            product.get("brand", "N/A")
        )

        print(
            "Category:",
            product.get("category_path", "N/A")
        )

        print(
            "Price:",
            product.get("price", "N/A")
        )

        print(
            "Rating:",
            product.get("rating", "N/A")
        )

        print(
            "Similarity:",
            product.get("similarity_score", "N/A")
        )

        print(
            "Image:",
            product.get("image_url", "N/A")
        )

        print("-" * 70)


# ==========================================
# INTERACTIVE SEARCH
# ==========================================

def main():

    model, index, products = load_search_engine()

    print("\nMULTIMODAL PRODUCT SEARCH ENGINE")
    print("Type 'exit' to close.")

    while True:

        query = input(
            "\nWhat product are you looking for? "
        ).strip()

        if query.lower() in ["exit", "quit"]:
            print("Search engine closed.")
            break

        results = search_products(
            query=query,
            model=model,
            index=index,
            products=products,
            top_k=10
        )

        display_results(results)


if __name__ == "__main__":
    main()
