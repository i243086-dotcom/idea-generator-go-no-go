"""Canonical Phase 2 data/search contracts; IdeaCard/EvidenceItem remain defined once."""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal, Self

from pydantic import Field, JsonValue, StringConstraints, model_validator

from schemas.models import (
    Confidence,
    Contract,
    EvidenceItem,
    IdeaCard,
    Nonnegative,
    Number,
    OpaqueID,
    ShortText,
    Text,
    Timestamp,
)

Source = Literal["hackernews", "github", "producthunt"]
RetrievalMode = Literal["lexical", "semantic", "hybrid", "hybrid_rerank"]


class FetchRequest(Contract):
    source: Source
    operation: Literal["hn_list", "hn_item", "github_search", "producthunt_posts"]
    parameters: dict[str, JsonValue] = Field(default_factory=dict, max_length=8)
    run_id: OpaqueID
    step_id: Annotated[int, Field(strict=True, ge=10)]

    @model_validator(mode="after")
    def source_operation(self) -> Self:
        allowed = {
            "hackernews": {"hn_list", "hn_item"},
            "github": {"github_search"},
            "producthunt": {"producthunt_posts"},
        }
        if self.operation not in allowed[self.source]:
            raise ValueError("operation does not belong to source")
        return self


class FetchResponse(Contract):
    source: Source
    # A valid bounded GitHub query plus enforced filters can exceed ShortText's256 chars.
    url: Annotated[str, StringConstraints(min_length=8, max_length=4096, pattern=r"^https://")]
    data: JsonValue
    fetched_at: Timestamp
    cache_hit: bool
    retries: Annotated[int, Field(strict=True, ge=0, le=2)]
    latency_ms: Nonnegative
    sanitized_fields: Annotated[int, Field(strict=True, ge=0)]
    content_trust: Literal["untrusted_source_data"] = "untrusted_source_data"


class SourceProvenance(Contract):
    source: Source
    source_id: ShortText
    source_url: Text
    product_url: Text | None = None
    publication_kind: Literal["submission", "repository_created", "product_post"]
    source_group_id: OpaqueID
    fetched_at: Timestamp
    attribution: ShortText
    redistribution: Literal["local_only", "licensed"] = "local_only"
    license_id: ShortText | None = None


class CollectedCard(Contract):
    card: IdeaCard
    provenance: SourceProvenance

    @model_validator(mode="after")
    def matching_source(self) -> Self:
        if (
            self.card.source != self.provenance.source
            or self.card.url != self.provenance.source_url
        ):
            raise ValueError("card and provenance source/URL must match")
        return self


class ScoutRequest(Contract):
    source: Source
    limit: Annotated[int, Field(strict=True, ge=1, le=100)] = 25
    cursor: ShortText | None = None
    query: Annotated[str, Field(max_length=200)] = ""
    run_id: OpaqueID
    step_id: Annotated[int, Field(strict=True, ge=10)] = 100


class ScoutResult(Contract):
    source: Source
    cards: list[CollectedCard] = Field(max_length=100)
    next_cursor: ShortText | None
    fetched: Annotated[int, Field(strict=True, ge=0)]
    rejected: Annotated[int, Field(strict=True, ge=0)]
    errors: list[ShortText] = Field(default_factory=list, max_length=100)
    checkpoint_id: OpaqueID


class IngestRequest(Contract):
    run_id: OpaqueID
    cards: list[CollectedCard] = Field(min_length=1, max_length=100)


class IngestionRun(Contract):
    run_id: OpaqueID
    received: Annotated[int, Field(strict=True, ge=0)]
    added: Annotated[int, Field(strict=True, ge=0)]
    updated: Annotated[int, Field(strict=True, ge=0)]
    duplicates: Annotated[int, Field(strict=True, ge=0)]
    rejected: Annotated[int, Field(strict=True, ge=0)]
    chunks_added: Annotated[int, Field(strict=True, ge=0)]
    rejection_reasons: dict[str, int]
    corpus_version: ShortText
    completed_at: Timestamp


