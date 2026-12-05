# AI-assisted provisional retrieval evaluation

Frozen Compose corpus `kb-v50`: 1,705 cards / 1,747 chunks. Twenty AI-draft queries; 236 pooled candidate assessments from two AI review passes. No human-authored query or human-verified grade is claimed. This is **not** the approved release baseline.

The original `kb-v46` worksheet and `kb-v50` inventory have identical IDs and all 80 ordered mode result lists. Five fetched-at observations changed; source content and publication dates did not. These numbers use the actual `kb-v50` live HTTP result lists and their measured cold-cache/warm-model latency; no new corpus collection or retrieval run was needed.

| Mode | Hits / 100 slots | Pooled Recall@5 | MRR@5 | Precision@5 | nDCG@5 | Mean ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Lexical | 100 | 0.249 | 0.178 | 0.080 | 0.180 | 78.5 | 98.8 |
| Semantic | 96 | 0.715 | 0.571 | 0.250 | 0.540 | 77.0 | 115.1 |
| Hybrid RRF | 100 | 0.612 | 0.480 | 0.210 | 0.460 | 121.4 | 256.7 |
| Hybrid + reranker | 22 | 0.141 | 0.176 | 0.050 | 0.150 | 412.8 | 627.6 |

Card and exact-evidence metrics are identical for this pool because the returned relevant cards use the same reviewed evidence IDs; both are retained in the JSON artifact. Seventeen queries have at least one AI-graded positive; three have none. The harness metric formulas exclude null Recall/MRR/nDCG on those three from macro means; Precision includes all 20. Unjudged results count nonrelevant under the documented pooled convention. Pooled judgments may miss relevant cards, so these are not exhaustive corpus recall estimates.

AI grades: 200 irrelevant, 29 marginal, 6 relevant, 1 highly relevant. Hybrid+reranker returned 22/100 slots. The read-only diagnostic found 748 hybrid eligible chunks, 27 above unchanged raw-logit cutoff -6, 22 distinct top-five cards, and 11 empty queries. The cutoff was not adjusted. Product Hunt `createdAt` is a post creation date, not verified original launch date.

Reproduce with `python -m scripts.provisional_retrieval_eval --review-zip <private ZIP> --pool <private kb-v50 review.json> --corpus docs/evidence/phase2/member1/corpus-inventory.json --output <report.json>`. The private ZIP and pool contain third-party excerpts and stay outside Git. `scripts/provisional_retrieval_eval.py` validates manifest hashes, all IDs, query/filter identity and 80 result-list equality before scoring, and reuses Member 2?s `harness.metrics` formulas. The provisional reference JSON contains observed values only, no approved floor or reviewer identity.

Human release gate remains mandatory: a human must author/refine 20 queries, verify 236 judgments and reasons, record reviewer/date, repool material query changes, run the real release evaluator and explicitly approve a versioned baseline. The AI-only preparation dataset still exits 2 with an invalid gate under `--release`.

Screenshot instruction: after human review, open the actual approved full-corpus evaluator report or GitHub Actions artifact, show the 20-query count, four-mode metrics and corpus version, and capture `docs/evidence/screenshots/21-retrieval-result.png` with caption "Human-verified full-corpus retrieval comparison at the approved corpus and baseline." The provisional table above can be captured separately as `docs/evidence/phase2/member1/screenshots/ai-provisional-retrieval-comparison.png` with caption "Two-pass AI-assisted diagnostic comparison; not human-approved." Do not mark SS-21 captured from the provisional table.
