"""Generate the checked-in executable notebook without adding notebook dependencies."""

import json
from pathlib import Path


def notebook() -> dict[str, object]:
    cells: list[dict[str, object]] = []

    def markdown(text: str) -> None:
        cells.append({"cell_type": "markdown", "metadata": {}, "source": text.splitlines(True)})

    def code(text: str) -> None:
        cells.append(
            {
                "cell_type": "code",
                "metadata": {},
                "execution_count": None,
                "outputs": [],
                "source": text.splitlines(True),
            }
        )

    markdown("""# M10t Qwen QLoRA — genuine approved data only
AI-assisted implementation; no GPU, training or performance result is pre-populated.
Sign into Colab, select a free GPU runtime, then execute in order. Stop if no GPU.
Do not upload secrets/private profiles. Use a pseudonymous corpus-authorized dataset.
Capture GPU/dependency output, the release gate, training loss and comparison table.
""")
    code("""import importlib
import importlib.metadata
import json
import pathlib
import shutil
import subprocess
import sys

import torch
subprocess.run(["nvidia-smi"], check=True)
assert torch.cuda.is_available(), "Allocate a free GPU; do not train on the laptop CPU"
print({"python": sys.version, "torch": torch.__version__, "cuda": torch.version.cuda,
       "gpu": torch.cuda.get_device_name(0), "free_gpu_bytes": torch.cuda.mem_get_info()[0],
       "storage_free": shutil.disk_usage("/content").free})
""")
    markdown(
        "## Exact source and persistent checkpoint directory\nMount Drive interactively. Set the reviewed 40-character implementation commit before cloning."
    )
    code("""import os

from google.colab import drive, files
drive.mount("/content/drive")
REPO_COMMIT = "88a3482d9a18964c00fb416dc40be71cfa73e019"
assert len(REPO_COMMIT) == 40 and all(c in "0123456789abcdef" for c in REPO_COMMIT)
subprocess.run(["git", "clone", "https://github.com/i243086-dotcom/idea-generator-go-no-go", "/content/project"], check=True)
subprocess.run(["git", "-C", "/content/project", "checkout", "--detach", REPO_COMMIT], check=True)
os.chdir("/content/project")
sys.path.insert(0, os.getcwd())
RUN = pathlib.Path("/content/drive/MyDrive/scd-m10t/run")
RUN.mkdir(parents=True, exist_ok=True)
""")
    markdown(
        "## Install pinned libraries while preserving CUDA PyTorch\nRun pip check; resolve actual runtime conflicts before proceeding. No claim of tested Colab compatibility."
    )
    code("""torch_before = torch.__version__
subprocess.run([sys.executable, "-m", "pip", "install", "-r", "jobs/finetune/requirements-training.txt",
                "pydantic[email]==2.11.4", "httpx==0.28.1", "PyYAML==6.0.2"], check=True)
subprocess.run([sys.executable, "-m", "pip", "check"], check=True)
for package in ["transformers", "peft", "accelerate", "datasets", "bitsandbytes"]:
    importlib.import_module(package)
assert importlib.metadata.version("torch") == torch_before
versions = {p: importlib.metadata.version(p) for p in
            ["torch", "transformers", "peft", "accelerate", "datasets", "bitsandbytes"]}
(RUN / "environment.json").write_text(json.dumps(versions, indent=2))
print(versions)
""")
    markdown(
        "## Upload approved dataset and verify transfer hash\nObtain approved.json and its SHA256 from Member 1. Do not fill permission or human fields without actual review."
    )
    code("""from jobs.finetune.dataset import load
from services.scorer.core import BASE_MODEL, BASE_REVISION, sha256
uploaded = files.upload()
DATASET = pathlib.Path("/content/approved.json")
assert "approved.json" in uploaded
DATASET.write_bytes(uploaded["approved.json"])
EXPECTED_SHA256 = "REPLACE_WITH_ACTUAL_APPROVED_DATASET_SHA256"
assert sha256(DATASET) == EXPECTED_SHA256
data = load(DATASET)
gate = data.training_gate()
print(json.dumps(gate, indent=2))
assert gate["ready"], "Stop: genuine data/permissions/human-review requirements not met"
""")
    markdown(
        "## Tokenizer, QLoRA forward smoke, training and resume\nThe pipeline checks assistant boundaries, rejects oversized examples, loads pinned NF4 Qwen, runs an actual forward pass, then trains. Checkpoints persist in Drive. Use an actual checkpoint path to resume."
    )
    code("""from transformers import AutoTokenizer

from jobs.finetune.train import run
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, revision=BASE_REVISION)
assert tokenizer.chat_template
print({"base_model": BASE_MODEL, "revision": BASE_REVISION})
RESUME = None  # e.g. str(RUN / "checkpoint-100"), only if actually present
run(DATASET, RUN, resume=RESUME, max_length=2048, epochs=2)
print((RUN / "adapter/metadata.json").read_text())
""")
    markdown(
        "## Base versus fine-tuned held-out evaluation\nEach subprocess releases model memory. Hosted evaluation happens separately on Member 1's laptop after permission; copy that genuine prediction file here to compare. Never label missing hosted results as zero."
    )
    code("""import gc
gc.collect()
torch.cuda.empty_cache()
for mode in ["base", "finetuned"]:
    command = [sys.executable, "-m", "jobs.finetune.evaluate", str(DATASET), str(RUN / f"{mode}.json"), "--mode", mode]
    if mode == "finetuned":
        command += ["--adapter", str(RUN / "adapter")]
    subprocess.run(command, check=True)
subprocess.run([sys.executable, "-m", "jobs.finetune.evaluate", str(DATASET), str(RUN / "comparison.json"),
                "--mode", "report", "--predictions", str(RUN / "base.json"), str(RUN / "finetuned.json")], check=True)
print((RUN / "comparison.json").read_text())
""")
    markdown(
        "## Adapter export, merge validation and transfer\nSave the adapter and measured metadata first. Merge requires enough RAM/disk. GGUF conversion is a separate pinned llama.cpp command in README; CPU compatibility is verified only after real deployment."
    )
    code("""subprocess.run([sys.executable, "-m", "jobs.finetune.artifacts", "manifest", str(RUN / "adapter")], check=True)
subprocess.run([sys.executable, "-m", "jobs.finetune.artifacts", "verify", str(RUN / "adapter")], check=True)
subprocess.run([sys.executable, "-m", "jobs.finetune.artifacts", "merge", str(RUN / "adapter"),
                "--output", str(RUN / "merged")], check=True)
archive = shutil.make_archive(str(RUN.parent / "m10-adapter"), "zip", RUN / "adapter")
print({"adapter_archive": archive, "sha256": sha256(pathlib.Path(archive)), "run_directory": str(RUN)})
files.download(archive)
""")
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


if __name__ == "__main__":
    Path("jobs/finetune/colab.ipynb").write_text(json.dumps(notebook(), indent=2), encoding="utf-8")
