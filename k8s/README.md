# Current local Phase2 deployment

Dedicated context kind-idea-p1 / cluster idea-p1 / namespace idea-validator; Kubernetes1.36.1 with Calico
NetworkPolicy enforcement. Existing PostgreSQL17/pgvector and PVC data are preserved. No production claim.

Build from repository root with services/<name>/Dockerfile for profile,gateway,ui,orchestrator,verdict,
agentops,tools,scouts,kb,analyst, plus jobs/ingestion/Dockerfile. Use immutable tested Git tags. Export one
linux/amd64 archive with docker image save --platform linux/amd64, then `.tools/kind.exe load image-archive
--name idea-p1 <archive>`. Base images/dependencies and offline model checksums are pinned.

Run `python scripts/deploy_p2.py --tag <tested-sha>` after ignored .env is configured. The helper passes
Secrets on stdin, applies Kustomize, tags images and gives migration Jobs immutable names. Never apply
secret.template.json unchanged. Inspect both profile-migrate-<tag> and kb-migrate-<tag>; the latter creates
only additive schema kb and restricted kb_app role. Existing M2 application records remain intact.

Stage genuine acquired snapshots into the ingestion-data PVC, then apply k8s/base/ingestion-job.yaml with
the matching image tag and unique Job name. The template is intentionally excluded from Kustomize until
snapshots are staged. It runs actual M6i -> M6 ingestion. Three enabled daily UTC scout CronJobs (02:00 HN,
02:10 GitHub,02:20 ProductHunt) run bounded M6i -> M4 -> M5 acquisitions. A manual job from a CronJob template
verifies that configuration; it does not claim an automatic scheduled firing has been observed.

All ten application Deployments plus PostgreSQL/Redis were observed Ready, and genuine P2 validation,
seven citations, actual M11 abstention and persistent traces/SSE survived targeted service restarts.
Old failed p1-dev migration Jobs are retained historical artifacts, not hidden or relabeled successful.
Full results/versions/limitations are in docs/evidence/phase2/member1 and handoffs/P2-M1.md.

Default-deny ingress/egress remains active. Only tools(M5) has public TCP443 egress; private/link-local/
reserved IP ranges are excluded. Explicit DNS and required internal service paths are allowed. Same-source
M5 external TCP/fetch succeeded; scouts/KB/profile external attempts timed out; internal calls and KB-only
DB permissions passed. Reproduce: `python docs/evidence/phase2/member1/reproduce_networkpolicy.py`.
Kubernetes enforces the mandatory runtime network boundary. Compose retains its supported development
bridge because Docker Desktop internal bridges prevented published localhost access in an actual test;
Compose is not claimed to provide Kubernetes NetworkPolicy enforcement.

`python scripts/verify_phase2_runtime.py --mode kubernetes --output .runtime/p2/recheck.json` runs real
workflow/restart tests. `kubectl --context kind-idea-p1 -n idea-validator get pods,jobs,cronjobs,pvc` inspects
actual status. Port-forward svc/ui 8081:8080 for the browser. No secrets in URLs or committed output.
Actual cgroup memory/CPU counters cover12 Ready project workloads after smoke; they are not capacity or
representative-load results. HPA/metrics-server/Jenkins/scans/final operational hardening remain later scope.
