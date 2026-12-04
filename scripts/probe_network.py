"""Real P1 policy checks: allowed internal call and denied lateral/external connections."""
import subprocess

PREFIX = ["kubectl", "--context", "kind-idea-p1", "-n", "idea-validator", "exec"]


def probe(workload: str, command: list[str], expected_success: bool, label: str) -> None:
    result = subprocess.run([*PREFIX, "deploy/" + workload, "--", *command], capture_output=True, text=True)
    passed = (result.returncode == 0) == expected_success
    if not expected_success:
        passed = passed and any(marker in (result.stdout + result.stderr).lower() for marker in ("timed out", "timeout"))
    print(f"{'PASS' if passed else 'FAIL'}: {label}; native exit={result.returncode}")
    print((result.stdout + result.stderr).strip())
    if not passed:
        raise SystemExit(1)


probe("gateway", ["python", "-c", "import urllib.request; print(urllib.request.urlopen('http://profile:8000/health', timeout=3).read().decode())"], True, "gateway -> profile allowed")
probe("ui", ["wget", "-q", "-T", "3", "-O", "-", "http://profile:8000/health"], False, "UI -> profile direct denied")
probe("profile", ["python", "-c", "import socket; socket.create_connection(('1.1.1.1',443),timeout=3); print('unexpected internet access')"], False, "non-M5 profile external TCP denied")
print("M5 positive-egress comparison NOT RUN: M5 is a later module. This is subset policy evidence only.")
