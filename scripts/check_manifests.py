"""Check rendered Kubernetes resource structure and security intent without a cluster."""

import json
import subprocess
from pathlib import Path

import yaml


def main() -> None:
    resources = list(
        yaml.safe_load_all(subprocess.check_output(["kubectl", "kustomize", "k8s/base"], text=True))
    )
    assert all(
        isinstance(item, dict)
        and item.get("apiVersion")
        and item.get("kind")
        and item.get("metadata", {}).get("name")
        for item in resources
    )
    policies = [item for item in resources if item["kind"] == "NetworkPolicy"]
    deny = next(item["spec"] for item in policies if item["metadata"]["name"] == "default-deny")
    assert deny == {"podSelector": {}, "policyTypes": ["Ingress", "Egress"]}
    for policy in policies:
        for rule in policy["spec"].get("egress", []):
            assert rule.get("to"), "No unrestricted destination-less egress permitted"
            for target in rule["to"]:
                if "ipBlock" in target:
                    assert policy["spec"]["podSelector"] == {"matchLabels": {"app": "tools"}}, (
                        "Only M5 may have internet egress"
                    )
                    assert target["ipBlock"]["cidr"] == "0.0.0.0/0"
                    assert {
                        "10.0.0.0/8",
                        "172.16.0.0/12",
                        "192.168.0.0/16",
                        "127.0.0.0/8",
                        "169.254.0.0/16",
                    } <= set(target["ipBlock"]["except"])
                    assert rule["ports"] == [{"protocol": "TCP", "port": 443}], (
                        "M5 external access is HTTPS only"
                    )
    for item in resources:
        if item["kind"] in ("Deployment", "StatefulSet", "Job", "CronJob"):
            pod = (
                item["spec"]["jobTemplate"]["spec"]["template"]["spec"]
                if item["kind"] == "CronJob"
                else item["spec"]["template"]["spec"]
            )
            assert pod.get("automountServiceAccountToken") is False
            for container in pod["containers"]:
                assert ":" in container["image"] and not container["image"].endswith(":latest")
                assert container["resources"]["requests"] and container["resources"]["limits"]
                if item["kind"] not in ("Job", "CronJob"):
                    assert container.get("livenessProbe") and container.get("readinessProbe")
    secret = json.loads(Path("k8s/base/secret.template.json").read_text())
    assert set(secret["stringData"].values()) == {"REPLACE_FROM_IGNORED_ENV"}
    print(
        f"PASS: {len(resources)} rendered resources; probes, resource budgets, secret template and default-deny/explicit-only egress"
    )


if __name__ == "__main__":
    main()
