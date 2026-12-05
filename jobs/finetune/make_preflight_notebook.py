"""Build a no-training Colab companion pinned to a published source revision."""

import argparse
import json
from pathlib import Path
from typing import Any


def notebook(revision: str) -> dict[str, Any]:
    if len(revision) != 40 or any(c not in "0123456789abcdef" for c in revision):
        raise ValueError("exact implementation revision required")
    cells = []

    def add(kind: str, text: str) -> None:
        cell: dict[str, Any] = {"cell_type": kind, "metadata": {}, "source": text.splitlines(True)}
        if kind == "code":
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)

    add(
        "markdown",
        """# M10 public-base preflight — NO TRAINING
Run CPU cells 1–3 before reserving a GPU. Sign in and mount Drive yourself.
No corpus, Gemini credential, labels or dataset authorization is required for public-base checks.
All output starts empty. The GPU cell releases its runtime in finally, even on failure.
Do not use Run all on the separate training notebook until genuine data is approved.
""",
    )
    add(
        "code",
        f'''import importlib.metadata
import json
import os
import pathlib
import subprocess
import sys

from google.colab import drive

drive.mount("/content/drive")
SOURCE_REVISION = "{revision}"
ROOT = pathlib.Path("/content/m10-preflight")
if not ROOT.exists():
    subprocess.run(["git", "clone", "https://github.com/i243086-dotcom/idea-generator-go-no-go", str(ROOT)], check=True)
subprocess.run(["git", "-C", str(ROOT), "checkout", "--detach", SOURCE_REVISION], check=True)
os.chdir(ROOT)
OUT = pathlib.Path("/content/drive/MyDrive/scd-m10t-preflight")
OUT.mkdir(parents=True, exist_ok=True)
CACHE = OUT / "hf-cache"
print({{"source": SOURCE_REVISION, "reports": str(OUT)}})
''',
    )
    add(
        "markdown",
        "## CPU cell 2 — dependencies and tokenizer\nPreserve installed CUDA torch; verify imports in a fresh process. No weights or GPU loading.",
    )
    add(
        "code",
        """torch_before = importlib.metadata.version("torch")
subprocess.run([sys.executable, "-m", "pip", "install", "-r", "jobs/finetune/requirements-training.txt", "Jinja2==3.1.6"], check=True)
assert importlib.metadata.version("torch") == torch_before
subprocess.run([sys.executable, "-m", "pip", "check"], check=True)
subprocess.run([sys.executable, "-c", "import torch, transformers, peft, accelerate, datasets, bitsandbytes; print('Required imports passed')"], check=True)
versions = subprocess.check_output([sys.executable, "-m", "pip", "freeze"], text=True)
(OUT / "resolved-requirements.txt").write_text(versions)
subprocess.run([sys.executable, "-m", "jobs.finetune.preflight", "tokenizer", "--cache", str(CACHE), "--output", str(OUT / "tokenizer.json")], check=True)
print((OUT / "tokenizer.json").read_text())
""",
    )
    add(
        "markdown",
        "## CPU cell 3 — optional complete public-base download\nSeveral GB, at least10GiB free. Cache persists in your task Drive folder for the GPU switch. This is a download/hash check, not model inference.",
    )
    add(
        "code",
        """subprocess.run([sys.executable, "-m", "jobs.finetune.preflight", "download", "--cache", str(CACHE), "--output", str(OUT / "base-download.json")], check=True)
print((OUT / "base-download.json").read_text())
""",
    )
    add(
        "markdown",
        """## GPU cell 4 — bounded NF4 forward/inference smoke only
Only after CPU preparation succeeds: Runtime → Change runtime type → available free GPU.
The runtime may restart: rerun cell1 and cell2, then this cell (cached download need not repeat).
Watch the cell; do not leave it idle. Capture actual GPU/VRAM/result. It automatically disconnects
in finally; if execution is interrupted before finally, use Runtime → Disconnect and delete runtime.
No optimizer, Trainer, dataset, labels, adapter or training call exists in this notebook.
""",
    )
    add(
        "code",
        """from google.colab import runtime

try:
    subprocess.run(["nvidia-smi"], check=True)
    subprocess.run([sys.executable, "-m", "jobs.finetune.preflight", "gpu", "--cache", str(CACHE), "--output", str(OUT / "gpu-smoke.json")], check=True)
    print((OUT / "gpu-smoke.json").read_text())
finally:
    print("Reports persisted in task Drive folder; releasing runtime now.")
    runtime.unassign()
""",
    )
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("revision")
    args = parser.parse_args()
    Path("jobs/finetune/colab-preflight.ipynb").write_text(
        json.dumps(notebook(args.revision), indent=2), encoding="utf-8"
    )
