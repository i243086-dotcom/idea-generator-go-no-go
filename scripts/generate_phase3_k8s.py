"""Generate reviewable Phase 3 Kubernetes manifests with default-deny-compatible links."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "k8s" / "base"
TOKEN = {"secretKeyRef": {"name": "app-secrets", "key": "INTERNAL_SERVICE_TOKEN"}}
SERVICES = {
    "scorer": {"M5_SCORING_URL": "http://tools:8000/hosted/generate", "M5_SCORING_CONTRACT_APPROVED": "0"},
    "validators": {"SCORER_URL": "http://scorer:8000"},
    "critic": {},
    "ideation": {},
}


def deployment(name: str, settings: dict[str, str]) -> dict:
    env = [{"name": "INTERNAL_SERVICE_TOKEN", "valueFrom": TOKEN}]
    env += [{"name": key, "value": value} for key, value in settings.items()]
    return {
        "apiVersion": "apps/v1", "kind": "Deployment",
        "metadata": {"name": name, "namespace": "idea-validator"},
        "spec": {
            "replicas": 1, "selector": {"matchLabels": {"app": name}},
            "template": {"metadata": {"labels": {"app": name}}, "spec": {
                "automountServiceAccountToken": False,
                "securityContext": {"runAsNonRoot": True, "runAsUser": 10001,
                                    "runAsGroup": 10001, "seccompProfile": {"type": "RuntimeDefault"}},
                "containers": [{
                    "name": name, "image": f"idea-{name}:p3-dev", "imagePullPolicy": "Never",
                    "ports": [{"containerPort": 8000}], "env": env,
                    "securityContext": {"allowPrivilegeEscalation": False,
                                        "readOnlyRootFilesystem": True,
                                        "capabilities": {"drop": ["ALL"]}},
                    "resources": {"requests": {"cpu": "25m", "memory": "64Mi"},
                                  "limits": {"cpu": "500m", "memory": "768Mi" if name == "scorer" else "256Mi"}},
                    "livenessProbe": {"httpGet": {"path": "/health", "port": 8000},
                                      "initialDelaySeconds": 5},
                    # M10 can serve explicit abstentions without an approved model.
                    # Its own /ready remains 503 until a real backend is available.
                    "readinessProbe": {"httpGet": {"path": "/health" if name == "scorer" else "/ready", "port": 8000},
                                       "initialDelaySeconds": 5},
                }],
            }},
        },
    }


def service(name: str) -> dict:
    return {"apiVersion": "v1", "kind": "Service",
            "metadata": {"name": name, "namespace": "idea-validator"},
            "spec": {"selector": {"app": name}, "ports": [{"port": 8000, "targetPort": 8000}]}}


def policy(source: str, target: str) -> list[dict]:
    selector = {"matchLabels": {"app": source}}
    peer = {"podSelector": {"matchLabels": {"app": target}}}
    return [
        {"apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy",
         "metadata": {"name": f"p3-egress-{source}-to-{target}", "namespace": "idea-validator"},
         "spec": {"podSelector": selector, "policyTypes": ["Egress"],
                  "egress": [{"to": [peer], "ports": [{"protocol": "TCP", "port": 8000}]}]}},
        {"apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy",
         "metadata": {"name": f"p3-ingress-{target}-from-{source}", "namespace": "idea-validator"},
         "spec": {"podSelector": {"matchLabels": {"app": target}}, "policyTypes": ["Ingress"],
                  "ingress": [{"from": [{"podSelector": selector}],
                               "ports": [{"protocol": "TCP", "port": 8000}]}]}},
    ]


items = [obj for name, settings in SERVICES.items() for obj in (deployment(name, settings), service(name))]
for src, dst in [("orchestrator", "validators"), ("orchestrator", "critic"),
                 ("orchestrator", "ideation"), ("orchestrator", "analyst"),
                 ("validators", "scorer"), ("scorer", "tools")]:
    items.extend(policy(src, dst))
(ROOT / "phase3.yaml").write_text(json.dumps({"apiVersion": "v1", "kind": "List", "items": items}, indent=2) + "\n")
