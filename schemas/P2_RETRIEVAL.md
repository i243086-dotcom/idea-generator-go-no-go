# Phase 2 canonical retrieval/evaluation interface — v1

Member1 owns these definitions and implementation; Member2 owns eval/retrieval/ and separate
supporting evaluation tests/docs. This specification is the stable shared boundary, published
early on feat/p2-data-rag. No Member2 files are overwritten. Original private source requirements
remain authoritative. Models: schemas/data.py importing existing IdeaCard/EvidenceItem.

M6 authenticated `POST /search`: canonical SearchRequest→SearchResponse. Header X-Internal-Token.
Modes exactly `lexical`, `semantic`, `hybrid`, `hybrid_rerank` (default); top_k1–20. Query1–2000chars.
filters={sources:[hackernews|github|producthunt],niches:[],published_from?,published_to?}; optional
ISO dates are inclusive, undated cards excluded when a date filter is active. Filters apply before
candidate ranking. Empty arrays mean no restriction; multiple niches mean any matching niche.
profile_version(default1) and rubric_version(defaultr1) enter version-aware cache keys. Optional
run_id correlates diagnostics. No browser-provided user identity is authoritative.

Response results preserve rank1-based and evidence={evidence_id,card_id,quote,source,url,retrieved_at,
source_group_id,platform}. Quotes exactly match stored chunks; stable evidence ID is cardID#c<hash>.
Optional lexical/semantic/fusion/rerank scores identify algorithm stages; scores are **retrieval**
scores, never dimension scores/confidences. Corpus metadata/version, model revisions, measured
latency_ms and cache_hit are explicit. Empty relevance returns [] and insufficient_reason, never
invented citations. GET /stats→CorpusStats. Health/ready as existing conventions.

Evaluation: use response.results[*].evidence.evidence_id or card_id; declare judgment granularity
and avoid repeated chunks inflating card recall. Evaluate all four modes with identical corpus,
filters, query set and top_k. Persist corpus_version/model/config/queryset/qrels hashes and actual
Recall@K/MRR@K/latency. Separate cold/warm cache and fixture/full-corpus results. Human authorship
and relevance judgments must be supplied/recorded by humans, not inferred from generated fixtures.
At least20 handwritten queries remain required. A measured versioned baseline requires review;
do not lower it to pass. Member1 integrates the reviewed Member2 harness only after human merge.

M5 POST/fetch FetchRequest→FetchResponse uses named connector operations, not arbitrary browser URLs.
M4 POST/scout ScoutRequest→ScoutResult, bounded100 cards/cursor. M6 POST/ingest IngestRequest→
IngestionRun is an internal capability invoked by the independent M6i job. Additive KB logical
schema/tables/migrations preserve M2; no direct cross-service application table writes. M7 GET/niches
returns TrendResponse; actual dates/uncertainty retained. Full endpoint/security/algorithm details
are appended to CONTRACTS.md as implementation becomes verified.
