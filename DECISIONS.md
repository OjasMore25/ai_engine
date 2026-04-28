## Why PostgreSQL for Memory
Memory must survive `docker compose restart`. In-memory stores (dicts, non-persisted Redis)
reset on container restart and fail the hard requirement. PostgreSQL with a persistent volume
gives us durability, queryability, and JSONB for flexible metrics storage with no extra infra.

## Why Groq (llama-3.3-70b-versatile)
Groq provides free, low-latency LLM inference with streaming support. It achieves sub-400ms
time-to-first-token on warm calls, meeting the SSE streaming requirement without cost barriers.

## Why SSE over WebSocket
The coaching endpoint is unidirectional (server → client). SSE is simpler, HTTP-native,
and automatically reconnects — matching the spec's streaming requirement with less overhead.

## Why Rule-Based Detection in Signal Layer
LLM-based detection introduces non-determinism and latency. The five behavioral signals have
deterministic definitions in the spec (e.g. revenge trade = < 90s after losing close + anxious state).
Rule-based detection is fast, testable, and auditable — LLM is reserved for coaching language only.

## Tenancy Enforcement
Every endpoint extracts `sub` from the JWT and compares it to the requested `userId`.
Mismatch returns HTTP 403 (never 404 or 200) with a traceId in the response body, as specified.