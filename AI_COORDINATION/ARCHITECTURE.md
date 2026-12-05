# Architecture and ownership

Status: Phase 1 decisions approved by coordinator; see PHASE1_DECISIONS.md for the controlling technical summary. Implementation evidence is separate. Source: Project Sections 2-5; Guide Sections 2-10; coordination plan Section 7.

## Module and file ownership

| Module | Member | Boundary | Responsibility |
|---|---|---|---|
| M1 | 1 | `services/gateway` | Web UI and API Gateway; runtime API URL, auth, live progress, verdicts |
| M2 | 1 | `services/profile` | Profile, sessions and cache; layered routes/services/repositories and migrations |
| M3 | 2 | `services/orchestrator` | Testable Discover/Validate state machines; parallelism, retries, budget pauses |
| M4 | 1 | `services/scouts` | Scheduled and on-demand scouts; all external requests delegated to M5 |
| M5 | 1 | `services/tools` | Controlled external connectors, allow-list, robots, sanitization and budgets |
| M6 | 1 | `services/kb` | Hybrid retrieval, reranking, filters, citation ids, freshness and coverage |
| M6i | 1 | `jobs/ingestion` | Idempotent ingestion, dedupe, chunking, local embeddings and indexing |
| M7 | 1 | `services/analyst` | Named niches, monthly trends and gaps |
| M8 | 2 | `services/ideation` | Ideator, Gap Analyst and Skeptic; at most three debate rounds |
| M9 | 2 | `services/validators` | Four parallel rubric scorers emitting six evidence-backed dimensions |
| M10 | 2 | `services/scorer` | Dedicated fine-tuned 1B-3B scoring service and controlled fallback |
| M10t | 2 | `jobs/finetune` | Offline dataset, LoRA/QLoRA training, export and comparison |
| M11 | 2 | `services/verdict` | Deterministic gates, scores, confidence, stability and what-if |
| M12 | 2 | `services/critic` | Claim verification, injection defense, input rails and approval gate |
| M13 | 2 | `services/agentops` | Trace store, replay, budgets, evaluation, drift and dashboard |
| M14 | 1 | `k8s/, .github/, scripts/` | Reviewed delivery, images, CI/CD, Kubernetes, rollout and rollback |

M1 also owns services/ui. M14 is a platform boundary comprising CI/CD and infrastructure workloads, rather than an invented HTTP application. Each application module has an independent image/container; M6i and M10t have job images. Do not merge scorers, orchestrator and verdict into a monolith. M2 must have its own service. M14 includes Jenkins and platform dependencies; the exact platform image inventory awaits review.

| Shared area | Accountable maintainer | Required collaboration |
|---|---|---|
| schemas/ and API contracts | Member 1 | Member 2 reviews scoring, verdict, orchestration and trace records; both approve compatibility |
| Integration configuration, Compose, service addresses | Member 1 | Both test integration; contract changes recorded first |
| CI/CD, Jenkins, GHCR, Kubernetes, NetworkPolicy | Member 1 | Member 2 reviews and independently verifies |
| Rubrics, verdict configuration, fine-tuning, AgenticOps | Member 2 | Member 1 reviews gateway/data consumers |
| Final report consolidation and screenshot index | Member 1 | Member 2 supplies and checks own results; both review and sign contributions |
| Consolidated handoff | Each member owns own section | Sequential edits, shared integration fields only with evidence |

## Stack and compatibility

Python 3.12, FastAPI, Pydantic JSON Schema, React/Vite/TypeScript, PostgreSQL with pgvector, Alembic, Redis, hybrid keyword/vector retrieval plus reranker, Python state machines, Hugging Face PEFT LoRA/QLoRA, independent M10 scoring service, Pytest/Ruff/mypy/Vitest, Docker/Compose, kind with enforcing CNI, GitHub Actions, Jenkins, GHCR, structured traces/metrics and custom AgenticOps dashboard.

