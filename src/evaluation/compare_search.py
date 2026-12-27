
import csv
import time
from pathlib import Path

from src.search.hybrid_search import HybridSearchEngine
from src.search.advanced_hybrid_search import AdvancedHybridSearchEngine

from src.evaluation.metrics import (
    precision_at_k,
    recall_at_k,
    ndcg_at_k,
    reciprocal_rank,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_PATH = PROJECT_ROOT / "data" / "processed" / "search_comparison_report.csv"

QUERIES = [
    "gaming laptop",
    "wireless headphones",
    "books for programming",
    "bluetooth speaker",
    "gaming controller",
]

TOP_K = 10
EVALUATION_K = [5, 10]


def get_product_id(result):
    return str(result["product_id"])


def display_candidates(baseline_results, advanced_results):
    combined = {}

    for result in baseline_results:
        product_id = get_product_id(result)
        combined.setdefault(product_id, {
            "product_id": product_id,
            "title": result.get("title", ""),
            "sources": [],
        })
        combined[product_id]["sources"].append("BASELINE")

    for result in advanced_results:
        product_id = get_product_id(result)
        combined.setdefault(product_id, {
            "product_id": product_id,
            "title": result.get("title", ""),
            "sources": [],
        })
        combined[product_id]["sources"].append("ADVANCED")

    print("\n" + "=" * 100)
    print("RELEVANCE JUDGMENT — COMBINED SEARCH RESULTS")
    print("=" * 100)

    for index, item in enumerate(combined.values(), start=1):
        sources = " + ".join(item["sources"])
        print(f"\n{index}. Product ID : {item['product_id']}")
        print(f"   Title      : {item['title'][:130]}")
        print(f"   Retrieved  : {sources}")

    return combined


def evaluate_system(ranked_ids, relevant_ids):
    metrics = {}

    for k in EVALUATION_K:
        metrics[f"precision_at_{k}"] = precision_at_k(
            ranked_ids, relevant_ids, k
        )
        metrics[f"recall_at_{k}"] = recall_at_k(
            ranked_ids, relevant_ids, k
        )
        metrics[f"ndcg_at_{k}"] = ndcg_at_k(
            ranked_ids, relevant_ids, k
        )

    metrics["mrr"] = reciprocal_rank(ranked_ids, relevant_ids)

    return metrics


def measure_search(engine, query):
    start = time.perf_counter()
    results = engine.search(query, top_k=TOP_K)
    latency_ms = (time.perf_counter() - start) * 1000

    return results, round(latency_ms, 2)


def main():
    print("\n" + "=" * 70)
    print("NOVAFIND — BASELINE vs ADVANCED MULTIMODAL SEARCH")
    print("=" * 70)

    print("\nInitializing baseline search engine...")
    baseline_engine = HybridSearchEngine()

    print("\nInitializing advanced multimodal search engine...")
    advanced_engine = AdvancedHybridSearchEngine()

    # Warm-up: first model execution is excluded from latency measurements.
    print("\nWarming up search engines...")
    baseline_engine.search("bluetooth speaker", top_k=TOP_K)
    advanced_engine.search("bluetooth speaker", top_k=TOP_K)

    print("\nWarm-up complete. Starting evaluation.")

    report = []

    for query_number, query in enumerate(QUERIES, start=1):
        print("\n\n" + "#" * 100)
        print(f"QUERY {query_number}/{len(QUERIES)}: {query}")
        print("#" * 100)

        baseline_results, baseline_latency = measure_search(
            baseline_engine, query
        )

        advanced_results, advanced_latency = measure_search(
            advanced_engine, query
        )

        baseline_ids = [
            get_product_id(item) for item in baseline_results
        ]

        advanced_ids = [
            get_product_id(item) for item in advanced_results
        ]

        combined = display_candidates(
            baseline_results,
            advanced_results,
        )

        print("\nEnter the Product IDs that are genuinely relevant")
        print("to this search query.")
        print("Separate multiple IDs with commas.")
        print("Example: B001234567,B009876543")
        print("Type SKIP if you cannot judge this query.")

        user_input = input("\nRelevant Product IDs: ").strip()

        if not user_input or user_input.upper() == "SKIP":
            print("Query skipped — no relevance judgment recorded.")
            continue

        relevant_ids = {
            product_id.strip()
            for product_id in user_input.split(",")
            if product_id.strip() in combined
        }

        if not relevant_ids:
            print("No valid Product IDs found. Query skipped.")
            continue

        print(f"\nJudged relevant products: {len(relevant_ids)}")

        baseline_metrics = evaluate_system(
            baseline_ids,
            relevant_ids,
        )

        advanced_metrics = evaluate_system(
            advanced_ids,
            relevant_ids,
        )

        row = {
            "query": query,
            "judged_relevant_count": len(relevant_ids),
            "baseline_latency_ms": baseline_latency,
            "advanced_latency_ms": advanced_latency,
        }

        for metric, value in baseline_metrics.items():
            row[f"baseline_{metric}"] = round(value, 4)

        for metric, value in advanced_metrics.items():
            row[f"advanced_{metric}"] = round(value, 4)

        report.append(row)

        print("\nRESULT COMPARISON")
        print("-" * 70)

        for metric in baseline_metrics:
            print(
                f"{metric:20} "
                f"Baseline: {baseline_metrics[metric]:.4f} | "
                f"Advanced: {advanced_metrics[metric]:.4f}"
            )

        print(
            f"{'Latency (ms)':20} "
            f"Baseline: {baseline_latency:.2f} | "
            f"Advanced: {advanced_latency:.2f}"
        )

    if not report:
        print("\nNo queries were evaluated.")
        print("Run again and enter relevant Product IDs.")
        return

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = list(report[0].keys())

    with OUTPUT_PATH.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(report)

    print("\n" + "=" * 80)
    print("FINAL EVALUATION SUMMARY")
    print("=" * 80)

    metric_names = [
        "precision_at_5",
        "recall_at_5",
        "ndcg_at_5",
        "precision_at_10",
        "recall_at_10",
        "ndcg_at_10",
        "mrr",
    ]

    for metric in metric_names:
        baseline_avg = sum(
            row[f"baseline_{metric}"] for row in report
        ) / len(report)

        advanced_avg = sum(
            row[f"advanced_{metric}"] for row in report
        ) / len(report)

        print(
            f"{metric:20} "
            f"Baseline: {baseline_avg:.4f} | "
            f"Advanced: {advanced_avg:.4f}"
        )

    baseline_latency_avg = sum(
        row["baseline_latency_ms"] for row in report
    ) / len(report)

    advanced_latency_avg = sum(
        row["advanced_latency_ms"] for row in report
    ) / len(report)

    print(
        f"{'Average latency (ms)':20} "
        f"Baseline: {baseline_latency_avg:.2f} | "
        f"Advanced: {advanced_latency_avg:.2f}"
    )

    print(f"\nEvaluated queries: {len(report)}")
    print(f"Report saved: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
