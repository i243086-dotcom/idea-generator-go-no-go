# M10t: corpus to QLoRA adapter and measured comparison

This is executable tooling, not evidence of a trained model. Run commands from repository root.
Use Python 3.12 application `.venv/Scripts/python.exe` on Windows (shown as `python` below).
GPU libraries belong in Colab/an isolated training environment, not the application venv.
Qwen/Qwen2.5-1.5B-Instruct is pinned to `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`;
the official model card identifies Apache-2.0. Source-data and provider permissions remain separate.

## Member 1: portable genuine input

Export one JSON document matching [Corpus.json](schemas/Corpus.json):

- `format_version: m10-corpus-v1`, actual `corpus_version`, `source_permissions_confirmed`.
- `synthetic_test_only: false` only for actual permitted corpus data.
- `cards`: canonical `IdeaCard` objects, including actual full text, attribution and unknown dates as null.
- `evidence`: canonical `EvidenceItem` objects. Each quote must occur verbatim in its card;
  card/source/URL must match. Preserve chunk IDs and independence metadata.
- `ideas`: actual proposed idea_id/idea_text, canonical pseudonymous StudentProfile and selected
  relevant evidence_ids. Do not automatically equate a competitor card with a new student idea.
- `verdict_tuning_idea_ids`: separate verdict-tuning ideas, rejected from scorer data.

Do not send private profiles or credentials to hosted APIs. Identity fields are removed from model
prompts. Public evidence can still contain personal information; inspect permitted inputs before export.
Member 1 owns corpus extraction; this pipeline imports a portable file and never writes to M6.

```text
python -m jobs.finetune.pipeline prepare .runtime/corpus.json .runtime/unlabeled.json
python -m jobs.finetune.dataset .runtime/unlabeled.json
```

Preparation creates six **unlabeled** dimension records per idea, never guessed scores. Grouped
deterministic 5:1:1 train/validation/test assignment uses normalized idea content before labeling;
renamed identical content is deduplicated. Plan at least 70 distinct supported ideas (~420 rows),
then check actual counts; missing score-anchor coverage must be obtained honestly, never forced.
Hash-based ordering can change assignment if ideas are added: freeze a dataset before experiments.
The validator checks actual split leakage again on every load. Inventory hashes detect changes
relative to the imported corpus; they cannot independently establish provenance or usage rights.

## Member 1: Gemini discovery and label drafting

**Training-label use remains disabled pending actual applicable permission.** The human explicitly
confirmed it is unconfirmed. Implemented scripts do not establish provider clearance. Do not put
`permitted: true` in a permission record until the coordinator/provider resolves the intended use.
Discovery alone is safe to test with the existing locally configured key; it establishes visibility,
not free-tier entitlement. No key needs to be shared with Member 2.

Use a PowerShell session where `GEMINI_API_KEY` is already securely configured. The script never
loads or prints the full `.env`, sends secrets in URLs, or logs provider error bodies.

```text
python -m jobs.finetune.hosted discover
```

Choose the **exact returned `models/...` resource**, confirm its free entitlement/quota in the
account dashboard, and document the permission reference. Permission JSON fields are
`permitted`, `purpose: training_labels`, `approved_by`, `terms_reference`.

```text
python -m jobs.finetune.hosted label --dataset .runtime/unlabeled.json --output .runtime/drafts.json --permission .runtime/provider-permission.json --model models/ACTUAL_DISCOVERED_ID --max-requests 10
```

Defaults reflect human-reported 15 RPM / 250000 TPM / 500 RPD, not authenticated verified quotas.
`Gemini(...)` accepts narrower account limits; local SQLite records all reserved attempts including
retries and failures, across restarts. The ledger is shared by labeling/evaluation. It cannot account
for other machines/tools using the same account: reduce limits and coordinate with Member 1.
Minute caps wait in bounded five-second intervals; daily caps stop and preserve progress. Resume
after the real reset. A single request larger than the token allowance is rejected. Do not evade quota.
Batch output records remaining unlabeled rows. Cache keys bind exact prompt/rubric/model; SQLite
stores raw outputs (including invalid ones), actual token metadata, retries and measured latency.
Only use cached provider outputs where applicable terms permit. Cost remains unknown/null without
actual billing evidence. No automatic switch to paid models or guessed display-name identifiers.

