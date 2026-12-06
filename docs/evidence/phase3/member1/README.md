# Phase 3 evidence index

- `compose-http-smoke.json`: real local Compose HTTP flow on 6 December 2026. The script creates a random test account, saves a profile, calls Discover, completes Validate through M11, checks history and unauthorized access, replays SSE, and challenges one actual evidence quote. No credentials or private student profile are printed.
- `targeted-pytest.txt`, `ci-scope-lint.txt`, `ci-scope-types.txt`: actual local command outputs, including skipped/error limitations where present.
- `ci-latest.md`: 26/26 successful GitHub checks at tested implementation commit `1152249`.
- `kubernetes-http-smoke.json` and `kubernetes-verification.md`: real port-forward workflow and positive/negative NetworkPolicy observations in the preserved kind cluster.
- `scripts/smoke_phase3.py`: reproduction command is `.\.venv\Scripts\python.exe scripts/smoke_phase3.py` after `docker compose up -d`. It creates a new disposable test user per run.

## Screenshots to capture before submission

Open `http://127.0.0.1:8080` in a browser, register a disposable account, save a profile, and capture a real Discover result in `docs/evidence/screenshots/phase3-discover.png` with caption “Actual evidence-linked Discover response; zero proposals are shown if the corpus has no supported gap.” Validate a genuine idea and capture the returned M11 card, missing evidence, citation links and run progress as `phase3-validate.png`. Open History, select a completed run and challenge a displayed citation; capture `phase3-history-challenge.png` with caption “Actual persisted run history and M12 citation check.” Do not show passwords, access tokens or `.env` values. Save only screenshots actually taken.

For the Kubernetes Phase 3 screenshot, first load the reviewed images into the existing kind node, apply `k8s/base`, wait for new deployments and verify NetworkPolicy. Only then capture `phase3-kubernetes.png`; the existing Phase 2 pod screenshot does not satisfy this requirement.
