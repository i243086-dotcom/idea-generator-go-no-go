"""Actual isolated rollback, evaluation and resource measurements; no default-context mutations."""

from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from eval.delivery.__main__ import CONTEXT, NAMESPACE, kube

OUTPUT = Path("docs/evidence/phase4/member2")


def resources() -> dict[str, Any]:
    pods = json.loads(kube("get", "pods", "-o", "json"))["items"]
    rows = []
    try:
        top = kube("top", "pods", "--containers")
    except RuntimeError:
        top = None
    for pod in pods:
        if pod["status"]["phase"] != "Running":
            continue
        name = pod["metadata"]["name"]
        for container in pod["spec"]["containers"]:
            command = [
                "exec",
                name,
                "-c",
                container["name"],
                "--",
                "sh",
                "-c",
                "cat /sys/fs/cgroup/memory.current /sys/fs/cgroup/memory.peak /sys/fs/cgroup/cpu.stat",
            ]
            try:
                start = time.perf_counter()
                before = kube(*command).splitlines()
                time.sleep(1)
                after = kube(*command).splitlines()
                elapsed = time.perf_counter() - start
                first = int(
                    next(line.split()[1] for line in before if line.startswith("usage_usec "))
                )
                last = int(
                    next(line.split()[1] for line in after if line.startswith("usage_usec "))
                )
                rows.append(
                    {
                        "pod": name,
                        "container": container["name"],
                        "memory_bytes": int(after[0]),
                        "memory_peak_bytes": int(after[1]),
                        "cpu_millicores_sample": (last - first) / 1000 / elapsed,
                        "interval_seconds": elapsed,
                        "resources": container.get("resources"),
                        "method": "actual cgroup-v2 counters; short lab sample, not a capacity benchmark",
                    }
                )
            except (RuntimeError, ValueError, StopIteration):
                rows.append({"pod": name, "container": container["name"], "measurement": None})
    return {
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "namespace": NAMESPACE,
        "kubectl_top": top,
        "measurements": rows,
        "scope": "isolated thin-workflow lab",
    }


def rollback() -> dict[str, Any]:
    before = json.loads(kube("get", "deployment", "gateway", "-o", "json"))
    image = before["spec"]["template"]["spec"]["containers"][0]["image"]
    kube("rollout", "restart", "deployment/gateway")
    rolling = kube("rollout", "status", "deployment/gateway", "--timeout=120s")
    rolled = json.loads(kube("get", "deployment", "gateway", "-o", "json"))
    bad = image.rsplit(":", 1)[0] + ":deliberately-missing-p4-rollback"
    try:
        kube("set", "image", "deployment/gateway", "gateway=" + bad)
        try:
            kube("rollout", "status", "deployment/gateway", "--timeout=35s")
            failed = False
        except RuntimeError:
            failed = True
        observed = json.loads(kube("get", "pods", "-l", "app=gateway", "-o", "json"))
    finally:
        undo = kube("rollout", "undo", "deployment/gateway")
        recovered = kube("rollout", "status", "deployment/gateway", "--timeout=120s")
    after = json.loads(kube("get", "deployment", "gateway", "-o", "json"))
    if not failed or after["spec"]["template"]["spec"]["containers"][0]["image"] != image:
        raise RuntimeError("rollback verification did not restore the original image")
    return {
        "before_revision": before["metadata"]["annotations"]["deployment.kubernetes.io/revision"],
        "rolling_revision": rolled["metadata"]["annotations"]["deployment.kubernetes.io/revision"],
        "rolling_update": rolling,
        "controlled_bad_image": bad,
        "failure_observed": failed,
        "failed_rollout_pods": observed,
        "undo": undo,
        "recovery": recovered,
        "restored_image": image,
        "available_replicas": after["status"].get("availableReplicas", 0),
    }


def evaluation(sha: str, registry: str) -> dict[str, Any]:
    from eval.delivery.__main__ import validate_image

    validate_image(registry, sha)
    resource = json.loads(Path("k8s/base/agentops-evaluation-job.yaml").read_text())
    resource["metadata"]["namespace"] = NAMESPACE
    resource["metadata"]["name"] += "-" + sha[:12]
    container = resource["spec"]["template"]["spec"]["containers"][0]
    container["image"] = f"{registry}/agentops:{sha}"
    container["imagePullPolicy"] = "IfNotPresent"
    kube("apply", "-f", "-", data=json.dumps(resource))
    name = resource["metadata"]["name"]
    kube("wait", "--for=condition=complete", "job/" + name, "--timeout=180s")
    return {
        "job": json.loads(kube("get", "job", name, "-o", "json")),
        "logs": kube("logs", "job/" + name),
        "release_baseline": False,
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=["resources", "rollback", "evaluation"])
    p.add_argument("--sha")
    p.add_argument("--registry", default="localhost:5001/idea-p4")
    args = p.parse_args()
    os.environ.setdefault("KUBECONFIG", str(Path(".runtime/p4/kubeconfig").resolve()))
    if args.operation == "resources":
        result = resources()
    elif args.operation == "rollback":
        result = rollback()
    else:
        if not args.sha:
            p.error("--sha required for actual evaluation image")
        result = evaluation(args.sha, args.registry)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / f"kubernetes-{args.operation}.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    print("Verified", args.operation, "in", CONTEXT, NAMESPACE)


if __name__ == "__main__":
    main()
