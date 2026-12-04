"""Discover all implemented backend source and runtime images without a module allow-list."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

BACKEND_ROOTS = {"schemas", "services", "jobs", "eval", "tests"}
CI_SCRIPTS = {"ci_scope.py", "ci_docker_smoke.py", "export_schemas.py",
              "check_manifests.py", "deploy_p1.py"}


def repository_files(root: Path) -> list[Path]:
    output = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=root
    )
    return sorted({Path(name.decode()) for name in output.split(b"\0") if name})


def is_test(path: Path) -> bool:
    return ("tests" in path.parts or path.name == "conftest.py"
            or path.name.startswith("test_") or path.name.endswith("_test.py"))


def python_sources(files: list[Path], *, production: bool) -> list[str]:
    return [p.as_posix() for p in files if p.suffix in {".py", ".pyi"}
            and (p.parts[0] in BACKEND_ROOTS or
                 (p.parent == Path("scripts") and p.name in CI_SCRIPTS))
            and (not production or not is_test(p))]


def runtime_services(files: list[Path]) -> list[str]:
    services = set()
    for path in files:
        if len(path.parts) < 3 or path.parts[0] != "services" or path.parts[1] == "common":
            continue  # common is an explicitly shared library, not a deployable module.
        if (path.name in {"Dockerfile", "package.json", "pyproject.toml", "requirements.txt"}
                or (path.suffix in {".py", ".pyi"} and path.name != "__init__.py")):
            services.add(path.parts[1])
    return sorted(services)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("check", choices=["inventory", "lint", "types"])
    parser.add_argument("--github-output", type=Path)
    args = parser.parse_args()
    root = Path.cwd()
    files = repository_files(root)
    lint = python_sources(files, production=False)
    types = python_sources(files, production=True)
    services = runtime_services(files)
    print(json.dumps({"runtime_services": services, "lint_files": lint, "type_files": types},
                     indent=2), flush=True)
    if not lint or not types or not services:
        parser.error("Expected implemented backend code and runtime services")
    if args.check == "inventory":
        missing = [name for name in services if not (root / "services" / name / "Dockerfile").is_file()]
        if missing:
            print("Introduced service lacks Dockerfile: " + ", ".join(missing), file=sys.stderr)
            return 1
        if args.github_output:
            with args.github_output.open("a", encoding="utf-8") as stream:
                stream.write("services=" + json.dumps(services) + "\n")
        return 0
    command = ([sys.executable, "-m", "ruff", "check", *lint] if args.check == "lint"
               else [sys.executable, "-m", "mypy", *types])
    return subprocess.call(command, cwd=root)


if __name__ == "__main__":
    raise SystemExit(main())
