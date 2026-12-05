"""Add missing ignored Phase2 development secret; preserve every existing value."""

import secrets
from pathlib import Path

from dotenv import dotenv_values


def main() -> None:
    path = Path(".env")
    if not path.exists():
        raise SystemExit("Create the existing Phase1 development environment first")
    values = dotenv_values(path)
    if not values.get("KB_DB_PASSWORD"):
        with path.open("a", encoding="utf-8") as output:
            output.write("\nKB_DB_PASSWORD=" + secrets.token_hex(32) + "\n")
        print("Added ignored KB runtime credential; existing values preserved, secret withheld")
    else:
        print("Existing KB runtime credential preserved")


if __name__ == "__main__":
    main()
