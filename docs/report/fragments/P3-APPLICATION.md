# Phase 3 application fragment

## Implemented architecture

Separate M8 ideation, M9 validation and M12 claim-check services were added. M5 alone owns hosted egress and defaults to fail-closed. M3 retrieves actual KB evidence, checks citations, calls four validators and sends their canonical scores or abstentions to deterministic M11. The Discover path queries the frozen corpus and links proposals to source evidence. No unmodified model is described as fine-tuned.

## Phase 3B final verification, 6 December 2026

The Member 2 takeover in PR #21 retained both members' work. Member 1 then
diagnosed a real M5 Groq `json_validate_failed` response and M10's rejection
of omitted computed features. A compact rubric prompt, bounded 768-token
completion, safe upstream error identity and measured quota reconciliation
were tested. One real Groq call on a **synthetic nonpersonal fixture** used
769 input and 332 output tokens, with cost unknown. Through the corrected
M10/M5 boundary it returned a model-attributed abstention with trusted
features, not a numeric score. The persisted application run was not sent
externally again because the platform approval reviewer could not verify its
redaction. Numeric scoring on permitted real evidence remains unverified.

Focused local checks: 34 scorer/M5 tests including the four-worker M5
reservation regression, 8 actual KB database tests, 33
profile/integration/orchestrator tests, 33 schema tests and 12 UI tests passed;
these selections may overlap and are not a unique-suite total. Repository Ruff,
strict mypy on 97 production files, foundation and 96-resource manifest checks
passed. The prior eight KB fixture errors disappeared with the guarded isolated
test database. The affected M5/M10 images started in Compose and rolled out
1/1 Ready each in the existing kind cluster. The frozen KB remained `kb-v50`,
1,705 cards and 1,747 chunks.
The concurrent regression exposed a real SQLite WAL initialization race; a
one-time locked initialization removed it without changing quota limits.

A focused live Compose run approved a one-card search, fetched/ingested zero,
rejected replay with HTTP 409, and persisted an M13 approval trace. A
clarification produced completed version 2 and changed evidence count from
zero to one. M11 kept both verdicts `INSUFFICIENT_EVIDENCE`; no unsupported
score or verdict was inserted. Real Edge captures show Discover, the verdict,
supported-quote challenge, version comparison and approved zero-card search.
Exact commands and limits: `docs/evidence/phase3/member1/P3B-FINAL.md`.

## Measured verification

On 6 December 2026, 45 targeted existing backend tests and 3 new Phase 3 service boundary tests passed. Real Compose and Kubernetes gateway HTTP smokes registered new test users, saved profiles, queried Discover, completed Validate through M11 with `INSUFFICIENT_EVIDENCE`, replayed SSE, read history and challenged a source quote through M12. For the broad AI query, actual retrieval returned 20 evidence records and one evidence-linked proposal. M11 supplied the proposal's insufficient-evidence verdict and M3 assigned rank 1. A subsequent Compose run returned a hypothetical M11 what-if result with zero unsupported suggestions. Sanitized results are in `docs/evidence/phase3/member1/`. The preserved kind cluster reached 15/15 project deployments Ready; M5-to-HN and M9-to-M10 calls succeeded, while direct M9-to-internet egress was blocked. M10 served explicit abstentions because a verified scoring model artifact was unavailable. Screenshots of protected main and prior Phase 2 deployment were supplied by the human and are tracked separately; they do not verify Phase 3 functionality.
