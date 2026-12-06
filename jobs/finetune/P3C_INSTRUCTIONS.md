# Phase3C Stage A — manual Colab handoff

**Current package is PREPARED, NOT DATASET-APPROVED. STOP at the release gate until actual data,
source rights, labels,60 real human checks and authorization are complete.** No training has run.
Do not enable paid compute or run post-training integration. These steps require no Python edits.
Do not connect a GPU while data approval is pending. You can inspect the notebook in a CPU runtime;
switch to a free GPU and execute the sequence only after obtaining the approved dataset.

## 1. Transfer Member1's existing files, without regenerating them

Member1 runs this single PowerShell command from his repository root:

```powershell
Compress-Archive -LiteralPath .runtime/p3/m10-corpus-v1.json,.runtime/p3/m10-unlabeled-v1.json,.runtime/p3/m10-idea-review.md,.runtime/p3/m10-corpus-v1-inventory.json -DestinationPath ../p3c-member1-input.zip -Force
```

This explicit allowlist excludes .env, credentials and unrelated runtime files. Transfer ZIP privately.
Member2 saves it in `C:\Users\shahe\OneDrive\Desktop\SCD Project`, then from repository root:

```powershell
Expand-Archive -LiteralPath ../p3c-member1-input.zip -DestinationPath .runtime/p3 -Force
.\.venv\Scripts\python.exe -m jobs.finetune.dataset .runtime/p3/m10-unlabeled-v1.json
.\.venv\Scripts\python.exe -m jobs.finetune.pipeline review-template .runtime/p3/m10-unlabeled-v1.json .runtime/p3/human-corrections.json
```

The dataset command should fail readiness for unlabeled inputs; that is expected. The worksheet
creates .json plus .md for held-out review. Actual source records stay outside Git. Do not transfer
the inventory publicly or treat a model's synthetic example as real KB evidence.

## 2. Resolve the real data gates

Reported existing counts:70 distinct proposals,420 UNLABELED rows,300/60/60. Not locally validated
until transfer. Reported source/training flags false; human-reviewed evaluation count0; all36
dimension/anchor cells missing. These are Member1's recorded results, not a new local measurement.

- Source rights: check actual quotes/provenance and applicable licenses/terms. A GitHub repository's
  reported MIT license does not automatically clear every third-party comment or product description.
  Approve a precise source subset or replace uncertain evidence with genuinely permitted material;
  preserve attribution/license notices. Do not flip permission flags merely to unblock training.
- Provider rights: Groq inference approval is NOT training-label approval. Current Gemini competing-
  model restriction remains unresolved. Hosted labels need an actual applicable permission record.
  References: https://console.groq.com/docs/legal/services-agreement,
  https://groq.com/terms-of-use, https://ai.google.dev/gemini-api/terms.
- Legitimate alternative: humans author canonical rubric labels themselves against cleared corpus
  evidence, recording actual review. This avoids hosted-output permission dependency. Open-weight
  local Qwen-assisted draft labels are another candidate (model card Apache2.0), but source rights,
  human checking and any course-required hosted-drafting exception still need coordinator resolution.
  No such labels were generated here; do not call an unapproved provider or fabricate a clearance.
- With permission established, reuse the existing `jobs.finetune.hosted` drafting tooling, not the
  runtime Groq service for an unauthorized training use. Exact existing CLI is in OPERATOR_GUIDE.md.

Human review: divide complete ideas between both members. Five ideas per batch =30 dimensions;
review all six together against the actual profile and quotes. At least10 held-out ideas/60 rows
must have actual named reviewer, timezone-aware review date and specific review_notes. Check cited
IDs/quotes, computed features, rubric anchor, score/confidence, reason and abstention. Review is
not a checkbox/AI verification; unchanged accepted labels still require a real record. Preserve drafts
and corrections. Human-authored labels use label_origin=human; do not hide a hosted origin.

The correction JSON maps example_id→{label,human_reviewer,reviewed_at,review_notes}. Each label
is a complete canonical DimensionScore/DimensionAbstention, not just a numeric score. For labeling
from scratch keep both draft_label and final label as actually authored; record their true origin.
Use your JSON editor/schema; neither member needs to write training code.

```powershell
.\.venv\Scripts\python.exe -m jobs.finetune.pipeline review .runtime/p3/labeled-drafts.json .runtime/p3/reviewed.json --corrections .runtime/p3/human-corrections.json
```

After actual approval, freeze `.runtime/p3/approved.json` with source_permissions_confirmed,
training_authorized and (if hosted labels) label_permissions_confirmed recording truthful decisions.
Never remove synthetic markers or verdict-tuning rows to conceal provenance. Validator requires
>=300 labeled training examples, validation,>=60 actual human-checked held-out rows, six dimensions
and genuine integer0..5 anchors, valid quoted evidence and idea-disjoint splits. Do not force scores.

```powershell
.\.venv\Scripts\python.exe -m jobs.finetune.dataset .runtime/p3/approved.json
.\.venv\Scripts\python.exe -m jobs.finetune.colab_package ../P3C-COLAB --dataset .runtime/p3/approved.json
```

Successful package status must say dataset_ready=true. If data is pending, the existing source-only
package remains usable for handoff, but cannot train. No synthetic dataset is bundled as real data.

## 3. Exact local files and upload

