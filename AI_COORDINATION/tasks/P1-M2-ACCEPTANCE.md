# P1-M2 — Supplied acceptance criteria

Provenance: consolidated criteria explicitly supplied by the human coordinator during the
independent PR #6 review. The original task prompt exists only in Member 2's separate Codex
conversation and is not available as a standalone repository file. This document is **not** an
exact reconstruction of that prompt. Owner: Member 2, branch feat/p1-m2-decision, PR #6.
Read original local requirements, approved coordinator decisions, architecture/contracts and
AGENTS; use canonical schemas without changing shared ownership.

M11 acceptance:

- Independent FastAPI service, deterministic code without LLM verdicts; canonical schemas.
- Four gates and approved evidence-first precedence/unknown handling; independent groups/platform
  counting, total-person-hours feasibility and shortfall, duplicate differentiation exception.
- Six dimensions, all three goal presets, weighted score/confidence and exact threshold/floor
  boundaries, explicit abstention; no guessed numeric evidence.
- Fourteen independent sensitivity perturbations, deterministic ties, redistribution and clamping;
  BORDERLINE as stability. Accepted challenge deductions, caps and deduplication; deterministic
  minimum-change what-if. Trusted versioned configuration.
- Internal authentication, POST /verdict, POST /whatif, /health, /ready and dedicated non-root image.

All six separately versioned rubrics require anchors 0 through 5, computed feature definitions,
evidence requirements, output schema, at least one worked example per level and the approved
four-agent/six-dimension mapping.

M3 acceptance:

- Independent canonical service, persistent/idempotent run creation and queued/running/completed/
  failed states, actual authenticated HTTP to M2, actual M11 invocation and actual M13 submission.
- Bounded safe retries/timeouts, persistent transitions/verdict results, ordered SSE and replay,
  ownership, dependency failure handling, health/readiness and dedicated non-root image.
- Phase 1 sends six explicit abstentions for unavailable evidence/scoring. M11 determines the
  genuine INSUFFICIENT_EVIDENCE result; infrastructure failure yields a failed run.

M13 foundation acceptance:

- Canonical TraceRecord validation, persistent storage, concurrent write safety and step dedup.
- Trace submission/retrieval, genuine basic metrics, internal auth, health/readiness and non-root image.

Mandatory tests:

- Gates separately/simultaneously, evidence independence/platform counts, feasibility equality/
  shortfall/regression, duplicate differentiation boundary and known/unknown risk.
- All weight calculations; thresholds 50/70, floor 1.5, confidence 0.5, abstention/invalid inputs,
  repeated determinism, all sensitivity cases/ties/clamping, challenge arithmetic/caps and minimum
  what-if; official portfolio example score 70.5 with BORDERLINE.
- Orchestrator transitions/idempotency/persistence/service-client integration, timeouts/dependency
  failure, SSE, trace persistence/concurrent dedup, endpoint auth/validation; applicable lint,
  types, schema and foundation checks.
- Accurate independent handoff, report fragment, actual evidence and official-format AI-use record.

Later phases: real RAG/ingestion/fine-tuning/full Discover/advanced AgenticOps. Full integrated
Kubernetes deployment occurs in the separate Phase 1 continuation. These are not current defects.
No modification of Member 1-owned shared files without coordination, self-approval or unreviewed merge.
