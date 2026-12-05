"""Versioned offline evaluation and measured adapter execution."""

from __future__ import annotations

import hashlib
import json
import math
import time
from collections.abc import Callable
from datetime import date
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Mode = Literal["lexical", "semantic", "hybrid", "reranked"]
Text = Annotated[str, Field(min_length=1, pattern=r"\S")]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Filters(Record):
    date_from: date | None = None
    date_to: date | None = None
    sources: list[Text] = Field(default_factory=list)
    niches: list[Text] = Field(default_factory=list)

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError("date_from exceeds date_to")
        return self


class Judgment(Record):
    target: Literal["card", "evidence"]
    id: Text
    relevance: Annotated[int, Field(strict=True, ge=0, le=3)]
    notes: Text


class Query(Record):
    query_id: Text
    query: Text
    category: Text
    filters: Filters = Field(default_factory=Filters)
    expected_card_ids: list[Text]
    expected_evidence_ids: list[Text] = Field(default_factory=list)
    judgments: list[Judgment]
    judgment_notes: Text
    reviewer: Text
    author: Text
    verification_status: Literal["verified"]

    @model_validator(mode="after")
    def judged(self) -> Self:
        keys = [(j.target, j.id) for j in self.judgments]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate judgment")
        for target, expected in (
            ("card", self.expected_card_ids),
            ("evidence", self.expected_evidence_ids),
        ):
            positives = {j.id for j in self.judgments if j.target == target and j.relevance > 0}
            if len(expected) != len(set(expected)) or set(expected) != positives:
                raise ValueError("expected IDs must equal positively judged IDs")
        if not self.judgments:
            raise ValueError("record assessed negatives even for no-relevant-result queries")
        return self


class Dataset(Record):
    format_version: Literal["retrieval-eval-v1"]
    dataset_version: Text
    corpus_version: Text
    provenance: Literal["human", "synthetic_test_only"]
    queries: list[Query] = Field(min_length=1)

    @model_validator(mode="after")
    def unique(self) -> Self:
        ids = [q.query_id for q in self.queries]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate query ID")
        return self


class Corpus(Record):
    """Exported ID inventory for evaluation validation, not a KB service schema."""

    corpus_version: Text
    card_ids: list[Text]
    evidence_to_card: dict[str, str]

    @model_validator(mode="after")
    def links(self) -> Self:
        if len(self.card_ids) != len(set(self.card_ids)):
            raise ValueError("duplicate corpus card")
        for evidence, card in self.evidence_to_card.items():
            if (
                card not in self.card_ids
                or not evidence.startswith(card + "#")
                or evidence.endswith("#")
            ):
                raise ValueError("invalid evidence/card inventory link")
        return self


class Hit(Record):
    card_id: Text
    evidence_id: Text | None = None


class Retrieved(Record):
    corpus_version: Text
    hits: list[Hit]


def validate_dataset(dataset: Dataset, corpus: Corpus, *, release: bool = False) -> None:
    if dataset.corpus_version != corpus.corpus_version:
        raise ValueError("corpus version mismatch")
    if release and (dataset.provenance != "human" or len(dataset.queries) < 20):
        raise ValueError("release requires >=20 verified human-authored queries")
    for query in dataset.queries:
        for judgment in query.judgments:
            inventory = corpus.card_ids if judgment.target == "card" else corpus.evidence_to_card
            if judgment.id not in inventory:
                raise ValueError("judgment references unknown corpus ID")


def metrics(ranked: list[str], grades: dict[str, int], k: int) -> dict[str, float | None]:
    """Deduplicate before K; unjudged results are nonrelevant, never extra positives."""
    if k < 1:
        raise ValueError("K must be positive")
    top = list(dict.fromkeys(ranked))[:k]
    relevant = {key for key, grade in grades.items() if grade > 0}
    found = len(set(top) & relevant)
    dcg = sum((2 ** grades.get(key, 0) - 1) / math.log2(i + 2) for i, key in enumerate(top))
    ideal = sum(
        (2**grade - 1) / math.log2(i + 2)
        for i, grade in enumerate(sorted(grades.values(), reverse=True)[:k])
    )
    return {
        "recall": found / len(relevant) if relevant else None,
        "mrr": next((1 / (i + 1) for i, key in enumerate(top) if key in relevant), 0.0)
        if relevant
        else None,
        "precision": found / k,
        "ndcg": dcg / ideal if ideal else None,
    }