class RetrievalFilters(Contract):
    sources: list[Source] = Field(default_factory=list, max_length=3)
    niches: list[ShortText] = Field(default_factory=list, max_length=20)
    published_from: date | None = None
    published_to: date | None = None

    @model_validator(mode="after")
    def date_order(self) -> Self:
        if self.published_from and self.published_to and self.published_from > self.published_to:
            raise ValueError("published_from exceeds published_to")
        if len(set(self.sources)) != len(self.sources) or len(set(self.niches)) != len(self.niches):
            raise ValueError("filters must be unique")
        return self


class SearchRequest(Contract):
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    top_k: Annotated[int, Field(strict=True, ge=1, le=20)] = 5
    mode: RetrievalMode = "hybrid_rerank"
    filters: RetrievalFilters = Field(default_factory=RetrievalFilters)
    profile_version: Annotated[int, Field(strict=True, ge=1)] = 1
    rubric_version: ShortText = "r1"
    run_id: OpaqueID | None = None


class RankedEvidence(Contract):
    rank: Annotated[int, Field(strict=True, ge=1)]
    evidence: EvidenceItem
    lexical_score: Nonnegative | None = None
    semantic_score: Annotated[Number, Field(ge=-1.000001, le=1.000001)] | None = None
    fusion_score: Nonnegative | None = None
    rerank_score: Number | None = None
    published_at: date | None
    niche_tags: list[ShortText]


class CorpusStats(Contract):
    corpus_version: ShortText
    unique_cards: Annotated[int, Field(strict=True, ge=0)]
    chunks: Annotated[int, Field(strict=True, ge=0)]
    source_counts: dict[Source, int]
    missing_publication_dates: Annotated[int, Field(strict=True, ge=0)]
    stale_cards: Annotated[int, Field(strict=True, ge=0)]
    latest_fetched_at: Timestamp | None
    niche_counts: dict[str, int]


class CorpusInventory(Contract):
    corpus_version: ShortText
    card_ids: list[OpaqueID] = Field(max_length=100000)
    evidence_to_card: dict[ShortText, OpaqueID] = Field(max_length=100000)

    @model_validator(mode="after")
    def links(self) -> Self:
        if len(self.card_ids) != len(set(self.card_ids)):
            raise ValueError("duplicate card identity")
        cards = set(self.card_ids)
        if any(
            card not in cards or not evidence.startswith(card + "#")
            for evidence, card in self.evidence_to_card.items()
        ):
            raise ValueError("invalid evidence/card link")
        return self


class SearchResponse(Contract):
    query: Text
    mode: RetrievalMode
    results: list[RankedEvidence] = Field(max_length=20)
    corpus: CorpusStats
    cache_hit: bool
    latency_ms: Nonnegative
    embedding_version: ShortText
    reranker_version: ShortText
    retrieval_version: ShortText = "hybrid-rrf-v2"
    insufficient_reason: Text | None = None


class MonthlyCount(Contract):
    month: Annotated[str, Field(pattern=r"^\d{4}-\d{2}$")]
    mentions: Annotated[int, Field(strict=True, ge=0)]
    launches: Annotated[int, Field(strict=True, ge=0)] | None


class GapRecord(Contract):
    description: Text
    evidence_ids: list[ShortText] = Field(min_length=1, max_length=20)
    source_urls: list[Text] = Field(min_length=1, max_length=20)
    interpretation: Literal["observed_request", "coverage_gap"]
    limitation: Text


class NicheResult(Contract):
    id: OpaqueID
    name: ShortText
    size: Annotated[int, Field(strict=True, ge=0)]
    monthly: list[MonthlyCount]
    trend: Literal["rising", "flat", "saturated", "insufficient_data"]
    trend_slope: Number | None
    confidence: Confidence
    evidence_ids: list[ShortText]
    gaps: list[GapRecord]
    limitations: list[Text]
    member_card_ids: list[OpaqueID] = Field(default_factory=list, max_length=10000)


class TrendResponse(Contract):
    corpus_version: ShortText
    algorithm_version: ShortText
    niches: list[NicheResult]
    generated_at: Timestamp


class NicheMembership(Contract):
    card_id: OpaqueID
    niche_id: OpaqueID


class NicheIndexRequest(Contract):
    expected_corpus_version: ShortText
    memberships: list[NicheMembership] = Field(max_length=10000)
