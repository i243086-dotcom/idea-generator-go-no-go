# Idea Generator with Go / No-Go

CS4032, FAST NUCES. Syed Ayaan Haider (24i-3086), Member 1; Shaheer Shoaib (24i-3064),
Member 2. Deadline: 6 December 2026, Asia/Karachi; confirm the GCR submission cutoff.

Phase 1 was accepted and PR #10 merged. This Phase 2 branch implements real three-source data
collection and hybrid retrieval, preserving the Phase 1 authentication, profile, validation,
deterministic verdict, SSE and trace workflow. Phase 2 PR #16 is ready for Member 2's technical review;
it must not be merged as an accepted Phase 2 release because the final
20-query human-authored and verified relevance benchmark and baseline are pending. Phase 3 scoring
and fine-tuning have not begun. The active status is in [P2-M1 handoff](AI_COORDINATION/handoffs/P2-M1.md).

## Current architecture

Independent services: UI, gateway M1, profile M2, orchestrator M3, scouts M4, external tool layer M5,
knowledge base M6, niche analyst M7, verdict engine M11 and AgenticOps M13. M6i is a separate offline
ingestion Job. PostgreSQL17 with pgvector stores authoritative application/KB data in separate schemas;
Redis stores TTL caches. M5 alone reaches official external APIs at runtime. Kubernetes Calico enforces
default-deny plus explicit internal and M5 outside paths. [Architecture](AI_COORDINATION/ARCHITECTURE.md),
[canonical contracts](schemas/CONTRACTS.md), [retrieval contract](schemas/P2_RETRIEVAL.md).

## Reproduce the local development environment

Use Python 3.12, Node 24 LTS, Docker Desktop Linux engine and the ignored local `.env`. The helper
adds missing project secrets without overwriting existing values:

```powershell
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
.venv/Scripts/python.exe scripts/init_dev_env.py
.venv/Scripts/python.exe scripts/init_p2_env.py
```

Product Hunt collection additionally needs a free authorized developer token in the **ignored**
`PRODUCTHUNT_TOKEN` variable. Never paste it into Git/logs. Model revisions and hashes are pinned in
`config/rag-models.json`; runtime images bundle the two small ONNX models and do not download weights
while serving. [Phase 2 operations](docs/P2_DATA_RAG.md) has source permissions, safe additive migration,
image build, bounded acquisition, snapshots, Compose and kind steps. Preserve existing volumes and PVCs.

The current tested Compose project is `idea-p1-m1`. Open `http://127.0.0.1:8080`; the UI calls only the
same-origin gateway proxy. Register, save and update a profile, enter an idea and Validate. M3 retrieves
actual source citations. M11 currently returns **INSUFFICIENT_EVIDENCE** with six explicit scoring
abstentions because scoring agents belong to Phase 3; it never invents numerical scores.

## Verification

Tested head `7dad374` had all 21 GitHub checks successful and 270 backend tests
passed; any later handoff-only commit status belongs in the [handoff](AI_COORDINATION/handoffs/P2-M1.md). Focused M7
correction: six analyst tests, 12 UI tests, lint/types/build and real Compose/kind rollout passed.
See [CI guide](docs/CI.md), [Phase 2 evidence](docs/evidence/phase2/member1/README.md) and the genuine
[screenshots](docs/evidence/phase2/member1/screenshots/). The eight protected-main checks and one human
approval remain mandatory. No agent self-approval or direct push to main is permitted.

The synthetic retrieval fixture tests CI plumbing and actual model execution, **not** full-corpus
quality. The 20 current queries are AI drafts; Member 2's second review ZIP contains proposed grades
but zero human-verified judgments. An explicitly [AI-assisted provisional comparison](docs/evidence/phase2/member1/PROVISIONAL_RETRIEVAL_EVALUATION.md)
now reports actual four-mode pooled metrics/latency from the frozen kb-v50 result lists. Human query
authorship, relevance review and an approved release baseline remain required.

Read [AGENTS.md](AGENTS.md), [requirements access](docs/requirements/README.md),
[task register](AI_COORDINATION/tasks/README.md), [requirements tracker](AI_COORDINATION/REQUIREMENTS_TRACKER.md)
and [AI-use log](docs/AI_USAGE_LOG.md). The original university documents are local and ignored because
public redistribution is not authorized.
