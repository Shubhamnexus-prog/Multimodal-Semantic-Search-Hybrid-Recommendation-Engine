
import time

from src.search.hybrid_search import HybridSearchEngine
from src.search.cross_encoder_reranker import CrossEncoderSearchEngine


QUERIES = [
    "gaming controller",
    "books for programming",
    "wireless headphones",
    "bluetooth speaker",
    "gaming laptop",
]

TOP_K = 10
CANDIDATE_K = 30


def main():

    print("\nInitializing comparison engines...")

    cross_engine = CrossEncoderSearchEngine()

    hybrid_engine = cross_engine.hybrid_engine

    for query in QUERIES:

        print("\n" + "=" * 85)
        print("QUERY:", query)
        print("=" * 85)

        # -----------------------------
        # 1. Original Hybrid Search
        # -----------------------------

        start = time.perf_counter()

        hybrid_results = hybrid_engine.search(
            query,
            top_k=TOP_K,
        )

        hybrid_time = time.perf_counter() - start

        # -----------------------------
        # 2. Cross-Encoder Search
        # -----------------------------

        start = time.perf_counter()

        reranked_results = cross_engine.search(
            query=query,
            top_k=TOP_K,
            candidate_k=CANDIDATE_K,
        )

        rerank_time = time.perf_counter() - start

        hybrid_ids = [
            str(item["product_id"])
            for item in hybrid_results
        ]

        reranked_ids = [
            str(item["product_id"])
            for item in reranked_results
        ]

        # -----------------------------
        # 3. Compare rankings
        # -----------------------------

        print("\nORIGINAL HYBRID RANKING")

        for rank, item in enumerate(
            hybrid_results,
            start=1,
        ):

            print(
                f"{rank:2}. "
                f"{item['product_id']} | "
                f"{item['title'][:75]}"
            )

        print("\nCROSS-ENCODER RANKING")

        for rank, item in enumerate(
            reranked_results,
            start=1,
        ):

            print(
                f"{rank:2}. "
                f"{item['product_id']} | "
                f"Score: {item['cross_encoder_score']:.4f} | "
                f"{item['title'][:65]}"
            )

        # -----------------------------
        # 4. Ranking changes
        # -----------------------------

        print("\nRANKING CHANGES")

        hybrid_rank = {
            product_id: rank
            for rank, product_id in enumerate(
                hybrid_ids,
                start=1,
            )
        }

        reranked_rank = {
            product_id: rank
            for rank, product_id in enumerate(
                reranked_ids,
                start=1,
            )
        }

        common_ids = set(hybrid_ids) & set(reranked_ids)

        if not common_ids:

            print("No common products found.")

        for product_id in common_ids:

            old_rank = hybrid_rank[product_id]
            new_rank = reranked_rank[product_id]

            movement = old_rank - new_rank

            if movement > 0:
                status = f"UP {movement} positions"

            elif movement < 0:
                status = f"DOWN {abs(movement)} positions"

            else:
                status = "UNCHANGED"

            print(
                f"{product_id}: "
                f"{old_rank} -> {new_rank} "
                f"({status})"
            )

        print("\nPERFORMANCE")

        print(
            f"Hybrid Search Time: "
            f"{hybrid_time:.4f} seconds"
        )

        print(
            f"Cross-Encoder Search Time: "
            f"{rerank_time:.4f} seconds"
        )

        print(
            f"Hybrid Results: {len(hybrid_results)}"
        )

        print(
            f"Reranked Results: {len(reranked_results)}"
        )


if __name__ == "__main__":
    main()
