# Idea Generator with Go / No-Go

CS4032 Software Construction and Development, FAST NUCES. Deadline: 6 December 2026 (Asia/Karachi).

Syed Ayaan Haider (24i-3086), Member 1; Shaheer Shoaib (24i-3064), Member 2.

Phase 0 repository foundation only. Discover, Validate, services, data collection, model training, containers and deployment are **not implemented**. There is no application startup command yet.

Read [agent instructions](AGENTS.md), [architecture and ownership](AI_COORDINATION/ARCHITECTURE.md), [proposed contracts](schemas/CONTRACTS.md), [roadmap](AI_COORDINATION/MASTER_PLAN.md), [requirements](AI_COORDINATION/REQUIREMENTS_TRACKER.md), and [handoff](AI_COORDINATION/CHATGPT_HANDOFF.md).

## Verify this foundation

Use Python 3.12 for the approved project runtime. The standard-library foundation checker also runs on the audited Python 3.11.9:

```powershell
python scripts/check_foundation.py
python scripts/check_foundation.py --local-requirements
git diff --check
```

Place the three authoritative documents locally as described in [requirements access](docs/requirements/README.md). They are excluded from this public repository. CI does not require private course documents.

The temporary PR job is `foundation-check`; later CI must add lint, types, unit and UI tests, retrieval gates, builds, image scans and manifest validation. Its workflow uses JSON syntax, a valid YAML representation, so it can be checked with the Python standard library without installing packages.

## Planned runtime

Python 3.12 / FastAPI / Pydantic; React / Vite / TypeScript; PostgreSQL + pgvector / Alembic / Redis; hybrid retrieval and reranking; Python state machines; PEFT LoRA or QLoRA; dedicated scoring service; Pytest / Ruff / mypy / Vitest; Docker Compose for development; kind with an enforcing CNI for Kubernetes; GitHub Actions / Jenkins / GHCR; structured traces, metrics and custom AgenticOps dashboard.

Each module will have its own deployable unit and genuine Dockerfile when assigned. M1 UI and gateway may use separate images under the same ownership. No Compose or Jenkins pipeline is supplied until there is a genuine workload to build. See [audit and setup actions](docs/ENVIRONMENT_AUDIT.md).

## Collaboration and evidence

Task branches and reviewed PRs only; never push directly to main. Member 2 reviews P0-M1. Both members maintain the sequential consolidated handoff. See [task tracker](AI_COORDINATION/TASK_TRACKER.md), [AI disclosure](docs/AI_USAGE_LOG.md), [contributions](docs/CONTRIBUTIONS.md), [screenshots](docs/SCREENSHOT_TRACKER.md), and [actual Phase 0 evidence](docs/evidence/phase0/member1/README.md).
