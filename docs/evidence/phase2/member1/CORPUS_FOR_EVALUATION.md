# Frozen actual corpus inventory

Version **kb-v46**: 1,705 unique cards / 1,747 chunks; GitHub 985, Hacker News 128, Product Hunt 592.
All cards were acquired through M4/M5. This derived-ID inventory contains no source text or credentials.
Raw snapshots stay private under `.runtime/p2/source-snapshots/`; public visibility is not a redistribution license.

The original kb-v43 inventory has exactly the same card IDs and evidence-to-card links. An actual repeat
exposed a duplicate-alias overwrite bug; the genuine original primary record was restored, the pipeline
fixed, and a full new-run repeat passed with zero added/updated cards. M7 recomputation advanced metadata
to kb-v46. Preserve historical failure evidence; do not use those transient versions as baselines.

Canonical interface: schemas/P2_RETRIEVAL.md. Live adapter: scripts.retrieval_adapter:search.
Use --corpus docs/evidence/phase2/member1/corpus-inventory.json, actual KB_URL, private
INTERNAL_SERVICE_TOKEN and EVAL_CORPUS_VERSION=kb-v46. Member2 owns human queries/qrels.
Its approved PR13 harness is merged. The 20-query human dataset remains pending; this inventory is not
a quality result or approved baseline. All four modes must use the same corpus, filters and judgments.
