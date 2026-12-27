
import csv
import json
from pathlib import Path

from src.search.cross_encoder_reranker import CrossEncoderSearchEngine
from src.evaluation.metrics import (
    precision_at_k,
    recall_at_k,
    ndcg_at_k,
    reciprocal_rank,
)


ROOT = Path(__file__).resolve().parents[2]

JUDGMENT_FILE = (
    ROOT / "src" / "evaluation"
    / "cross_encoder_judgments.json"
)

REPORT_FILE = (
    ROOT / "data" / "processed"
    / "cross_encoder_evaluation.csv"
)

QUERIES = [
    "gaming controller",
    "books for programming",
    "wireless headphones",
    "bluetooth speaker",
]

TOP_K = 10
CANDIDATE_K = 30


def load_judgments():

    if JUDGMENT_FILE.exists():

        with open(
            JUDGMENT_FILE,
            "r",
            encoding="utf-8",
        ) as file:

            return json.load(file)

    return {}


def save_judgments(judgments):

    JUDGMENT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with open(
        JUDGMENT_FILE,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            judgments,
            file,
            indent=4,
        )


def calculate_metrics(ranked_ids, relevant_ids):

    return {
        "precision_at_5": precision_at_k(
            ranked_ids,
            relevant_ids,
            5,
        ),

        "recall_at_5": recall_at_k(
            ranked_ids,
            relevant_ids,
            5,
        ),

        "ndcg_at_5": ndcg_at_k(
            ranked_ids,
            relevant_ids,
            5,
        ),

        "mrr": reciprocal_rank(
            ranked_ids,
            relevant_ids,
        ),
    }


def main():

    print("\nInitializing NovaFind evaluation...")

    engine = CrossEncoderSearchEngine()

    judgments = load_judgments()

    report_rows = []

    for query in QUERIES:

        print("\n" + "=" * 75)
        print("QUERY:", query)
        print("=" * 75)

        # Retrieve the same candidate set for both methods.

        candidates = engine.hybrid_engine.search(
            query,
            top_k=CANDIDATE_K,
        )

        if not candidates:

            print("No candidates found. Skipping.")
            continue

        if len(candidates) < TOP_K:

            print(
                f"Only {len(candidates)} candidates found."
            )

            print(
                "This query needs candidate-retrieval "
                "improvement before a fair Top-10 evaluation."
            )

            continue

        candidates = engine.enrich_candidates(
            candidates
        )

        # Show candidates for human relevance judgment.

        if query not in judgments:

            print("\nCANDIDATES:")

            for index, product in enumerate(
                candidates,
                start=1,
            ):

                print(
                    f"{index:2}. "
                    f"{product['product_id']} | "
                    f"{product['title'][:90]}"
                )

            print(
                "\nEnter relevant product IDs separated by commas."
            )

            print(
                "Enter SKIP to skip this query."
            )

            user_input = input(
                "\nRelevant IDs: "
            ).strip()

            if user_input.lower() == "skip":
                continue

            relevant_ids = {
                value.strip()
                for value in user_input.split(",")
                if value.strip()
            }

            candidate_ids = {
                str(item["product_id"])
                for item in candidates
            }

            invalid_ids = relevant_ids - candidate_ids

            if invalid_ids:

                print(
                    "Invalid product IDs:",
                    ", ".join(sorted(invalid_ids)),
                )

                print(
                    "Judgment not saved. Run again."
                )

                return

            if not relevant_ids:

                print(
                    "No relevant IDs supplied. Query skipped."
                )

                continue

            judgments[query] = sorted(
                relevant_ids
            )

            save_judgments(judgments)

            print(
                "Judgments saved successfully."
            )

        relevant_ids = set(
            judgments[query]
        )

        # Original Hybrid ranking.

        hybrid_results = candidates[:TOP_K]

        # Cross-Encoder ranking on exactly the same candidates.

        reranked_results = engine.reranker.rerank(
            query=query,
            candidates=candidates,
            top_k=TOP_K,
        )

        hybrid_ids = [
            str(item["product_id"])
            for item in hybrid_results
        ]

        reranked_ids = [
            str(item["product_id"])
            for item in reranked_results
        ]

        # Calculate both sets of metrics.

        hybrid_metrics = calculate_metrics(
            hybrid_ids,
            relevant_ids,
        )

        reranked_metrics = calculate_metrics(
            reranked_ids,
            relevant_ids,
        )

        print("\nMETRIC COMPARISON")

        print(
            f"{'Metric':<20}"
            f"{'Hybrid':>12}"
            f"{'Cross-Encoder':>18}"
        )

        for metric in hybrid_metrics:

            print(
                f"{metric:<20}"
                f"{hybrid_metrics[metric]:>12.4f}"
                f"{reranked_metrics[metric]:>18.4f}"
            )

        report_rows.append({

            "query": query,

            **{
                f"hybrid_{key}": value
                for key, value in hybrid_metrics.items()
            },

            **{
                f"cross_encoder_{key}": value
                for key, value in reranked_metrics.items()
            },

            "relevant_products": len(relevant_ids),

            "candidate_count": len(candidates),

        })

        # Save after each query.

        REPORT_FILE.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with open(
            REPORT_FILE,
            "w",
            newline="",
            encoding="utf-8",
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=list(report_rows[0].keys()),
            )

            writer.writeheader()
            writer.writerows(report_rows)

    print("\n" + "=" * 75)

    print("EVALUATION COMPLETED")

    print(
        "Judgments:",
        JUDGMENT_FILE,
    )

    print(
        "Report:",
        REPORT_FILE,
    )

    print(
        "Queries evaluated:",
        len(report_rows),
    )


if __name__ == "__main__":
    main()
