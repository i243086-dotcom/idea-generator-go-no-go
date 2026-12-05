# Idea Generator with Go / No-Go

Shared CI commands, coverage limits and exact required-check settings: [CI guide](docs/CI.md).
Available parallel task specifications: [task register](AI_COORDINATION/tasks/README.md).

CS4032, FAST NUCES. Syed Ayaan Haider (24i-3086), Member 1; Shaheer Shoaib (24i-3064), Member 2. Deadline: 6 December 2026, Asia/Karachi; confirm GCR cutoff.

Phase 0 is accepted at `b08e944` (PRs #2/#3 merged). This branch implements P1-M1: canonical contracts, profile/auth/run persistence, gateway, initial React UI and platform subset. The real orchestrator, verdict and AgenticOps services belong to Member 2 and are deliberately absent. A validation request currently reports service unavailability; no complete Validate or Discover workflow is claimed.

Read [AGENTS.md](AGENTS.md), [approved decisions](AI_COORDINATION/PHASE1_DECISIONS.md), [architecture](AI_COORDINATION/ARCHITECTURE.md), [contracts](schemas/CONTRACTS.md), [requirements](AI_COORDINATION/REQUIREMENTS_TRACKER.md) and [P1-M1 handoff](AI_COORDINATION/handoffs/P1-M1.md). Obtain the ignored originals and coordinator decisions as described in [requirements access](docs/requirements/README.md).

## Run the implemented development subset

Python 3.12, Docker Desktop Linux engine and Compose are required. Never reuse secrets from another deployment. The helper creates ignored random local secrets once and refuses to overwrite an existing .env.

```powershell
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
.venv/Scripts/python.exe scripts/init_dev_env.py
docker compose up -d --build
```

Open **http://127.0.0.1:8080**. Register with an email and 12+ character password, save your profile and edit it to create a new version. The UI uses same-origin `/api`; the built bundle has no localhost service URL. For local Vite development, set `GATEWAY_PROXY_URL` for the Vite server; production Nginx proxies gateway:8000.

PostgreSQL/pgvector: loopback 55432, Redis: loopback 56379; credentials remain in .env. Application internal ports are not published. Compose runs the Alembic migration before profile starts. Named volume retains data across container recreation. Do not run volume removal commands unless you explicitly intend to destroy this project's data. `docker compose stop` preserves it.

Gateway /health is alive; /ready returns 503 until the actual orchestrator is available. Compose checks gateway liveness so auth/profile can be exercised; this is not full readiness. UI /ready verifies static assets. Profile /ready checks database migration/pgvector and Redis. All internal business routes require X-Internal-Token; gateway verifies short-lived bearer sessions through M2 and never accepts browser user IDs. Secrets/headers are not exposed in responses or access logs.

## Local checks

```powershell
.venv/Scripts/python.exe -m pytest tests/schemas services/gateway/tests -q
.venv/Scripts/python.exe -m ruff check schemas services/common services/profile services/gateway scripts/export_schemas.py scripts/check_manifests.py scripts/deploy_p1.py
.venv/Scripts/python.exe -m mypy schemas services/common services/profile services/gateway
.venv/Scripts/python.exe -m scripts.export_schemas --check
.venv/Scripts/python.exe -m scripts.check_manifests
.venv/Scripts/python.exe scripts/check_foundation.py --local-requirements
git diff --check
```

Real PostgreSQL/Redis tests use the **dedicated** `idea_p1_test` database; they do not substitute SQLite. Create it once: `docker compose exec -T postgres createdb -U app idea_p1_test`. Then run `.venv/Scripts/python.exe -m scripts.test_local tests/schemas services/profile/tests services/gateway/tests -q`. The helper uses ignored local .env and loopback ports; CI supplies TEST_DATABASE_URL and REDIS_URL. Tests skip clearly when the real database is not configured.

Node LTS is installed project-locally on this laptop. In PowerShell:

```powershell
$env:PATH = (Join-Path (Get-Location) '.tools/node-v24.23.0-win-x64') + ';' + $env:PATH
npm.cmd --prefix services/ui ci --no-fund --no-audit
npm.cmd --prefix services/ui run generate:types
npm.cmd --prefix services/ui run lint
npm.cmd --prefix services/ui run typecheck
npm.cmd --prefix services/ui test
npm.cmd --prefix services/ui run build
npm.cmd --prefix services/ui run smoke:browser
```

Use normal installed Node/npm elsewhere. Do not weaken PowerShell policy. The optional browser smoke uses installed Edge (`BROWSER_CHANNEL=chrome` can select installed Chrome); it runs actual registration/profile HTTP requests and checks that missing M3 is an infrastructure error. It creates a synthetic QA account and real screenshots with no credentials. UI component tests use explicitly identified test doubles only. Neither verifies full validation integration.

## Kubernetes subset

Pinned kind v0.33.0, Kubernetes v1.36.4 node digest, Calico v3.33.1; single node and default CNI disabled. Read [k8s instructions](k8s/README.md) before deployment. Default-deny stays active; explicit DNS/UI/gateway/profile/database flows only. No P1 internet egress is allowed. Final M5 positive/negative comparison, full deployment, HPA, ingress, Jenkins and later model/data requirements remain required.

Images must be tagged with the actual implementation commit for reviewable deployment. Development uses p1-dev explicitly; it is not release evidence. Build from repository root using services/<module>/Dockerfile. Details and commands for the tested deployment are in the handoff and evidence.

## CI and collaboration

Preserve foundation-check. New checks: python-lint, python-types, schema-check, python-tests (real Postgres/Redis), ui-check, docker-build (profile), docker-build (gateway), docker-build (ui), manifest-check. Ask administrator to require them once actual runs are green; human review remains mandatory. Retrieval gate/image scanning/Jenkins/nightly evaluation are future tasks, not dummy jobs.

Each agent uses its task branch and own report. Member 2 reviews P1-M1; no self-approval or merge. Full integration requires both implementation PRs reviewed/merged and separate human authorization. No Phase 2 work is included. [Audit](docs/ENVIRONMENT_AUDIT.md), [screenshots](docs/SCREENSHOT_TRACKER.md), [AI log](docs/AI_USAGE_LOG.md) and [evidence](docs/evidence/phase1/member1/README.md) distinguish actual results from pending work.

## Verified Phase1 thin workflow

The centralized successor completes actual gateway/profile/orchestrator/verdict/AgenticOps/UI
integration. Start with the documented ignored.env (never commit it), set IMAGE_TAG to a tested
commit, then `docker compose build` and `docker compose up -d`. Open http://127.0.0.1:8080.
Register/login, save a profile, enter an idea and Validate. M11 returns genuine INSUFFICIENT_EVIDENCE
with six abstentions because retrieval/scoring are later work; no invented numerical scores.

`python scripts/verify_phase1_runtime.py --mode compose --output .runtime/compose/results.json`
creates synthetic checks and tests restart persistence. For existing dedicated kind, load the
six SHA-tagged images and run `python -m scripts.deploy_p1 --tag <tested-sha>`; then use the probe's
`--mode kubernetes`. Exact archive/import/validation commands are in
[completion commands](docs/evidence/phase1/member1/completion/COMMANDS.md). Do not delete volumes.
The probe targets only kind-idea-p1/idea-validator and restarts only three named project services.
No browser-visible internal token; UI always uses the same-origin gateway proxy.

Operational journal and trace PVCs require local filesystem locking (single-node deployment);
PostgreSQL remains authoritative and Redis cache only. Details, actual tests/deployments and
remaining future work: [completion handoff](AI_COORDINATION/handoffs/P1-COMPLETION.md).

Phase2 operations, model pins, source permissions, acquisition and evaluation limitations: [data/RAG guide](docs/P2_DATA_RAG.md). Current task progress and verified versus pending scope: [P2-M1 handoff](AI_COORDINATION/handoffs/P2-M1.md).
