"""Measure actual Phase 1 cgroup memory/CPU counters; snapshots do not prove load capacity."""
import json
import subprocess
from datetime import datetime, timezone

prefix = ["kubectl", "--context", "kind-idea-p1", "-n", "idea-validator"]
pods = json.loads(subprocess.check_output([*prefix, "get", "pods", "-o", "json"], text=True))["items"]
measurements = []
for item in pods:
    app = item["metadata"].get("labels", {}).get("app")
    if app not in {"gateway", "profile", "ui", "postgres", "redis", "orchestrator", "verdict", "agentops"} or item["status"]["phase"] != "Running":
        continue
    name = item["metadata"]["name"]
    command = [*prefix, "exec", name, "--", "sh", "-c", "cat /sys/fs/cgroup/memory.current; cat /sys/fs/cgroup/memory.peak; cat /sys/fs/cgroup/cpu.stat"]
    sample = subprocess.run(command, capture_output=True, text=True)
    measurements.append({"pod": name, "app": app, "image": item["spec"]["containers"][0]["image"], "ready": all(status.get("ready", False) for status in item["status"].get("containerStatuses", [])), "cgroup_native_exit": sample.returncode, "cgroup_counters": sample.stdout.strip(), "error": sample.stderr.strip() or None, "resources": item["spec"]["containers"][0].get("resources")})
print(json.dumps({"measured_at_utc": datetime.now(timezone.utc).isoformat(), "scope": "after synthetic Phase 1 validation/restart smoke; not representative full-system load", "measurements": measurements}, indent=2))
