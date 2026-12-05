"""SYNTHETIC unit fixtures only: no human relevance or real retrieval claims."""

import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, cast

import pytest
from pydantic import ValidationError

from eval.retrieval.harness import (
    Baseline,
    Corpus,
    Dataset,
    Hit,
    Mode,
    Query,
    Retrieved,
    evaluate,
    fingerprint,
    metrics,
    regressions,
    validate_dataset,
)


def dataset() -> Dataset:
    return Dataset.model_validate(
        {
            "format_version": "retrieval-eval-v1",
            "dataset_version": "synthetic-v1",
            "corpus_version": "synthetic-c1",
            "provenance": "synthetic_test_only",
            "queries": [
                {
                    "query_id": "synthetic-q1",
                    "query": "Synthetic test query",
                    "category": "unit-test",
                    "filters": {"sources": ["synthetic"], "date_from": "2026-01-01"},
                    "expected_card_ids": ["fixture_a"],
                    "expected_evidence_ids": ["fixture_a#c0"],
                    "judgments": [
                        {"target": "card", "id": "fixture_a", "relevance": 2, "notes": "synthetic"},
                        {
                            "target": "evidence",
                            "id": "fixture_a#c0",
                            "relevance": 1,
                            "notes": "synthetic",
                        },
                    ],
                    "judgment_notes": "Not a real judgment",
                    "reviewer": "synthetic",
                    "author": "synthetic",
                    "verification_status": "verified",
                }
            ],
        }
    )


def corpus() -> Corpus:
    return Corpus(
        corpus_version="synthetic-c1",
        card_ids=["fixture_a", "fixture_b"],
        evidence_to_card={"fixture_a#c0": "fixture_a"},
    )


def report() -> dict[str, Any]:
    ticks = iter([0.0, 0.025])

    def adapter(query: Query, mode: Mode, k: int) -> Retrieved:
        assert query.filters.sources == ["synthetic"]
        assert query.filters.date_from is not None
        assert query.filters.date_from.isoformat() == "2026-01-01"
        assert mode == "hybrid" and k == 5
        return Retrieved(
            corpus_version="synthetic-c1",
            hits=[Hit(card_id="fixture_a", evidence_id="fixture_a#c0")],
        )

    return evaluate(dataset(), corpus(), adapter, ["hybrid"], 5, clock=lambda: next(ticks))


def test_exact_metrics() -> None:
    got = metrics(["x", "a", "b"], {"a": 3, "b": 1}, 2)
    assert got["recall"] == 0.5 and got["mrr"] == 0.5 and got["precision"] == 0.5
    assert got["ndcg"] == pytest.approx((7 / 1.584962500721156) / (7 + 1 / 1.584962500721156))


@pytest.mark.parametrize("ranked", [[], ["missing"]])
def test_missing_relevant(ranked: list[str]) -> None:
    assert metrics(ranked, {"a": 1}, 5) == {"recall": 0, "mrr": 0, "precision": 0, "ndcg": 0}


def test_duplicates_and_no_positives() -> None:
    assert metrics(["a", "a", "b"], {"a": 1, "b": 1}, 2)["recall"] == 1
    assert metrics([], {"a": 0}, 5)["recall"] is None
    with pytest.raises(ValueError):
        metrics([], {}, 0)


@pytest.mark.parametrize(
    "change", ["duplicate_query", "missing_judgment", "draft", "bad_dates", "duplicate_expected"]
)
def test_invalid_dataset(change: str) -> None:
    data = dataset().model_dump(mode="json")
    q = data["queries"][0]
    if change == "duplicate_query":
        data["queries"].append(q.copy())
    elif change == "missing_judgment":
        q["judgments"] = []
    elif change == "draft":
        q["verification_status"] = "draft"
    elif change == "bad_dates":
        q["filters"].update(date_to="2025-01-01")
    else:
        q["expected_card_ids"] *= 2
    with pytest.raises(ValidationError):
        Dataset.model_validate(data)


