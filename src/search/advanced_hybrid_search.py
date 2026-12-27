
from __future__ import annotations

import logging
from typing import Any

import numpy as np

from src.search.hybrid_search import HybridSearchEngine
from src.search.multimodal_search import MultimodalSearchEngine


# ============================================================
# CONFIGURATION
# ============================================================

CANDIDATE_LIMIT = 100
DEFAULT_TOP_K = 10

# Reciprocal Rank Fusion constant
RRF_K = 60

# Hybrid lexical + semantic search has higher priority.
HYBRID_WEIGHT = 0.70
CLIP_WEIGHT = 0.30

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# ADVANCED MULTIMODAL HYBRID SEARCH
# ============================================================

class AdvancedHybridSearchEngine:

    def __init__(self):

        logger.info("Initializing Advanced Hybrid Search...")

        self.hybrid_engine = HybridSearchEngine()

        self.clip_engine = MultimodalSearchEngine()

        logger.info(
            "Advanced Hybrid Search initialized successfully."
        )

    # --------------------------------------------------------
    # RECIPROCAL RANK FUSION
    # --------------------------------------------------------

    @staticmethod
    def reciprocal_rank_score(
        rank: int,
        weight: float,
    ) -> float:

        return weight / (RRF_K + rank)

    # --------------------------------------------------------
    # TEXT QUERY EMBEDDING
    # --------------------------------------------------------

    def _get_clip_scores(self, query: str) -> dict[str, float]:

        query_embedding = next(
            self.clip_engine.text_model.embed([query])
        )

        query_vector = self.clip_engine.normalize_vector(
            np.asarray(query_embedding)
        )

        scores = (
            self.clip_engine.image_vectors @ query_vector
        )

        return {
            product["product_id"]: float(scores[index])
            for index, product in enumerate(
                self.clip_engine.products
            )
        }

    # --------------------------------------------------------
    # SEARCH
    # --------------------------------------------------------

    def search(
        self,
        query: str,
        top_k: int = DEFAULT_TOP_K,
    ) -> list[dict[str, Any]]:

        query = query.strip()

        if not query:
            raise ValueError("Search query cannot be empty.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        logger.info(
            "Advanced multimodal search: %s",
            query,
        )

        # Step 1: Retrieve lexical + BGE semantic candidates.
        hybrid_results = self.hybrid_engine.search(
            query=query,
            top_k=CANDIDATE_LIMIT,
        )

        if not hybrid_results:
            return []

        # Step 2: Calculate CLIP similarity for all indexed images.
        clip_scores = self._get_clip_scores(query)

        # Step 3: Prepare product lookup.
        product_lookup = {
            product["product_id"]: product
            for product in self.clip_engine.products
        }

        # Step 4: Rank candidates from hybrid search.
        hybrid_rank = {
            item["product_id"]: rank
            for rank, item in enumerate(
                hybrid_results,
                start=1,
            )
        }

        # Step 5: Rank all CLIP products.
        clip_ranked_ids = sorted(
            clip_scores,
            key=clip_scores.get,
            reverse=True,
        )

        clip_rank = {
            product_id: rank
            for rank, product_id in enumerate(
                clip_ranked_ids,
                start=1,
            )
        }

        # Step 6: Fuse rankings.
        fused_results = []

        for item in hybrid_results:

            product_id = item["product_id"]

            clip_score = clip_scores.get(
                product_id,
                0.0,
            )

            h_rank = hybrid_rank[product_id]

            c_rank = clip_rank.get(
                product_id,
                len(clip_ranked_ids) + 1,
            )

            hybrid_rrf = self.reciprocal_rank_score(
                h_rank,
                HYBRID_WEIGHT,
            )

            clip_rrf = self.reciprocal_rank_score(
                c_rank,
                CLIP_WEIGHT,
            )

            final_score = hybrid_rrf + clip_rrf

            product_metadata = product_lookup.get(
                product_id,
                {},
            )

            result = {
                **item,

                "image_url": product_metadata.get(
                    "image_url",
                    item.get("image_url"),
                ),

                "image_path": product_metadata.get(
                    "image_path",
                ),

                "clip_score": round(
                    clip_score,
                    6,
                ),

                "hybrid_rank": h_rank,

                "clip_rank": c_rank,

                "hybrid_rrf_score": round(
                    hybrid_rrf,
                    8,
                ),

                "clip_rrf_score": round(
                    clip_rrf,
                    8,
                ),

                "final_score": round(
                    final_score,
                    8,
                ),

                "ranking_method": "Weighted RRF",

            }

            fused_results.append(result)

        # Step 7: Final ranking.
        fused_results.sort(
            key=lambda item: item["final_score"],
            reverse=True,
        )

        for rank, item in enumerate(
            fused_results[:top_k],
            start=1,
        ):
            item["final_rank"] = rank

        logger.info(
            "Hybrid candidates: %s | Results returned: %s",
            len(hybrid_results),
            min(top_k, len(fused_results)),
        )

        return fused_results[:top_k]

    # --------------------------------------------------------
    # DISPLAY
    # --------------------------------------------------------

    @staticmethod
    def display_results(
        results: list[dict[str, Any]],
    ):

        print("\n" + "=" * 80)
        print("NOVAFIND ADVANCED MULTIMODAL HYBRID RESULTS")
        print("=" * 80)

        if not results:
            print("No products found.")
            return

        for item in results:

            print(
                f"\nFinal Rank       : {item['final_rank']}"
            )

            print(
                f"Product ID       : {item['product_id']}"
            )

            print(
                f"Title            : {item['title']}"
            )

            print(
                f"Hybrid Rank      : {item['hybrid_rank']}"
            )

            print(
                f"CLIP Rank        : {item['clip_rank']}"
            )

            print(
                f"Semantic Score   : {item.get('semantic_score')}"
            )

            print(
                f"CLIP Score       : {item['clip_score']}"
            )

            print(
                f"Final RRF Score  : {item['final_score']}"
            )

            print(
                f"Image URL        : {item.get('image_url')}"
            )

            print("-" * 80)


# ============================================================
# CLI
# ============================================================

def main():

    engine = AdvancedHybridSearchEngine()

    while True:

        print("\n" + "=" * 55)
        print("       NOVAFIND ADVANCED HYBRID SEARCH")
        print("=" * 55)

        print("1. Search Products")
        print("2. Exit")

        choice = input("\nSelect option: ").strip()

        if choice == "1":

            query = input(
                "\nEnter your product search: "
            ).strip()

            try:

                results = engine.search(
                    query=query,
                    top_k=10,
                )

                engine.display_results(results)

            except Exception:

                logger.exception(
                    "Advanced hybrid search failed."
                )

                print(
                    "\nSearch failed. Check the terminal logs."
                )

        elif choice == "2":

            print("\nExiting NovaFind.")
            break

        else:

            print("\nInvalid option.")


if __name__ == "__main__":
    main()
