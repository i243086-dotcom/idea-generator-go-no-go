# Frozen actual corpus for retrieval evaluation

Compose KB `kb-v50`: 1,705 unique cards / 1,747 evidence chunks; GitHub 985, Hacker News 128,
Product Hunt 592. Derived IDs and links are in `corpus-inventory.json`; raw source content is private
under `.runtime/p2/source-snapshots/` and has no assumed redistribution permission.

The 20-query AI-draft review worksheet was collected at `kb-v46`. `corpus-version-transition.json`
records that v46 to v50 changed only five `fetched_at` observations; no card/evidence IDs, text or
source-record dates changed. A new 80-run query comparison reproduced all four ordered result lists
exactly and all 236 pooled candidate pairs. Thus the old candidate IDs and quoted text remain
compatible with this **specific** v50 corpus. Keep the original worksheet version in its provenance;
bind any eventual approved evaluator dataset explicitly to v50 after human review. The separate
Kubernetes corpus (`kb-v44`, 1,717 cards) is not this frozen evaluation instance.

The delivered ZIP `D:\SCD_Project\p2-final-retrieval-review.zip` is a second **AI-only** technical
review. Its manifest and 236 IDs passed validation against this inventory; human judgments: zero.
Its grades and AI-draft queries cannot be labeled handwritten or used for an approved quality
baseline. Human review, changed-query repooling where needed and baseline approval remain required.

Canonical search contract: `schemas/P2_RETRIEVAL.md`. Live adapter:
`scripts.retrieval_adapter:search`; pass an actual internal `KB_URL`, token via ignored environment,
and `EVAL_CORPUS_VERSION=kb-v50`. Run `python -m eval.retrieval --help` for the independently owned
evaluator's current CLI. All four modes must use this fixed corpus, filters and reviewed judgments.

Once a human has genuinely authored/refined all queries, personally judged the pooled candidates,
recorded reviewer/date and approved the immutable v50 dataset, execute from the repository root:

```powershell
$env:EVAL_CORPUS_VERSION = 'kb-v50'
$env:KB_URL = '<actual local authenticated KB base URL>'
# Inject INTERNAL_SERVICE_TOKEN into this process from ignored .env without echoing it.
.\.venv\Scripts\python.exe -m eval.retrieval --dataset <verified-human-dataset.json> --corpus docs/evidence/phase2/member1/corpus-inventory.json --adapter scripts.retrieval_adapter:search --retriever-version <tested-code-model-index-id> --modes lexical semantic hybrid reranked --k 5 --output <actual-report.json> --release
```

Only then obtain explicit human baseline approval and rerun with `--baseline <approved-baseline.json>`.
The currently delivered AI-only preparation dataset was actually sent through this CLI with `--release`:
exit 2 and `quality_gate=invalid` (see `evaluator-release-blocked.json`), with no quality report.