def test_unknown_evidence_and_corpus_versions() -> None:
    c = corpus()
    c.evidence_to_card = {}
    with pytest.raises(ValueError):
        validate_dataset(dataset(), c)
    with pytest.raises(ValidationError):
        Corpus(corpus_version="x", card_ids=["a"], evidence_to_card={"b#c0": "a"})
    with pytest.raises(ValueError):
        validate_dataset(dataset(), corpus(), release=True)


@pytest.mark.parametrize(
    "hit", [Hit(card_id="fixture_a", evidence_id="fixture_b#c0"), Hit(card_id="unknown")]
)
def test_invalid_retrieved_ids(hit: Hit) -> None:
    with pytest.raises(ValueError):
        evaluate(
            dataset(),
            corpus(),
            lambda q, m, k: Retrieved(corpus_version="synthetic-c1", hits=[hit]),
            ["hybrid"],
            5,
        )


def test_deterministic_report_and_real_clock_boundary() -> None:
    assert report() == report()
    assert report()["queries"][0]["latency_ms"] == 25
    assert json.dumps(report(), sort_keys=True) == json.dumps(report(), sort_keys=True)


def test_baseline_gate_and_context() -> None:
    base = Baseline(
        baseline_version="synthetic-v1",
        approved_by="synthetic",
        dataset_sha256=fingerprint(dataset()),
        corpus_version="synthetic-c1",
        k=5,
        minimums={"hybrid": {"card_recall": 1}},
    )
    assert regressions(report(), base) == []
    failed = report()
    failed["aggregate"]["hybrid"]["card_recall"] = 0
    assert len(regressions(failed, base)) == 1
    failed["k"] = 10
    with pytest.raises(ValueError):
        regressions(failed, base)


def test_modes_and_response_version() -> None:
    modes: list[Mode] = ["lexical", "semantic", "hybrid", "reranked"]
    for mode in modes:
        got = evaluate(
            dataset(),
            corpus(),
            lambda q, m, k: Retrieved(corpus_version="synthetic-c1", hits=[]),
            [mode],
            5,
        )
        assert cast(dict[str, Any], got["aggregate"])[mode]["card_recall"] == 0
    with pytest.raises(ValueError):
        evaluate(
            dataset(),
            corpus(),
            lambda q, m, k: Retrieved(corpus_version="wrong", hits=[]),
            ["hybrid"],
            5,
        )


def test_cli_regression_exit_and_stale_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from eval.retrieval.__main__ import main

    module = ModuleType("synthetic_retrieval_adapter")
    monkeypatch.setattr(
        module,
        "search",
        lambda q, m, k: Retrieved(corpus_version="synthetic-c1", hits=[]),
        raising=False,
    )
    monkeypatch.setitem(sys.modules, module.__name__, module)
    dataset_path, corpus_path, output = (
        tmp_path / name for name in ("queries.json", "corpus.json", "report.json")
    )
    dataset_path.write_text(dataset().model_dump_json())
    corpus_path.write_text(corpus().model_dump_json())
    baseline = Baseline(
        baseline_version="synthetic-v1",
        approved_by="synthetic",
        dataset_sha256=fingerprint(dataset()),
        corpus_version="synthetic-c1",
        k=5,
        minimums={"hybrid": {"card_recall": 1}},
    )
    baseline_path = tmp_path / "baseline.json"
    baseline_path.write_text(baseline.model_dump_json())
    argv = [
        "retrieval",
        "--dataset",
        str(dataset_path),
        "--corpus",
        str(corpus_path),
        "--output",
        str(output),
        "--adapter",
        "synthetic_retrieval_adapter:search",
        "--retriever-version",
        "synthetic-v1",
        "--modes",
        "hybrid",
        "--baseline",
        str(baseline_path),
    ]
    monkeypatch.setattr(sys, "argv", argv)
    assert main() == 1
    assert json.loads(output.read_text())["quality_gate"]["status"] == "fail"
    dataset_path.write_text("invalid")
    assert main() == 2
    assert json.loads(output.read_text())["quality_gate"]["status"] == "invalid"