## Human review and release

Inspect idea, profile, full quoted evidence, computed-feature definitions and rubric for each label.
At least 60 test examples must be genuinely checked by a named human; AI review is not hand checking.
Prepare a correction JSON object keyed by actual example_id. Each value has exactly `label`
(complete canonical DimensionScore/DimensionAbstention), `human_reviewer`, timezone-aware
`reviewed_at`, and substantive `review_notes`. Preserve the original draft even when unchanged.

Generate a held-out review worksheet and correction template with:
`python -m jobs.finetune.pipeline review-template .runtime/drafts.json .runtime/human-corrections.json`.
Blank human fields are intentional and do not count as review. Fill them only after actual inspection.

```text
python -m jobs.finetune.pipeline review .runtime/drafts.json .runtime/reviewed.json --corrections .runtime/human-corrections.json
```

Set `training_authorized` only after actual coordinator authorization, and
`label_permissions_confirmed` only after the hosted-label permission decision. These are auditable
human attestations, not automatically verified legal/human decisions. For human-authored labels,
record actual review and label_origin `human`; never replace a hosted origin to hide its provenance.

```text
python -m jobs.finetune.dataset .runtime/approved.json
python -m jobs.finetune.pipeline export .runtime/approved.json .runtime/released
```

The release gate rejects synthetic/unlabeled/verdict-tuning rows, missing permissions, <300 train,
empty validation, <60 human-reviewed test, missing six-dimension integer 0..5 anchor coverage,
unknown evidence/quote hashes, duplicate idea/dimension examples and split leakage. Approximately
60 validation rows are recommended. Do not manufacture a missing anchor to satisfy a counter.
Actual computed features are supplied by M9/M6/M7; defaults are empty, not invented measurements.
Review them before labeling; model outputs must preserve supplied features.

## Member 2: free Colab and training

Open [colab.ipynb](colab.ipynb) in https://colab.research.google.com → File → Upload notebook.
Sign in; Runtime → Change runtime type → available **free** GPU; connect. Availability is not guaranteed.
Set the reviewed implementation commit and actual dataset SHA256, then Run all in order. Mount
Drive interactively and upload approved.json when prompted. No key is embedded or needed for training.
Notebook cells check GPU/storage/packages, preserve CUDA torch, verify the data gate, test the
chat template, execute QLoRA, save actual loss/memory/checkpoints, compare models and export.
Capture actual GPU/versions, release gate, losses and comparison screenshots; no screenshots supplied
here represent a GPU run. Stop if pip check/imports/NF4/forward pass fail; report actual errors.

Equivalent commands in an isolated supported CUDA environment:

```text
python -m pip install -r jobs/finetune/requirements-training.txt
python -m pip check
python -m jobs.finetune.train .runtime/approved.json /persistent/run --max-length 2048 --epochs 2
python -m jobs.finetune.train .runtime/approved.json /persistent/run --resume /persistent/run/checkpoint-ACTUAL_STEP
```

PyTorch must already be CUDA-enabled (Docker base pins 2.6.0; Colab preserves its working version).
Pinned libraries are implementation candidates; GPU compatibility has not been executed here.
Training uses HF Transformers Trainer plus PEFT (no unnecessary second training framework), NF4
double quantization/FP16, rank16/alpha32/dropout0.05, microbatch1/accumulation8, LR2e-4, epoch
validation/save, best-checkpoint reload, seed42. Assistant-only loss and padding masks are explicit.
Oversized examples fail without truncating evidence or targets. Shorten context with genuine selected
evidence or increase measured sequence capacity; never silently discard rows. Resume is restricted
to the same output/data/config. Actual test split is never used for training or checkpoint selection.
Check available memory; the local AMD laptop is not a training target.

## Comparison and failures

