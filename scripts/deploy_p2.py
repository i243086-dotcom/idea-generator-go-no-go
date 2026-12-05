"""Apply only authorized project resources to existing kind; preserve databases/volumes.

Image/model builds and actual verification remain separate. Credentials pass via stdin only.
"""

import argparse
import json
import re
import subprocess
from pathlib import Path

from dotenv import dotenv_values

CONTEXT = "kind-idea-p1"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9-]{7,40}", args.tag):
        raise SystemExit("Use a tested immutable commit tag")
    values = dotenv_values(".env")
    values["KB_DATABASE_URL"] = (
        "postgresql+psycopg://kb_app:"
        + str(values.get("KB_DB_PASSWORD", ""))
        + "@postgres:5432/idea_generator"
    )
    values["KB_OWNER_DATABASE_URL"] = (
        "postgresql+psycopg://app:"
        + str(values.get("POSTGRES_PASSWORD", ""))
        + "@postgres:5432/idea_generator"
    )
    secret = json.loads(Path("k8s/base/secret.template.json").read_text())
    for key in secret["stringData"]:
        if not values.get(key) or len(str(values[key])) < 24:
            raise SystemExit("Required private configuration missing: " + key)
        secret["stringData"][key] = values[key]
    prefix = ["kubectl", "--context", CONTEXT]
    subprocess.run(prefix + ["apply", "-f", "k8s/base/namespace.yaml"], check=True)
    subprocess.run(
        prefix + ["apply", "--server-side", "-f", "-"],
        input=json.dumps(secret),
        text=True,
        check=True,
    )
    rendered = subprocess.check_output(["kubectl", "kustomize", "k8s/base"], text=True)
    rendered = re.sub(
        r"idea-([a-z]+):p[12]-dev", lambda match: "idea-" + match[1] + ":" + args.tag, rendered
    )
    rendered = rendered.replace("name: profile-migrate", "name: profile-migrate-" + args.tag)
    rendered = rendered.replace("name: kb-migrate\n", "name: kb-migrate-" + args.tag + "\n")
    subprocess.run(prefix + ["apply", "-f", "-"], input=rendered, text=True, check=True)
    print(
        "Applied Phase2 manifests. Actual migration, rollout, corpus import, policies and workflow must still be verified."
    )


if __name__ == "__main__":
    main()
