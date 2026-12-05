# Actual source acquisition and ingestion (5 December 2026)

Authenticated native M4 -> M5 official APIs produced 42 local snapshots:
GitHub991 canonical cards, HackerNews128, ProductHunt597; total1716. No synthetic cards.
Initial actual PostgreSQL ingestion:1705 added,0 updated,7 duplicate aliases,4 rejected (explicit unsafe source URL reasons),1747 chunks.
Retained primary-source counts: GitHub985,HackerNews128,ProductHunt592. All1705 cards have genuine publication dates;
publication_kind differentiates repository creation, HN submission and product post. Missing publication dates0.

New-run repeat after observed alias-overwrite and freshness corrections: 1,716 received, 1,712
duplicates, four same rejections, zero added/updated cards and zero chunks added. The primary content
was restored from the original acquired snapshot. Stable card/evidence ID mappings match the earlier
inventory exactly; five metadata-only fetched-at observations advanced Compose to frozen `kb-v50`.
See `repeat-metadata-results.json` and `corpus-version-transition.json`; historical failures remain
preserved privately. Kubernetes has a separate `kb-v44` corpus with 1,717 cards / 1,759 chunks after
a genuine Product Hunt CronJob-template run; do not mix it into this evaluation inventory.

Product Hunt's documented `createdAt` is post creation time, not verified original product launch.
All 592 stored Product Hunt records have source-record date 2026-12-05. A bounded live M5 audit
of 20 posts found 20 creation timestamps on that date and null `featuredAt` for all 20. M7 launch
counts are now unknown; source dates and citation IDs were not rewritten. See the sanitized
`retrieval-quality-investigation.json` for counts and source/date distribution.

Raw API snapshots and full source excerpts are local/private `.runtime/p2/source-snapshots/`; do not commit.
No redistribution license is inferred. Official source/permission references and acquisition commands:
[operations](../../../P2_DATA_RAG.md). Only permitted official APIs used; YC scraping excluded.
Full-corpus Recall/MRR await genuine human-reviewed queries/qrels; counts and latency are not quality metrics.
