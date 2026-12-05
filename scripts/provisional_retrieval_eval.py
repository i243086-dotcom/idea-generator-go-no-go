"""Score frozen live retrieval results against explicitly AI-assisted review grades.

This is diagnostic evidence, never a human release Dataset or approved quality gate.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

from eval.retrieval.harness import Corpus, metrics

MODES = ("lexical", "semantic", "hybrid", "hybrid_rerank")
K = 5


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def mean_nonnull(values: list[float | None]) -> float | None:
    valid = [value for value in values if value is not None]
    return statistics.mean(valid) if valid else None


def evaluate(zip_path: Path, pool_path: Path, corpus_path: Path) -> dict[str, Any]:
    corpus_bytes = corpus_path.read_bytes()
    corpus = Corpus.model_validate_json(corpus_bytes)
    pool = json.loads(pool_path.read_text(encoding="utf-8-sig"))
    if corpus.corpus_version != pool["corpus_version"] or len(pool["records"]) != 20:
        raise ValueError("frozen corpus/version or 20-query pool mismatch")
    with zipfile.ZipFile(zip_path) as archive:
        manifest = json.loads(archive.read("MANIFEST.json"))
        if any(digest(archive.read(name)) != expected for name, expected in manifest.items()):
            raise ValueError("AI review manifest mismatch")
        review = json.loads(archive.read("review.json"))
    if review["corpus_version"] != "kb-v46":
        raise ValueError("unexpected original review version")
    rows: list[dict[str, Any]] = []
    distribution: Counter[int] = Counter()
    for original, frozen in zip(review["records"], pool["records"], strict=True):
        draft = original["draft"]
        if draft["query_id"] != frozen["draft"]["query_id"] or draft["query"] != frozen["draft"]["query"] or draft["filters"] != frozen["draft"]["filters"]:
            raise ValueError("query or filters differ between AI review and frozen live pool")
        old_ids = [item["evidence"]["evidence_id"] for item in original["candidates"]]
        new_ids = [item["evidence"]["evidence_id"] for item in frozen["candidates"]]
        if old_ids != new_ids:
            raise ValueError("review candidate pool changed")
        card_grades: dict[str, int] = {}
        evidence_grades: dict[str, int] = {}
        for item in original["candidates"]:
            reviewed = item["ai_technical_review"]
            if item["human_grade"] is not None or reviewed["human_verified"]:
                raise ValueError("this utility is reserved for AI-only provisional review")
            grade = reviewed["grade"]
            if type(grade) is not int or not 0 <= grade <= 3:
                raise ValueError("invalid AI grade")
            evidence = item["evidence"]
            card_id, evidence_id = evidence["card_id"], evidence["evidence_id"]
            if card_id not in corpus.card_ids or corpus.evidence_to_card.get(evidence_id) != card_id:
                raise ValueError("reviewed ID outside frozen corpus")
            distribution[grade] += 1
            card_grades[card_id] = max(grade, card_grades.get(card_id, 0))
            evidence_grades[evidence_id] = grade
        for mode in MODES:
            record = frozen["modes"][mode]
            ranked_evidence = record["ids"]
            if ranked_evidence != original["modes"][mode]["ids"]:
                raise ValueError("ordered result list differs from original review")
            ranked_cards = [corpus.evidence_to_card[identifier] for identifier in ranked_evidence]
            if len(ranked_evidence) > K or any(identifier not in corpus.evidence_to_card for identifier in ranked_evidence):
                raise ValueError("invalid frozen live retrieval result")
            latency = record["latency_ms"]
            if record["cache_hit"] or not isinstance(latency, (float, int)) or not math.isfinite(latency) or latency < 0:
                raise ValueError("expected measured cold-cache finite latency")
            rows.append({"query_id": draft["query_id"], "mode": mode, "returned": len(ranked_evidence), "latency_ms": latency,
                         "card": metrics(ranked_cards, card_grades, K),
                         "evidence": metrics(ranked_evidence, evidence_grades, K),
                         "judged_card_positives": sum(x > 0 for x in card_grades.values()),
                         "judged_evidence_positives": sum(x > 0 for x in evidence_grades.values())})
    aggregate: dict[str, Any] = {}
    for mode in MODES:
        selected = [row for row in rows if row["mode"] == mode]
        latencies = sorted(row["latency_ms"] for row in selected)
        aggregate[mode] = {"returned_hits": sum(row["returned"] for row in selected),
                           "mean_latency_ms": statistics.mean(latencies),
                           "p95_latency_ms": latencies[math.ceil(.95 * len(latencies)) - 1],
                           "card": {name: mean_nonnull([row["card"][name] for row in selected]) for name in ("recall", "mrr", "precision", "ndcg")},
                           "evidence": {name: mean_nonnull([row["evidence"][name] for row in selected]) for name in ("recall", "mrr", "precision", "ndcg")}}
    return {"status": "PROVISIONAL_AI_ASSISTED_NOT_HUMAN_APPROVED", "release_gate_eligible": False,
            "baseline_approved": False, "corpus_version": corpus.corpus_version,
            "review_original_corpus_version": review["corpus_version"],
            "review_zip_sha256": digest(zip_path.read_bytes()),
            "corpus_inventory_sha256": digest(corpus_bytes), "pool_sha256": digest(pool_path.read_bytes()),
            "k": K, "queries": 20, "mode_runs": len(rows), "judged_candidate_pairs": sum(distribution.values()),
            "grade_distribution_ai_only": dict(sorted(distribution.items())), "human_verified_judgments": 0,
            "positive_query_count": sum(any(row["judged_card_positives"] for row in rows if row["query_id"] == q) for q in {row["query_id"] for row in rows}),
            "metric_rule": "Member2 harness.metrics; pooled unjudged hits count nonrelevant; null recall/MRR/nDCG excluded from macro means; card grade=max pooled evidence grade",
            "latency_rule": "Actual frozen kb-v50 HTTP acquisition per mode, warm ONNX models and cold retrieval cache; not replay timing",
            "limitations": ["AI-assisted queries and two AI review passes, no human authorship or relevance verification", "Pooled judgments may miss relevant unpooled cards; recall is relative to this incomplete pool", "Source record dates are not verified product launch dates", "No approved quality floor or release gate"],
            "aggregate": aggregate, "per_query": rows}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-zip", type=Path, required=True)
    parser.add_argument("--pool", type=Path, required=True)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = evaluate(args.review_zip, args.pool, args.corpus)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(f"AI-only provisional metrics: {result['queries']} queries, {result['mode_runs']} measured mode runs; no release approval")


if __name__ == "__main__":
    main()
