"""Provision only the owned Phase4 lab, private credentials and namespace-limited Jenkins access."""

import json
import os
import secrets
from pathlib import Path

import yaml

from eval.delivery.__main__ import CONTEXT, NAMESPACE, bootstrap, kube, run


def main() -> None:
    runtime = Path(".runtime/p4")
    os.environ["KUBECONFIG"] = str((runtime / "kubeconfig").resolve())
    namespace = {
        "apiVersion": "v1",
        "kind": "Namespace",
        "metadata": {"name": NAMESPACE, "labels": {"project": "idea-phase4"}},
    }
    kube("apply", "-f", "-", data=json.dumps(namespace))
    kube(
        "apply",
        "-f",
        "-",
        data=json.dumps(
            {
                "apiVersion": "v1",
                "kind": "ConfigMap",
                "metadata": {"name": "phase4-owner", "namespace": NAMESPACE},
                "data": {"project": "idea-phase4"},
            }
        ),
    )
    bootstrap()
    resources = [
        {
            "apiVersion": "v1",
            "kind": "ServiceAccount",
            "metadata": {"name": "jenkins-delivery", "namespace": NAMESPACE},
            "automountServiceAccountToken": False,
        },
        {
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "Role",
            "metadata": {"name": "jenkins-delivery", "namespace": NAMESPACE},
            "rules": [
                {
                    "apiGroups": ["", "apps", "batch", "autoscaling"],
                    "resources": [
                        "pods",
                        "pods/log",
                        "services",
                        "configmaps",
                        "secrets",
                        "persistentvolumeclaims",
                        "deployments",
                        "replicasets",
                        "statefulsets",
                        "jobs",
                        "cronjobs",
                        "horizontalpodautoscalers",
                    ],
                    "verbs": ["get", "list", "watch", "create", "update", "patch"],
                },
                {"apiGroups": [""], "resources": ["pods/portforward"], "verbs": ["create"]},
            ],
        },
        {
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "RoleBinding",
            "metadata": {"name": "jenkins-delivery", "namespace": NAMESPACE},
            "subjects": [
                {"kind": "ServiceAccount", "name": "jenkins-delivery", "namespace": NAMESPACE}
            ],
            "roleRef": {
                "apiGroup": "rbac.authorization.k8s.io",
                "kind": "Role",
                "name": "jenkins-delivery",
            },
        },
    ]
    kube(
        "apply",
        "-f",
        "-",
        data=json.dumps({"apiVersion": "v1", "kind": "List", "items": resources}),
    )
    token = kube("create", "token", "jenkins-delivery", "--duration=12h").strip()
    original = yaml.safe_load((runtime / "kubeconfig").read_text(encoding="utf-8"))
    cluster = next(item["cluster"] for item in original["clusters"] if item["name"] == CONTEXT)
    config = {
        "apiVersion": "v1",
        "kind": "Config",
        "current-context": CONTEXT,
        "clusters": [
            {
                "name": CONTEXT,
                "cluster": {
                    "server": "https://idea-p4-control-plane:6443",
                    "certificate-authority-data": cluster["certificate-authority-data"],
                },
            }
        ],
        "users": [{"name": "jenkins-delivery", "user": {"token": token}}],
        "contexts": [
            {
                "name": CONTEXT,
                "context": {"cluster": CONTEXT, "user": "jenkins-delivery", "namespace": NAMESPACE},
            }
        ],
    }
    (runtime / "jenkins-kubeconfig.json").write_text(json.dumps(config), encoding="utf-8")
    authfile = runtime / "jenkins-auth.json"
    if not authfile.exists():
        auth = {"user": "phase4-admin", "password": secrets.token_urlsafe(36)}
        descriptor = os.open(authfile, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w") as stream:
            json.dump(auth, stream)
    auth = json.loads(authfile.read_text())
    (runtime / "jenkins.env").write_text(
        "P4_JENKINS_USER="
        + auth["user"]
        + "\nP4_JENKINS_PASSWORD="
        + auth["password"]
        + "\nJAVA_OPTS=-Djenkins.install.runSetupWizard=false\nKUBECONFIG=/run/p4/kubeconfig.json\n",
        encoding="utf-8",
    )
    # Private loopback registry; no global Docker insecure-registry change or exposed listener.
    run(["docker", "volume", "create", "--label", "project=idea-phase4", "idea-p4-registry-data"])
    try:
        run(["docker", "inspect", "idea-p4-registry"])
    except RuntimeError:
        run(
            [
                "docker",
                "run",
                "--rm",
                "--user",
                "0",
                "--entrypoint",
                "sh",
                "-v",
                "idea-p4-registry-data:/var/lib/registry",
                "registry:2.8.3",
                "-c",
                "chown 10001:10001 /var/lib/registry",
            ]
        )
        run(
            [
                "docker",
                "run",
                "-d",
                "--name",
                "idea-p4-registry",
                "--label",
                "project=idea-phase4",
                "--user",
                "10001:10001",
                "--network",
                "kind",
                "-p",
                "127.0.0.1:5001:5000",
                "-v",
                "idea-p4-registry-data:/var/lib/registry",
                "registry:2.8.3",
            ]
        )
    mirror = runtime / "hosts.toml"
    mirror.write_text(
        '[host."http://idea-p4-registry:5000"]\n  capabilities = ["pull", "resolve"]\n'
    )
    run(
        [
            "docker",
            "exec",
            "idea-p4-control-plane",
            "mkdir",
            "-p",
            "/etc/containerd/certs.d/localhost:5001",
        ]
    )
    run(
        [
            "docker",
            "cp",
            str(mirror),
            "idea-p4-control-plane:/etc/containerd/certs.d/localhost:5001/hosts.toml",
        ]
    )
    print(
        "Provisioned dedicated lab, loopback-only non-root registry and12h namespace-limited Jenkins credential; no secrets printed"
    )


if __name__ == "__main__":
    main()
