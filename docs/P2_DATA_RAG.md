# Phase 2 data and retrieval operations

M5 tools is the sole external-source runtime client. M4 scouts invokes its named official connectors;
M6i is an independent offline/job image; M6 stores KB metadata and vectors; M7 derives niche statistics.
M3 retrieves citations, optionally performs one bounded five-card scout on an empty result, and preserves
real tool responses/traces for recovery. Six scoring abstentions remain until Phase3. M11 alone decides.

## Sources and permissions

- Hacker News official Firebase API: https://github.com/HackerNews/API. Public official JSON endpoints;
  actual robots policy permits `/*.json$` and `/*.json?*$` while denying other paths. RFC9309 wildcard,
  longest-match and Allow tie semantics are enforced. Conservative 0.3s/request even without a formal limit.
- GitHub official REST repository search: https://docs.github.com/en/rest/search/search#search-repositories;
  https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#h-api-terms. Public metadata only,
  bounded pagination, 6.5s spacing, forks/archived/private excluded. Repository license metadata does not
  license all API text; full snapshots are local only.
- Product Hunt official noncommercial API: https://api.producthunt.com/v2/docs. Human supplied authorized
  developer token privately; attribution/source links retained, conservative 1.2s spacing/20 posts per page.
  No login/CAPTCHA/rate-limit circumvention. YC excluded because its terms prohibit automated scraping.
  The official [Post schema](https://api-v2-docs.producthunt.com/object/post/) defines `createdAt` as
  post creation and `featuredAt` as time featured. Neither establishes the original product launch.

The project does not publish third-party raw text snapshots. Reacquisition is reproducible with official
credentials and current source permissions; live data can change. IDs/counts/provenance and measured derived
results may be published. Product post dates, repository creation dates and HN submission dates have distinct
meanings; none is silently promoted to a verified product launch. Funding/customer/problem fields are unknown
when not supplied by the source. Retrieved text is untrusted data; model-directed fields are quarantined.

## Setup and safe migration

Use Python3.12, `pip install -r requirements-dev.txt`, then `python scripts/prepare_rag_models.py` for explicit
build/offline model acquisition. Runtime is offline: local MiniLM-L6-v2 embeddings (384 dimensions) and
TinyBERT-L2-v2 cross-encoder. Exact revisions, SHA256 and Apache2 license links are in config/rag-models.json.
No runtime model download is allowed. No model weights are committed.

Run `python scripts/init_p2_env.py` to add only a missing KB_DB_PASSWORD. Existing ignored .env must include
PRODUCTHUNT_TOKEN, POSTGRES_PASSWORD, INTERNAL_SERVICE_TOKEN and JWT_SECRET. Never print .env or expanded
Compose configuration. `IMAGE_TAG=<tested-sha> docker compose up -d --no-build` keeps existing volumes and
runs additive migration Jobs. The KB runtime role kb_app can use only schema kb, not M2 application tables.

Build each services/*/Dockerfile from repository root, plus jobs/ingestion/Dockerfile. For initial collection:
`docker compose --profile jobs run --rm ingestion --source hackernews --limit 20 --max-batches 1`.
Select github/producthunt for their adapters; --query and --max-batches bound acquisition. Checkpoints live
in the ingestion volume. `--snapshot-dir /var/lib/ingestion/raw` imports legitimately acquired snapshots.
`--direct` runs actual embedding/persistence in an isolated configured job; --check only checks packaging.
Do not delete volumes or substitute chunks for card counts. Inspect explicit rejection/run reports.

## Algorithms and limitations

Canonical APIs are documented in schemas/P2_RETRIEVAL.md. All require internal authentication except health.
Search supports lexical OR-token PostgreSQL tsquery/GIN, MiniLM pgvector cosine/HNSW, RRF k=60 over 60
candidates/stage and actual TinyBERT reranking of up to40 fused candidates. Retrieval version hybrid-rrf-v2.
Semantic cutoff0.28 and reranker logit cutoff-6 bound irrelevant output; empty results name insufficiency.
These are documented initial parameters, not an evaluated quality claim. Filters precede ranking. One
returned chunk per card avoids duplicate citations inflating recall. Quotes exactly match stored chunks.
Redis TTL300s keys include query/filter/K/profile/rubric/corpus/model/retrieval versions; Redis is not authoritative.

Deduplication uses stable source IDs, canonical URLs and near-exact text Jaccard>=0.92. Alias provenance can
never overwrite the retained primary card; true primary updates receive new content-based chunk IDs.
900-character chunks overlap120; evidence ID is cardID#c<content-hash>. Repeated run IDs replay committed
reports; new IDs with unchanged inputs create no cards/content changes. Advisory transaction lock serializes
shared KB mutation, while separate M2 tables/migrations remain untouched.

M7 deterministic spherical k-means uses actual stored embeddings, farthest-first seeds, k=round(sqrt(n/25))
bounded1..12 and20 iterations. Names use summary token frequencies. Trends require>=12 observations in>=3
of the last6 complete months. Rising slope>0.15; saturated means sampled density>=100 cards and mean>=10,
not market saturation. Sparse coverage returns insufficient_data. Request-language gap records quote real
source chunks and are investigation leads, not verified unmet demand. No fabricated trends/funding/complaints.
The `spherical-kmeans-monthly-v2` snapshot key includes algorithm, corpus version and UTC month.
Monthly mentions use source-record creation/submission dates. Monthly launches are `null` because
the three sources do not supply a verified uniform product launch date; the UI labels dates as
source record dates. Existing v1 cached launch counts are not reused.

## Deployment and evaluation

Existing kind-idea-p1 and namespace idea-validator are preserved. Load immutable images then run
`python scripts/deploy_p2.py --tag <tested-sha>`. Wait for both migration Jobs and every rollout. Stage legitimate
snapshots in ingestion-data PVC before applying k8s/base/ingestion-job.yaml with the same image tag.
Three daily scout CronJobs invoke M6i/M4/M5; default-deny and only M5 public443 egress remain mandatory.
Positive and negative NetworkPolicy checks are separate from health/startup. Do not claim policy enforcement
from static manifests alone. See actual evidence/handoff for observed status.

Member2 independently owns eval/retrieval and its human dataset. Live adapter and frozen derived inventory
are supplied by Member1. CI retrieval-check uses actual models and PostgreSQL with explicitly SYNTHETIC
fixtures, plus harness unit tests. It is not full-corpus quality. A >=20-human-query full-corpus measurement
and reviewed versioned baseline remain separately required; never invent human authorship/judgments/approval.
The actual frozen Compose corpus is `kb-v50` (1,705 cards/1,747 chunks); the kb-v46 draft worksheet
still has identical IDs and all 80 four-mode result lists, with only five fetched-at metadata updates.
The second AI-only review ZIP proposes 200/29/6/1 grades 0/1/2/3 but has zero human verification.
At K=5, actual reranked output filled 22 of 100 slots. A read-only diagnostic found 748 hybrid
eligible chunks and only 27 above the unchanged raw-logit cutoff -6; 11 queries returned none.
This is a fill-rate diagnosis, not Recall/MRR or a basis to lower the cutoff. See
`docs/evidence/phase2/member1/retrieval-quality-investigation.json`. The separate Kubernetes
instance has 1,717 cards and its own corpus version; do not mix it into the frozen benchmark.

The coordinator subsequently authorized a **provisional AI-assisted** evaluation on the frozen
kb-v50 80-run result lists and two-pass AI grades. `scripts/provisional_retrieval_eval.py` validates
ZIP manifest, exact corpus IDs, queries/filters and ordered results, then applies Member2's metric
formulas. `docs/evidence/phase2/member1/PROVISIONAL_RETRIEVAL_EVALUATION.md` gives actual comparison
tables, per-query artifacts and observed latency. Its reference JSON deliberately has no approved
floors or human identity and is ineligible for the mandatory `--release` baseline gate.
