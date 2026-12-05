# Report draft

Consolidated draft. Phase 1 verified results and attribution are in [the completion fragment](fragments/P1-COMPLETION.md); verified Phase 2 facts and pending human retrieval work are in [the Phase 2 fragment](fragments/P2-M1.md). Human review/final PDF consolidation remain pending; original member fragments are historical contributions.

CS4032; Syed Ayaan Haider 24i-3086 and Shaheer Shoaib 24i-3064. Draft only, 5 December 2026 (Asia/Karachi). Final PDF must be at most 10 pages excluding screenshots. Exactly the eight required report sections follow; all unmeasured content is pending.

## 1. summary and changes from the architecture above

Phase 0 foundation and accepted Phase 1 path are implemented. Phase 2 adds real M4/M5/M6/M6i/M7 data and retrieval services and actual evidence integration. Phase 1 services remain operational. Original Member 2 contributions/history are preserved. Phase 2 PR #16 requires personal review; human retrieval evaluation remains pending.

## 2. modules and architecture figure

Independently deployable boundaries and architecture figure are in AI_COORDINATION/ARCHITECTURE.md. Phase 1 and Phase 2 runtime modules, PostgreSQL/pgvector and Redis run in Compose and kind. M5 is the only outside-source runtime gateway.

## 3. verdict design (gates, weights, thresholds, rubrics, tuning results with a before and after confusion matrix, one worked example)

Approved deterministic gates/presets/thresholds, fourteen sensitivity perturbations, challenge arithmetic and exact minimum-change what-if are implemented and tested. The official synthetic example produces 70.5 and BORDERLINE. Six versioned rubrics include 36 explicitly illustrative worked examples. Real labelled tuning and before/after confusion matrices remain PENDING; no model evaluation is claimed.

## 4. knowledge base (sources, card counts, retrieval results)

Actual official-API corpus: 1,705 unique cards/1,747 chunks (GitHub985, Hacker News128, Product Hunt592). Real lexical, semantic, hybrid and reranked retrieval and source citations are verified. Twenty AI-draft queries and 236 candidate assessments now have an explicitly **AI-assisted provisional** four-mode metric comparison in the Phase 2 fragment. Genuine human authorship/verification and a human-approved release baseline are **PENDING**.

## 5. fine-tuning (data, settings, comparison table, one case where it did not help)

PENDING: dataset, human labels, training, settings, real comparison and failure-to-help case. No fine-tuning has run.

## 6. AgenticOps results

Canonical durable traces, actual timing, deduplication and restart persistence verified in Phase1. Advanced budgets/evaluation/drift/dashboard results remain PENDING; see completion fragment.

## 7. platform (pipeline, Kubernetes design, how you measured requests and limits)

The latest fully observed Phase 2 CI implementation head before the focused provenance correction had 21 successful checks and 268 passing backend tests; latest-head results belong in the Phase 2 handoff. UI12 tests pass. Eleven project images were built; 12 Compose containers healthy and 12 kind project pods Ready. Actual end-to-end and eight positive/negative Calico policy probes passed. Resources and test scope are recorded in Phase 2 evidence. Jenkins, scans, metrics-server/HPA and final delivery remain **PENDING**.

## 8. known limits and next steps

Python3.12/Node/Docker/kind/Calico are working; mandatory branch protection remains active. Phase 2 corpus coverage is limited to the sampled official-API windows, and source-record dates do not establish product launch dates. Human query/judgment review, full-corpus quality baseline, PR #16 review/merge, advanced Ops/Jenkins/scans and final submission remain **PENDING**. Phase 3 has not begun.
