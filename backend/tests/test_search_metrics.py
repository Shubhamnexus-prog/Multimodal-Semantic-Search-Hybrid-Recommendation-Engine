
import pytest

from src.evaluation.metrics import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    ndcg_at_k,
    evaluate_ranking,
)


def test_precision_at_k():
    ranked = ["A", "B", "C", "D"]
    relevant = {"A", "C"}

    assert precision_at_k(ranked, relevant, 4) == 0.5


def test_recall_at_k():
    ranked = ["A", "B", "C"]
    relevant = {"A", "C", "D"}

    assert recall_at_k(ranked, relevant, 3) == pytest.approx(2 / 3)


def test_reciprocal_rank():
    ranked = ["A", "B", "C"]
    relevant = {"C"}

    assert reciprocal_rank(ranked, relevant) == pytest.approx(1 / 3)


def test_ndcg_at_k():
    ranked = ["A", "B", "C"]
    relevance = {"A": 3, "B": 2, "C": 1}

    assert ndcg_at_k(ranked, relevance, 3) == pytest.approx(1.0)


def test_evaluate_ranking():
    ranked = ["A", "B", "C"]
    relevant = {"A", "C"}

    result = evaluate_ranking(ranked, relevant, k=3)

    assert result["precision_at_k"] == pytest.approx(0.6667)
    assert result["recall_at_k"] == 1.0
    assert result["mrr"] == 1.0
    assert result["ndcg_at_k"] > 0


def test_invalid_k():
    with pytest.raises(ValueError):
        precision_at_k(["A"], {"A"}, k=0)
