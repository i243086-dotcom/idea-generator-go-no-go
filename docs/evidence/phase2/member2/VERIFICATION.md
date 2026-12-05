# P2-M2 verification

2026-12-05; local Windows; Python 3.12.10 through supported escalated invocation of `.venv\Scripts\python.exe`. Base main e1f392a; implementation 3d97b5f542c5c6ae9e2dbde11f6073c9b10ee7a0. No corpus retrieval evaluation performed. All added unit data is synthetic.

| Actual command | Actual result |
|---|---|
| `python -m pytest eval/retrieval -q` | 16 passed in 0.60s, no skipped/failed |
| `python -m pytest -q` | 186 passed, 14 skipped, 1 framework deprecation warning in 25.48s; DB/cache/native integration dependencies not configured locally |
| `python -m ruff check eval` | All checks passed |
| `python -m mypy eval` | Success, no issues in 5 source files, including synthetic tests |
| `python -m scripts.export_schemas --check` | JSON schema exports current |
| `python scripts/check_foundation.py` | 0 failures |
| `git diff --check` | PASS |

The CLI regression test runs the actual argument parser/main with a test-only adapter and files; verifies regression exit 1, invalid input exit 2 and invalidation of stale output. Other tests check exact graded metrics, empty retrieval, missing relevant hits, duplicates, no-positive nulls, invalid judgments/evidence/card links, date order, filter propagation, four modes, response corpus mismatch, deterministic timing/report and baseline context mismatch. Synthetic perfect or failed results are not evidence of real retrieval quality.

No system tool/dependency installation performed during P2-M2. Initial `mypy eval` reported test annotation errors; added annotations/casts and reran clean. Production-only mypy also passed before publication (see command output if retained in conversation). No lint exclusions, disabled rules, test deletions, hidden skip conversions or changed expected metric values.

Human query status: 20 blank authoring slots, zero real queries/judgments. No approved quality floor set; genuine corpus IDs and search adapter pending Member 1 integration. No application, deployment or CI files modified.
