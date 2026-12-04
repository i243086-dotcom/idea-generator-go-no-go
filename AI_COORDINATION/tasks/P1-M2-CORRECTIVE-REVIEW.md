# P1-M2 — Corrective review and re-review criteria

Category: subsequent review summary, not the original task prompt. Review identity:
a3e88e7010a9dc14c4d83d548eeef3886474358f, PR #6. Recommendation at that head: CHANGES REQUIRED.
Member 2 independently owns application corrections. Later commits must be reviewed on their
own evidence; this document does not assert defects remain in an unreviewed later revision.

Required correction categories from the independent review:

- Real runnable image dependencies/shared package imports and non-root writable durable trace storage.
- Canonical run-create adaptation (valid HTTP must reach M2); canonical trace JSON serialization.
- Runtime secret/URL configuration and secure internal authentication on all internal data actions;
  SSE ownership before disclosure, safe cursor validation and appropriate error propagation.
- Gate precedence with incomplete inputs; duplicate differentiation exception/unknown behavior;
  full sensitivity/stability, challenge arithmetic, canonical minimum-change what-if and trusted
  goal-based versioned configuration.
- Replay-safe terminal responses, no duplicate scheduling, abandoned-run recovery/failure,
  safe bounded retries, persistent failure handling and dependency/storage readiness.
- Actual computed rubric features/worked examples at every level, genuine tests, lint/types and
  accurate member-specific handoff/evidence/AI-use records.

Current independent review criteria: supplied P1-M2 acceptance plus original requirements,
approved contracts/decisions and AGENTS. Re-review the immutable actual latest head, complete
diff and CI scopes. Use safe worktrees and actual Python/service/image probes; distinguish
mocked calls from native service communication and deployment. Never modify Member 2's branch,
approve/merge it or perform full integration as part of independent review.

Private historical evidence and the portable 56-case bundle stay ignored/local and are sent
human-to-human. Preserve originals. One original assertion requires Pydantic to accept a different
model class directly; dictionary adaptation is permitted by the contract. The human approved a
future HTTP-boundary adapter correction; original assertions remain unchanged. Other internal
fixtures may need explicitly documented adapters after refactoring. A harness incompatibility
does not prove an application defect; 29 historical failures are not 29 independent defects.

Before approval, verify all corrected requirements with actual tests and runnable images.
Green shared CI is necessary but does not replace human code review or demonstrate integrated
completion. No Phase 2 or full Kubernetes integration during this review task.
