# Retrieval dataset preparation evidence

5 December 2026. Base main 1052e2e (verified PR #13 merge). Remote contract inspection only: feat/p2-data-rag at 6e49a2c. No changes to that branch. Actual commands used local Python 3.12 via `.venv\Scripts\python.exe` in the project clone with supported escalation.

| Command | Actual result |
|---|---|
| `python -m eval.retrieval.drafts` | Validated 20 AI drafts, zero human approvals; no corpus judgments/metrics |
| `python -m pytest eval/retrieval -q` | 22 passed in 0.66s; zero failed/skipped |
| `python -m ruff check eval --fix` followed by formatting | All checks passed; formatting of new draft module only |
| `python -m mypy eval` | Success: no issues in 7 source files |
| `python -m scripts.export_schemas --check` | Exports current; no canonical schema changes |
| `python scripts/check_foundation.py` | 0 failures |
| `git diff --check` | PASS |

Dataset preparation tests cover exact category counts and 20 records, no fabricated IDs/reviewers/corpus versions, rejection by final verified evaluator, duplicate IDs, missing coverage, false approval, invented relevant ID, and absent date-window bound. The 16 existing evaluator cases remain passing. No test is represented as real retrieval quality or latency.

Actual retrieval across four modes, genuine candidate pooling/inspection, human relevance verification, real corpus-bound dataset evaluation and measured baseline: NOT RUN; no genuine corpus/inventory or functioning KB was present in the merged baseline or inspected early remote implementation. Intent and relevance guidance are prospective, not judgments. No installs or application data modifications occurred. Human review and corpus work remain pending as described in eval/retrieval/DATASET_PREPARATION.md.
