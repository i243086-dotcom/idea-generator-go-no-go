# Report draft

Consolidated Phase1 draft. Current verified results and attribution are in [the completion fragment](fragments/P1-COMPLETION.md). Human review/final PDF consolidation remain pending; original member fragments are historical contributions.

CS4032; Syed Ayaan Haider 24i-3086 and Shaheer Shoaib 24i-3064. Draft only, 5 December 2026 (Asia/Karachi). Final PDF must be at most 10 pages excluding screenshots. Exactly the eight required report sections follow; all unmeasured content is pending.

## 1. summary and changes from the architecture above

Phase 0 foundation and authorized Phase 1 application/platform thin path implemented. The real profile/gateway/UI and M3/M11/M13 services are integrated and locally verified. Coordinator transferred remaining corrective work to Member 1 after Member 2's handover; original contributions/history remain preserved. Operational single-node journal/trace decisions are documented in ADR004/005. Human successor review/merge and coordinator acceptance remain pending.

## 2. modules and architecture figure

Proposed independently deployable boundaries and ownership are in AI_COORDINATION/ARCHITECTURE.md, including a proposed architecture figure. Running Phase1 modules: gateway, profile, orchestrator, verdict, AgenticOps and UI, plus PostgreSQL/pgvector and Redis. Real Compose/kind integration verified; architecture figure is tracked in coordination docs.

## 3. verdict design (gates, weights, thresholds, rubrics, tuning results with a before and after confusion matrix, one worked example)

Approved deterministic gates/presets/thresholds, fourteen sensitivity perturbations, challenge arithmetic and exact minimum-change what-if are implemented and tested. The official synthetic example produces 70.5 and BORDERLINE. Six versioned rubrics include 36 explicitly illustrative worked examples. Real labelled tuning and before/after confusion matrices remain PENDING; no model evaluation is claimed.

## 4. knowledge base (sources, card counts, retrieval results)

PENDING: real corpus, permissions, source counts, labelled queries and retrieval metrics. No collection has run.

## 5. fine-tuning (data, settings, comparison table, one case where it did not help)

PENDING: dataset, human labels, training, settings, real comparison and failure-to-help case. No fine-tuning has run.

## 6. AgenticOps results

Canonical durable traces, actual timing, deduplication and restart persistence verified in Phase1. Advanced budgets/evaluation/drift/dashboard results remain PENDING; see completion fragment.

## 7. platform (pipeline, Kubernetes design, how you measured requests and limits)

Expanded Phase 1 CI covers all six service images and repository-wide backend tests/lint/types. Local verification: 184 backend and 8 UI tests pass, six non-root images start, all 39 manifests validate. Real Compose and kind/Calico auth/profile/validation/IE/SSE/trace/ownership/restart workflows pass. Eight project pods are Ready; default-deny policy probes pass. Actual cgroup CPU/memory and Docker snapshots are recorded in Phase 1 completion evidence, with requests/limits and measurement limits. Jenkins, scans, metrics-server/HPA and final project delivery remain PENDING. Latest actual online CI belongs in the completion handoff.

## 8. known limits and next steps

Python3.12/Node/Docker/kind/Calico are working; mandatory branch protection is API-verified. Human successor review/merge and coordinator acceptance are pending. Single-node operational storage/shared internal token are explicit limits. All real data/model/full workflow/advanced Ops/Jenkins/scans/final submission work remains pending; no Phase2 begun.
