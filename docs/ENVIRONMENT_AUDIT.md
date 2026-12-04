# Environment audit and required setup

**Current Phase 1 update:** Phase 0 rows/recommendations below are historical. Routine official free tool installation was authorized for P1 and performed; current actual versions are in docs/evidence/phase1/member1/installed-tools.txt and installation outcomes in AI_COORDINATION/handoffs/P1-M1.md. Python 3.12.10, Node 24.23.0/npm 11.21.3, kind 0.33.0, real Docker engine/Compose and kind/Calico subset now work. GitHub PRs #2/#3 are merged, baseline b08e944 accepted. Main still needs required status checks configured by administrator.

Audited 4 December 2026, Asia/Karachi, in `D:\SCD_Project\idea-generator-go-no-go`. Actual sanitized command output: [environment.txt](evidence/phase0/member1/environment.txt). The first sandbox attempts denied Git metadata writes, network sockets and CIM queries; read-only/effect-scoped elevated retries succeeded. The initial sandbox authentication error was environmental, not evidence that the actual keyring login was invalid. No credentials, full environment dumps, machine identifiers or private requirement contents are stored.

| Check | Observed result |
|---|---|
| Initial repository | main tracking origin/main; one initial commit 798f6719b6bdef7fcff193f41cd6f6622bf6aeb7; only README.md and .gitignore tracked |
| Pre-existing work | Only untracked docs/requirements/ with all three mandatory originals; fully read, preserved and excluded from Git |
| Remote/fetch | HTTPS origin i243086-dotcom/idea-generator-go-no-go; elevated git fetch origin succeeded; main exists |
| Branch | feat/p0-m1-foundation created from fetched origin/main; tracked-file tree clean before switch |
| Identity | Git user.name and user.email configured; personal values omitted from public audit |
| Git/GitHub CLI | Git 2.56.1.windows.1; gh 2.105.0 (2026-11-17) |
| Authentication/access | Keyring authentication works outside sandbox; current account ADMIN; public repository; m-shaheer-shoaib has push permission |
| Protection | One approving review, stale reviews dismissed, admin enforcement enabled; required_status_checks was null at audit |
| Issue | P0-M1 issue #1 created; https://github.com/i243086-dotcom/idea-generator-go-no-go/issues/1 |
| Python | 3.11.9 on PATH; elevated launcher py -0p lists 3.15 and 3.11 (paths redacted); sandbox launcher initially reported no installed Pythons; approved 3.12 not found in elevated list |
| Node/npm | Both not found on PATH |
| Docker/Compose | Docker CLI 29.9.2 a82e528; Compose v5.6.1; Linux engine named pipe missing, daemon unavailable |
| WSL | Default Ubuntu-24.04, default WSL version 2; Ubuntu and docker-desktop stopped. WSL1 unsupported warning is not a WSL2 failure |
| Kubernetes | kubectl v1.36.1, Kustomize v5.8.1; no current context; no cluster verified |
| kind | Not found on PATH |
| RAM | TotalVisibleMemorySize 16,436,192 KiB (~15.67 GiB); free 6,970,348 KiB (~6.65 GiB) in first elevated sample; volatile, see later raw audit |
| CPU | Intel Core i5-10310U @ 1.70GHz, 4 cores/8 logical processors |
| Disk | D: size 64,486,371,328 bytes (~60.06 GiB), free 22,964,178,944 bytes (~21.39 GiB) at sample |
| GPU | Intel UHD Graphics, reported AdapterRAM 1,073,741,824 bytes; shared-memory report does not imply dedicated CUDA VRAM. nvidia-smi not found |
| Existing services/files | No application, manifests, dependency manifests, Compose, Jenkinsfile, model or service source on fetched main. Docker unavailable/no Kubernetes context: runtime services cannot be verified |

## Historical Phase 0 setup recommendations (superseded by P1 authorization/outcomes)

No system-wide installation was performed. Humans must approve and execute installations; restart terminals/VS Code after PATH changes. These actions prepare later phases and do not authorize module implementation.

1. Python 3.12: obtain the 64-bit installer from [official Python 3.12.10 release](https://www.python.org/downloads/release/python-31210/) (last 3.12 full maintenance release with standard Windows installer); choose per-user installation and Python launcher, then `py -3.12 --version`. Reopen terminal; normally no OS restart. Alternative for current 3.12 security patch: use the approved `python:3.12-slim` container once Docker runs and pin a maintained digest in the assigned implementation. Patch/security compatibility requires review; do not silently replace the approved Python minor version. Create project-local venv later: `py -3.12 -m venv .venv`.
2. Node/npm: open [official Node download](https://nodejs.org/en/download), choose Windows x64 LTS installer and include npm; follow [npm installation guidance](https://docs.npmjs.com/downloading-and-installing-node-js-and-npm/). Human installer approval/UAC may be required; reopen VS Code/terminal, then `node --version` and `npm --version`. Usually no OS reboot. Pin the chosen LTS/tool versions with Vite when assigned, after compatibility checks.
3. Docker already installed: open Docker Desktop from Start, wait for Linux engine ready, enable WSL2 backend/Ubuntu integration if prompted; run `docker info` and `docker compose version`. Human interaction required. Reboot only if Desktop/WSL requests it. Do not reinstall before checking the existing installation.
4. WSL2 is present: no reinstall indicated. If Docker reports an outdated kernel, human runs `wsl --update`, then `wsl --shutdown` after saving WSL work and restarts Desktop. This interrupts WSL processes; human approval required. Reboot only when requested by Windows. Recheck `wsl --status` and `wsl --list --verbose`.
5. kind: [official Windows AMD64 instructions](https://kind.sigs.k8s.io/docs/user/quick-start/) provide v0.33.0 binary. A human can run `New-Item -ItemType Directory -Force "$env:LOCALAPPDATA\Programs\kind"`, `curl.exe -Lo "$env:LOCALAPPDATA\Programs\kind\kind.exe" https://kind.sigs.k8s.io/dl/v0.33.0/kind-windows-amd64`, then invoke `& "$env:LOCALAPPDATA\Programs\kind\kind.exe" version`. Verify the release checksum before use and add that directory to user PATH in Windows Environment Variables. Per-user install needs no admin or reboot; reopen terminal for persistent PATH. Confirm a compatible kind/node/CNI version matrix before cluster creation. No cluster creation is part of P0-M1.
6. kubectl is installed. After future approved cluster creation with an enforcing CNI, verify `kubectl config current-context`, `kubectl get nodes`, then real M5/non-M5 policy tests. Existing context is unset, so do not assume NetworkPolicy works. Choosing/installing Calico/Cilium must follow the reviewed architecture and assigned deployment task.
7. Training GPU: no CUDA GPU verified. Human must arrange free Colab/Kaggle or approved external GPU, licenses and artifact transfer; no paid resource provisioned. CPU-only/quantized serving is a proposed compatibility option, not a replacement for required training.
8. GitHub: no reauthentication needed after successful elevated audit. Human administrator must add `foundation-check` as a required main check once it appears, retain review and admin enforcement. Later replace/extend required checks with full project pipeline. Member 2 must review this PR. Jenkins, GHCR credentials and test-cluster setup await future assigned tasks; no system installation is requested for this foundation.

## Compatibility and evidence limits

Full stack cannot be validated while engine/context/tools are unavailable. All dependency/runtime tests are NOT RUN, and no service health/deployment/evaluation claim is made. RAM/disk constrain simultaneous full cluster, Jenkins and CPU model serving; measure actual workloads before setting limits and discuss disk capacity with coordinator. Alternatives and undecided domain rules are in ARCHITECTURE.md; no silent architecture changes.
