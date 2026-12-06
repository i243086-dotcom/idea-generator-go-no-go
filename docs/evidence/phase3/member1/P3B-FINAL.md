# Phase 3B final focused verification — 6 December 2026

Tested implementation checkpoint: `fbb6ef0` on `feat/p3b-m2-takeover`.
Commands below ran against the existing checkout and preserved Compose/kind
resources. Earlier successful Phase 3 smokes were not repeated.

## Hosted scoring diagnosis and correction

- Failed deployed run `run_1f05834bd57052f94ea8695b7409f789`: M5 SQLite
  recorded one call and 5,832 estimated tokens. M13 recorded
  `provider_rejected` with unknown usage; six M10 fallback attempts logged
  `invalid_or_failed_inference` with null model/usage. This is an observed
  failure, not evidence of a scored dimension.
- A nonpersonal synthetic scorer request reproduced Groq HTTP 400 machine code
  `json_validate_failed`. A bounded shorter canonical prompt and 768-token
  completion returned valid JSON through M5. Actual provider usage on that
  request: 769 input and 332 output tokens, cost unknown. M10 initially rejected
  the output because the model omitted trusted computed features. M10 now fills
  only omitted features from the authenticated request; invented nonempty
  feature values still fail. A repeat through live M10/M5 HTTP returned
  `abstained`, model `openai/gpt-oss-20b`, three trusted feature keys and no
  numeric score. The response was synthetic and does not establish genuine
  evidence-backed scoring or model accuracy.
- M5 now records only safe upstream status/machine code, estimates reservations
  from UTF-8 size with a conservative margin, reconciles successful measured
  usage, and enforces 10 RPM/7,500 TPM/100 RPD local limits below the
  previously confirmed Groq free-tier limits. Six calls and 12,000 run tokens
  remain the per-run ceiling. Unknown usage retains its reservation.
- A new four-worker quota test exposed `database is locked` when M5 set SQLite
  WAL on every new connection. M5 now initializes WAL/schema once per store
  under a process lock. The same concurrent test passes with six unique
  reservation steps; no quota or security check was disabled.
- The automatic platform approval reviewer rejected replaying stored real-run
  content through Groq because redaction and source permission could not be
  proved for that payload. No workaround or replay was attempted. The later
  approval/clarification checks ran with hosted scoring disabled. Numeric
  evidence-backed scoring remains unverified; a human must approve a redacted
  permitted input set before that live acceptance check. No GO/NO-GO/PIVOT was
  forced.

## Actual commands and results

| Command or check | Observed result |
|---|---|
| `.venv/Scripts/python.exe -m pytest -q services/scorer/test_scorer.py tests/tools/test_groq.py` | Final combined suite 34 passed, including four-worker reservation test |
| `.venv/Scripts/python.exe -m scripts.test_local -q tests/kb/test_kb.py` | 8 passed against dedicated isolated PostgreSQL test database; prior eight setup errors absent |
| `.venv/Scripts/python.exe -m scripts.test_local -q services/profile/tests tests/integration/test_native_workflow.py tests/orchestrator/test_phase3_actions.py tests/orchestrator/test_runtime.py` | 33 passed using isolated PostgreSQL and Redis test resources |
| `.venv/Scripts/python.exe -m scripts.ci_scope lint` | All repository backend lint targets passed; command inventory in ignored `.runtime/p3b-lint.txt` |
| `.venv/Scripts/python.exe -m scripts.ci_scope types` | Strict mypy: no issues in 97 source files; inventory in ignored `.runtime/p3b-types.txt` |
| `.venv/Scripts/python.exe -m scripts.export_schemas --check` and `pytest -q tests/schemas` | Export current; 33 schema tests passed |
| `.venv/Scripts/python.exe -m scripts.check_foundation --local-requirements` | 0 failures; originals locally accessible and excluded from Git |
| `.venv/Scripts/python.exe -m scripts.check_manifests` | 96 rendered Kubernetes resources passed |
| UI `npm run generate:types`, `npm run typecheck`, `npm test` using local Node 24.23.0 | Generated types current; TypeScript passed; 12 Vitest tests passed |
| UI `npm run lint`, `npm run build` | ESLint passed; Vite production bundle built (33 modules transformed) |
| `docker compose build scorer tools` and `docker compose up -d --no-deps scorer tools` | Both affected non-root images built and started; final tools/scorer/KB containers reported running and healthy |
| `kind load docker-image idea-tools:p3b-fix2 idea-scorer:p3b-fix --name idea-p1`, `kubectl set image`, `kubectl rollout status` | Both in-place deployments rolled out; tools/scorer 1/1 Ready, pods Running. Existing NetworkPolicies retained. No PVC or database reset. |

The previous KB fixture failure was an environment setup issue: default pytest
had no `TEST_DATABASE_URL`. The guarded `scripts.test_local` runner supplied the
dedicated disposable database, after which all eight tests passed. This did
not weaken or skip their assertions.

## Focused live application paths

`python -m scripts.verify_phase3b` used a disposable account against the real
Compose gateway with hosted scoring temporarily disabled:

- Positive search approval: `approved=true`, one-card cap, fetched 0, ingested
  0; second approval returned HTTP 409. A persistent M13 decision trace has
  `approval=true`.
- Clarification: version 2 completed for the same idea ID; validation evidence
  changed from 0 to 1 item. M11 returned `INSUFFICIENT_EVIDENCE` on both
  versions, as scoring remained unavailable for this privacy-safe check.
- Actual UI approval click separately returned `Fetched 0; added or updated
  0.`. An Edge browser session captured Discover, M11 verdict, citation
  challenge, and applied version 2/history comparison. See `screenshots/`.
- KB `/stats` before and after these paths: `kb-v50`, 1,705 unique cards and
  1,747 chunks. No ingestion or corpus replacement occurred.

The positive path verifies consent, bound and replay behavior with zero new
cards; it does not demonstrate a successful new-card ingest or spend. The
clarification changed retrieved evidence, while the verdict remained honestly
insufficient. Full numeric scoring and a trained model remain outside this
verification.

Latest tested implementation GitHub evidence: `pr21-ci.md` (26 successful
checks and 340 passed backend cases at `1ddeefb`).
