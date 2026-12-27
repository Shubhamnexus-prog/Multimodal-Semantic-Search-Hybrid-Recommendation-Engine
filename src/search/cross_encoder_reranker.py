
from pathlib import Path
import sys
import time

import numpy as np

from fastembed.rerank.cross_encoder import TextCrossEncoder

from src.search.hybrid_search import HybridSearchEngine


# =========================================================
# CONFIGURATION
# =========================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

MODEL_NAME = "Xenova/ms-marco-MiniLM-L-6-v2"

DEFAULT_TOP_K = 10
CANDIDATE_K = 30

MAX_DOCUMENT_CHARS = 1800

MODEL_THREADS = 4


# =========================================================
# CROSS-ENCODER RERANKER
# =========================================================

class CrossEncoderReranker:

    def __init__(
        self,
        model_name=MODEL_NAME,
        threads=MODEL_THREADS,
    ):

        print("\nInitializing Cross-Encoder...")

        self.model_name = model_name

        self.model = TextCrossEncoder(
            model_name=model_name,
            threads=threads,
        )

        print("Cross-Encoder initialized successfully!")

    # =====================================================
    # BUILD DOCUMENT FOR RERANKING
    # =====================================================

    @staticmethod
    def build_document(product):

        parts = []

        title = product.get("title")

        brand = product.get("brand")

        category = product.get("category_path")

        description = product.get("description")

        features = product.get("features")

        if title and str(title) != "N/A":
            parts.append(
                f"Product title: {title}"
            )

        if brand and str(brand) != "N/A":
            parts.append(
                f"Brand: {brand}"
            )

        if category and str(category) != "N/A":
            parts.append(
                f"Category: {category}"
            )

        if description and str(description) != "N/A":
            parts.append(
                f"Description: {description}"
            )

        if features and str(features) != "N/A":
            parts.append(
                f"Features: {features}"
            )

        document = ". ".join(parts)

        return document[:MAX_DOCUMENT_CHARS]

    # =====================================================
    # RERANK CANDIDATES
    # =====================================================

    def rerank(
        self,
        query,
        candidates,
        top_k=DEFAULT_TOP_K,
    ):

        query = str(query).strip()

        if not query:
            return []

        if not candidates:
            return []

        if top_k <= 0:
            return []

        documents = [
            self.build_document(product)
            for product in candidates
        ]

        valid_positions = [
            index
            for index, document in enumerate(documents)
            if document.strip()
        ]

        if not valid_positions:
            return []

        valid_documents = [
            documents[index]
            for index in valid_positions
        ]

        print(
            f"\nCross-Encoder evaluating "
            f"{len(valid_documents)} candidates..."
        )

        start_time = time.perf_counter()

        # FastEmbed returns relevance scores in
        # the same order as the supplied documents.

        scores = list(
            self.model.rerank(
                query,
                valid_documents,
            )
        )

        elapsed = (
            time.perf_counter() - start_time
        )

        if len(scores) != len(valid_documents):

            raise RuntimeError(
                "Cross-Encoder returned an unexpected "
                "number of scores."
            )

        scores = np.asarray(
            scores,
            dtype=np.float32,
        )

        if not np.all(np.isfinite(scores)):

            raise RuntimeError(
                "Cross-Encoder produced invalid scores."
            )

        # Map scores to original candidate positions.

        score_map = {}

        for position, score in zip(
            valid_positions,
            scores,
        ):

            score_map[position] = float(score)

        # Sort candidates by Cross-Encoder score.

        ranked_positions = sorted(
            score_map.keys(),
            key=lambda position: score_map[position],
            reverse=True,
        )

        results = []

        for rank, position in enumerate(
            ranked_positions[:top_k],
            start=1,
        ):

            product = dict(
                candidates[position]
            )

            product["cross_encoder_score"] = round(
                score_map[position],
                6,
            )

            product["rerank_rank"] = rank

            product["ranking_method"] = (
                "Hybrid Search + Cross-Encoder"
            )

            results.append(product)

        print(
            f"Reranking completed in {elapsed:.3f} seconds."
        )

        return results


# =========================================================
# ADVANCED SEARCH ENGINE
# =========================================================

