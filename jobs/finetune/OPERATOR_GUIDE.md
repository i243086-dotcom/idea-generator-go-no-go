# Phase 3 operating instructions before corpus delivery

This supplements a907553 / draft PR18. Do not rerun completed service implementation or start
training before approved genuine data. No Phase4. Source/code schemas remain authoritative.

## Open the notebooks

1. Open https://colab.research.google.com/ and complete Google account verification yourself.
   On this laptop Google currently displays “Verify it's you”; no runtime was allocated here.
2. Select **Upload notebook** (or File → Upload notebook). Browse to the repository's
   `jobs/finetune/colab-preflight.ipynb` for checks now; use `colab.ipynb` only for later training.
   Alternatively open the GitHub-linked notebook from PR18 in Colab, then save a private copy.
3. For preflight CPU cells1–3, choose Runtime → Change runtime type → CPU/no hardware accelerator.
   Run cells individually using their play buttons. Mount Drive when asked; use only your task folder.
4. Only when CPU preparation is finished, select an available **free** GPU. The runtime may restart;
   rerun preflight cells1–2, then GPU cell4. The GPU cell cannot train and calls `runtime.unassign()`
   in finally. If interrupted, manually use Runtime → Disconnect and delete runtime.
   Closing a tab alone is not the explicit release procedure. Do not select a paid plan.
5. Reports/cache are in MyDrive/scd-m10t-preflight. Return tokenizer.json, base-download.json,
   gpu-smoke.json and resolved-requirements.txt with their actual results, not credentials.

GPU allocation is not guaranteed: https://research.google.com/colaboratory/faq.html.
Automatic release uses Google's actual runtime API:
https://github.com/googlecolab/colabtools/blob/main/google/colab/runtime.py.

### Original training notebook: seven code cells

| Code cell | Before data? | Exact action |
|---|---|---|
| 1 GPU/environment | Yes, briefly, if deliberately checking allocation | Consumes GPU time; prefer companion CPU prep first |
| 2 repo/Drive setup | Yes | Requires cell1 imports; companion supplies CPU-safe setup |
| 3 dependencies | Yes | Requires setup; companion verifies dependencies on CPU |
| 4 upload/hash/data gate | No | Requires actual approved.json and its transfer SHA256 |
| 5 tokenizer + forward + training | **No** | Calls train.run; never run before the genuine release gate |
| 6 base/adapter evaluation | No | Requires >=60 actual reviewed held-out examples and real adapter |
| 7 merge/export | No | Requires actual trained artifact |

The companion separates tokenizer/download/forward checks from training. It performs no dataset
load, label generation, Trainer/optimizer construction, backpropagation or adapter training.
Local equivalent: `python -m jobs.finetune.preflight tokenizer --output .runtime/tokenizer.json`.
Use `download` only with sufficient storage/network; `gpu` refuses CPU fallback and records actual
forward/generation and peak CUDA memory. Public-base smoke output is synthetic, not scoring evidence.

## Exact corpus input

One UTF-8 JSON document: `jobs/finetune/schemas/Corpus.json` (generated from pipeline.Corpus).
Use actual current corpus version, never silently relabel an older KB snapshot.

| Top-level field | Exact content |
|---|---|
| format_version | `m10-corpus-v1` |
| corpus_version | Actual nonempty version string |
| source_permissions_confirmed | Actual boolean permission attestation; false until confirmed |
| synthetic_test_only | false only for genuine data; true for test fixtures |
| cards | Canonical IdeaCard[] |
| evidence | Canonical EvidenceItem[] |
| ideas | IdeaInput[]: idea_id, idea_text, profile, evidence_ids |
| verdict_tuning_idea_ids | Actual separate verdict-tuning idea IDs; these are rejected from scorer data |

IdeaCard fields: id,name,summary,problem,customer,niche_tags,stage,funding_usd (number or null),
source,url,published_at (ISO date or null),fetched_at (timezone-aware timestamp),text (original
cleaned full text). EvidenceItem fields: evidence_id,card_id,quote,source,url,retrieved_at,
source_group_id,platform. Evidence ID starts `card_id#`; quote occurs verbatim in its card text,
source and URL match that card. Preserve real independence groups, dates, attribution and IDs.

StudentProfile fields: user_id (pseudonymous),profile_version (integer>=1),skills[],hours_per_week
(number0..168),weeks_available (integer1..520),team_size (integer1..100),compute
(`laptop|free_gpu|paid`),goal (`startup|portfolio|course_project`),interests[]. Use genuine relevant
context, not random profiles. Never reinterpret corpus product cards as student proposals silently.
All extra keys are forbidden; exact limits/strict numeric types are in the linked JSON Schema.

