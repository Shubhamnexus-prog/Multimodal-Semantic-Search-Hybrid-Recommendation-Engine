
import math
from typing import Iterable, Sequence


def precision_at_k(
    ranked_ids: Sequence[str],
    relevant_ids: Iterable[str],
    k: int = 10,
) -> float:
    """Fraction of top-k results that are relevant."""

    if k <= 0:
        raise ValueError("k must be greater than 0")

    relevant = set(relevant_ids)
    if not ranked_ids or not relevant:
        return 0.0

    top_k = ranked_ids[:k]
    hits = sum(1 for product_id in top_k if product_id in relevant)

    return hits / len(top_k)


def recall_at_k(
    ranked_ids: Sequence[str],
    relevant_ids: Iterable[str],
    k: int = 10,
) -> float:
    """Fraction of all relevant products retrieved in top-k."""

    if k <= 0:
        raise ValueError("k must be greater than 0")

    relevant = set(relevant_ids)
    if not relevant:
        return 0.0

    hits = sum(
        1 for product_id in ranked_ids[:k]
        if product_id in relevant
    )

    return hits / len(relevant)


def reciprocal_rank(
    ranked_ids: Sequence[str],
    relevant_ids: Iterable[str],
) -> float:
    """Reciprocal rank of the first relevant result."""

    relevant = set(relevant_ids)

    for rank, product_id in enumerate(ranked_ids, start=1):
        if product_id in relevant:
            return 1.0 / rank

    return 0.0


def mrr(
    rankings: Sequence[Sequence[str]],
    relevance_judgments: Sequence[Iterable[str]],
) -> float:
    """Mean Reciprocal Rank across multiple queries."""

    if len(rankings) != len(relevance_judgments):
        raise ValueError(
            "Rankings and relevance judgments must have equal lengths"
        )

    if not rankings:
        return 0.0

    scores = [
        reciprocal_rank(ranking, relevant)
        for ranking, relevant in zip(rankings, relevance_judgments)
    ]

    return sum(scores) / len(scores)


def dcg_at_k(
    ranked_ids: Sequence[str],
    relevance_scores: dict[str, int],
    k: int = 10,
) -> float:
    """Discounted Cumulative Gain using graded relevance."""

    if k <= 0:
        raise ValueError("k must be greater than 0")

    score = 0.0

    for index, product_id in enumerate(ranked_ids[:k]):
        relevance = relevance_scores.get(product_id, 0)

        if relevance < 0:
            raise ValueError("Relevance scores cannot be negative")

        score += (2**relevance - 1) / math.log2(index + 2)

    return score


def ndcg_at_k(
    ranked_ids: Sequence[str],
    relevance_scores: dict[str, int],
    k: int = 10,
) -> float:
    """Normalized Discounted Cumulative Gain."""

    actual_dcg = dcg_at_k(ranked_ids, relevance_scores, k)

    ideal_ids = sorted(
        relevance_scores,
        key=lambda product_id: relevance_scores[product_id],
        reverse=True,
    )

    ideal_dcg = dcg_at_k(ideal_ids, relevance_scores, k)

    if ideal_dcg == 0:
        return 0.0

    return actual_dcg / ideal_dcg


def evaluate_ranking(
    ranked_ids: Sequence[str],
    relevant_ids: Iterable[str],
    relevance_scores: dict[str, int] | None = None,
    k: int = 10,
) -> dict:
    """Calculate all ranking metrics for one search query."""

    relevant = set(relevant_ids)

    if relevance_scores is None:
        relevance_scores = {
            product_id: 1 for product_id in relevant
        }

    return {
        "precision_at_k": round(
            precision_at_k(ranked_ids, relevant, k), 4
        ),
        "recall_at_k": round(
            recall_at_k(ranked_ids, relevant, k), 4
        ),
        "mrr": round(
            reciprocal_rank(ranked_ids, relevant), 4
        ),
        "ndcg_at_k": round(
            ndcg_at_k(ranked_ids, relevance_scores, k), 4
        ),
    }
