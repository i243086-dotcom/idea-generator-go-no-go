# Draft-to-evaluation procedure

Dataset: `queries.ai-draft-v1.json`; complete presentation: `QUERY_REVIEW.md`; preparation validator: `python -m eval.retrieval.drafts`. Reuses the worksheet's core query/filter/expected-ID/judgment fields and the existing Filters validation; separate metadata records intent and pending human/corpus state. Draft format deliberately cannot be consumed by `Dataset` or the evaluator. Do not change pending fields to pretend evaluation has occurred.

Coverage: 4 problem, 3 niche, 3 competitor, 3 customer-segment, 3 date-filtered, 2 source-filtered, 2 ambiguous/low-evidence = 20. Date windows are fixed as of 2026-12-05 for reproducibility; review before moving to a new benchmark version. Sources github/hackernews match Member 1's early contract. Niche queries use natural-language topics, not fabricated canonical niche IDs.

## Human approval and provenance

Human must personally review the whole set, refine wording and criteria, and record reviewer/date/changes/decision per ID. Review has not happened. Do not call AI-authored drafts handwritten after mere approval. The original >=20 handwritten-query requirement is still unfulfilled until the human/coordinator establishes acceptable actual authorship; retain AI assistance in author/notes. Do not invent signatures, review dates or approvals. DraftSet is an immutable preparation snapshot; store actual reviews separately and create a versioned final evaluation file only after real verification.

For judgments, grade 0 irrelevant, 1 marginal, 2 relevant, 3 directly addresses the stated constraints. Record a quote and reason tied to each actual card/evidence ID in judgment notes. Penalize missing essential constraints; never equate a marketing reliability claim with demonstrated accuracy. A low-evidence query may have no positive judgments. Follow README's explicit negative judgments/no-positive metric rules.

## Member 1 interface coordination

Read-only inspection of `origin/feat/p2-data-rag:schemas/P2_RETRIEVAL.md` found a published early contract: authenticated M6 POST /search using SearchRequest/SearchResponse in schemas/data.py. This is not merged into this task's baseline. Do not duplicate or edit canonical schemas.

Mapping for the existing harness adapter: lexical/semantic/hybrid unchanged; harness `reranked` maps to canonical `hybrid_rerank`; K maps to top_k (1–20); query.filters.date_from/date_to map to published_from/published_to; sources/niches retain values. Canonical date boundaries are inclusive, undated cards excluded under active date filters; multiple niches are any-of. Map `results[*].evidence` into card/evidence Hit objects and bind response corpus metadata/version. Validate exact imported canonical models when Member 1 publishes implementation. Keep auth in environment/client, not datasets or logs. Record actual model/index/config revisions and cold/warm cache behavior.

Main 1052e2e has no SearchRequest/SearchResponse implementation, service code or corpus inventory. The inspected remote branch had early schemas/task specification and a services/kb README, not a functioning KB/corpus. Therefore no endpoint was guessed, no deployment modified, no actual retrieval or metrics performed.

## Remaining execution sequence

1. Obtain the genuine frozen corpus version, card inventory and evidence-to-card links, plus approved reachable KB/client and credentials through existing secure configuration. Verify completeness/version against actual source data.
2. Complete personal query review and authorship recording. Create the final query set with exact harness fields; retain intent/guidance/review details in this sidecar. Do not put unknown extra fields into harness Query (extra fields are forbidden).
3. Before verified judgments exist, collect four modes through the approved client as a separate unjudged candidate-acquisition step, NOT the scoring harness. Pool by query/card, retaining every unique evidence chunk, mode/rank and excerpt/source/date. Do not manufacture temporary relevance labels just to run the harness. Inspect genuine contents and search beyond the pool to find missed relevant results.
4. Present proposed corpus-backed judgments with specific supporting quotes/reasons to the human. Human verifies/corrects; record actual reviewer and verification status. Populate expected_card_ids/evidence_ids from positive graded judgments only. Add inspected negatives and uncertainty/coverage limitations. Bind final dataset corpus_version and version/hash.
5. Only after actual verification, create an evaluation Dataset with format_version retrieval-eval-v1, actual authorship/provenance, nonempty author/reviewer, verification_status verified. Original human-only release gate must not be bypassed or mislabel AI authorship; coordinator resolves any authorship-policy change. No exporter auto-approves drafts.
6. Run the README command with --release against lexical semantic hybrid reranked, keep actual per-query latency/results and pooled-label limitations, then present a measured baseline for explicit human approval. Baseline hash binds final queries/filters/judgments/version. Invoke --baseline only with approved floors; no invented/default quality targets.

Core-service deployment, CI wiring and corpus exports remain Member 1-owned. This preparation can be reviewed and merged independently while those proceed.
