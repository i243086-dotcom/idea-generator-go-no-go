"""Reproducibly export canonical JSON Schemas; --check detects stale exports."""
import argparse
import json
from pathlib import Path

from pydantic import BaseModel, TypeAdapter

import schemas


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = Path(__file__).resolve().parents[1] / "schemas" / "json"
    output.mkdir(exist_ok=True)
    stale = []
    for name in schemas.__all__:
        model = getattr(schemas, name)
        if isinstance(model, type) and issubclass(model, BaseModel):
            schema = model.model_json_schema()
        elif name == "DimensionResult":
            schema = TypeAdapter(model).json_schema()
        else:
            continue
        text = json.dumps(schema, indent=2, sort_keys=True) + "\n"
        target = output / (name + ".json")
        if args.check:
            if not target.exists() or target.read_text(encoding="utf-8") != text:
                stale.append(name)
        else:
            target.write_text(text, encoding="utf-8")
    if stale:
        raise SystemExit("Stale JSON schemas: " + ", ".join(stale))
    print("JSON schema exports are current" if args.check else "JSON schemas exported")


if __name__ == "__main__":
    main()
