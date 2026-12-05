# Pre-data checks — actual outcomes

5 December2026, Asia/Karachi; follow-up to a907553 / draft PR18. Existing implementation preserved.

- Native Chrome loaded Colab and followed sign-in. Google displays “Verify it's you / Please sign
  in again to continue.” Browser connector unavailable; native UI was successfully used instead.
  No account security bypass, cloud runtime allocation, paid option or GPU connection occurred.
  Human must finish account re-verification privately; no password/OTP requested in chat.
- Separate ignored `.venv-m10-preflight` with Python3.12.10, Transformers4.49.0, tokenizers0.21.4,
  Jinja2 3.1.6; `pip check`: no broken requirements. Application venv unchanged; no Torch install.
- Actual public pinned config/tokenizer downloaded. Qwen2TokenizerFast / qwen2 config and real
  `apply_chat_template` assistant-prefix boundary PASS,36 prompt tokens for explicitly synthetic
  smoke text. Evidence: preflight-tokenizer.json. No score/data/evaluation claim.
- First attempt failed ImportError: apply_chat_template requires jinja2. Initial failure retained
  as preflight-tokenizer-initial.json; added pinned Jinja2 in the isolated environment and reran.
- Full base-weight download, NF4 model loading, real forward pass, GPU memory and GPU-library
  compatibility **NOT VERIFIED**. Local modest-memory AMD laptop is not used for heavy model
  loading; multi-GB public download is prepared for CPU Colab before GPU allocation.
- New preflight safety/schema tests:3 passed; Ruff and strict mypy on the3 new Python files pass.
  Existing implementation/tests are not rerun merely to repeat earlier evidence. Automatic PR CI
  may run its normal complete scope after publication.
- No corpus import, label generation, model training or hosted API request occurred. Current
  inspected Member1 remote feat/p2-data-rag73d28a7 still describes hosted M5 shape as needing
  approval; exact adapter proposal is documented, never falsely called an approved endpoint.

No-training companion has four code cells: CPU setup, dependency/tokenizer, optional CPU public
weight download, then bounded GPU smoke with `runtime.unassign()` in finally. Task Drive cache
persists across runtime switch; save reports there before automatic disconnection. If interrupted
before cleanup, use Runtime→Disconnect and delete runtime manually. Never run original training
notebook cell5 before approved data: that cell combines smoke and actual training.

Exact operator instructions/fields/commands/review procedure: jobs/finetune/OPERATOR_GUIDE.md.
Original corpus/M10 input JSON Schemas and canonical shared output models remain unchanged.
