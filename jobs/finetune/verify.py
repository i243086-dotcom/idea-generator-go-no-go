"""Record genuine command outcomes for this task without environment/credential dumps."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def main() -> int:
    output = Path("docs/evidence/phase3/member2")
    output.mkdir(parents=True, exist_ok=True)
    commands = {
        "pytest": [sys.executable, "-m", "pytest", "-q", "-rs"],
        "owned-lint": [sys.executable, "-m", "ruff", "check", "services/scorer", "jobs/finetune"],
        "scope-lint": [sys.executable, "-m", "scripts.ci_scope", "lint"],
        "scope-types": [sys.executable, "-m", "scripts.ci_scope", "types"],
        "owned-types": [sys.executable, "-m", "mypy", "services/scorer", "jobs/finetune"],
        "schema": [sys.executable, "-m", "scripts.export_schemas", "--check"],
        "foundation": [sys.executable, "-m", "scripts.check_foundation"],
        "whitespace": ["git", "diff", "--check"],
    }
    report: dict[str, object] = {
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "scope": "working tree implementation; synthetic tests, not GPU/model/hosted integration",
        "results": {},
    }
    results = {}
    for name, command in commands.items():
        result = subprocess.run(command, capture_output=True, text=True, timeout=300)
        log = result.stdout + result.stderr
        for key in ("POSTGRES_PASSWORD", "INTERNAL_SERVICE_TOKEN", "JWT_SECRET", "GEMINI_API_KEY"):
            value = os.getenv(key)
            if value:
                log = log.replace(value, "<redacted>")
        (output / f"{name}.txt").write_text(log, encoding="utf-8")
        results[name] = {"command": command, "exit_code": result.returncode, "log": f"{name}.txt"}
        print(f"{name}: {result.returncode}", flush=True)
    report["results"] = results
    (output / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return int(any(r["exit_code"] for r in results.values()))


if __name__ == "__main__":
    raise SystemExit(main())
