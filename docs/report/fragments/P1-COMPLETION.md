# Phase 1 consolidated report fragment

5 December2026. Genuine local results; human review/merge pending. This supersedes stale Phase1
pending-integration descriptions without erasing original member contributions/evidence.

## 1. summary and changes from the architecture above

Coordinator transferred remaining Phase1 corrections to Member1 after Member2's c458b10 handover.
All original commits retained. M1/M2/UI foundation +M3/M11/M13 now run together. No fake scorer;
M11 computes genuine insufficient evidence from six abstentions. Operational recovery journal
and locked trace storage choices are documented in ADR004/005, including single-node limitations.

## 2. modules and architecture figure

Six independently built non-root application images, PostgreSQL/pgvector and Redis. Same-origin
UI→gateway→profile/orchestrator; orchestrator→profile/verdict/AgenticOps. Real Compose and kind/
Calico deployments verified. Architecture diagram and contracts are in coordination/schema docs.

## 3. verdict design (gates, weights, thresholds, rubrics, tuning results with a before and after confusion matrix, one worked example)

Deterministic approved gates/presets/thresholds, fourteen perturbations, exact minimum-change
what-if and challenge arithmetic are tested. Official synthetic example70.5/BORDERLINE passes.
Six rubrics contain36 explicitly illustrative worked examples. They are not collected training
evidence. Real labelled tuning and before/after confusion matrices remain pending later phases.

## 4. knowledge base (sources, card counts, retrieval results)

Pending. No corpus collection,1500-card claim or retrieval evaluation.

## 5. fine-tuning (data, settings, comparison table, one case where it did not help)

Pending. No trained model, real data labels or fabricated evaluations.

## 6. AgenticOps results

Canonical durable traces, process-concurrent deduplication, actual timing/retries and restart
persistence verified. Synthetic deployed decision samples531.601ms Compose/533.04ms Kubernetes;
these are individual observations, not latency benchmarks. Zero model calls/cost is correct for
the deterministic thin path. Advanced dashboard/replay/drift/budget evaluation remains pending.

## 7. platform (pipeline, Kubernetes design, how you measured requests and limits)

184 backend tests and8 UI tests pass locally; Ruff/mypy/schema/foundation/39 manifests pass.
Six images build/start as non-root. Actual Compose/Kubernetes full thin workflow, storage restart,
SSE/ownership and Calico deny tests pass. Actual cgroup memory/current/peak and cumulative CPU
counters recorded after smoke with resource requests/limits. No kubectl-top/metrics-server/HPA
claim; Jenkins/scans/full project delivery remain later requirements. Mandatory protection's
eight checks and review/admin protections are API-verified. Latest PR/CI belongs in handoff.

## 8. known limits and next steps

Human review/merge and coordinator acceptance pending. Single-node operational storage/shared
internal token are explicit limits. All real data/model/workflow extensions and final signed
<=10-page PDF (excluding screenshots) remain pending. No Phase2 begun.
