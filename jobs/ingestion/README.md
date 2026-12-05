# M6i ingestion

Independent non-root job image; actual normalize/deduplicate/chunk/embed/index pipeline lives in pipeline.py.
`python -m jobs.ingestion --snapshot-dir <permitted-snapshots>` imports via authenticated M6. Add --direct
with isolated KB_DATABASE_URL/RAG_MODEL_DIR to execute the same real embedding pipeline in the job process.
`--source hackernews|github|producthunt --limit 20 --max-batches 1` collects only through M4/M5 and persists
checkpoints under /var/lib/ingestion. --check is offline packaging verification, not database verification.

Stable source/URL/text dedupe preserves primary cards and alias provenance. Re-observing an unchanged
primary advances freshness without embeddings/chunk changes; older observations cannot overwrite newer
content. Identical snapshot reruns remain idempotent. Metadata-only updates count as updated, chunks_added0.
Reports distinguish cards/chunks/rejected/duplicates. See ../../docs/P2_DATA_RAG.md and actual evidence.
