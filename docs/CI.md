# Shared Phase 1 CI

The old Phase 1 workflow checked only schemas/common/profile/gateway and three M1 images.
Its pytest command and testpaths omitted root `tests/test_verdict.py`; M3/M13 had no submitted
tests. Thus ten green checks at PR #6 a3e88e7 established neither implementation acceptance
nor runnable Member 2 images. The old local expansion found 50 passing tests but 0% submitted
coverage of M3/M13; independent acceptance and startup probes found genuine failures.

## Coverage and commands

Run with an isolated Python 3.12 venv and `pip install -r requirements-dev.txt`:

```text
python -m scripts.ci_scope inventory
python -m scripts.ci_scope lint
python -m scripts.ci_scope types
python -m pytest --collect-only -q
python -m pytest -q
python -m scripts.export_schemas --check
python scripts/check_foundation.py
python -m scripts.check_manifests
```

pytest discovers from the repository root using importlib mode, including root tests and all
backend/job/evaluation test directories. Hidden tooling/review/venv directories, dependencies
and build artifacts are excluded. `scripts/test_local.py` is now guarded so test collection
cannot invoke its database setup or recursively run pytest. `TEST_DATABASE_URL` must identify
a dedicated disposable PostgreSQL database; set REDIS_URL to an isolated test cache. Never point
tests at development/production records. GitHub provides fresh PostgreSQL/Redis service containers.
Local missing-dependency skips are not evidence of database tests passing.

ci_scope enumerates Git-visible Python files (tracked plus nonignored local additions) under
schemas/, services/, jobs/, eval/ and tests/. Ruff checks production code and tests. Strict mypy
checks all production backend Python, including Alembic, plus maintained typed CI/deployment/schema
scripts; test files are executed by pytest and linted, rather than made a new strict-type requirement.
No production service allow-list or migration exclusion remains. Each invocation prints its exact
file inventory. Root CLI utilities outside the maintained typed-script set remain a documented
scope limitation; introduced application modules inside backend roots are covered automatically.
PyYAML stubs are pinned to permit checking the manifest validator without suppressing type errors.

Any direct services/ child with Python code/tests or runtime/package/build metadata enters the
runtime image inventory. README-only later modules do not. `common` is the explicitly shared
library. Missing Dockerfile in an introduced service fails inventory; a Dockerfile with missing
COPY inputs fails its real build. Build context is always repository root. On main the matrix is
gateway/profile/ui; with reviewed PR #6 it additionally includes orchestrator/verdict/agentops.
Future offline job images/scan/retrieval/Jenkins/nightly gates require their later assigned work.

## Actual startup checks

Each `docker-build (<service>)` builds its real image then runs ci_docker_smoke. The script creates
a uniquely named **internal** Docker network and container, generates test-only credentials in
process environment, and makes real HTTP requests to the application on its container loopback.
It requires `/health` 200 and a nonzero runtime uid, records `/ready`, and removes only its own
container/network. No host ports, existing Compose network, Kubernetes objects or real credentials
are used. nginx gets a loopback-only gateway name for startup resolution; no fake upstream API
is supplied. Build artifacts retain a sanitized startup JSON/log report, even on failure.

Dependencies are deliberately unavailable: profile/gateway may return readiness 503. A readiness
200 from another service does not establish correct dependency checks; readiness integration is
not asserted here. Unexpected readiness errors fail the smoke job. This gate detects packaging,
import, process, non-root and basic HTTP startup failures; it does not prove authenticated workflow
behavior, persistence, durable traces or full deployment. Those require module tests and the later
separately authorized integration continuation. Original independent assertions stay in the private
portable review bundle, with documented harness limitations, rather than being silently changed
or added as an invalid shared gate.

## Required checks and administrator actions

Read-only protection API on 4 December 2026 reported **required_status_checks=null**, with one
approving review and stale-approval dismissal enabled. No protection setting was changed here.

Administrator: Settings → Branches → main protection rule (or equivalent ruleset): require PRs,
retain at least one human approval and stale-approval dismissal, require up-to-date branches as
appropriate, and require these exact check names after their first successful run:

- foundation-check
- python-lint
- python-types
- schema-check
- python-tests
- ui-check
- manifest-check
- docker-verify

Keep existing `docker-build (profile)`, `docker-build (gateway)` and `docker-build (ui)` requirements
until docker-verify is selected and validated. Then the stable aggregate can replace matrix-specific
requirements; no image is dropped from verification. Avoid requiring dynamic later-module matrix
names before they exist on main. All emitted matrix names remain unchanged; new services emit their
own `docker-build (<service>)` job including startup verification. `service-inventory` discovers
the matrix; always-running docker-verify requires both inventory and the entire matrix to have
succeeded. Failed/skipped/cancelled prerequisites therefore fail the aggregate instead of granting
approval. Workflows run on every PR with no path filters or success-on-absence runtime jobs.
Do not weaken review rules or use an administrator bypass to merge this task.

