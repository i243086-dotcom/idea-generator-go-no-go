# Phase3B takeover working evidence

## Execution blocker after verified milestones

Milestonee9a49e0 was pushed to feat/p3-application. Follow-upaa3e592 was committed locally
on feat/p3b-m2-takeover to allow independent human review, preserving all original history.
Automatic approval review repeatedly timed out before launching authorized escalated commands.
The normal sandbox can commit files, but cannot reach github.com:443 and cannot resolve the
actual Python3.12 venv base executable (the supported escalated environment previously worked).
Thus successor push/PR creation/latest CI and final deployed acceptance are NOT complete.
No inference that the commands were unsafe: the review result explicitly states a deadline timeout.
All local work is committed; actual recent targeted results19pass, UI12pass/typespass, strict97
production sources pass. Three new DB tests locally skip; final two approval guard changes await
execution in the working environment. Phase3B is NOT marked ready. Do not merge PR20.

Human can publish the preserved successor from the real laptop terminal:

```powershell
git push -u origin feat/p3b-m2-takeover
& 'C:\Program Files\GitHub CLI\gh.exe' pr create --base main --head feat/p3b-m2-takeover --draft --title 'Phase3B Member2 takeover: Groq and application workflows' --body-file .runtime/p3b-pr.md --reviewer i243086-dotcom
```

Resume final tests/CI and genuine deployed workflow verification after local execution access is
restored. No fine-tuning, Phase4, human approval, live Groq result or new screenshot claimed.

6 December2026. Authorized Member2 takeover of6194215 on feat/p3-application / draft PR20.
Checkpoint and all previous contributions preserved. This working record is not acceptance.

Implemented Groq through existing M5 DNS-pinned TLS transport, fixed api.groq.com destination,
explicit provider/model allowlist, existing free-entitlement gate, quotas, trace outbox and JSON
output validation. No key accessed/requested; no live request. Model openai/gpt-oss-20b is a
documented production option, but account-specific free entitlement is unverified.
Compose passes Groq credential/provider; Kubernetes optional secret and flags default disabled.
Fixed approval replay issuing a second search: persisted decisions are consumed once; repeated
requests explicitly409 before egress. Unchanged revisions rejected. Existing queued version
workflow reruns evidence/validators/M11; deployed version2 verification remains pending.

Initial focused run16 passed/1 failed: unknown hosted usage triggered TraceRecord validation in
finally, masking provider errors. Corrected canonical trace tokens to allow null (never fake zero)
and metrics to propagate unknown aggregate usage/cost. Regenerated JSON schema. Rerun17 passed.
Affected four production services pass strict mypy. Full type inventory initially lacked NumPy;
installed required numpy1.26.4 locally, application dependencies otherwise unchanged.

Compose structural check could not interpolate absent local application secrets. No production
secrets generated/replaced and no secret requested from Member1. Rendered manifest check96 pass.
Docker Engine was stopped; launched installed Docker Desktop for subsequent isolated checks.
Local genuine kb-v50 and Member1's provider account remain external execution dependencies.

Remaining: complete workflow/budget/clarification acceptance, regression tests and isolated/native
integration, KB fixture diagnosis, UI checks, final CI/deployment evidence and human review.
No claim Phase3B ready. No fine-tuning or Phase4.

## Member1 authenticated Groq verification (own laptop, existing ignored environment)

Leave M5_HOSTED_ENABLED=0 and M5_FREE_TIER_CONFIRMED=0 until dashboard confirms free entitlement.
Set M5_HOSTED_PROVIDER=groq and M5_HOSTED_MODEL=openai/gpt-oss-20b. GROQ_API_KEY is passed only
to tools. After rebuilding only changed tools image/recreating it, list models through M5:

```powershell
docker compose exec -T tools python -c "import os,json; from services.tools.security import request; s,h,b=request('https://api.groq.com/openai/v1/models',{'Authorization':'Bearer '+os.environ['GROQ_API_KEY']}); assert s==200, s; print([m['id'] for m in json.loads(b)['data']])"
```

Visibility does not establish free entitlement. Confirm account/model/free quota separately.
Only then enable M5_HOSTED_ENABLED=1 and M5_FREE_TIER_CONFIRMED=1 in the private local environment
and recreate tools/scorer. Use authenticated application validation with public permitted evidence;
check actual M13 token/latency/error records. Never echo keys, dump .env or enable paid billing.
This configuration authorizes inference only, not training-label generation.

Groq reference: https://console.groq.com/docs/structured-outputs and /docs/models.

## Member1 genuine kb-v50 deployment and verification

Run from your existing checkout with its preserved ignored secrets and volumes. Do not ingest,
reset databases, run down -v, or replace the frozen corpus. After human review of the successor:

```powershell
git fetch origin
git switch feat/p3b-m2-takeover
git pull --ff-only origin feat/p3b-m2-takeover
$env:IMAGE_TAG = (git rev-parse --short HEAD)
docker compose build profile gateway orchestrator tools agentops ui
docker compose up -d --no-deps profile gateway orchestrator tools agentops ui
.\.venv\Scripts\python.exe -m scripts.smoke_phase3
```

This builds only affected application images; no ingestion or unchanged model/job builds.
Confirm `/stats` still reports your real kb-v50 before and after smoke. The smoke creates a fresh
test user and idea, declines search (no additional egress), verifies replay409, applies a changed
idea, waits for real M9/M11 version2 and checks persisted version history. It does not fabricate GO.

For the preserved kind cluster, load these six newly built images with
`kind load docker-image idea-SERVICE:$env:IMAGE_TAG --name idea-p1` (replace SERVICE with each
of profile,gateway,orchestrator,tools,agentops,ui), then update each deployment explicitly:
`kubectl --context kind-idea-p1 -n idea-validator set image deployment/SERVICE SERVICE=idea-SERVICE:$env:IMAGE_TAG`.
Check rollout status for each and rerun the same smoke through your existing gateway port-forward
using SMOKE_BASE_URL. Tools' Groq env/optional secret template is in k8s/base/tools.yaml; flags remain
disabled. Apply reviewed manifest changes without changing corpus PVCs or enabling free flags blindly.

Capture actual applied-version/approval/history UI frames and sanitized smoke JSON. Full native
deployed acceptance, Groq account entitlement and the old local KB fixture errors remain explicit
verification dependencies, not successes inferred from unit doubles.
