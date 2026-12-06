# Phase3B takeover working evidence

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
