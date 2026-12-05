# Independent retrieval evaluation

Member 2 owns this tooling under P2-M2; Member 1 owns KB services and the canonical search contract. No corpus, human query set, real quality baseline or retrieval-quality claim is supplied here. Unit data is explicitly synthetic and exists only in `test_harness.py`.

## Human preparation (required)

Copy `human_queries.template.json` to a new versioned dataset. Its 20 blank slots are an authoring worksheet, NOT handwritten queries and intentionally fail validation. Shaheer must author the natural-language queries and inspect actual corpus results. Suggested coverage: 4 problem, 3 niche, 3 competitor, 3 customer segment, 3 date-filtered, 2 source-filtered and 2 ambiguous/low-evidence queries. Do not use AI-generated queries as handwritten submissions.

1. Freeze the genuine corpus and record its version/hash. Export its actual card IDs and evidence-to-card links as an evaluation `Corpus` inventory. This inventory is not an invented KB API.
2. Human writes queries before judging systems, including precise date/source/niche constraints. Use ISO dates; boundaries are inclusive by agreement with Member 1. Empty filters mean no constraint. Record actual author/reviewer; use `verified` only after human verification. Remove the worksheet's `notice` field from the finished dataset.
3. Pool and deduplicate candidate results across lexical/semantic/hybrid/reranked runs, inspect original cards/quotes and filters, and seek missed relevant items beyond the initial pool. Avoid judging only one retriever's output. Record grades 0 irrelevant, 1 marginally relevant, 2 relevant, 3 highly relevant, with specific human notes. Explicit negatives are required even when no positive exists. Expected IDs must exactly match positively graded judgments. Evidence IDs must exist in the inventory and link to the correct card. No invented IDs or quotes.
4. A second human may adjudicate ambiguous grades; record disagreement/resolution in judgment_notes. Incomplete pooled judgments limit measured recall: label this limitation rather than claiming exhaustive relevance. Hold the set fixed when comparing implementations; changes require a new dataset version and baseline approval.
5. Human records the approved baseline version, approver and metric floors after genuine evaluation. Never use synthetic unit values as the approved quality baseline.

## Adapter contract (evaluation-only)

The approved Guide capability is M6 `POST /search`; merged main e1f392a has no executable search request/response schema. Therefore the CLI accepts `--adapter approved_package.module:search` and does not invent a service URL, authentication scheme or request fields. Member 1 implements the thin mapping when its canonical contract is published:

```python
from eval.retrieval.harness import Query, Mode, Retrieved

def search(query: Query, mode: Mode, k: int) -> Retrieved:
    # Call the approved canonical client with query.query, query.filters, mode, k.
    # Validate canonical response and map its ranked evidence IDs/card IDs.
    # Verify requested corpus version in the client (bound configuration).
    # Return Retrieved(corpus_version=actual_version, hits=[Hit(...) ...]).
    raise NotImplementedError("Integration example only; supply Member 1's real client")
```

This is documentation, not a production stub. Adapter exceptions fail the run. Client must use configured internal URL/auth, bounded timeouts, no secret logging, no runtime internet outside M5 and no hidden fallback or ignored modes/filters. The harness forwards filters unchanged and validates returned corpus/card/evidence identities against the supplied inventory. Actual filter enforcement and actual backend mode selection must be verified against the real service. A saved-response adapter is permissible for reproducible replay but must be explicitly labeled replay; measured adapter latency then measures replay, not live retrieval. Record that label in `--retriever-version`.

Corpus inventory shape: `{"corpus_version":"<actual version>","card_ids":["<actual card>"],"evidence_to_card":{"<actual card>#<chunk>":"<actual card>"}}`. Do not substitute these placeholders for actual IDs.

## Execution and metrics

From repository root, after supplying the real adapter and human-verified JSON:

```powershell
.\.venv\Scripts\python.exe -m eval.retrieval --dataset <human-set.json> --corpus <corpus-inventory.json> --adapter <approved.module:search> --retriever-version <commit-model-index-version> --modes lexical semantic hybrid reranked --k 5 --output <report.json> --release
```

Latency uses monotonic `perf_counter` around each adapter call (including transport/mapping); report milliseconds per query and arithmetic mean per mode. No generated timestamps/random IDs enter reports: fixed inputs/results and a fixed test clock reproduce byte-equivalent JSON; live latencies naturally vary. Store commit/model/index revision and cold/warm-cache/test-host conditions alongside reports. Errors abort evaluation, never become successful empty retrieval.

Card and evidence metrics are separate. Rankings are deduplicated before top K, preserving first occurrence; multiple chunks from a card cannot inflate card recall. Reports retain original hits and duplicate-card counts. Recall = relevant unique hits / all judged positive IDs; MRR = reciprocal first relevant rank; precision = relevant hits / K (empty slots are misses); nDCG uses `(2^grade-1)/log2(rank+1)` with the ideal graded top K. Unjudged hits are nonrelevant under this documented pooled-judgment convention. No-positive queries have null recall/MRR/nDCG and are excluded from those macro means, but precision remains zero. Inspect per-query nulls/counts; do not interpret absent evidence judgments as measured evidence recall. Report `query_count` and per-query values, including no-hit cases.

## Approved baseline gate

Pass `--baseline <approved-baseline.json>`. Schema `Baseline` requires `baseline_version`, `approved_by`, exact `dataset_sha256` (from report), `corpus_version`, `k`, and `minimums` mapping modes to metric floors, e.g. keys `card_recall`, `card_mrr`, `card_precision`, `card_ndcg` or their `evidence_` equivalents. Floors must be actual human-approved values, not this document's suggestions. The fingerprint binds queries, filters, judgments, authors, dataset version and corpus version. Mismatched contexts fail rather than comparing incomparable runs. Each approved mode/metric must exist and meet its floor; absent values fail. No automatic baseline creation/approval or baseline rewriting occurs.

Exit 0: evaluation succeeded (quality gate `not_configured` without baseline; no acceptance claim). Exit 1: approved metric regression. Exit 2: invalid input/adapter/configuration; output overwritten with `quality_gate.status=invalid` to prevent reuse of stale success. Compare different corpus versions only after human-reviewed relabeling/rebaselining; do not silently approve a new dataset to evade regression.

Member 1 can invoke this command in its separately owned CI/Jenkins once the real adapter, corpus and approved baseline exist. This PR does not change CI/deployment.

## Local checks

`python -m pytest eval/retrieval -q`; `python -m ruff check eval`; `python -m mypy eval/retrieval/harness.py eval/retrieval/__main__.py`.
