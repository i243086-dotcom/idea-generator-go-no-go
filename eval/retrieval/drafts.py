"""Validate preparation drafts without allowing them to masquerade as verified labels."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, model_validator

from eval.retrieval.harness import Filters, Record, Text

COVERAGE = {
    "problem": 4,
    "niche": 3,
    "competitor": 3,
    "customer_segment": 3,
    "date_filtered": 3,
    "source_filtered": 2,
    "ambiguous_low_evidence": 2,
}


class Draft(Record):
    query_id: Text
    query: Text = Field(max_length=2000)
    category: Text
    filters: Filters
    search_intent: Text
    expected_characteristics: Text
    judgment_guidance: Text
    expected_card_ids: list[str] = Field(max_length=0)
    expected_evidence_ids: list[str] = Field(max_length=0)
    judgments: list[dict[str, str]] = Field(max_length=0)
    judgment_notes: Text
    author: Literal["Codex (AI-assisted draft)"]
    reviewer: None
    human_review_status: Literal["pending"]
    verification_status: Literal["pending_corpus_and_human_review"]

    @model_validator(mode="after")
    def search_contract_limits(self) -> Self:
        sources, niches = self.filters.sources, self.filters.niches
        if (
            len(sources) > 3
            or len(sources) != len(set(sources))
            or not set(sources) <= {"github", "hackernews", "producthunt"}
        ):
            raise ValueError("sources violate pinned P2 retrieval contract")
        if (
            len(niches) > 20
            or len(niches) != len(set(niches))
            or any(len(niche) > 256 for niche in niches)
        ):
            raise ValueError("niches violate pinned P2 retrieval contract")
        return self


class DraftSet(Record):
    draft_format_version: Literal["retrieval-draft-v1"]
    dataset_version: Text
    provenance: Literal["ai_assisted_draft"]
    corpus_version: None
    coverage: dict[str, int]
    queries: list[Draft]

    @model_validator(mode="after")
    def complete_preparation(self) -> Self:
        if self.coverage != COVERAGE or Counter(q.category for q in self.queries) != Counter(
            COVERAGE
        ):
            raise ValueError("draft coverage differs from assignment")
        if len({q.query_id for q in self.queries}) != len(self.queries) or len(
            {q.query for q in self.queries}
        ) != len(self.queries):
            raise ValueError("duplicate query IDs or text")
        for q in self.queries:
            if q.category == "date_filtered" and not (q.filters.date_from and q.filters.date_to):
                raise ValueError("date queries need explicit bounded windows")
            if q.category == "source_filtered" and not q.filters.sources:
                raise ValueError("source queries need explicit source")
        return self


if __name__ == "__main__":
    draft = DraftSet.model_validate_json(
        Path("eval/retrieval/queries.ai-draft-v1.json").read_text(encoding="utf-8")
    )
    print(
        f"Validated {len(draft.queries)} AI drafts; 0 human approvals, no corpus judgments or metrics"
    )