Audited Python is 3.11.9; 3.12 is required before application runtime verification. Node/npm and kind are missing from PATH. Docker CLI/Compose exist but engine is stopped. No Kubernetes context. WSL2 is installed with stopped Ubuntu/docker-desktop distributions. Integrated Intel graphics is not evidence of CUDA support; plan free external GPU training, never claim local QLoRA readiness. CPU quantized serving is a proposed option with latency/resource measurements pending. 16 GB RAM and ~21.4 GiB free D: constrain images, datasets and weights. Smaller batches/quantized serving or externally provisioned compute require review; do not replace the mandated fine-tuned 1B-3B model with hosted-only scoring.

Dependencies must be pinned during implementation after Python 3.12/Linux compatibility checks. pgvector avoids an additional vector database; changing to a dedicated vector store is an explicit alternative requiring review. Calico v3.33.1 on kind v0.33.0 / Kubernetes v1.36.4 is selected for P1; the default CNI is disabled. Actual readiness/enforcement results are in Phase 1 evidence. Routine official free tooling installation is authorized under AGENTS.md; preserve unrelated resources.

## Data and workflows

```mermaid
flowchart LR
  Browser --> M1
  M1 --> M2
  M1 --> M3
  M3 --> M7
  M7 --> M6
  M3 --> M8
  M8 --> M6
  M3 --> M9
  M9 --> M10
  M3 --> M12
  M12 --> M11
  M4 --> M5
  M5 --> Internet
  M5 --> M6i
  M6i --> M6
  M10t --> M10
  M10 -->|hosted fallback request only| M5
  M3 --> M13
  M11 --> M13
```

All modules emit telemetry to M13 (diagram shows representative edges). M2 stores users with password hashes, editable versioned profiles, ideas/versions, verdicts, scores, approvals, conversations and trace indexes in PostgreSQL. M6 owns cards, sources, ingestion runs, chunks/embeddings and metadata; M7 owns niches and monthly stats. Separate logical schemas/roles prevent cross-module writes. M2 and M6 expose APIs rather than sharing repositories. pgvector in PostgreSQL is the vector store; keyword indexes and vector retrieval fuse candidates before reranking. Cite chunk ids linked to cards and original URLs. Snapshot permitted public card data for reproducibility.

Redis holds only TTL caches for verdict and retrieval, never authoritative records. Keys must include input/idea version, profile version, rubric version, engine/config/model versions and retrieval/corpus version as relevant; cache hits are visible in traces/UI. M2 has an initial Alembic migration for its application/session/run tables and pgvector extension; later KB migrations remain required. Trace JSONL, permitted snapshots, model artifacts and evaluation results use volumes/artifact storage with retention and redaction; large model weights stay outside Git.

Discover: profile/niche request -> M7/M6 fit and trends -> M8 Ideator -> Gap Analyst -> Skeptic -> M12 supported objection check; loop at most three rounds, dropping defeated ideas -> survivors run Validate -> rank and show reason/verdict cards. Source text has an unclear last-step reference; use the explicit workflow table provisionally and ask coordinator if behavior differs.

Validate: idea/profile intake and result-changing clarifications -> M6 retrieval and M4/M5 on-demand acquisition -> four parallel M9 scorers use M10, versioned rubrics and computed M6/M7 features -> M11 deterministic gates/score/confidence -> M8 challenge with M12 claim checks -> M11 sensitivity/minimal what-if -> versioned M2 persistence, M1 card and M13 cost/trace. Only changed dependencies re-run after edits; preserve immutable previous versions. No model emits the verdict.

## APIs and records

See [shared contract specification](../schemas/CONTRACTS.md), mapping every Guide Section 2 record and Section 3 capability. Every long-running service exposes /health for process liveness and /ready for dependency/model readiness. Jobs report completion/failure through Job status and telemetry; job probe conventions need review. Gateway authenticates/authorizes access, validates JSON, limits requests and proxies browser requests. Approved P1 internal authentication and idempotency behavior are specified in schemas/CONTRACTS.md; future API extensions still require review.

## Model and external access

