
import argparse
import csv
import json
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


ROOT = Path(__file__).resolve().parents[2]

JUDGMENTS_FILE = (
    ROOT / "src" / "evaluation" / "relevance_judgments.json"
)

REPORT_FILE = (
    ROOT / "data" / "processed" / "evaluation_v2_report.csv"
)

QUERIES = [
    "gaming laptop",
    "wireless headphones",
    "books for programming",
    "bluetooth speaker",
    "gaming controller",
]

TOP_K = 10
METRIC_K = [5, 10]


def load_judgments():
    if not JUDGMENTS_FILE.exists():
        return {}

    with JUDGMENTS_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Judgments JSON must contain an object.")

    return data


def save_judgments(judgments):
    JUDGMENTS_FILE.parent.mkdir(parents=True, exist_ok=True)

    temp_file = JUDGMENTS_FILE.with_suffix(".tmp")

    with temp_file.open("w", encoding="utf-8") as file:
        json.dump(judgments, file, indent=4, ensure_ascii=False)

    temp_file.replace(JUDGMENTS_FILE)


def get_product_id(item):
    return str(item["product_id"])


def measure_search(engine, query):
    start = time.perf_counter()
    results = engine.search(query, top_k=TOP_K)
    latency = (time.perf_counter() - start) * 1000

    return results, round(latency, 2)


def show_candidates(baseline, advanced):
    candidates = {}

    for source, results in [
        ("BASELINE", baseline),
        ("ADVANCED", advanced),
    ]:
        for item in results:
            product_id = get_product_id(item)

            if product_id not in candidates:
                candidates[product_id] = {
                    "product_id": product_id,
                    "title": item.get("title", ""),
                    "sources": [],
                }

            candidates[product_id]["sources"].append(source)

    print("\nCANDIDATE PRODUCTS")
    print("-" * 90)

    for index, item in enumerate(candidates.values(), start=1):
        sources = " + ".join(item["sources"])

        print(f"\n{index}. ID: {item['product_id']}")
        print(f"   Title: {item['title'][:120]}")
        print(f"   Source: {sources}")

    return candidates


def calculate_metrics(ranked_ids, relevant_ids):
    output = {}

    for k in METRIC_K:
        output[f"precision_at_{k}"] = precision_at_k(
            ranked_ids, relevant_ids, k
        )

        output[f"recall_at_{k}"] = recall_at_k(
            ranked_ids, relevant_ids, k
        )

        output[f"ndcg_at_{k}"] = ndcg_at_k(
            ranked_ids, relevant_ids, k
        )

    output["mrr"] = reciprocal_rank(ranked_ids, relevant_ids)

    return output


def judge_query(query, candidates, judgments):
    if query in judgments:
        print("\nSaved relevance judgments found.")
        print("Relevant IDs:", judgments[query])
        return set(judgments[query])

    print("\nSelect genuinely relevant product IDs.")
    print("Separate IDs using commas.")
    print("Type SKIP if you cannot judge this query.")

    valid_ids = set(candidates.keys())

    while True:
        user_input = input("\nRelevant Product IDs: ").strip()

        if user_input.upper() == "SKIP":
            return None

        if not user_input:
            print("Blank input is not accepted. Use SKIP explicitly.")
            continue

        selected = {
            item.strip()
            for item in user_input.split(",")
            if item.strip()
        }

        invalid = selected - valid_ids

        if invalid:
            print("These IDs are not in the displayed candidates:", invalid)
            continue

        if not selected:
            print("Enter at least one relevant ID or SKIP.")
            continue

        judgments[query] = sorted(selected)
        save_judgments(judgments)

        print("Judgments saved successfully.")
        return selected


def append_report(rows):
    if not rows:
        return

    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = list(rows[0].keys())

    with REPORT_FILE.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--rejudge",
        action="store_true",
        help="Ask for relevance judgments again.",
    )
    args = parser.parse_args()

    judgments = load_judgments()

    if args.rejudge:
        print("Rejudging enabled. Existing judgments will be replaced.")
        judgments = {}

    print("=" * 75)
    print("NOVAFIND — EVALUATION V2")
    print("=" * 75)

    print("\nInitializing baseline engine...")
    baseline_engine = HybridSearchEngine()

    print("\nInitializing advanced engine...")
    advanced_engine = AdvancedHybridSearchEngine()

    print("\nWarming up engines...")
    baseline_engine.search("bluetooth speaker", top_k=TOP_K)
    advanced_engine.search("bluetooth speaker", top_k=TOP_K)

    rows = []

    try:
        for number, query in enumerate(QUERIES, start=1):
            print("\n" + "#" * 90)
            print(f"QUERY {number}/{len(QUERIES)}: {query}")
            print("#" * 90)

            baseline, baseline_latency = measure_search(
                baseline_engine, query
            )

            advanced, advanced_latency = measure_search(
                advanced_engine, query
            )

            candidates = show_candidates(baseline, advanced)

            relevant_ids = judge_query(
                query, candidates, judgments
            )

            if relevant_ids is None:
                print("Query skipped.")
                continue

            baseline_ids = [
                get_product_id(item) for item in baseline
            ]

            advanced_ids = [
                get_product_id(item) for item in advanced
            ]

            baseline_metrics = calculate_metrics(
                baseline_ids, relevant_ids
            )

            advanced_metrics = calculate_metrics(
                advanced_ids, relevant_ids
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

            rows.append(row)
            append_report(rows)

            print("\nBASELINE vs ADVANCED")

            for metric in baseline_metrics:
                print(
                    f"{metric:20} "
                    f"{baseline_metrics[metric]:.4f} | "
                    f"{advanced_metrics[metric]:.4f}"
                )

            print(
                f"{'Latency (ms)':20} "
                f"{baseline_latency:.2f} | "
                f"{advanced_latency:.2f}"
            )

    except KeyboardInterrupt:
        print("\nInterrupted. Saved judgments and completed results are preserved.")

    if not rows:
        print("\nNo queries evaluated in this run.")
        print("Previously saved judgments are preserved.")
        return

    print("\n" + "=" * 75)
    print("EVALUATION SUMMARY")
    print("=" * 75)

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
            row[f"baseline_{metric}"] for row in rows
        ) / len(rows)

        advanced_avg = sum(
            row[f"advanced_{metric}"] for row in rows
        ) / len(rows)

        print(
            f"{metric:20} "
            f"Baseline: {baseline_avg:.4f} | "
            f"Advanced: {advanced_avg:.4f}"
        )

    print(f"\nQueries evaluated: {len(rows)}")
    print(f"Judgments file: {JUDGMENTS_FILE}")
    print(f"CSV report: {REPORT_FILE}")


if __name__ == "__main__":
    main()
