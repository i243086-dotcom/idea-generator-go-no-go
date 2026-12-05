"""Explicit OFFLINE artifact import/build step. Runtime services never download models."""

import argparse
import hashlib
import json
from pathlib import Path

import httpx


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".runtime/rag-models"))
    args = parser.parse_args()
    manifest = json.loads(Path("config/rag-models.json").read_text())
    with httpx.Client(timeout=120, follow_redirects=True, trust_env=False) as client:
        for alias, model in manifest.items():
            folder = args.output / alias
            folder.mkdir(parents=True, exist_ok=True)
            for filename in ["onnx/model.onnx", "tokenizer.json", "config.json", "README.md"]:
                target = folder / Path(filename).name
                if target.is_file() and (
                    filename != "onnx/model.onnx"
                    or hashlib.sha256(target.read_bytes()).hexdigest() == model["onnx_sha256"]
                ):
                    continue
                url = f"https://huggingface.co/{model['repository']}/resolve/{model['revision']}/{filename}"
                with client.stream("GET", url) as response:
                    response.raise_for_status()
                    with target.with_suffix(".partial").open("wb") as output:
                        for chunk in response.iter_bytes():
                            output.write(chunk)
                downloaded = target.with_suffix(".partial")
                if (
                    filename == "onnx/model.onnx"
                    and hashlib.sha256(downloaded.read_bytes()).hexdigest() != model["onnx_sha256"]
                ):
                    raise RuntimeError("Model checksum mismatch; refusing artifact")
                downloaded.replace(target)
            license_text = client.get("https://www.apache.org/licenses/LICENSE-2.0.txt")
            license_text.raise_for_status()
            (folder / "LICENSE").write_bytes(license_text.content)
            (folder / "manifest.json").write_text(json.dumps(model, indent=2) + "\n")
            print("Prepared licensed pinned artifact:", alias, model["revision"])


if __name__ == "__main__":
    main()