class CrossEncoderSearchEngine:

    def __init__(self):

        print("\n" + "=" * 65)

        print(
            "NOVAFIND CROSS-ENCODER SEARCH ENGINE"
        )

        print("=" * 65)

        # Existing hybrid engine remains unchanged.

        self.hybrid_engine = HybridSearchEngine()

        # New independent Cross-Encoder.

        self.reranker = CrossEncoderReranker()

        # Product metadata lookup.

        self.product_lookup = {}

        for _, row in self.hybrid_engine.df.iterrows():

            product_id = str(
                row.get("product_id", "")
            )

            self.product_lookup[product_id] = row

        print(
            "\nCross-Encoder Search Engine Ready!"
        )

    # =====================================================
    # ENRICH PRODUCT DOCUMENTS
    # =====================================================

    def enrich_candidates(self, candidates):

        enriched = []

        for candidate in candidates:

            product = dict(candidate)

            product_id = str(
                product.get("product_id", "")
            )

            row = self.product_lookup.get(
                product_id
            )

            if row is not None:

                for column in [
                    "description",
                    "features",
                    "category_path",
                    "brand",
                    "title",
                ]:

                    value = row.get(
                        column,
                        None,
                    )

                    if value is not None:

                        try:

                            if not np.isnan(value):

                                product[column] = str(
                                    value
                                )

                        except (TypeError, ValueError):

                            product[column] = str(
                                value
                            )

            enriched.append(product)

        return enriched

    # =====================================================
    # SEARCH
    # =====================================================

    def search(
        self,
        query,
        top_k=DEFAULT_TOP_K,
        candidate_k=CANDIDATE_K,
    ):

        query = str(query).strip()

        if not query:
            return []

        if top_k <= 0 or candidate_k <= 0:
            return []

        candidate_k = max(
            top_k,
            candidate_k,
        )

        print("\n" + "=" * 65)

        print(
            f"SEARCH QUERY: {query}"
        )

        print("=" * 65)

        # STEP 1: Hybrid retrieval

        print(
            "\nSTEP 1: Retrieving hybrid candidates..."
        )

        candidates = self.hybrid_engine.search(
            query,
            top_k=candidate_k,
        )

        if not candidates:

            print(
                "\nNo hybrid candidates found."
            )

            return []

        print(
            f"Hybrid candidates retrieved: {len(candidates)}"
        )

        # STEP 2: Add product descriptions/features

        candidates = self.enrich_candidates(
            candidates
        )

        # STEP 3: Cross-Encoder reranking

        print(
            "\nSTEP 2: Cross-Encoder reranking..."
        )

        final_results = self.reranker.rerank(
            query=query,
            candidates=candidates,
            top_k=top_k,
        )

        return final_results

    # =====================================================
    # DISPLAY RESULTS
    # =====================================================

    @staticmethod
    def display_results(results):

        if not results:

            print(
                "\nNo matching products found."
            )

            return

        print("\n" + "=" * 75)

        print(
            "NOVAFIND - CROSS-ENCODER FINAL RESULTS"
        )

        print("=" * 75)

        for product in results:

            print(
                f"\nRANK {product['rerank_rank']}: "
                f"{product['title']}"
            )

            print("-" * 75)

            print(
                f"Product ID       : {product['product_id']}"
            )

            print(
                f"Brand            : {product.get('brand', 'N/A')}"
            )

            print(
                f"Category         : {product.get('category', 'N/A')}"
            )

            print(
                f"Hybrid RRF Score : {product.get('hybrid_score', 0)}"
            )

            print(
                f"Semantic Score   : {product.get('semantic_score', 0)}"
            )

            print(
                f"Cross-Encoder    : "
                f"{product['cross_encoder_score']}"
            )

            print(
                f"Ranking Method   : {product['ranking_method']}"
            )

            print(
                f"Price INR        : {product.get('price_inr', 'N/A')}"
            )

            print(
                f"Rating           : {product.get('rating', 'N/A')}"
            )

            print(
                f"Image URL        : {product.get('image_url', 'N/A')}"
            )

        print("\n" + "=" * 75)


# =========================================================
# INTERACTIVE CLI
# =========================================================

def main():

    try:

        engine = CrossEncoderSearchEngine()

    except Exception as error:

        print(
            "\nINITIALIZATION FAILED"
        )

        print(
            f"Error: {error}"
        )

        print(
            "\nCheck FastEmbed installation and model availability."
        )

        sys.exit(1)

    print("\n" + "=" * 65)

    print(
        "NOVAFIND - ADVANCED SEMANTIC SEARCH"
    )

    print("=" * 65)

    print(
        "Hybrid retrieval + Cross-Encoder reranking"
    )

    print(
        "Type exit to stop."
    )

    while True:

        try:

            query = input(
                "\nEnter search query: "
            ).strip()

            if query.lower() in [
                "exit",
                "quit",
            ]:

                print(
                    "\nSearch engine stopped."
                )

                break

            if not query:

                print(
                    "Please enter a search query."
                )

                continue

            results = engine.search(
                query=query,
                top_k=10,
                candidate_k=30,
            )

            engine.display_results(
                results
            )

        except KeyboardInterrupt:

            print(
                "\nSearch engine stopped."
            )

            break

        except Exception as error:

            print(
                f"\nSEARCH ERROR: {error}"
            )


if __name__ == "__main__":
    main()
