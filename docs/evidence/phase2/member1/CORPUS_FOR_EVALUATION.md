# Actual frozen corpus inventory for Member2

Version kb-v43:1705 unique cards,1747 chunks; GitHub985,HackerNews128,ProductHunt592.
All records are actual source acquisitions through M4/M5. This file exports derived identifiers
and links, not third-party copyrighted source text. Raw API snapshots remain local/private under
.runtime/p2/source-snapshots; no public redistribution license is inferred. Corpus was clustered
into8 named groups; historical trend classifications are all insufficient_data (honest sparse
recent-month coverage), not invented rising/saturated trends.10 source-linked request-language
observations are candidates for further investigation, not verified unmet market gaps.

Canonical API: schemas/P2_RETRIEVAL.md. Member1 live adapter scripts.retrieval_adapter:search maps
Member2 reranked→hybrid_rerank and date_from/date_to→published_from/published_to, enforcing the
fixed EVAL_CORPUS_VERSION. Use --corpus docs/evidence/phase2/member1/corpus-inventory.json with
the independently human-authored dataset and all4 harness modes. Set KB_URL to the actual internal
service endpoint, INTERNAL_SERVICE_TOKEN privately, EVAL_CORPUS_VERSION=kb-v43. Never put secrets
in a command argument or dataset. This inventory is actual; human queries/qrels/baseline approval
are separate Member2 work and are not claimed complete here. No eval/retrieval files modified.
