# M10 scoring contract and runtime

Module-owned API-19 contract: [contracts.py](contracts.py), generated
[ScoreRequest.json](../../jobs/finetune/schemas/ScoreRequest.json). Version `m10-v1`.
Input: run_id, idea_id, version, idea_text, canonical StudentProfile, one canonical dimension,
rubric_version (currently `r1`), canonical evidence[], computed features{}.
Output is exactly canonical DimensionScore or DimensionAbstention from schemas/models.py;
there is no second score/verdict schema. The input awaits Member 1 shared-schema adoption.
Member 1 can import ScoreRequest in M9 now or review its generated schema before integration.

`POST /score` requires X-Internal-Token from INTERNAL_SERVICE_TOKEN (>=32 characters), compared
securely. Missing/invalid credentials →401; invalid input→422; rubric mismatch→409.
Empty evidence→explicit abstention without calling a model. Invalid JSON, out-of-range score,
unknown citations, mismatched dimension/rubric or changed computed features trigger one local
retry, then configured M5 fallback; failure→explicit abstention, never a fabricated numeric zero.
Backend provenance overrides the model's self-reported identity. Model calls log measured latency,
usage where supplied, retries, errors and fallback status without input text/profile/secrets.
Those stdout operational records are not claimed as persisted M13 canonical traces; Member 1's
integration must map/forward them, preserving unknown usage rather than inventing zeros.

`GET /health` is process liveness. `/ready` is 503 without valid authentication configuration and
a genuinely loaded model. No fake artifact/model is embedded. Import the actual fine-tuned GGUF
beside manifest.json in a read-only /models volume. Manifest fields: base_model, base_revision,
kind=finetuned_gguf, dataset_sha256, file (basename), sha256. Exporter supplies these. The loader
verifies identity/checksum before CPU loading and performs no Hub/provider network calls. Restart
after replacing an unavailable artifact. Readiness does not establish quality or throughput.

```text
docker build -f services/scorer/Dockerfile -t scd-m10:REVIEWED_COMMIT .
docker run --rm --env INTERNAL_SERVICE_TOKEN -v ACTUAL_CPU_ARTIFACT_DIR:/models:ro -p 127.0.0.1:8010:8000 scd-m10:REVIEWED_COMMIT
```

SCORER_MANIFEST defaults /models/manifest.json; RUBRIC_DIR defaults rubrics. CPU llama.cpp backend,
2 threads/8192-token context/512 generated-token bound, temperature0. Model download/merge occurs
offline, never in application startup. No unmodified base model is misrepresented as fine-tuned.
Templates/deployment.yaml is module-owned, unintegrated; resource values are estimates requiring
actual measurements. Apply reviewed central NetworkPolicy through Member 1; only M5 gets internet.

## M5 fallback coordination — actual external dependency

Current inspected M5 contract offers only source connector /fetch operations, not hosted inference.
**No invented production endpoint has been wired.** The independent HTTP adapter is implemented
in m5.py but disabled by default. Member 1 must review/adopt this proposal or provide its actual
canonical replacement. Proposal request: `{contract_version: m10-fallback-proposal-v1,
run_id, messages: [{role,content}], max_output_tokens:512}`. Proposed response:
`{text, model, tokens_in?, tokens_out?, cost_usd?}`; all unknown measurements remain null.
M5 owns provider selection/permissions, budgets, external credentials, quotas and actual egress.

Only after agreement set M5_SCORING_CONTRACT_APPROVED=1 and M5_SCORING_URL to the exact approved
internal M5 endpoint (short internal service hostname, never a provider URL); token is shared
through the secret store. Adapter sends one bounded 45s authenticated request, follows no redirects,
does not blindly retry state-changing hosted work, and validates output through the same M10 checks.
Synthetic adapter tests prove transport behavior, not a working Member 1 hosted implementation.
Missing approved M5 capability is an integration dependency, not delegated M10 implementation work.