```text
python -m jobs.finetune.evaluate .runtime/approved.json .runtime/base.json --mode base
python -m jobs.finetune.evaluate .runtime/approved.json .runtime/finetuned.json --mode finetuned --adapter /persistent/run/adapter
python -m jobs.finetune.evaluate .runtime/approved.json .runtime/hosted.json --mode hosted --permission .runtime/evaluation-permission.json --model models/ACTUAL_DISCOVERED_ID
python -m jobs.finetune.evaluate .runtime/approved.json .runtime/comparison.json --mode report --predictions .runtime/base.json .runtime/finetuned.json .runtime/hosted.json
```

Hosted evaluation permission uses purpose `evaluation`; it is a separate permitted-use decision.
It shares quota accounting with drafts. Run base/adapter on Colab, hosted on Member 1's laptop,
then transfer actual prediction JSON files; exact dataset hashes must match. Raw invalid outputs,
failures and latency remain recorded. Interrupted output resumes by example ID. A quota-stop row
is a recorded failure, not success; use a fresh output filename for a new full authorized experiment.
MAE is explicitly conditional on valid numeric predictions, with numeric-failure counts alongside;
within-one rate includes every numeric target, invalid predictions count as misses. JSON/evidence/
canonical rates use all examples. Legitimate abstention targets have separate agreement counts.
Token/cost metrics remain null if unavailable. No invented free-tier cost. The generated Markdown
table lists observed numeric non-improvement cases; inspect their actual rubric/evidence to explain.

## Artifacts and CPU serving

```text
python -m jobs.finetune.artifacts manifest /persistent/run/adapter
python -m jobs.finetune.artifacts verify /persistent/run/adapter
python -m jobs.finetune.artifacts merge /persistent/run/adapter --output /persistent/run/merged
python -m jobs.finetune.artifacts gguf /persistent/run/merged --output /persistent/run/cpu --llama-dir /path/to/clean/llama.cpp --llama-revision ACTUAL_REVIEWED_40_CHARACTER_COMMIT
```

Build llama.cpp per its official instructions and install that checkout's converter requirements.
The exporter checks its exact clean revision, converts merged HF to F16 GGUF, quantizes Q4_K_M,
copies license and emits checksums. Adapter merge compares actual forward logits at stated FP16
tolerance; this is not semantic quality verification. Quantized CPU output/latency still require
real scoring tests. Preserve original adapter, pinned base revision, tokenizer, run metadata,
resolved dependencies, measured evaluation/logs and license. A checksums manifest detects tampering,
not a malicious producer. ZIP genuine outputs outside Git; transfer through approved storage and
verify SHA256 at destination. Never commit weights/checkpoints/private datasets.

M10 deployment is documented in [services/scorer/README.md](../../services/scorer/README.md).

## Container and checks

```text
docker build -f jobs/finetune/Dockerfile -t scd-m10t:REVIEWED_COMMIT .
docker run --rm --gpus all -v APPROVED_DATA_DIR:/data:ro -v PERSISTENT_OUTPUT:/output scd-m10t:REVIEWED_COMMIT /data/approved.json /output/run
python -m pytest services/scorer jobs/finetune -q
python -m ruff check services/scorer jobs/finetune
python -m scripts.ci_scope types
python -m scripts.export_schemas --check
python -m scripts.check_foundation
```

Module-owned offline Job template is under templates/. It requires an explicitly approved GPU
infrastructure/network environment for model download; it grants no application internet bypass.
Central CI/Compose/Kubernetes and Member 1 application code are untouched. Full Phase 3 acceptance
requires genuine training, comparison, permitted M5 fallback and integrated deployment after review.

Official references: [Qwen](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct),
[Transformers 4.49 Trainer](https://huggingface.co/docs/transformers/v4.49.0/en/main_classes/trainer),
[PEFT quantization](https://huggingface.co/docs/peft/developer_guides/quantization),
[Gemini REST models](https://ai.google.dev/api/models),
[Gemini REST generation](https://ai.google.dev/api/generate-content),
[Gemini terms](https://ai.google.dev/gemini-api/terms).
