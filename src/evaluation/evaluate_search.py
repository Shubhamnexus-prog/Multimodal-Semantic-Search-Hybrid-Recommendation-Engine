
import csv
from pathlib import Path
from statistics import mean

from src.search.hybrid_search import HybridSearchEngine
from src.evaluation.metrics import evaluate_ranking


# ==========================================
# CONFIGURATION
# ==========================================

QUERIES = [
    "gaming laptop",
    "wireless headphones",
    "books for programming",
    "bluetooth speaker",
    "gaming controller",
]

TOP_K = 5
CANDIDATE_DISPLAY = 10

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "search_evaluation_report.csv"
)


# ==========================================
# MAIN EVALUATION
# ==========================================

def main():

    print("\n" + "=" * 65)
    print("NOVAFIND - HYBRID SEARCH EVALUATION")
    print("=" * 65)

    print("\nInitializing hybrid search engine...")

    engine = HybridSearchEngine()

    print("\nSearch engine initialized successfully.")

    evaluation_results = []

    for query in QUERIES:

        print("\n" + "=" * 65)
        print(f"QUERY: {query}")
        print("=" * 65)

        results = engine.search(
            query,
            top_k=CANDIDATE_DISPLAY,
        )

        if not results:
            print("No search results found.")
            continue

        print("\nTOP SEARCH RESULTS:")

        for rank, product in enumerate(results, start=1):

            print(f"\n[{rank}] {product['title']}")
            print(f"Product ID : {product['product_id']}")
            print(f"Category   : {product['category']}")
            print(f"Hybrid     : {product['hybrid_score']}")

        print("\nRELEVANCE JUDGMENT")
        print("-" * 65)

        print(
            "Enter ALL relevant product IDs for this query, "
            "including relevant products outside these 10 results "
            "if you know them."
        )

        print("Separate IDs using commas.")
        print("Leave blank to skip this query.")

        user_input = input("\nRelevant Product IDs: ").strip()

        if not user_input:
            print("Skipping evaluation for this query.")
            continue

        relevant_ids = {
            product_id.strip()
            for product_id in user_input.split(",")
            if product_id.strip()
        }

        ranked_ids = [
            str(product["product_id"])
            for product in results
        ]

        # Binary relevance judgments:
        # Relevant = 1, Not relevant = 0

        relevance_scores = {
            product_id: 1
            for product_id in relevant_ids
        }

        metrics = evaluate_ranking(
            ranked_ids=ranked_ids,
            relevant_ids=relevant_ids,
            relevance_scores=relevance_scores,
            k=TOP_K,
        )

        row = {
            "query": query,
            "precision_at_5": metrics["precision_at_k"],
            "recall_at_5": metrics["recall_at_k"],
            "ndcg_at_5": metrics["ndcg_at_k"],
            "mrr": metrics["mrr"],
        }

        evaluation_results.append(row)

        print("\nQUERY EVALUATION:")
        for metric, value in metrics.items():
            print(f"{metric:<20}: {value:.4f}")

    # ======================================
    # AGGREGATE RESULTS
    # ======================================

    if not evaluation_results:
        print("\nNo queries were evaluated.")
        return

    metric_columns = [
        "precision_at_5",
        "recall_at_5",
        "ndcg_at_5",
        "mrr",
    ]

    averages = {
        metric: mean(
            row[metric] for row in evaluation_results
        )
        for metric in metric_columns
    }

    print("\n" + "=" * 65)
    print("NOVAFIND OVERALL SEARCH PERFORMANCE")
    print("=" * 65)

    print(f"Evaluated queries: {len(evaluation_results)}")

    for metric, value in averages.items():
        print(f"{metric:<20}: {value:.4f}")

    # ======================================
    # SAVE CSV REPORT
    # ======================================

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with REPORT_PATH.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "query",
                "precision_at_5",
                "recall_at_5",
                "ndcg_at_5",
                "mrr",
            ],
        )

        writer.writeheader()
        writer.writerows(evaluation_results)

    print("\nEvaluation report saved:")
    print(REPORT_PATH)


if __name__ == "__main__":
    main()
