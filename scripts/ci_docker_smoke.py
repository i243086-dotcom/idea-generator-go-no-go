"""Probe a real image's non-root process and health on an isolated, temporary network.

This is startup verification. Missing upstream dependencies may make /ready return 503;
no successful readiness or application integration is inferred from that result.
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import subprocess
import time
from pathlib import Path


def smoke(image: str, service: str, output: Path, *, wait_seconds: float = 60) -> int:
    suffix = secrets.token_hex(6)
    name = f"ci-startup-{service}-{suffix}"
    network = f"ci-startup-{suffix}"
    env = os.environ.copy()
    generated = secrets.token_hex(32)
    env.update(INTERNAL_SERVICE_TOKEN=generated, JWT_SECRET=secrets.token_hex(32),
               DATABASE_URL="postgresql+psycopg://ci:startup-only@127.0.0.1:9/ci_startup",
               REDIS_URL="redis://127.0.0.1:9/0", PROFILE_URL="http://profile:8000",
               ORCHESTRATOR_URL="http://orchestrator:8000", VERDICT_URL="http://verdict:8000",
               AGENTOPS_URL="http://agentops:8000")
    secret_values = [env[k] for k in ("INTERNAL_SERVICE_TOKEN", "JWT_SECRET", "DATABASE_URL")]

    def redact(value: str) -> str:
        for secret in secret_values:
            value = value.replace(secret, "<redacted>")
        return value

    def docker(*args: str, check: bool = True) -> str:
        result = subprocess.run(["docker", *args], capture_output=True, text=True,
                                env=env, timeout=120)
        if check and result.returncode:
            raise RuntimeError(redact(result.stderr.strip() or result.stdout.strip()))
        return result.stdout.strip()

    report: dict[str, object] = {"service": service, "image": image, "scope": "isolated startup",
                                 "readiness_scope": "dependencies deliberately unavailable",
                                 "probe_transport": "real HTTP on container loopback"}
    created_network = False
    created_container = False
    try:
        docker("network", "create", "--internal", network)
        created_network = True
        port = "8080" if service == "ui" else "8000"
        args = ["run", "--detach", "--name", name, "--network", network]
        for key in ("INTERNAL_SERVICE_TOKEN", "JWT_SECRET", "DATABASE_URL", "REDIS_URL",
                    "PROFILE_URL", "ORCHESTRATOR_URL", "VERDICT_URL", "AGENTOPS_URL"):
            args += ["--env", key]  # Values stay out of shell arguments/logs.
        if service == "ui":
            # nginx resolves the proxy name on startup; no requests are sent to this alias.
            args += ["--add-host", "gateway:127.0.0.1"]
        docker(*args, image)
        created_container = True
        def probe(path: str) -> int:
            url = f"http://127.0.0.1:{port}{path}"
            if service == "ui":
                docker("exec", name, "wget", "--spider", "-q", url)
                return 200  # wget success requires a successful real HTTP response.
            code = ("import urllib.request, urllib.error\n"
                    "try:\n"
                    f" print(urllib.request.urlopen({url!r}, timeout=40).status)\n"
                    "except urllib.error.HTTPError as exc:\n print(exc.code)\n")
            return int(docker("exec", name, "python", "-c", code))
        deadline = time.monotonic() + wait_seconds
        while True:
            running = docker("inspect", "--format", "{{.State.Running}}", name)
            if running != "true":
                raise RuntimeError("Container exited before health succeeded")
            try:
                if probe("/health") == 200:
                    report["health_status"] = 200
                    break
            except RuntimeError:
                pass
            if time.monotonic() >= deadline:
                raise RuntimeError("Health endpoint did not return 200 before deadline")
            time.sleep(1)
        uid = docker("exec", name, "id", "-u")
        report["uid"] = uid
        if not uid.isdecimal() or int(uid) == 0:
            raise RuntimeError("Application container must run as a non-root user")
        status = probe("/ready")
        report["ready_status"] = status
        if status not in (200, 503):
            raise RuntimeError(f"Readiness endpoint returned unexpected HTTP {status}")
        report["result"] = "passed startup; readiness dependency integration not asserted"
        result = 0
    except (OSError, RuntimeError, subprocess.SubprocessError, KeyError, ValueError) as exc:
        report["result"] = "failed"
        report["error"] = redact(str(exc))
        result = 1
    finally:
        if created_container:
            # uvicorn diagnostics use stderr; capture both streams for failure evidence.
            logs = subprocess.run(["docker", "logs", name], capture_output=True, text=True,
                                  timeout=30)
            report["logs"] = redact(logs.stdout + logs.stderr)
            docker("rm", "--force", name, check=False)
        if created_network:
            docker("network", "rm", network, check=False)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("service")
    parser.add_argument("image")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    return smoke(args.image, args.service, args.output)


if __name__ == "__main__":
    raise SystemExit(main())
