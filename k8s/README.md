# Kubernetes Member 1 subset

Dedicated cluster idea-p1/context kind-idea-p1; namespace idea-validator. Pinned kind v0.33.0, Kubernetes v1.36.4 node digest in kind.yaml, Calico v3.33.1. Official references: https://kind.sigs.k8s.io/docs/user/quick-start/ and https://docs.tigera.io/calico/latest/getting-started/kubernetes/kind . Default CNI is disabled; initial node wait can expire before Calico installation. No existing clusters/volumes are deleted.

```powershell
.tools/kind.exe create cluster --name idea-p1 --config k8s/kind.yaml
curl.exe -fsSL https://raw.githubusercontent.com/projectcalico/calico/v3.33.1/manifests/calico.yaml -o .tools/calico-v3.33.1.yaml
kubectl --context kind-idea-p1 apply --server-side -f .tools/calico-v3.33.1.yaml
kubectl --context kind-idea-p1 get nodes
kubectl --context kind-idea-p1 get pods -n kube-system
```

Inspect downloaded settings/CIDR/images before applying. Calico CNI requires privileged node components in kube-system; application pods remain non-root and do not receive service account tokens. No host networking/NetworkPolicy bypass is used. PostgreSQL's official entrypoint initializes its PVC then drops to its database user; application images explicitly run non-root.

Build actual committed application images from root. Set IMAGE_TAG to implementation short SHA for Compose builds. Export only linux/amd64 and load archives if Docker's multi-platform content index causes kind digest errors (official workaround: https://kind.sigs.k8s.io/docs/user/known-issues/). Example:

```powershell
$env:IMAGE_TAG = (git rev-parse --short HEAD)
docker compose build profile gateway ui
docker image save --platform linux/amd64 -o .tools/app-amd64.tar "idea-profile:$env:IMAGE_TAG" "idea-gateway:$env:IMAGE_TAG" "idea-ui:$env:IMAGE_TAG"
.tools/kind.exe load image-archive --name idea-p1 .tools/app-amd64.tar
docker image save --platform linux/amd64 -o .tools/postgres-amd64.tar pgvector/pgvector:0.8.0-pg17
.tools/kind.exe load image-archive --name idea-p1 .tools/postgres-amd64.tar
docker image save --platform linux/amd64 -o .tools/redis-amd64.tar redis:7.4.3-alpine
.tools/kind.exe load image-archive --name idea-p1 .tools/redis-amd64.tar
.venv/Scripts/python.exe -m scripts.deploy_p1 --tag $env:IMAGE_TAG
```

The deployment helper reads ignored .env, supplies Secrets on stdin without printing them, renders Kustomize, sets image tags and versioned migration Job names. Never apply secret.template.json unchanged or commit real secret values. New image tags produce new migration Jobs; database PVCs persist. Inspect job logs/status before declaring migration success. Namespace/network policies are applied in the same subset, and remain default-deny.

```powershell
kubectl --context kind-idea-p1 -n idea-validator get pods,pvc,jobs
.venv/Scripts/python.exe -m scripts.probe_network
kubectl --context kind-idea-p1 -n idea-validator port-forward service/ui 8081:8080
```

With M3 absent, gateway is Running but not Ready and its Service deliberately has no ready endpoint. UI static assets/profile storage can run; complete browser validation and gateway readiness are pending actual Member 2 integration. Do not publish unready addresses or relax policies. Use Compose for the currently available browser auth/profile subset. Any K8s gateway -> profile health check is a subset probe, not full workflow verification.

Policies allow DNS; UI -> gateway; gateway -> profile/orchestrator; profile -> postgres/redis; migration -> postgres; prepared future orchestrator -> profile/verdict/agentops. There is no external egress allowance in P1. The probe compares actual allowed gateway/profile with denied UI/profile and denied profile/external requests. M5 positive-egress comparison remains NOT RUN until M5 exists. Public UI ingress only on 8080; final ingress/controller/HPA/metrics setup and full system manifests remain later requirements.

Resource snapshots are in docs/evidence/phase1/member1/k8s-resources.json and docker-resources.txt; RESOURCE_NOTES.md explains profile memory request 160Mi and UI request/limit 32Mi/64Mi, adjusted from measured subset peaks. Other budgets remain conservative until representative full-workflow load. Do not infer full-system capacity from these subset samples. Validate with scripts/check_manifests.py, kubeconform strict v1.36.0 schemas and actual kubectl server dry-run. Jenkins/rollout/rollback/full images and production hardening remain required later.
