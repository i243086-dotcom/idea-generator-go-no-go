# Actual commands and reproducible checks

Use the existing Python3.12 venv executable directly on Windows (`.venv/Scripts/python.exe`).
Set TEST_DATABASE_URL to a dedicated disposable PostgreSQL database and REDIS_URL to a dedicated
test cache; do not publish values. The native test creates/drops only its own UUID database and
requires permission to create a test database. It starts five real loopback service processes.

```text
python -m pytest --collect-only -q
python -m pytest -q --tb=short --junitxml=.runtime/p1-completion/checks/submitted.xml
python -m pytest .runtime/reviews/pr6-evidence/test_independent_review.py -c pyproject.toml --rootdir=. -q
python -m pytest tests/review -q
python -m scripts.ci_scope lint
python -m scripts.ci_scope types
python -m scripts.export_schemas --check
python scripts/check_foundation.py --local-requirements
python -m scripts.check_manifests
npm.cmd --prefix services/ui run lint
npm.cmd --prefix services/ui run typecheck
npm.cmd --prefix services/ui test
npm.cmd --prefix services/ui run build
git diff --check
.tools/actionlint/1.7.7/actionlint.exe
```

Actual local baseline/check runners are ignored .runtime/p1_baseline.py and p1_checks.py; logs
are sanitized. Original private test execution uses configured synthetic authentication but no
adapter fixtures. The original output is retained privately; see ADAPTER.md for exact failures.

```powershell
$env:IMAGE_TAG='783ee38'
docker compose build
docker compose up -d
# Each of profile,gateway,ui,orchestrator,verdict,agentops:
python -m scripts.ci_docker_smoke <service> idea-<service>:783ee38 --output .runtime/startup-<service>.json
python scripts/verify_phase1_runtime.py --mode compose --output .runtime/compose/results.json
node services/ui/scripts/smoke-phase1.mjs
docker save --platform linux/amd64 -o .runtime/images.tar idea-profile:783ee38 idea-gateway:783ee38 idea-ui:783ee38 idea-orchestrator:783ee38 idea-verdict:783ee38 idea-agentops:783ee38
.tools/kind.exe load image-archive .runtime/images.tar --name idea-p1
python -m scripts.deploy_p1 --tag 783ee38
kubectl --context kind-idea-p1 -n idea-validator rollout status deployment --timeout=180s
python scripts/verify_phase1_runtime.py --mode kubernetes --output .runtime/kubernetes/results.json
python -m scripts.probe_network
python -m scripts.measure_p1
kubectl --context kind-idea-p1 apply --dry-run=server -k k8s/base
kubectl kustomize k8s/base | .tools/kubeconform.exe -strict -summary -kubernetes-version 1.36.0
```

The runtime probe creates synthetic accounts/runs, restarts only the three named project services,
and cleans up only its temporary port-forwards. It preserves all databases/volumes. Subsequent
operators should choose their own tested image tag rather than reusing a changed local checkout
under an old tag. Kubernetes target is explicitly kind-idea-p1/idea-validator. Never run down -v.
