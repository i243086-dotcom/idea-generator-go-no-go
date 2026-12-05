"""Apply the authorized Phase 1 services to dedicated kind, preserving existing data volumes."""
import argparse
import json
import subprocess
from pathlib import Path

from dotenv import dotenv_values

CONTEXT = "kind-idea-p1"
NS = "idea-validator"


def kubectl(*args: str, data: str | None = None) -> None:
    subprocess.run(["kubectl", "--context", CONTEXT, *args], input=data, text=True, check=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", required=True, help="Verified image tag, normally git short SHA")
    args = parser.parse_args()
    values = dotenv_values(".env")
    template = json.loads(Path("k8s/base/secret.template.json").read_text())
    for key in template["stringData"]:
        value = values.get(key)
        if not value or len(value) < 24:
            raise SystemExit("Missing local secret " + key + "; run scripts/init_dev_env.py first")
        template["stringData"][key] = value
    kubectl("apply", "-f", "k8s/base/namespace.yaml")
    kubectl("apply", "--server-side", "-f", "-", data=json.dumps(template))
    rendered = subprocess.check_output(["kubectl", "kustomize", "k8s/base"], text=True)
    for service in ("profile", "gateway", "ui", "orchestrator", "verdict", "agentops"):
        rendered = rendered.replace(f"idea-{service}:p1-dev", f"idea-{service}:{args.tag}")
    # Immutable Job names are versioned by tag, preserving previous migration evidence.
    rendered = rendered.replace("name: profile-migrate", "name: profile-migrate-" + args.tag)
    kubectl("apply", "-f", "-", data=rendered)
    print("Applied Phase 1 services; actual rollout/readiness, persistence, policies and workflow must be verified separately.")


if __name__ == "__main__":
    main()
