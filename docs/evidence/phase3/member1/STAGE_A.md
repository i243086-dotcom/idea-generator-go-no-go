# Phase 3 Stage A actual evidence, 2026-12-05

All artifact paths below are ignored local files; they are not redistributed in the public repository. Commands used `.venv/Scripts/python.exe` on Windows from repository root. No key value was printed.

| Check | Actual result |
|---|---|
| `git merge --no-ff origin/main` on `feat/p3-finetuning` | Merge `194f084` with Member 2 `e0444d6` and main `8bec079` parents; only `jobs/__init__.py` docstring conflict resolved. |
| `python -m pytest jobs/finetune services/scorer -q` | **50 passed**, 1 Starlette deprecation warning, 0 failed. This tests tooling and service contracts; it does not exercise a trained model. |
| `python -m scripts.export_m10_corpus .runtime/p3/m10-corpus-v1-inventory.json` | kb-v50, 1,705 cards, 1,747 chunks; GitHub 985/HN 128/Product Hunt 592. GitHub provenance reports MIT for 985; 720 other records have no license ID. Read-only SQL transaction; no KB mutation. |
| `python -m scripts.prepare_m10_candidates .runtime/p3/m10-corpus-v1-inventory.json .runtime/p3/m10-corpus-v1.json` | 70 distinct AI-assisted candidate proposals, 140 source cards and 140 source-linked evidence items. Category counts: learning 12, developer 12, testing 12, automation 12, productivity 11, knowledge 11. |
| Review worksheet | `.runtime/p3/m10-idea-review.md` has 70 proposal sections, each with two linked sources and blank human decision fields. |
| `python -m jobs.finetune.pipeline prepare .runtime/p3/m10-corpus-v1.json .runtime/p3/m10-unlabeled-cli.json` | 420 unlabeled rows; deterministic grouped splits 300 train, 60 validation, 60 test. |
| `python -m jobs.finetune.dataset .runtime/p3/m10-unlabeled-v1.json` | `ready:false`: permissions/training authorization false; labels absent; 0 human-checked held-out; 36 score-anchor cells missing. The count criterion alone passes. |
| Authenticated Gemini `models.list` using local `.env` key | Succeeded: 49 generateContent-capable resource IDs. No generation request or quota tier verification. Local discovery ledger: `.runtime/p3/gemini-discovery.sqlite3`. |
| Initial synchronized CI run [47550369592](https://github.com/i243086-dotcom/idea-generator-go-no-go/actions/runs/47550369592) at `06653a2` | 21 checks passed, `job-build (finetune)` failed exit 2 because its CLI did not accept the workflow's `--check`; required `docker-verify` failed as its correct aggregate consequence. This is a genuine packaging check defect. Follow-up implements a real offline check of dependency imports and canonical schemas; new latest-head CI must verify the correction. |

Source-rights caveat: GitHub's [license detection documentation](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository) says detection is a starting point and may be mistaken. The 140 MIT metadata records are **candidates only**; `source_permissions_confirmed` remains false pending scope and attribution review. No Hacker News/Product Hunt source enters the candidate training input. The representative profile is coordinator-supplied, not a verified person. References demonstrate existing implementations; they do not establish demand, feasibility, differentiation, or a score. The proposal text is AI-assisted and remains unapproved.

For exact local output paths and next gates, see `AI_COORDINATION/handoffs/P3-A-M1.md`. Source URLs and quotes can be inspected in the ignored local JSON. The dataset has no fabricated numerical labels or human identities.