Package folder: `C:\Users\shahe\OneDrive\Desktop\SCD Project\P3C-COLAB`.
Files: p3c-colab-package.zip, p3c-training.ipynb, PACKAGE_SHA256.txt, DATASET_STATUS.json,
READ_ME_FIRST.md. The ZIP includes pinned source copies, rubrics, canonical schemas, required
dependencies/scripts, notebook, configuration, per-file hashes and data status. Approved data and
train/validation/test exports are available only after real release. Source-only ZIP has no labels.

1. Open https://colab.research.google.com/ in your browser. Complete account/password/OTP privately.
2. File→Upload notebook→select **P3C-COLAB\p3c-training.ipynb**. Save a private copy in Drive.
3. Runtime→Change runtime type→Python3→an available FREE GPU (T4 if offered)→Save→Connect.
   Do not buy a plan or assume a GPU allocation is guaranteed. If none available, stop and preserve files.
4. Execute each of the8 code cells separately, top-to-bottom, using its play button. **Do not Run all
   while the dataset is unapproved.** Colab may request consent to execute your uploaded notebook;
   inspect the code/source before accepting. No API key is needed in this notebook.

## 4. Cell order, progress and expected results

| Code cell | Human action | Expected actual result / stop condition |
|---|---|---|
| 1 Package/Drive | Allow Drive mount; upload p3c-colab-package.zip when chooser appears | Package integrity PASS and exact source commit; files hash-check before execution |
| 2 GPU/dependencies | Watch install output | nvidia-smi actual GPU/VRAM, CUDA true, pip check success, CUDA torch version unchanged; stop on failure |
| 3 Approved dataset | If ZIP lacks data, upload actual approved.json when prompted | Real counts/permissions/human checks and ready:true; stop on ready:false; frozen hash/splits written to Drive |
| 4 Model/tokenizer | No code changes | Actual pinned Qwen NF4 forward/inference smoke JSON, finite logits, actual memory; stop on error |
| 5 QLoRA | Run only after cells1–4 passed | Loss/logging/progress advances; validation/save each epoch, checkpoint folders and final adapter metadata |
| 6 Evaluation | Wait for both subprocesses | Actual base.json/finetuned.json on same held-out data and comparison.md; invalid responses remain failures |
| 7 Return ZIP | Allow downloads, wait for completion | COMPLETE plus Drive ZIP path/hash; download ZIP and .sha256 |
| 8 Release GPU | Run only after files saved/downloaded | runtime disconnects via runtime.unassign(); never leave idle GPU connected |

All persistent data is in **MyDrive/SCD-P3C**: run/checkpoint-*, run/adapter, loss logs, environment,
frozen approved.json, released splits, measured predictions, model smoke and return ZIP. Cache also
persists there; training/evaluation share it. Free Colab may disconnect: checkpoints are in Drive,
not just temporary /content. Checkpoint saving is each epoch; interruptions can lose unsaved work.

GPU smoke is a base-model check, not training success. Training success requires final actual
run/adapter/metadata.json and adapter_model.safetensors, not just a progress bar/model download.
No guaranteed duration/quality improvement is claimed. On OOM/import error, stop and return logs;
do not edit dataset, disable gates, buy compute or silently reduce required examples.

## 5. Resume without editing Python

Reconnect a free GPU, reopen the same notebook, and execute cells1–4 with the **same ZIP, approved
dataset and Drive folder**. Cell5 automatically picks the highest actual checkpoint-N and resumes
that same data/config. If completed adapter metadata already exists, it skips retraining. Evaluation
resumes saved predictions by ID with matching data/prompt/model fingerprints. A mismatched run
fails rather than silently mixing results. Do not run two sessions against the same run directory.
If disconnected before an epoch checkpoint exists, cell5 restarts that unfinished run from base.

## 6. Required genuine screenshots

Capture only actual outputs; exclude account email, keys and unrelated Drive contents:

- `p3c-01-gpu.png`: nvidia-smi GPU model/VRAM, torch/CUDA from cell2.
- `p3c-02-dataset-release.png`: cell3 ready:true, actual300+/validation/60+review counts and hash.
- `p3c-03-model-smoke.png`: finite forward-pass verification and actual peak GPU memory from cell4.
- `p3c-04-training.png`: actual training/validation losses and checkpoint progress from cell5.
- `p3c-05-adapter.png`: final saved adapter metadata/model revision/data checksum.
- `p3c-06-comparison.png`: actual sample counts/MAE/within-one/JSON/evidence/latency from cell6.
- `p3c-07-export.png`: COMPLETE return ZIP path and SHA256 from cell7.

No screenshot is pre-created or marked captured by this preparation task. If training fails, capture
the real failure and logs instead of a fake success. Preserve an observed non-improvement case.

## 7. Return to coordinator for Stage B

Download **p3c-training-results.zip** and **p3c-training-results.sha256** (cell7) to
`C:\Users\shahe\OneDrive\Desktop\SCD Project\idea-generator-go-no-go\.runtime\p3c\returned\`.
Save screenshots in `docs/evidence/phase3/member2/p3c-screenshots/` after privacy inspection.
The ZIP contains actual adapter/config/tokenizer/license/checksums, dataset validation/hash,
model smoke, training console/config/metadata, resolved dependencies, base/tuned predictions and
comparison. Full checkpoints remain in Drive for resume and need not be included in the ZIP.
If cell7 fails, manually download the Drive return folder and training-console.log; preserve originals.
Return screenshots, ZIP and actual error logs to the coordinator. Do not merge adapters, quantize,
deploy, start hosted comparisons or begin Phase4 without the separately authorized Stage B.
