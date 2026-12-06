# Actual Kubernetes verification, 6 December 2026

The existing `idea-p1` kind cluster and persistent volumes were preserved. The nine changed `p3-dev` images were loaded with `.tools/kind.exe load docker-image`, the Phase 3 deployments/services/NetworkPolicies were applied, and `kubectl get deploy -n idea-validator` showed 15/15 deployments at 1/1 Ready after rollout. `kubectl kustomize k8s/base` completed without error. This verifies pod availability, not model-training readiness.

NetworkPolicy checks:

| Pod and destination | Command | Observed |
|---|---|---|
| M5 tools to HN official API | `kubectl exec -n idea-validator deploy/tools -- python -c "import urllib.request; print(urllib.request.urlopen('https://hacker-news.firebaseio.com/v0/showstories.json', timeout=5).status)"` | HTTP 200 |
| M9 validators to M10 internal health | `kubectl exec -n idea-validator deploy/validators -- python -c "import urllib.request; print(urllib.request.urlopen('http://scorer:8000/health', timeout=5).status)"` | HTTP 200 |
| M9 validators directly to HN | same command as M5 using `deploy/validators`, timeout 4 | `URLError: [Errno 101] Network is unreachable`, exit 1 |

`scripts/smoke_phase3.py` was run through `kubectl port-forward service/gateway 18080:8000` with `SMOKE_BASE_URL=http://127.0.0.1:18080`. Its sanitized actual result is `kubernetes-http-smoke.json`: registration 201, login 200, profile v1, Discover 200 with 20 real evidence records and 1 evidence-linked proposal ranked 1 with an M11 `INSUFFICIENT_EVIDENCE` verdict, completed Validate with the same M11 verdict, hypothetical what-if with zero suggestions, history and unauthorized access check, terminal SSE replay and a supported-quote M12 challenge.

M10 `/ready` remains unavailable without a genuine approved model artifact. Its Kubernetes probe uses `/health` because `/score` can serve explicit abstentions; this is an abstention-capable deployment, not a trained scoring deployment. Live Gemini inference remains disabled pending current free-tier entitlement and exact model confirmation.
