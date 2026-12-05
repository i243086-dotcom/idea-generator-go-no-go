# Design decision record

**Title:** Additive offline hybrid KB with preserved primary evidence

**Status:** implemented under authorized Phase2; peer review pending. Date:5December2026.

**Context:** preserve functioning M2 data on a constrained laptop, collect genuine permitted records and return
stable citations without creating scoring-agent results. Product Hunt requires human-authorized API token;
YC prohibits scraping. Models must be small, licensed, reproducible and offline at runtime.

**Decision:** separate schema kb/Alembic chain and restricted kb_app role; M5-only named official API connectors
with pinned-IP/TLS transport, RFC9309 robots and sanitized untrusted content. Use Apache2 MiniLM384-d ONNX
and TinyBERT cross-encoder pinned by revision/SHA256. PostgreSQL tsquery/vector indexes and RRF combine both
retrieval signals before actual reranking. Explicit semantic/logit cutoffs may honestly return empty results.
Exact versions/parameters: config/rag-models.json and docs/P2_DATA_RAG.md. M3 retains real retrieval snapshots/
trace outboxes and abstains on scoring. No hosted-model or synthetic evidence substitute is introduced.

**Why:** full genuine-corpus repeat exposed alias-overwrite. Aliases now preserve the primary text;
original source snapshot restored affected content; unchanged full repeat added/updated0, retained1705cards/
1747chunks and original stable IDs. A later audit corrected unchanged-primary freshness and stale-overwrite:
metadata-only re-observation advances fetched_at/version without embeddings; old snapshots cannot roll back
newer records. Regression tests use real disposable PostgreSQL/models. No evaluation numbers are invented.

**Options:** lexical-only would not meet semantic retrieval; in-process whole-service collapse would violate
module boundaries; large GPU models are unnecessary here. Shared privileged app DB credentials at KB runtime
were replaced by a verified KB-only role. Compose internal bridge isolation was tested but blocked published
host ports on Docker Desktop, so supported development networking was restored. Mandatory sole-M5 egress is
actually enforced by Calico, with positive/negative tests and no policy weakening.

**Cost:** cached keys bind corpus/model/retrieval versions; each real metadata change invalidates older
cached freshness. Independent deployment histories may have different monotonic corpus versions, so evaluation
binds one frozen instance plus exact derived-ID inventory. Full-corpus quality awaits genuine human judgments;
fixture checks and AI query drafts cannot establish that baseline or handwritten authorship.

**AI use:** Codex implemented the authorized Phase2 code and drafted this record from actual observed data/repeat/runtime failures and verified corrections. Personal review is pending; no human benchmark approval is inferred.

**5 December evidence correction:** Product Hunt's official Post schema says `createdAt` is post
creation and `featuredAt` is featured time. A bounded real M5 API sample of20 posts had20 null
featured timestamps; all592 retained Product Hunt cards had the same source-record date. M7's
earlier launch counter therefore overstated provenance. Algorithm v2 reports launch counts unknown,
versions its monthly snapshot cache, and labels UI dates as source records. Actual images and six
focused M7 tests verified this. The corpus date/IDs and reranking thresholds were not changed.
The second AI-only review confirms low apparent relevance, but zero human labels means no quality
parameter or baseline change is authorized by evidence.
