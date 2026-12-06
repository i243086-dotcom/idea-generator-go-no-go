"""Jenkins stages: SHA images, isolated thin-workflow staging, and human quality gates."""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

import httpx

from eval.retrieval.harness import Baseline, Corpus, Dataset, validate_dataset

CONTEXT = "kind-idea-p4"
NAMESPACE = "idea-p4"
SERVICES = ("profile", "gateway", "orchestrator", "verdict", "agentops")


def binary(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    if name == "gh":
        github = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "GitHub CLI/gh.exe"
        if github.is_file():
            return str(github)
    candidate = (
        Path(os.environ.get("LOCALAPPDATA", ""))
        / "Programs/DockerDesktop/resources/bin"
        / (name + ".exe")
    )
    if candidate.is_file():
        return str(candidate)
    raise FileNotFoundError(f"Required {name} executable unavailable")


def validate_image(registry: str, sha: str) -> None:
    if not re.fullmatch(r"[a-z0-9.-]+(?::[0-9]{1,5})?/[a-z0-9][a-z0-9_/-]*", registry):
        raise ValueError(
            "registry must be a configured host/project prefix, no shell or URL syntax"
        )
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("full actual commit SHA required")


def run(command: list[str], *, data: str | None = None) -> str:
    if command[0] in {"kubectl", "docker", "gh"}:
        command = [binary(command[0]), *command[1:]]
    result = subprocess.run(command, input=data, text=True, capture_output=True, timeout=1800)
    if result.returncode:
        # Never echo potentially secret Kubernetes bodies/credentials into Jenkins logs.
        detail = (
            result.stderr[-1500:] if data is None else "request body withheld for credential safety"
        )
        raise RuntimeError(
            f"{command[0]} {command[1]} failed with exit {result.returncode}: {detail}"
        )
    return result.stdout


def kube(*args: str, data: str | None = None) -> str:
    if os.name == "nt":
        # Own kind node only: bypass the broken Windows port-forwarder, never TLS verification.
        return run(
            [
                "docker",
                "exec",
                "-i",
                "idea-p4-control-plane",
                "kubectl",
                "--kubeconfig=/etc/kubernetes/admin.conf",
                "-n",
                NAMESPACE,
                *args,
            ],
            data=data,
        )
    return run(["kubectl", "--context", CONTEXT, "-n", NAMESPACE, *args], data=data)


def quality_inputs(directory: Path) -> tuple[Dataset, Corpus, Baseline]:
    dataset = Dataset.model_validate_json((directory / "dataset.json").read_text(encoding="utf-8"))
    corpus = Corpus.model_validate_json((directory / "corpus.json").read_text(encoding="utf-8"))
    baseline = Baseline.model_validate_json(
        (directory / "baseline.json").read_text(encoding="utf-8")
    )
    human_release_guard(dataset.provenance, len(dataset.queries))
    validate_dataset(dataset, corpus, release=True)
    if not baseline.approved_by.strip() or "provisional" in baseline.approved_by.casefold():
        raise ValueError("provisional approval is not a human release baseline")
    return dataset, corpus, baseline


def human_release_guard(provenance: str, query_count: int) -> None:
    if provenance != "human" or query_count < 20:
        raise ValueError("release requires at least20 genuinely human-verified retrieval queries")


def release_quality(directory: Path, output: Path) -> None:
    quality_inputs(directory)
    run(
        [
            sys.executable,
            "-m",
            "eval.retrieval",
            "--dataset",
            str(directory / "dataset.json"),
            "--corpus",
            str(directory / "corpus.json"),
            "--baseline",
            str(directory / "baseline.json"),
            "--adapter",
            "scripts.retrieval_adapter:search",
            "--modes",
            "lexical",
            "semantic",
            "hybrid",
            "reranked",
            "--k",
            str(quality_inputs(directory)[2].k),
            "--release",
            "--retriever-version",
            run(["git", "rev-parse", "HEAD"]).strip(),
            "--output",
            str(output),
        ]
    )


def bootstrap() -> None:
    # Only this dedicated namespace; no default context, unrelated databases or existing volumes.
    marker = json.loads(kube("get", "configmap", "phase4-owner", "-o", "json"))
    if marker.get("data", {}).get("project") != "idea-phase4":
        raise ValueError("dedicated namespace ownership marker required; provision first")
    found = kube("get", "secret", "app-secrets", "--ignore-not-found", "-o", "name")
    if found.strip():
        return
    password = secrets.token_urlsafe(32)
    body = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {"name": "app-secrets", "namespace": NAMESPACE},
        "type": "Opaque",
        "stringData": {
            "POSTGRES_PASSWORD": password,
            "INTERNAL_SERVICE_TOKEN": secrets.token_urlsafe(32),
            "JWT_SECRET": secrets.token_urlsafe(32),
            "DATABASE_URL": f"postgresql+psycopg://app:{password}@postgres:5432/idea_generator",
        },
    }
    kube("create", "-f", "-", data=json.dumps(body))