From repository root in PowerShell, use the actual Python3.12 venv directly:

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m jobs.finetune.pipeline prepare .runtime/corpus.json .runtime/unlabeled.json
& $py -m jobs.finetune.dataset .runtime/unlabeled.json
```

The second command should report NOT READY before labeling/review; this is expected, not a
reason to invent scores. Six unlabeled dimensions per idea; grouped5:1:1 splits. Freeze input
before labels/experiments. Aim >=70 supported distinct ideas/~420 examples, verify actual counts.

## Exact M10 and M5 boundary

M10 `POST /score`, header X-Internal-Token from configured >=32-character INTERNAL_SERVICE_TOKEN.
Body: `{contract_version:"m10-v1",run_id,idea_id,version,idea_text,profile,dimension,
rubric_version:"r1",evidence:[],features:{}}` with canonical nested records. One of
demand_pain,competition,differentiation,feasibility,risk,learning per request. Output is the
existing shared DimensionScore or DimensionAbstention, **never a verdict**. Full exact input:
`schemas/ScoreRequest.json` in this directory; shared output definitions: schemas/models.py.
401 bad auth,422 invalid request,409 rubric mismatch. Supplied computed features must be
preserved and output citations must be a subset of supplied IDs. Two local attempts, then fallback.

M5 hosted generation is **a proposal awaiting owner adoption, not an existing canonical endpoint**.
No production path is invented. The independently implemented adapter accepts an exact
owner-provided internal HTTP service URL through M5_SCORING_URL, gated by
M5_SCORING_CONTRACT_APPROVED=1, and uses X-Internal-Token. Its exact proposed request is:

```json
{"contract_version":"m10-fallback-proposal-v1","run_id":"ACTUAL_RUN_ID","messages":[{"role":"system","content":"ACTUAL_SCORING_RULES"},{"role":"user","content":"ACTUAL_PERMITTED_CONTEXT"}],"max_output_tokens":512}
```

Proposed response: `{text:string,model:string,tokens_in?:integer|null,tokens_out?:integer|null,
cost_usd?:number|null}`. M10 validates the text as the same canonical result. Timeout45s, one HTTP
attempt, no redirects, no provider URL. Current adapter accepts a short internal service hostname
(e.g. tools), not a dotted FQDN. M5 owns actual provider secrets, quotas, budgets/cost authorization
and internet egress. Do not enable before agreement. Unknown measurements remain null.

## Member 1: exact Gemini commands

Use only your own laptop's existing securely configured GEMINI_API_KEY environment variable.
Do not send the key/.env to Member2 or place it in shell history/arguments. If .env is not already
loaded by your approved local launcher, configure only that key privately before these commands.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m jobs.finetune.hosted discover
```

This tests authentication/model visibility, not free entitlement or provider training permission.
Choose an exact returned `models/...` resource. Confirm its free status and quota in your account.
**Training-label permission remains unconfirmed. Do not execute label until genuinely resolved.**
Permission file must record permitted=true, purpose=training_labels, actual approved_by and
terms_reference only after that confirmation; do not fabricate an approval to unblock the script.

```powershell
$model = 'models/ACTUAL_DISCOVERED_ID'
& $py -m jobs.finetune.hosted label --dataset .runtime/unlabeled.json --output .runtime/drafts.json --permission .runtime/provider-permission.json --model $model --max-requests 10 --rpm 15 --tpm 250000 --rpd 500
# After checking the real small-batch output, resume with the same files/model/cache.
# Replace quota flags with actual lower account limits where applicable; share the ledger.
& $py -m jobs.finetune.hosted label --dataset .runtime/unlabeled.json --output .runtime/drafts.json --permission .runtime/provider-permission.json --model $model --max-requests 420 --rpm 15 --tpm 250000 --rpd 500
```

Check batch_error and remaining_unlabeled; zero exit alone does not mean every label completed.
Successful/invalid raw outputs persist in .runtime/label-cache.sqlite3; accepted proposed labels
export to drafts.json. Exact same rerun reuses cache; never delete the quota ledger to evade limits.
No request from this agent has used Member1's credential.

After real human verification and release, hosted evaluation uses a separate actual permitted-use
record (purpose=evaluation). Run on the identical frozen approved.json supplied to Colab:

```powershell
& $py -m jobs.finetune.evaluate .runtime/approved.json .runtime/hosted.json --mode hosted --permission .runtime/evaluation-permission.json --model $model
# Copy actual Colab base.json and finetuned.json to .runtime/, preserving dataset/prompt hashes.
& $py -m jobs.finetune.evaluate .runtime/approved.json .runtime/comparison.json --mode report --predictions .runtime/base.json .runtime/finetuned.json .runtime/hosted.json
```

Quota defaults for evaluation are the same ledger/15RPM/250000TPM/500RPD; if actual limits are
lower, agree/configure them before executing that existing CLI. Never assume listing means free.
Cost stays null without billing evidence. Preserve failures and invalid outputs in comparisons.

## Efficient genuine human review

1. Generate held-out Markdown worksheet + correction JSON (no marks are auto-verified):

```powershell
& $py -m jobs.finetune.pipeline review-template .runtime/drafts.json .runtime/human-corrections.json
```

2. Divide **complete ideas** between the two humans. Review six dimensions together against the
same actual evidence/profile. Use batches of five ideas/30 dimension examples; at least10 complete
held-out ideas give60 examples if each has six valid rows. Confirm actual counts, never assume them.
Review supporting IDs/quotes first, rubric anchor and computed features next, then score/confidence,
reason and abstention. Insufficient evidence is not automatically score0. Mark uncertain cases and
resolve with the other human. Inspect all required score bands without forcing unsupported labels.
3. Each actual reviewed example needs exactly label (full canonical final result), human_reviewer,
reviewed_at (actual timezone-aware ISO timestamp) and review_notes (specific supporting/correction
reason). Even unchanged accepted drafts require actual reviewer/time/notes. Preserve draft_label
and hosted origin. AI preparation/checking alone never fills these fields.

```powershell
& $py -m jobs.finetune.pipeline review .runtime/drafts.json .runtime/reviewed.json --corrections .runtime/human-corrections.json
```

4. Freeze approved.json only after all labels, source/provider permissions and actual coordinator
training authorization are complete. Record true authorization attestations; do not change
synthetic/hosted provenance to pass the gate. Verify >=300 train, validation, >=60 actual reviewed
test and genuine anchor coverage, then export and hash:

```powershell
& $py -m jobs.finetune.dataset .runtime/approved.json
& $py -m jobs.finetune.pipeline export .runtime/approved.json .runtime/released
Get-FileHash .runtime/approved.json -Algorithm SHA256
```

Only then use the original training notebook, upload approved.json and its exact SHA256 and run
training. Keep held-out data out of training and keep separate verdict-tuning ideas excluded.