M10t prepares 300+ rubric examples, 60+ human-checked, idea-disjoint train/test and no verdict-tuning leakage; records training configuration and exports adapters/merged artifacts outside Git. M10 loads a 1B-3B fine-tuned model, validates each result, retries invalid output once then requests hosted fallback **through M5**. Fallback output also requires schema/evidence validation; inability to obtain valid evidence yields an explicit abstention. Model files must be preloaded/imported at build or controlled artifact import; runtime model downloads, telemetry SDK calls, remote embeddings and rerankers must not create bypass egress. Prefer local embeddings/reranking. External training access is an offline infrastructure exception requiring review, not permission for workload bypass.

M5 alone performs internet requests, including hosted-model generation, source APIs, robots and allowed pages. Enforce allow-lists, per-source limits/backoff, cache, timeouts, public-only data, safe redirects, page sanitation and budget checks. M12 treats fetched text as untrusted data and checks claims against evidence.

## Kubernetes and delivery

Proposed namespace idea-validator on kind with a NetworkPolicy-capable CNI. Deployments/Services per long-running boundary, M4 scout CronJobs plus on-demand job dispatch, M6i CronJobs, evaluation/model-import Jobs and M10t offline image. PostgreSQL/pgvector and appropriate persistent services use PVCs/StatefulSets. ConfigMaps hold versioned weights, thresholds, floors, budgets and rubric versions; Secrets hold credentials outside Git. M1 has ingress; UI reaches gateway only; gateway HPA needs metrics-server and measured demand. Every workload uses pinned SHA images, non-root execution, probes where applicable and measured requests/limits. RollingUpdate uses maxUnavailable 0; demonstrate rollout and rollback.

Default-deny ingress/egress, restricted cluster DNS, explicit internal service/telemetry/database flows, and internet egress only for labeled M5 pods. M5 should exclude cluster/private/link-local destinations except explicit internal dependencies; host/node routing and redirects must be tested. Prove non-M5 denied and M5 allowed from actual pods using an enforcing CNI. Browser cannot call internal modules directly.

PRs: temporary foundation-check now. Later add lint/types, unit/verdict tests, UI component tests, retrieval quality gate, Docker build, image scan and manifest validation as required checks. Jenkins after reviewed merge builds SHA tags, pushes GHCR, deploys test cluster and smoke tests; nightly Kubernetes evaluation compares baseline. Failed prerequisite stage stops promotion; demonstrate rollout undo for bad releases. SCM polling can avoid exposing laptop Jenkins. Credentials belong in Jenkins/GitHub secret stores. No pipeline deployment has run.

## AgenticOps

M13 records every decision/tool/model step under run_id with parent relationships, tokens, costs, latency, retries, errors, versions, cache and fallback flags. Redact sensitive inputs. M3 and M5 enforce token/page/step/cost caps before work and resume only on authorized approval; replay uses stored tool results. Version prompts/rubrics and evaluate changes. Dashboard shows cost/verdict, per-agent latency, cache hits, fallbacks, approvals and blocked injections. Evaluate verdict agreement/confusion, evidence/tool/budget/injection behavior using recorded model responses; invalid JSON, timeout, empty source and poisoned page cases are mandatory. After ingestion, report freshness, niche coverage and verdict-distribution drift.

## Approved decisions and current phase

The original Phase 0 questions are resolved by [PHASE1_DECISIONS.md](PHASE1_DECISIONS.md): four-to-six mapping, gate/threshold precedence, unknown facts, BORDERLINE, sensitivity, challenge cap, what-if and approval/abstention semantics. That approved summary supersedes provisional wording above. Calico is selected; exact version and tested readiness are recorded with Phase 1 deployment evidence. P1 uses no RAG/scoring results: absent evidence is explicit abstention. Python tool state above is the historical Phase 0 audit, not current installation status.

