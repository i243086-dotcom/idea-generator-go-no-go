# M13 AgenticOps

Canonical authenticated durable traces, deduplication, file locking and redaction are preserved.
INTERNAL_SERVICE_TOKEN must be >=32 characters; TRACE_STORE is persistent writable storage.
Never put the internal token in a URL, committed file, screenshot or browser storage.

New internal-token routes: GET /registry, GET /dashboard/data, POST /reports/evaluation,
POST /reports/drift. Static GET /dashboard contains no data; enter the token once in the password
field, which is cleared immediately and is held only during the request. No unsafe HTML insertion.

Registry entries bind prompt-source versions and six canonical rubrics to SHA256 identities.
Source identity is the file hash; editing a prompt requires reviewing its new hash even if the
human-readable version is unchanged. No duplicate scoring implementation or hosted call added.

`python -m eval.agentops --output .runtime/p4/faults.json` executes actual JSON/empty-source guards,
poison sanitizer and bounded M3 retry handling against controlled injected faults. No actual
provider/production failure is claimed. Optional --agentops-url uploads the measured report and
four traces using INTERNAL_SERVICE_TOKEN from environment. --replay traces.jsonl validates steps,
parents and the archive fingerprint without reissuing side effects or provider requests.

Drift input uses canonical cards and verdicts, explicit actual_corpus/controlled_test_fixture
provenance, corpus_version, timezone-aware as_of, freshness_days and expected_niches. Unknown
dates, future dates, missing niches and empty denominators are explicit. Distinct immutable
run/idea/version verdict distribution is not a human confusion matrix. Reports persist atomically
beside traces and survive restart; they cannot approve the retrieval release baseline.

Dashboard aggregates cost/usage only if every contributing value is known; otherwise total is
null with unknown counts. Shows measured latency, cache, retries, fallback/unknown, approvals,
declines, errors, blocked-injection flags and report provenance. Fault-evaluation traces are
explicitly controlled fixtures. No assertion is made that uninstrumented paths have zero errors.
