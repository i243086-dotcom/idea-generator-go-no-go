# Phase 2 Member 1 evidence index

All counts below are observed, not targets. This directory contains sanitized result summaries,
derived identifiers and actual browser captures. Raw official API snapshots, source excerpts,
credentials, model weights and the unverified human worksheet remain ignored in `.runtime/`.

| Evidence | Actual scope |
|---|---|
| `COLLECTION.md`, `corpus-inventory.json`, `repeat-metadata-results.json`, `corpus-version-transition.json` | Genuine 3-source kb-v50 Compose corpus, 1,705 cards/1,747 chunks; 42-batch idempotent repeat. |
| `direct-ingestion-job.json` | Independent non-root Docker ingestion into a disposable DB: 100 genuine HN cards/135 chunks/384-dimensional embeddings and unchanged replay. |
| `retrieval-quality-investigation.json`, `final-review-integrity.json` | Actual source/date/ranking/latency diagnostics and integrity of Member 2's **AI-only** ZIP; no human qrels or quality baseline. |
| `evaluator-release-blocked.json` | Actual Member 2 release CLI exited 2 with `quality_gate=invalid` on its AI-only preparation dataset; no passing quality report was emitted. |
| `PROVISIONAL_RETRIEVAL_EVALUATION.md`, `provisional-ai-retrieval-evaluation.json`, `provisional-ai-reference-v1.json` | Actual four-mode kb-v50 results scored with two-pass AI judgments; comparison table, per-query metrics, latency and an **unapproved** observed reference. Human release gate stays separate. |
| `github-checks-0c1b5a7.json` | Actual provisional evaluator implementation head: 21/21 GitHub checks SUCCESS and downloaded JUnit 270 tests with zero failures/errors/skips. |
| `compose-integration-final.json`, `kube-integration-final.json` | Actual authenticated end-to-end M3/M6/M11/M13 workflow, citations, SSE, ownership, replay and restart on separate corpus instances. |
| `compose-analyst-v2.json`, `kube-analyst-v2.json` | Actual authenticated focused rollout: eight niches, launch counts all unknown, eight insufficient-data classifications. |
| `kube-networkpolicy.json`, `reproduce_networkpolicy.py` | Actual eight positive/negative Calico probes, including only M5 outside egress and restricted KB DB role. |
| `kube-resource-summary.json` | Actual 12-Ready-pod cgroup snapshot, requests/limits; not a load benchmark or a post-rollout measurement. |
| `runtime-current.json` | Post-rollout snapshot of 12 healthy Compose containers, 12 Ready kind project pods and three unsuspended scout CronJobs. |
| `verification-current.json` | Focused checks after the provenance correction, with prior-head full regression clearly separated from latest-head CI still pending. |
| `docker-builds-ca3a54b.json`, `github-checks-73d28a7.json`, `github-checks-7dad374.json`, `backend-tests.xml`, `ui-tests.txt` | Historical image build inventory plus actual head7dad CI 21/21 and 270-test JUnit; older head73d check file is labeled historical. |
| `screenshots/actual-retrieval-desktop.png`, `screenshots/actual-retrieval-mobile.png` | Real updated Compose browser workflow with source-record date label; no intercepted requests or fabricated result. |

The historical `compose-integration.json`, original `repeat-ingestion-results.json`, and startup
files are preserved as their original checkpoints.
Scope and commit are explicit in filenames or corresponding handoff; do not treat them as
latest-head measurements. `AI_COORDINATION/handoffs/P2-M1.md` gives the final status and limitations.

## Reproduction command ledger (selected exact commands)

From the repository root, with ignored `.env`, isolated Python 3.12 venv, running Docker Desktop and
existing `kind-idea-p1` context:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/analyst/test_analyst.py -q
.\.venv\Scripts\python.exe -m ruff check services/analyst tests/analyst
.\.venv\Scripts\python.exe -m mypy services/analyst
npm.cmd --prefix services/ui run test -- --run
npm.cmd --prefix services/ui run lint
npm.cmd --prefix services/ui run typecheck
npm.cmd --prefix services/ui run build
docker build --tag idea-analyst:69725ea --file services/analyst/Dockerfile .
docker build --tag idea-ui:69725ea --file services/ui/Dockerfile .
kubectl --context kind-idea-p1 -n idea-validator rollout status deployment/analyst --timeout=180s
kubectl --context kind-idea-p1 -n idea-validator rollout status deployment/ui --timeout=180s
.\.venv\Scripts\python.exe docs/evidence/phase2/member1/reproduce_networkpolicy.py
node services/ui/scripts/smoke-phase2.mjs
```

Full corpus re-acquisition is intentionally **not** rerun to reproduce this evidence: official data
and rate limits change over time. The preserved raw snapshots and fixed derived inventory support
repeat checks without inflating counts. `docs/P2_DATA_RAG.md` documents source permissions and setup.
