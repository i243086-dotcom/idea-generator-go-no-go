# Actual source acquisition and ingestion (5 December 2026)

Authenticated native M4 -> M5 official APIs produced 42 local snapshots:
GitHub991 canonical cards, HackerNews128, ProductHunt597; total1716. No synthetic cards.
Initial actual PostgreSQL ingestion:1705 added,0 updated,7 duplicate aliases,4 rejected (explicit unsafe source URL reasons),1747 chunks.
Retained primary-source counts: GitHub985,HackerNews128,ProductHunt592. All1705 cards have genuine publication dates;
publication_kind differentiates repository creation, HN submission and product post. Missing publication dates0.

New-run repeat after an observed alias-overwrite correction:1716 received,1712duplicates,4same rejections,
0added,0updated;1705cards/1747chunks unchanged. The primary content was restored from the original acquired
snapshot. Stable card/evidence ID mappings match the earlier kb-v43 inventory exactly; computed metadata
advanced to frozen kb-v46. See repeat-ingestion-results.json; failures remain preserved privately.

Raw API snapshots and full source excerpts are local/private `.runtime/p2/source-snapshots/`; do not commit.
No redistribution license is inferred. Official source/permission references and acquisition commands:
[operations](../../../P2_DATA_RAG.md). Only permitted official APIs used; YC scraping excluded.
Full-corpus Recall/MRR await genuine human-reviewed queries/qrels; counts and latency are not quality metrics.
