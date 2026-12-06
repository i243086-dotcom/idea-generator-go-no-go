# Phase 3C — experimental abstention pilot (Member 1)

Date: 6 December 2026. Syed Ayaan Haider (24i-3086). Related PR #23.

## Scope and release boundary
The original numeric-scoring dataset was not approved. This bounded pilot has 420 AI-derived, rule-labelled no-evidence examples across 70 proposals (300 train, 60 validation, 60 test, separated by idea). No third-party quotes or descriptions are used as evidence, and zero human-reviewed examples or numerical targets are claimed. The original source-rights and training-approval gates remain unresolved. `production_release_ready` remains false. The adapter must not be deployed as a production scorer. A hosted-model comparison and human-reviewed numerical evaluation are not completed. Empty citation lists are expected; their validity does not establish accuracy for real evidence citations.

## Actual settings and training
Pinned Qwen/Qwen2.5-1.5B-Instruct revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`. Tesla T4, CUDA 13.0, PyTorch 2.14.1+cu130, bitsandbytes 0.50.2. NF4 double quantization; FP32 computation and model preparation; LoRA rank 16, alpha 32, dropout 0.05; microbatch 1, gradient accumulation 8, one epoch, max length 2048, learning rate 0.0001, seed 42, gradient clipping 1.0, finite-value guard. 37 optimizer steps, runtime 922.1946 s, average train loss 0.3392376616, validation loss 0.001550954, peak allocated GPU memory 3430151680 bytes. All recorded losses and gradients finite. Initial FP16 run failed with NaN gradients/validation loss; no successful result is claimed for it.

## Corrected held-out comparison
| Metric | Base | Fine-tuned |
|---|---:|---:|
| Test cases | 60 | 60 |
| Strict JSON | 14/60 (23.33%) | 60/60 (100%) |
| Canonical output | 0/60 | 60/60 |
| Valid evidence IDs | 0/60 | 60/60 |
| Correct abstention | 0/60 | 60/60 |
| Mean latency | 9.727 s | 8.571 s |
| MAE / within-one | N/A | N/A |

First inference attempt produced repeated exclamation marks for all outputs (see failed-inference directory). The inference path was corrected by preparing both quantized models with PEFT's k-bit preparation before generation, with the same strict validation criteria. Corrected predictions were generated on the same 60 test IDs. The fine-tuned model exactly matches all 60 deterministic pilot targets. This is narrow abstention behavior, not general scoring quality. A case where fine-tuning fails to help on numeric scoring was not evaluated; the first inference failure affected both models and is separately retained as debugging evidence. Local dollar cost was not measured. Sliding-window/eager warning remained; this is not a claim of production performance.

## Worked example
`m10_candidate_004:demand_pain`: the base output is Markdown-fenced JSON assigning score 5, confidence 1 and no evidence; strict validation fails and the score is unsupported. Fine-tuned output correctly abstains with null score/confidence and identifies missing independent observations of user pain and workaround cost. See raw predictions.

## Reproduction and artifact handling
Extract `pilot-source-corrected.zip` into a separate directory. Its source snapshot preserves the original package and substitutes the actual corrected script. Use a CUDA-capable environment with the recorded versions in `resolved-requirements.txt`; set `USE_TF=0`, `USE_FLAX=0`, `USE_TORCH=1` before importing Transformers. The Colab runtime used Python 3.13; this is distinct from the application runtime. From the extracted package root, use `python pilot.py check WORK`, `python pilot.py train WORK`, `python pilot.py base WORK`, `python pilot.py finetuned WORK` with a new output directory. To reproduce inference from the actual saved adapter, extract the original results bundle's `experimental-adapter` directory into `WORK/run/adapter` instead of retraining. No hosted calls are needed. The package was syntax-checked, not rerun on GPU during this offline audit. Keep this experiment outside the production M10 model manifest.

Final ZIP SHA256: `70bff890e1a23358425929a3aad03d97de829beeb41f86d29b5febe02e169c34`
Dataset SHA256: `63637f4f115a4e8de4f9c80748cfe5fea9e625c1e8a01356b0b3b49cb21dbb85`
Adapter SHA256: `db5a4a34b8483b3f145847c770e1036ef05d4b22297d223b354493863456074e`

The full 71,959,812-byte results ZIP and checksum are retained separately on the operator laptop; the weights are not committed into normal Git history. A separately approved release asset is still needed for remote adapter distribution. The checked-in evidence contains metadata, both sets of predictions, metrics, dependency versions, logs, and a source snapshot with the pilot dataset.

## Offline evidence audit
ZIP CRC, both uploaded ZIP hashes, dataset and adapter hashes, group separation, split counts, finite logged losses/gradients, all 120 corrected prediction IDs, aggregate metrics from recorded flags, raw JSON validity, and all 60 tuned target matches were checked using Python. No new GPU or application tests were executed during packaging.

## Screenshots
Member 1 supplies the six captured Colab outputs separately under `screenshots/`: GPU, dataset validation, successful training, inference diagnostic, corrected comparison, and export.
