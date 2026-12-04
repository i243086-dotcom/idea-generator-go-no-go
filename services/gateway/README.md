# M1: gateway

Owner: Member 1.

Web UI and API Gateway; runtime API URL, auth, live progress, verdicts.

Phase 0 boundary placeholder only; no executable module, tests or image exists. Implement only after an explicit coordinator task and contract review. Each module must retain an independent image/deployment; jobs use their own images. Every long-running service requires /health and /ready. M1 UI lives in services/ui; gateway in services/gateway.
