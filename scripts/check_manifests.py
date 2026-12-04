"""Check rendered Kubernetes resource structure and security intent without a cluster."""
import json
import subprocess
from pathlib import Path

import yaml


def main() -> None:
    resources = list(yaml.safe_load_all(subprocess.check_output(["kubectl", "kustomize", "k8s/base"], text=True)))
    assert all(isinstance(item, dict) and item.get("apiVersion") and item.get("kind") and item.get("metadata", {}).get("name") for item in resources)
    policies = [item for item in resources if item["kind"] == "NetworkPolicy"]
    deny = next(item["spec"] for item in policies if item["metadata"]["name"] == "default-deny")
    assert deny == {"podSelector": {}, "policyTypes": ["Ingress", "Egress"]}
    for policy in policies:
        for rule in policy["spec"].get("egress", []):
            assert rule.get("to"), "No unrestricted egress permitted in P1"
            assert all("ipBlock" not in target for target in rule["to"]), "P1 has no external internet egress"
    for item in resources:
        if item["kind"] in ("Deployment", "StatefulSet", "Job"):
            pod = item["spec"]["template"]["spec"]
            assert pod.get("automountServiceAccountToken") is False
            for container in pod["containers"]:
                assert ":" in container["image"] and not container["image"].endswith(":latest")
                assert container["resources"]["requests"] and container["resources"]["limits"]
                if item["kind"] != "Job":
                    assert container.get("livenessProbe") and container.get("readinessProbe")
    secret = json.loads(Path("k8s/base/secret.template.json").read_text())
    assert set(secret["stringData"].values()) == {"REPLACE_FROM_IGNORED_ENV"}
    print(f"PASS: {len(resources)} rendered resources; probes, resource budgets, secret template and default-deny/explicit-only egress")


if __name__ == "__main__":
    main()