The task issue/PR and actual results are recorded in the CI correction handoff. Member 2 personally
reviews this CI PR; after human merge, Member 2 synchronizes main into PR #6 and obtains new checks.
Green CI remains necessary, not sufficient, for independent acceptance review.

## Verified protection configuration — 4 December 2026

The administrator subsequently authorized configuration after Member 2 approved final PR #8
head d088cfd and the human owner merged it as a2fbb63. The eight exact checks listed above are
now mandatory with strict up-to-date enforcement, bound to GitHub Actions app15368. One approving
review, stale dismissal, administrator enforcement and conversation resolution remain enabled;
force pushes and branch deletion remain disabled. Every unrelated protection field was compared
and preserved. Earlier no-required-checks statements above describe the prior audit snapshot.

Initial enablement required the full protection PUT after the targeted PATCH returned404 because
checks were not enabled. The PUT and independent protection/status/rules GETs returned200. No
individual Docker requirements existed to remove. The merged aggregate workflow and all16 local
Bash outcome combinations were verified. Actual API evidence and screenshot instructions:
[protection evidence](evidence/phase1/member1/branch-protection/README.md); detailed
[handoff](../AI_COORDINATION/handoffs/P1-BRANCH-PROTECTION.md). No bypass or PR merge was performed
by the agent. The protection documentation/evidence was preserved and is included in the centralized Phase1 successor.

## Centralized Phase1 successor

The successor introduces all six runtime services; inventory automatically includes their image
build/startup jobs. Root pytest now discovers184 passing backend cases including the native TCP
five-service test against real disposable PostgreSQL/Redis. Native logs/results are retained in
the Python-test artifact. Tests/review is a separately labeled/provenance-checked56-case adapter;
the original private file remains unchanged and its harness failures are disclosed. No assertions
were silently weakened. Local discovery/lint/types/image inventories and deployment results are
in completion evidence. Final latest online checks are recorded in P1-COMPLETION handoff.
The same eight mandatory check names remain unchanged; no protection/review relaxation needed.

## Phase2 implemented-module checks

Inventory now builds/starts10runtime images and builds the independent ingestion job image. docker-verify
aggregates service-inventory, all applicable docker-build matrix jobs and job-build; it fails if a present
job fails. Job startup runs offline --check as non-root; this does not claim database readiness. Canonical
schemas and foundation checker remain active. Python scope automatically includes jobs/services/schemas/eval/
tests. Tested head `7dad374` passed all21 GitHub checks (run47544969446); downloaded JUnit reports
270 backend tests, zero failures/errors/skips. Six analyst cases and12 UI cases passed locally with
Ruff/mypy/UI lint/types/build. A subsequent handoff-only commit needs its own check readback;
previous-head success is never called latest-head evidence.

Coordinator-authorized provisional AI-assisted evaluation is separate from the required human
release gate. `scripts/provisional_retrieval_eval.py` is in the shared Ruff/mypy scope and produces
observed AI-only metrics with no approved floor. Its tested head `0c1b5a7` passed all21 GitHub
checks (run47547491537) with downloaded JUnit270/0/0/0. Member2's `--release` evaluator and an
actual human-approved baseline remain required; CI fixture success does not substitute for them.
UI12component tests pass. Model artifacts are preloaded only in explicit build/test setup, with pinned hashes.

New retrieval-check executes actual ONNX+PostgreSQL retrieval regression on explicitly synthetic fixtures and
the reviewed Member2 evaluator unit tests. It is a fixture gate, not full-corpus quality. Full-corpus human
queries/qrels/measured versioned baseline remain separately required. Existing eight required status names
are unchanged: foundation-check,python-lint,python-types,schema-check,python-tests,ui-check,manifest-check,
docker-verify. No review/protection rule was changed. After peer review, administrator may additionally require
retrieval-check; do not replace the eight existing checks or remove up-to-date/human review requirements.

Genuine initial PR16 failure: foundation whitespace check detected trailing blank lines in copied evidence
logs; normalized formatting and preserved actual result content. Other20checks passed at e0105d0.
At `ca3a54b`, Python CI failed five tests because a test-only local runner modified the Redis URL for
subsequent tests; `73d28a7` restored the environment and all21 checks passed. Genuine failure evidence
is retained privately. Latest-head outcomes are recorded in P2-M1 handoff after publication.
