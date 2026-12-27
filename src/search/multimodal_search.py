
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
from fastembed import ImageEmbedding, TextEmbedding


# ============================================================
# PATHS AND CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

EMBEDDINGS_PATH = (
    PROJECT_ROOT / "data" / "processed" / "image_embeddings.npy"
)

METADATA_PATH = (
    PROJECT_ROOT / "data" / "processed" / "image_metadata.json"
)

VISION_MODEL = "Qdrant/clip-ViT-B-32-vision"
TEXT_MODEL = "Qdrant/clip-ViT-B-32-text"

DEFAULT_TOP_K = 10
EXPECTED_DIMENSION = 512

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# MULTIMODAL SEARCH ENGINE
# ============================================================

class MultimodalSearchEngine:

    def __init__(self):

        logger.info("Initializing NovaFind Multimodal Search...")

        self._validate_files()

        # Load image embeddings
        self.image_vectors = np.load(
            EMBEDDINGS_PATH
        ).astype(np.float32)

        # Load product metadata
        with open(
            METADATA_PATH,
            "r",
            encoding="utf-8",
        ) as file:

            self.metadata = json.load(file)

        self.products = self.metadata["products"]

        self._validate_index()

        # Load CLIP text model
        logger.info("Loading CLIP text model...")

        self.text_model = TextEmbedding(
            model_name=TEXT_MODEL
        )

        # Load CLIP vision model
        logger.info("Loading CLIP vision model...")

        self.vision_model = ImageEmbedding(
            model_name=VISION_MODEL
        )

        logger.info(
            "Multimodal search engine initialized successfully."
        )

        logger.info(
            "Indexed products: %s",
            len(self.products),
        )

    # --------------------------------------------------------
    # VALIDATION
    # --------------------------------------------------------

    def _validate_files(self):

        if not EMBEDDINGS_PATH.exists():
            raise FileNotFoundError(
                f"Image embeddings not found: {EMBEDDINGS_PATH}"
            )

        if not METADATA_PATH.exists():
            raise FileNotFoundError(
                f"Image metadata not found: {METADATA_PATH}"
            )

    def _validate_index(self):

        if self.image_vectors.ndim != 2:
            raise ValueError(
                "Image embeddings must be a 2D matrix."
            )

        if self.image_vectors.shape[1] != EXPECTED_DIMENSION:
            raise ValueError(
                f"Expected {EXPECTED_DIMENSION} dimensions, "
                f"got {self.image_vectors.shape[1]}."
            )

        if len(self.products) != len(self.image_vectors):
            raise ValueError(
                "Metadata and embedding counts do not match."
            )

        if not np.isfinite(self.image_vectors).all():
            raise ValueError(
                "Image embeddings contain invalid values."
            )

    # --------------------------------------------------------
    # VECTOR NORMALIZATION
    # --------------------------------------------------------

    @staticmethod
    def normalize_vector(vector: np.ndarray) -> np.ndarray:

        vector = np.asarray(
            vector,
            dtype=np.float32,
        ).reshape(-1)

        norm = np.linalg.norm(vector)

        if norm == 0:
            raise ValueError(
                "Cannot normalize a zero-length embedding."
            )

        return vector / norm

    # --------------------------------------------------------
    # SEARCH RESULTS
    # --------------------------------------------------------

    def _rank_results(
        self,
        query_vector: np.ndarray,
        top_k: int = DEFAULT_TOP_K,
    ) -> list[dict[str, Any]]:

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        query_vector = self.normalize_vector(query_vector)

        # Cosine similarity because both vectors are normalized
        scores = self.image_vectors @ query_vector

        top_indices = np.argsort(scores)[::-1][:top_k]

        results = []

        for rank, index in enumerate(top_indices, start=1):

            product = self.products[int(index)]

            results.append({

                "rank": rank,

                "product_id": product["product_id"],

                "title": product["title"],

                "image_url": product.get("image_url"),

                "image_path": product.get("image_path"),

                "score": round(
                    float(scores[index]),
                    6,
                ),

            })

        return results

    # --------------------------------------------------------
    # TEXT-TO-IMAGE SEARCH
    # --------------------------------------------------------

    def search_text(
        self,
        query: str,
        top_k: int = DEFAULT_TOP_K,
    ) -> list[dict[str, Any]]:

        query = query.strip()

        if not query:
            raise ValueError("Search query cannot be empty.")

        logger.info(
            "Text-to-image search: %s",
            query,
        )

        query_embedding = next(
            self.text_model.embed([query])
        )

        return self._rank_results(
            np.asarray(query_embedding),
            top_k,
        )

    # --------------------------------------------------------
    # IMAGE-TO-PRODUCT SEARCH
    # --------------------------------------------------------

    def search_image(
        self,
        image_path: str | Path,
        top_k: int = DEFAULT_TOP_K,
    ) -> list[dict[str, Any]]:

        image_path = Path(image_path).expanduser()

        if not image_path.is_file():
            raise FileNotFoundError(
                f"Query image not found: {image_path}"
            )

        logger.info(
            "Image-to-product search: %s",
            image_path,
        )

        query_embedding = next(
            self.vision_model.embed([str(image_path)])
        )

        return self._rank_results(
            np.asarray(query_embedding),
            top_k,
        )

    # --------------------------------------------------------
    # DISPLAY RESULTS
    # --------------------------------------------------------

    @staticmethod
    def display_results(
        results: list[dict[str, Any]],
    ):

        if not results:
            print("\nNo products found.")
            return

        print("\n" + "=" * 75)
        print("NOVAFIND MULTIMODAL SEARCH RESULTS")
        print("=" * 75)

        for item in results:

            print(f"\nRank       : {item['rank']}")

            print(f"Product ID : {item['product_id']}")

            print(f"Title      : {item['title']}")

            print(f"CLIP Score : {item['score']}")

            print(f"Image URL  : {item['image_url']}")

            print(f"Image Path : {item['image_path']}")

            print("-" * 75)


# ============================================================
# INTERACTIVE CLI
# ============================================================

def main():

    engine = MultimodalSearchEngine()

    while True:

        print("\n" + "=" * 55)
        print("          NOVAFIND MULTIMODAL SEARCH")
        print("=" * 55)

        print("1. Text-to-Image Search")
        print("2. Image-to-Product Search")
        print("3. Exit")

        choice = input(
            "\nSelect option: "
        ).strip()

        try:

            if choice == "1":

                query = input(
                    "\nEnter product description: "
                )

                results = engine.search_text(
                    query=query,
                    top_k=10,
                )

                engine.display_results(results)

            elif choice == "2":

                image_path = input(
                    "\nEnter image file path: "
                ).strip().strip('"')

                results = engine.search_image(
                    image_path=image_path,
                    top_k=10,
                )

                engine.display_results(results)

            elif choice == "3":

                print("\nExiting NovaFind.")
                break

            else:

                print("\nInvalid option. Select 1, 2 or 3.")

        except (ValueError, FileNotFoundError) as error:

            print(f"\nSearch error: {error}")

        except Exception:

            logger.exception(
                "Unexpected multimodal search error."
            )

            print(
                "\nAn unexpected error occurred. "
                "Check the terminal logs."
            )


if __name__ == "__main__":
    main()