def render(registry: str, sha: str) -> list[dict[str, Any]]:
    validate_image(registry, sha)
    names = [
        "postgres",
        "postgres-service",
        "redis",
        "redis-service",
        "configmap",
        "engine-config",
        "migrate",
    ]
    for service in SERVICES:
        if service in {"agentops", "orchestrator"}:
            names.append(service + "-pvc")
        names.extend([service, service + "-service"])
    resources = []
    for name in names:
        item = json.loads(Path(f"k8s/base/{name}.yaml").read_text(encoding="utf-8"))
        item["metadata"]["namespace"] = NAMESPACE
        if name == "configmap":
            item["data"] = {
                key: value
                for key, value in item["data"].items()
                if key
                in {"PROFILE_URL", "ORCHESTRATOR_URL", "VERDICT_URL", "AGENTOPS_URL", "REDIS_URL"}
            }
        if name == "migrate":
            item["metadata"]["name"] += "-" + sha[:12]
        if item["kind"] in {"Deployment", "StatefulSet", "Job"}:
            for container in item["spec"]["template"]["spec"]["containers"]:
                for service in SERVICES:
                    if container["image"].startswith(f"idea-{service}:"):
                        container["image"] = f"{registry}/{service}:{sha}"
                        container["imagePullPolicy"] = "IfNotPresent"
        resources.append(item)
    return resources


def deploy(registry: str, sha: str) -> None:
    bootstrap()
    kube(
        "apply",
        "-f",
        "-",
        data=json.dumps({"apiVersion": "v1", "kind": "List", "items": render(registry, sha)}),
    )
    kube("wait", "--for=condition=complete", "job/profile-migrate-" + sha[:12], "--timeout=180s")
    for service in SERVICES:
        kube("rollout", "status", "deployment/" + service, "--timeout=180s")


def smoke() -> dict[str, Any]:
    forward = subprocess.Popen(
        [
            binary("kubectl"),
            "--context",
            CONTEXT,
            "-n",
            NAMESPACE,
            "port-forward",
            "service/gateway",
            "18080:8000",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        with httpx.Client(base_url="http://127.0.0.1:18080", timeout=45, trust_env=False) as client:
            for _ in range(30):
                try:
                    client.get("/ready").raise_for_status()
                    break
                except httpx.HTTPError:
                    time.sleep(1)
            else:
                raise RuntimeError("isolated gateway never became ready")
            user = {
                "email": f"p4-{uuid.uuid4().hex}@example.com",
                "password": secrets.token_urlsafe(24),
            }
            client.post("/auth/register", json=user).raise_for_status()
            login = client.post("/auth/login", json=user)
            login.raise_for_status()
            client.headers["Authorization"] = "Bearer " + login.json()["access_token"]
            client.put(
                "/profile",
                json={
                    "skills": ["Python"],
                    "interests": ["testing"],
                    "hours_per_week": 10,
                    "weeks_available": 8,
                    "team_size": 1,
                    "compute": "laptop",
                    "goal": "course_project",
                    "expected_version": 0,
                },
            ).raise_for_status()
            start = client.post(
                "/validate",
                headers={"Idempotency-Key": uuid.uuid4().hex},
                json={"idea_text": "CONTROLLED P4 thin-workflow smoke", "profile_version": 1},
            )
            start.raise_for_status()
            run_id = start.json()["run_id"]
            for _ in range(60):
                response = client.get("/runs/" + run_id)
                response.raise_for_status()
                record = response.json()
                if record["state"] in {"completed", "failed"}:
                    break
                time.sleep(1)
            if (
                record["state"] != "completed"
                or record["result"]["verdict"] != "INSUFFICIENT_EVIDENCE"
            ):
                raise RuntimeError("actual M2/M3/M11 thin workflow failed")
            return {
                "scope": "isolated actual thin workflow; no corpus/scorer/model claim",
                "run_id": run_id,
                "state": record["state"],
                "verdict": record["result"]["verdict"],
                "deployment_images": json.loads(kube("get", "deployments", "-o", "json")),
                "release_accepted": False,
            }
    finally:
        forward.terminate()
        forward.wait(timeout=10)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "operation", choices=["build", "push", "deploy", "smoke", "quality", "reject-provisional"]
    )
    p.add_argument("--registry", default="localhost:5001/idea-p4")
    p.add_argument("--sha")
    p.add_argument("--directory", type=Path)
    p.add_argument("--output", type=Path, default=Path(".runtime/p4/delivery.json"))
    args = p.parse_args()
    if args.operation == "reject-provisional":
        try:
            human_release_guard("ai_proposed", 20)
        except ValueError:
            print(
                "Actual release guard rejected controlled provisional-AI input; promotion blocked"
            )
            return 1
        return 0
    if args.operation == "quality":
        if args.directory is None:
            p.error("--directory with actual dataset/corpus/human baseline required")
        release_quality(args.directory, args.output)
        return 0
    if args.operation in {"build", "push", "deploy"}:
        if not args.sha:
            p.error("--sha required")
        validate_image(args.registry, args.sha)
        if args.operation == "deploy":
            deploy(args.registry, args.sha)
        else:
            for service in SERVICES:
                image = f"{args.registry}/{service}:{args.sha}"
                if args.operation == "build":
                    run(
                        [
                            "docker",
                            "build",
                            "--label",
                            "org.opencontainers.image.revision=" + args.sha,
                            "--build-arg",
                            "SOURCE_REVISION=" + args.sha,
                            "-f",
                            f"services/{service}/Dockerfile",
                            "-t",
                            image,
                            ".",
                        ]
                    )
                else:
                    run(["docker", "push", image])
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(smoke(), indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
