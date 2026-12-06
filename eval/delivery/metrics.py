"""Install the official metrics-server in the isolated lab with verified, pinned TLS trust."""

from __future__ import annotations

import base64
import hashlib
import ipaddress
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
import yaml
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from eval.delivery.__main__ import kube, run


def main() -> None:
    os.environ.setdefault("KUBECONFIG", str(Path(".runtime/p4/kubeconfig").resolve()))
    node = json.loads(kube("get", "node", "idea-p4-control-plane", "-o", "json"))
    address = next(
        row["address"] for row in node["status"]["addresses"] if row["type"] == "InternalIP"
    )
    leaf = run(
        ["docker", "exec", "idea-p4-control-plane", "cat", "/var/lib/kubelet/pki/kubelet.crt"]
    )
    cert = x509.load_pem_x509_certificate(leaf.encode())
    san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    if "idea-p4-control-plane" in san.get_values_for_type(x509.DNSName):
        preference = "Hostname"
    elif ipaddress.ip_address(address) in san.get_values_for_type(x509.IPAddress):
        preference = "InternalIP"
    else:
        raise RuntimeError(
            "kubelet serving certificate lacks a verified node identity; no TLS bypass allowed"
        )
    now = datetime.now(timezone.utc)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "idea-p4-metrics-ca")])
    ca = (
        x509.CertificateBuilder()
        .subject_name(ca_name)
        .issuer_name(ca_name)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=7))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .sign(ca_key, hashes.SHA256())
    )
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "metrics-server.kube-system.svc")])
    serving = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(ca_name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=7))
        .add_extension(
            x509.SubjectAlternativeName(
                [
                    x509.DNSName(value)
                    for value in (
                        "metrics-server",
                        "metrics-server.kube-system.svc",
                        "metrics-server.kube-system.svc.cluster.local",
                    )
                ]
            ),
            critical=False,
        )
        .sign(ca_key, hashes.SHA256())
    )
    pem = serving.public_bytes(serialization.Encoding.PEM)
    private = key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    )
    kube(
        "-n",
        "kube-system",
        "apply",
        "-f",
        "-",
        data=json.dumps(
            {
                "apiVersion": "v1",
                "kind": "Secret",
                "metadata": {"name": "idea-p4-metrics-tls", "namespace": "kube-system"},
                "type": "kubernetes.io/tls",
                "data": {
                    "tls.crt": base64.b64encode(pem).decode(),
                    "tls.key": base64.b64encode(private).decode(),
                },
            }
        ),
    )
    kube(
        "-n",
        "kube-system",
        "apply",
        "-f",
        "-",
        data=json.dumps(
            {
                "apiVersion": "v1",
                "kind": "ConfigMap",
                "metadata": {"name": "idea-p4-kubelet-trust", "namespace": "kube-system"},
                "data": {"kubelet.crt": leaf},
            }
        ),
    )
    with httpx.Client(timeout=60, follow_redirects=True, trust_env=False) as client:
        release = client.get(
            "https://api.github.com/repos/kubernetes-sigs/metrics-server/releases/latest"
        )
        release.raise_for_status()
        url = next(
            asset["browser_download_url"]
            for asset in release.json()["assets"]
            if asset["name"] == "components.yaml"
        )
        response = client.get(url)
        response.raise_for_status()
    resources: list[dict[str, Any]] = list(yaml.safe_load_all(response.text))
    for resource in resources:
        if resource["kind"] == "APIService":
            resource["spec"].pop("insecureSkipTLSVerify", None)
            resource["spec"]["caBundle"] = base64.b64encode(
                ca.public_bytes(serialization.Encoding.PEM)
            ).decode()
        if resource["kind"] == "Deployment":
            pod = resource["spec"]["template"]["spec"]
            container = pod["containers"][0]
            container["args"] = [
                arg
                for arg in container["args"]
                if not arg.startswith("--kubelet-preferred-address-types")
            ]
            container["args"] += [
                "--kubelet-preferred-address-types=" + preference,
                "--kubelet-certificate-authority=/etc/kubelet-trust/kubelet.crt",
                "--tls-cert-file=/etc/metrics-tls/tls.crt",
                "--tls-private-key-file=/etc/metrics-tls/tls.key",
            ]
            container.setdefault("volumeMounts", []).extend(
                [
                    {"name": "kubelet-trust", "mountPath": "/etc/kubelet-trust", "readOnly": True},
                    {"name": "metrics-tls", "mountPath": "/etc/metrics-tls", "readOnly": True},
                ]
            )
            pod.setdefault("volumes", []).extend(
                [
                    {"name": "kubelet-trust", "configMap": {"name": "idea-p4-kubelet-trust"}},
                    {"name": "metrics-tls", "secret": {"secretName": "idea-p4-metrics-tls"}},
                ]
            )
            pod["hostAliases"] = [{"ip": address, "hostnames": ["idea-p4-control-plane"]}]
    kube(
        "-n",
        "kube-system",
        "apply",
        "-f",
        "-",
        data=json.dumps({"apiVersion": "v1", "kind": "List", "items": resources}),
    )
    kube("wait", "--for=condition=Available", "apiservice/v1beta1.metrics.k8s.io", "--timeout=180s")
    output = {
        "release": release.json()["tag_name"],
        "manifest_url": url,
        "manifest_sha256": hashlib.sha256(response.content).hexdigest(),
        "kubelet_leaf_sha256": cert.fingerprint(hashes.SHA256()).hex(),
        "tls_verification_disabled": False,
        "temporary_serving_certificate_days": 7,
        "top": kube("top", "pods", "--containers"),
    }
    path = Path("docs/evidence/phase4/member2/metrics-server.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(
        "Verified metrics API with explicit kubelet trust and aggregation CA; no insecure TLS flags"
    )


if __name__ == "__main__":
    main()