M2's PostgreSQL service owns profiles, secure auth/session records, immutable ideas/versions, runs, verdicts/dimension results, approvals, conversations and trace indexes. The gateway communicates with M2 and the real M3 over authenticated internal HTTP. Browser traffic enters UI/gateway only. P1 endpoints and deployment commands are in schemas/CONTRACTS.md and the root README. Only the implemented subset may be claimed deployed.

Main b08e944 incorporates reviewed PRs #2/#3. P1-M1 and P1-M2 proceed separately. No full-system integration claim until both implementation PRs merge and the human authorizes a separate integration branch. Later Jenkins, data, model, full Ops, final egress/ingress/HPA and submission requirements remain mandatory.

## Authorized Phase1 completion and observed deployment

Coordinator transferred remaining M3/M11/M13/rubric correction ownership to Member1 after Member2
stopped at c458b10. Contributions/history remain preserved; original future-module ownership remains.
Actual running Phase1 path: UI→M1 gateway→M2 profile/auth and M3 orchestrator→M11 verdict/M13 traces.
Six non-root images plus PostgreSQL/pgvector and Redis now run in Compose and dedicated kind/Calico.
M11 computes IE from six explicit abstentions; no RAG/scorer/model calls are invented. Native actual
HTTP and both deployed thin paths verified ownership, durable state/events/traces and restarts.

M2/PostgreSQL remains authoritative application storage; Redis remains cache. M3 operational SQLite
WAL journal/outbox/events and M13 locked JSONL use dedicated persistent volumes. A supervisor lock
and authenticated M2 recovery endpoint close queued-creation gaps; uncheckpointed running records
fail explicitly as abandoned. These files are single-node operational storage, not HA/multi-node
databases. See ADR004. Trusted engine JSON mounts through ConfigMap/read-only Compose file (ADR005).
All existing default-deny policies remain enforced; no Phase1 workload receives internet egress.
M5 positive-egress verification awaits actual M5 implementation.39 rendered resources validate;
resource snapshots are measured smoke observations, not throughput/latency capacity claims.

Phase1 public challenge/what-if/history/Discover, budget approvals, real corpus/scorers/training,
advanced AgenticOps, Jenkins/scans/HPA remain later work. Details/evidence in completion handoff.

## Authorized Phase2 implementation (5 December2026)

Member1 primary M4/M5/M6/M6i/M7 and M3/API/UI/platform integration; Member2 independent eval/retrieval
and human benchmark review. This explicit coordinator task supersedes historical Phase1-only restrictions.
Only M5 receives public443 runtime egress and ProductHunt token. M4 uses M5; M6i invokes M4/M6;
M7 reads/indexes KB via authenticated APIs; M3 retrieves and persists unscored evidence with real traces.
KB is an additive logical schema with its own Alembic chain and restricted kb_app role; M2 remains authoritative
for application records. Models downloaded only during explicit build/import, pinned offline at runtime.
See docs/P2_DATA_RAG.md and schemas/P2_RETRIEVAL.md for exact APIs/algorithms/cache/filter/version semantics.
The actual repeat exposed and corrected alias overwrite; retained primary identities/content are protected.
Human-reviewed full-corpus labels/metrics remain required; AI drafts/fixture checks are not that benchmark.

Observed Phase2 deployment: 1,705 unique Compose cards/1,747 chunks across GitHub, HN and Product Hunt;
separate kind corpus 1,717/1,759. Ten application services plus PostgreSQL/Redis were healthy in
Compose; 12 kind project pods Ready. Actual end-to-end citations/M11 abstention/SSE/traces/restart
and eight positive/negative Calico egress probes passed. The frozen kb-v50 corpus is identity and
result-list compatible with the original kb-v46 20-query draft worksheet; only five fetched-at
observations advanced. Its 236 candidates have **zero human-verified grades**. The source-date
audit established Product Hunt `createdAt` as post creation, not original product launch;
`spherical-kmeans-monthly-v2` leaves launches unknown and keeps actual source-record dates.
See the separate handoff and evidence for test scope; historical Phase0/1 paragraphs above are
not current deployment status. Phase3 modules and full human retrieval quality remain pending.
