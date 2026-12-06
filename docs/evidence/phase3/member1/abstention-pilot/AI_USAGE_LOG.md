# AI usage — Phase 3C (6 December 2026)

| Tool | Request | Changes and reason |
|---|---|---|
| ChatGPT / Codex | Prepare bounded Colab experiment and review release constraints | Prepared pilot package; kept production gate false because human-reviewed numerical data and source permissions were incomplete. |
| ChatGPT | Diagnose actual Colab dependency and training errors | Disabled unused TensorFlow/Flax imports, upgraded bitsandbytes, tested actual GPU quantization, changed training to FP32 computation and reduced LR; preserved failed run. |
| ChatGPT | Diagnose repeated invalid outputs | Tested one sample per model, prepared quantized models for inference, reran same test set with unchanged strict evaluator. |
| ChatGPT | Inspect exports and prepare repository evidence | Verified checksums, split grouping, metrics and target matches, generated evidence bundle; kept weights out of ordinary Git history. |

Member 1 executed the Colab cells and captured actual outputs. No human label review is claimed.
