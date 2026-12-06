# Phase3C Member 2 — Stage A handoff

6 December 2026, Shaheer Shoaib 24i-3064, AI-assisted preparation. Branch
`feat/p3c-colab-preparation`, based on main `39efd0d` (approved PR21 merge). Linked issue22.

## Completed preparation

`jobs/finetune/colab_package.py` reuses the merged training pipeline, schemas, rubrics,
dependency pins, public-base preflight, evaluator and adapter manifest verifier. It produces a
credential-free ZIP, standalone notebook, SHA256 sidecar and explicit data readiness record.
Eight code cells: Drive/package integrity; actual GPU/dependencies; dataset gate/freeze/export;
pinned model smoke; train/resume; base/tuned held-out comparison; return archive; GPU release.
Checkpoints/logs/cache/frozen inputs/results persist in MyDrive/SCD-P3C. No training code is copied
into a new implementation. No application/shared schema/CI/deployment files changed.

Full instructions: `jobs/finetune/P3C_INSTRUCTIONS.md`. Local package destination:
`C:\Users\shahe\OneDrive\Desktop\SCD Project\P3C-COLAB`.
After the final preparation commit, rebuild with `python -m jobs.finetune.colab_package ../P3C-COLAB`.
It can build the source-only handoff using stdlib alone; supplied dataset validation uses the
project environment. After genuine release use `--dataset .runtime/p3/approved.json` instead.

## Dataset status and exact missing work

No `.runtime/p3/` genuine corpus/dataset files were found on this laptop. No new labels, source
clearances or human reviews were produced. Member1's existing evidence reports kb-v50,70 candidate
proposals,420 UNLABELED rows (300/60/60),permission flags false,0 human-reviewed held-out labels,
36 missing score-anchor cells. These are reported upstream counts, not local revalidation.
Current package correctly records `dataset_ready:false`, no approved.json and no fabricated splits.

Shortest legitimate path: Member1 sends the four explicitly allowlisted files using the single
Compress-Archive command in the guide; extract to this repo's ignored `.runtime/p3/`; inspect actual
source scope/attribution and proposal quality; obtain permitted labels and genuine anchor coverage;
review at least60 held-out examples with actual named/time-stamped records; document source,
label and training approvals; validate/freeze approved.json; rebuild the package with that input.
Existing review-template generates a blank human correction worksheet once actual files arrive.
Humans can author rubric labels against cleared sources if hosted-label permission is unavailable;
do not silently waive any course-required drafting method. Gemini remains unconfirmed; Groq live
inference authorization is not training-label authorization. Model Apache2.0 does not clear source
rights. See guide for source/provider references and accurate origin recording.

## Actual verification and limitations

See `docs/evidence/phase3/member2/P3C-PREPARATION.md`. Ruff passed. Two dependency-free new package
regression functions executed successfully under available Python3.14.6, plus Python3.12 grammar
parsing of both new sources/all8 notebook code cells. Foundation:0 failures. Initial multi-command
escalation timed out twice; ordinary `.venv` invocation could not access Python312. Subsequent
narrowly scoped escalated commands succeeded: Python3.12 pytest **29 passed,0 failed,0 skipped**
(3 new package tests +26 existing dataset/pipeline/preflight tests; one Starlette deprecation
warning); mypy **no issues in2 source files**. No environment security settings changed.
No GPU availability/dependency-install/model-loading/training/evaluation/adapter is asserted.
No repeated previous-phase audit/image builds. Remote publication/CI must be verified separately.

## Manual execution and return

Follow READ_ME_FIRST.md in the local package. Until dataset approval: inspect files only, no GPU.
After approval: upload standalone notebook in Colab, select available free GPU, run8 code cells
individually in order. Upload ZIP at cell1; approved.json at cell3 only if not bundled. Stop on any
failed check; never edit code or bypass gates. Capture the7 named genuine screenshots in the guide.
Download p3c-training-results.zip and .sha256 to `.runtime/p3c/returned/`; screenshots go to the
member2 p3c-screenshots evidence directory after privacy review. Resume same ZIP/data/Drive folder;
cell5 picks the latest real Trainer checkpoint. Release GPU after saving outputs.

Stage A preparation complete; dataset release BLOCKED on actual inputs, permissions, labels and
human reviews. Stop here. Stage B requires returned real artifacts and separate coordinator approval.
