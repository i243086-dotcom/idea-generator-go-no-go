# CI correction evidence

Owner: Member 1. Date: 4 December 2026 (Asia/Karachi). Issue #7, branch fix/p1-ci-coverage.
Base main: 3da7686e0793ee18614425af6674760224fdd0ee. Historical review target:
a3e88e7010a9dc14c4d83d548eeef3886474358f. No newer Member 2 implementation is claimed reviewed.

Sanitized public summaries belong here. Full local command outputs and temporary-overlay results
are in ignored `.runtime/ci-correction-evidence/`; original private review remains unchanged in
`.runtime/reviews/pr6-evidence/`. Shareable ZIP is ignored at
`.runtime/share/pr6-a3e88e7-review.zip` (32 files; original assertions byte-identical).

The portable runner was executed from the detached a3e88e7 checkout and reproduces 27 passes /
29 failures. One historical assertion specifies a Pydantic adapter implementation rather than
an HTTP contract; the coordinator approved a future HTTP-boundary adaptation. This task preserves
all original assertions and records the limitation. It does not equate 29 failures to 29 defects.

Main with CI correction: 49 backend tests passed (47 existing plus 2 CI regression cases), lint
passed and mypy passed for 27 production/maintained-script files. Detached a3e88e7 with only shared
CI/config/test changes overlaid: 52 backend tests passed, Ruff failed with 172 findings and mypy
failed with 45 errors in 3 files (31 source files checked). Default discovery now includes its
three root-level verdict tests. Inventories/collected node IDs and exact command/exit ledger are
saved locally as main/reviewed-inventory/discovery/lint/types/tests.txt and commands.json.

Both checkouts pass canonical export, foundation (including local originals), and manifest
validation (30 resources). Tests use a separate `ci_scope_check` PostgreSQL database and Redis
DB 5; no development data was migrated/deleted. Gateway/service-client mocks are explicitly
isolated tests, not a deployed four-service workflow.

All six image builds succeeded. Final real HTTP startup probes: profile 200/non-root uid10001 /
ready503; gateway 200/uid10001/ready503; UI 200/uid101/ready200. Dependency readiness is intentionally
unasserted for this startup-only gate. Reviewed orchestrator/verdict/agentops images all fail startup:
missing httpx for M3, schemas for M11/M13. Their source is untouched. New startup reports and
commands are local final-startup-commands.json and *-startup-*.json; public summary is separate.

An initial harness attempt assumed an internal network would publish a host port; Docker returned
no binding. This was a harness defect, not an application failure. It was corrected to probe real
container-loopback HTTP. Original attempt logs are preserved in initial-harness-failure/. A first
external acceptance invocation also selected the wrong pytest config root; portable runner now
explicitly selects the disposable checkout's config/root, reproducing historical results.

Tool additions: types-PyYAML 6.0.12.20250516 installed in existing venv; actionlint 1.7.7 downloaded
from its official release into ignored .tools and verified against release SHA-256. No system
security setting changed. actionlint validates both workflows; standalone shellcheck/pyflakes are
disabled because those optional executables were not installed, not because workflow checks fail.

No full Kubernetes deployment/integration or Member 2 correction was performed. All 12 GitHub checks
at tested implementation bc1cae5 pass in PR #8 (Phase 1 run47390738334, foundation47390738369).
Real screenshots show this successful run and historical failed M1 run47364240617 at6f9fe416, clearly
separate from the reviewed PR #6. No expanded failing PR #6 Actions run is claimed. Exact metadata
and outstanding protection/PR screenshot instructions are recorded in SCREENSHOTS.md and handoff.
