# tools

M5: authenticated named official API connectors, RFC9309 robots, validated public-IP transport, sanitization, durable TTL cache/rate limits and real trace outbox.

Independent non-root image, /health and dependency/storage-aware /ready. See [operations](../../docs/P2_DATA_RAG.md), canonical schemas and actual Phase2 evidence. Runtime authentication uses private INTERNAL_SERVICE_TOKEN; never expose it to the browser.

Phase 3 hosted generation is fixed to the approved Groq or Gemini endpoint and
requires explicit enabled/free-tier flags, an exact model and a private key.
The Groq deployment uses `openai/gpt-oss-20b` with a six-call/12,000-token
run budget and conservative 10 RPM, 7,500 TPM, 100 RPD local caps. Concurrent
calls reserve an estimate; successful provider usage reconciles the reservation.
Failed calls retain their reservation when usage is unknown. Provider rejection
traces contain only HTTP status and a safe machine code, never messages,
prompts or credentials. External egress remains M5-only.