def fingerprint(dataset: Dataset) -> str:
    return hashlib.sha256(
        json.dumps(dataset.model_dump(mode="json"), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


Adapter = Callable[[Query, Mode, int], Retrieved]


def evaluate(
    dataset: Dataset,
    corpus: Corpus,
    adapter: Adapter,
    modes: list[Mode],
    k: int,
    *,
    clock: Callable[[], float] = time.perf_counter,
    release: bool = False,
) -> dict[str, object]:
    validate_dataset(dataset, corpus, release=release)
    if not modes or len(modes) != len(set(modes)) or k < 1:
        raise ValueError("unique nonempty modes and positive K required")
    rows: list[dict[str, object]] = []
    aggregate: dict[str, dict[str, float | None]] = {}
    for mode in modes:
        values: dict[str, list[float]] = {}
        for query in dataset.queries:
            start = clock()
            response = adapter(query.model_copy(deep=True), mode, k)
            latency = (clock() - start) * 1000
            if (
                latency < 0
                or not math.isfinite(latency)
                or response.corpus_version != corpus.corpus_version
            ):
                raise ValueError("invalid timing or response corpus version")
            for hit in response.hits:
                if hit.card_id not in corpus.card_ids or (
                    hit.evidence_id is not None
                    and corpus.evidence_to_card.get(hit.evidence_id) != hit.card_id
                ):
                    raise ValueError("retrieval references invalid card/evidence ID")
            row: dict[str, object] = {
                "query_id": query.query_id,
                "mode": mode,
                "latency_ms": latency,
                "hits": [hit.model_dump() for hit in response.hits],
                "duplicate_cards": len(response.hits) - len({h.card_id for h in response.hits}),
            }
            for target, ranked in (
                ("card", [h.card_id for h in response.hits]),
                ("evidence", [h.evidence_id for h in response.hits if h.evidence_id is not None]),
            ):
                grades = {j.id: j.relevance for j in query.judgments if j.target == target}
                for name, value in metrics(ranked, grades, k).items():
                    key = f"{target}_{name}"
                    row[key] = value
                    if value is not None:
                        values.setdefault(key, []).append(value)
            values.setdefault("latency_ms", []).append(latency)
            rows.append(row)
        aggregate[mode] = {key: sum(items) / len(items) for key, items in sorted(values.items())}
    return {
        "report_version": "retrieval-report-v1",
        "dataset_sha256": fingerprint(dataset),
        "dataset_version": dataset.dataset_version,
        "corpus_version": corpus.corpus_version,
        "provenance": dataset.provenance,
        "k": k,
        "query_count": len(dataset.queries),
        "modes": modes,
        "aggregate": aggregate,
        "queries": rows,
    }


class Baseline(Record):
    baseline_version: Text
    approved_by: Text
    dataset_sha256: Text
    corpus_version: Text
    k: Annotated[int, Field(strict=True, ge=1)]
    minimums: dict[Mode, dict[str, Annotated[float, Field(ge=0, le=1)]]]


def regressions(report: dict[str, object], baseline: Baseline) -> list[str]:
    for key in ("dataset_sha256", "corpus_version", "k"):
        if report[key] != getattr(baseline, key):
            raise ValueError("baseline comparison context differs: " + key)
    aggregates = report["aggregate"]
    assert isinstance(aggregates, dict)
    failures = []
    if not baseline.minimums or any(not minimum for minimum in baseline.minimums.values()):
        raise ValueError("baseline must contain approved metric minimums")
    for mode, minimums in baseline.minimums.items():
        for metric, floor in minimums.items():
            if metric not in {
                f"{target}_{name}"
                for target in ("card", "evidence")
                for name in ("recall", "mrr", "precision", "ndcg")
            }:
                raise ValueError("unknown baseline metric")
            actual = aggregates.get(mode, {}).get(metric)
            if actual is None or actual + 1e-12 < floor:
                failures.append(f"{mode}/{metric} below approved minimum {floor}")
    return failures
