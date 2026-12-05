# P3 Stage A — Member 1 integration handoff

Date: 2026-12-05. Issue/PR: [PR #18](https://github.com/i243086-dotcom/idea-generator-go-no-go/pull/18). Member 1 prepared this work for personal review; no self approval or merge.

## Integration

- Started from Member 2 head `e0444d6167a585fc06021aad53882c11361ba9a3` and approved main `8bec079936e1a3836c4d98e6881b51259d7f2197`.
- Local merge commit `194f0849b3460b32b53e6db4b80dc244b1781c85` preserves both parents and all Member 2 commits. The sole add/add conflict was `jobs/__init__.py`; retained main's descriptive package docstring. No M10 implementation was rewritten.
- PR #18 remains for Member 1's personal review; its latest published head and CI status must be read from GitHub after push. The original Phase 2 human retrieval release gate remains outstanding and was not represented as passed.
- First synchronized CI run at head `06653a2` exposed a genuine pre-existing job-image contract gap: the shared `job-build (finetune)` check invokes `--check`, but `jobs.finetune.train` required dataset/output and exited 2. The `docker-verify` aggregate therefore failed. Stage A follow-up adds a genuine non-GPU `--check` that verifies installed training dependency imports and canonical schema packaging without claiming GPU/training. Preserve the first failed Actions run as evidence; recheck the latest head before review.
- The next run at `4090b06` reached the new import check and exposed a separate real dependency mismatch: unpinned PyArrow 26 required NumPy 2 while M10t pins NumPy 1.26.4. The training manifest now pins PyArrow 19.0.1, which has a Python 3.11 wheel and is compatible with NumPy 1.x. The failure was not hidden; CI must verify the pin before review.
- Tested implementation commit `73615a4df826bf951fa2ffce23c98819f8d259b1`: [Actions run 47551494792](https://github.com/i243086-dotcom/idea-generator-go-no-go/actions/runs/47551494792) plus foundation run 47551494787 completed with **23/23 checks successful**, including the required `docker-verify`, actual finetune image build/non-root offline imports, scorer image health, **320 backend tests** and **12 UI tests**. This verifies image packaging and dependency imports, not CUDA execution, model inference, training or deployed M10 readiness.

## Offline corpus and dataset

- Read-only export from existing KB database version **kb-v50**: **1,705 actual cards**, **1,747 actual evidence chunks**. Source inventory: GitHub 985, Hacker News 128, Product Hunt 592. Source text remains in ignored `.runtime/p3/`; no raw external material is committed.
- `scripts/export_m10_corpus.py` preserves canonical card/chunk IDs, URLs, exact quotes, timestamps, source group provenance and source inventory. `scripts/prepare_m10_candidates.py` selects 140 distinct GitHub cards whose collection provenance reports `license_id: MIT`, then drafts 70 distinct two-reference course-project **candidates** using the coordinator-authorized representative profile. These are AI-assisted proposals requiring substantive human review. GitHub's detected license is a starting point, not an independent legal attestation for all metadata or third-party contributions.
- Output `.runtime/p3/m10-corpus-v1.json` validates against `Corpus`; `.runtime/p3/m10-unlabeled-v1.json` contains **420 actual unlabeled examples** with grouped train/validation/test counts **300/60/60**. All source-permission and training-authorization flags remain **false**. The 60 held-out rows have **zero human-reviewed labels**; all 36 score-anchor cells are missing. The training release gate correctly returns `ready:false`.
- Local review worksheet `.runtime/p3/m10-idea-review.md` lists every draft and both source links with proposal/source-rights fields explicitly **PENDING**.
- Full frozen inventory `.runtime/p3/m10-corpus-v1-inventory.json` and companion provenance file are local-only. `m10-corpus-v1.json` is a candidate subset, not an approved training corpus. No source snapshots, KB data, or Phase 2 evaluations were changed.
- Local SHA256: `m10-corpus-v1.json` `e5647b7371b4ca149d41b923c3999ea47cd9676c6675d81711939ab7d7b60c6d`; `m10-unlabeled-v1.json` `db3fa0f7432e14e596794cfdd4cd668d68fdc0bf3e7f6bc0e59506abe95396b3`; review worksheet `17f41ecf11a0ee329524915f74714639b50f7947ec5cf7defee8d0162db93c42`.

## Gemini

- Local `.env` contains `GEMINI_API_KEY`; authenticated `models.list` succeeded and returned **49 generateContent-capable resources**. Exact returned candidate identifiers include `models/gemini-2.5-flash`, `models/gemini-2.5-flash-lite`, `models/gemini-2.5-pro` and `models/gemini-flash-lite-latest`. No credential or response body with a key was logged.
- Model discovery does **not** prove account free-tier entitlement. The [Google rate-limit documentation](https://aistudio.google.com/docs/rate-limits) directs account-specific limits to AI Studio; this account's RPM/TPM/RPD and billing tier were not accessible via the models API. The [Gemini API Additional Terms](https://aistudio.google.com/docs/terms) prohibit using the service to develop competing models and warn that unpaid inputs/outputs can be reviewed and must not contain personal or confidential information. Whether using generated labels to fine-tune this separate scoring model is allowed is unresolved. No label smoke test, hosted evaluation or paid call was executed. `permitted` was never attested true.

## Verification and next actions

Actual commands/results are in [Stage A evidence](../../docs/evidence/phase3/member1/STAGE_A.md). Member 1 must personally review PR #18 and the 70 proposal candidates; confirm individual source rights and attribution, Gemini intended-use permission and account free quota; then obtain genuine score labels, at least 60 human-checked held-out examples, anchor coverage and explicit training authorization. Run the existing dataset release gate before any Colab training. Neither a model nor training accuracy is claimed here.
