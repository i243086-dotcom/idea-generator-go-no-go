"""Build a credential-free Colab handoff; missing/unapproved data remains blocked."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path
from typing import Any


def notebook() -> dict[str, Any]:
    cells: list[dict[str, Any]] = []

    def add(kind: str, text: str) -> None:
        cell: dict[str, Any] = {
            "id": f"p3c-{len(cells):02d}",
            "cell_type": kind,
            "metadata": {},
            "source": text.splitlines(True),
        }
        if kind == "code":
            cell.update(outputs=[], execution_count=None)
        cells.append(cell)

    add(
        "markdown",
        """# Phase3C — approved-data QLoRA execution
Free GPU only. No key, billing, hosted labels or post-training integration.
Execute cells in order; never continue past a failed integrity/release check.
Notebook outputs are initially empty. Training is not claimed by this package.
""",
    )
    add(
        "code",
        """import hashlib
import importlib.metadata
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import zipfile

from google.colab import drive, files

drive.mount('/content/drive')
WORK = pathlib.Path('/content/drive/MyDrive/SCD-P3C')
WORK.mkdir(parents=True, exist_ok=True)
uploaded = files.upload()  # select p3c-colab-package.zip only
assert 'p3c-colab-package.zip' in uploaded
archive = pathlib.Path('/content/p3c-colab-package.zip')
archive.write_bytes(uploaded['p3c-colab-package.zip'])
ROOT = pathlib.Path(tempfile.mkdtemp(prefix='p3c-package-', dir='/content'))
with zipfile.ZipFile(archive) as z:
    for entry in z.infolist():
        target = (ROOT / entry.filename).resolve()
        assert target.is_relative_to(ROOT.resolve()) and not entry.filename.startswith('/')
        assert (entry.external_attr >> 16) & 0o170000 != 0o120000, 'Symlink not allowed'
    z.extractall(ROOT)
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
os.environ['HF_HOME'] = str(WORK / 'hf-home')
manifest = json.loads((ROOT / 'MANIFEST.json').read_text())
for name, expected in manifest['sha256'].items():
    target = (ROOT / name).resolve()
    assert target.is_relative_to(ROOT.resolve())
    assert hashlib.sha256(target.read_bytes()).hexdigest() == expected, name
print('Package integrity PASS; source', manifest['source_commit'])
""",
    )
    add(
        "markdown",
        "## 2 — Environment\nStop if no free GPU is assigned. Install in this Colab runtime only, preserving CUDA torch.",
    )
    add(
        "code",
        """import torch

subprocess.run(['nvidia-smi'], check=True)
assert torch.cuda.is_available(), 'Select an available free GPU before continuing'
print({'gpu': torch.cuda.get_device_name(0), 'torch': torch.__version__, 'cuda': torch.version.cuda,
       'free_gpu_bytes': torch.cuda.mem_get_info()[0], 'free_disk_bytes': shutil.disk_usage('/content').free})
torch_version = importlib.metadata.version('torch')
subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'jobs/finetune/requirements-training.txt',
                'pydantic[email]==2.11.4', 'httpx==0.28.1', 'PyYAML==6.0.2', 'Jinja2==3.1.6'], check=True)
assert importlib.metadata.version('torch') == torch_version
subprocess.run([sys.executable, '-m', 'pip', 'check'], check=True)
(WORK / 'resolved-requirements.txt').write_text(subprocess.check_output([sys.executable, '-m', 'pip', 'freeze'], text=True))
""",
    )
    add(
        "markdown",
        "## 3 — Actual approved dataset\nIf not bundled, select the genuine approved.json. Do not rename unlabeled data to bypass checks.",
    )
    add(
        "code",
        """from jobs.finetune.dataset import load
from jobs.finetune.pipeline import export
from services.scorer.core import sha256

DATA = ROOT / 'data/approved.json'
if not DATA.exists():
    supplied = files.upload()  # approved.json, after actual human review/authorization
    assert 'approved.json' in supplied, 'Approved data is required; stop here'
    DATA.parent.mkdir(exist_ok=True)
    DATA.write_bytes(supplied['approved.json'])
data = load(DATA)
gate = data.training_gate()
(WORK / 'dataset-validation.json').write_text(json.dumps(gate, indent=2))
print(json.dumps(gate, indent=2))
assert gate['ready'], 'STOP: genuine data, labels, human reviews or permissions incomplete'
frozen = WORK / 'approved.json'
if frozen.exists():
    assert sha256(frozen) == sha256(DATA), 'Different dataset in this persistent run directory'
else:
    shutil.copy2(DATA, frozen)
DATA = frozen
export(data, WORK / 'released', ROOT / 'rubrics')
(WORK / 'dataset-sha256.txt').write_text(sha256(DATA))
print('RELEASE PASS; frozen dataset SHA256', sha256(DATA))
""",
    )
    add(
        "markdown",
        "## 4 — Pinned model, tokenizer and NF4 forward smoke\nNo training yet. This uses the existing preflight and saves measured results.",
    )
    add(
        "code",
        """subprocess.run([sys.executable, '-m', 'jobs.finetune.preflight', 'gpu',
                '--cache', str(WORK / 'hf-home/hub'), '--output', str(WORK / 'model-smoke.json')], check=True)
print((WORK / 'model-smoke.json').read_text())
""",
    )
    add(
        "markdown",
        "## 5 — Train or resume\nPersistent epoch checkpoints; interrupted sessions automatically select the latest actual checkpoint. Never press this cell twice concurrently.",
    )
    add(
        "code",
        """RUN = WORK / 'run'
checkpoints = sorted(RUN.glob('checkpoint-*'), key=lambda p: int(p.name.split('-')[-1]))
command = [sys.executable, '-m', 'jobs.finetune.train', str(DATA), str(RUN), '--epochs', '2', '--max-length', '2048']
if (RUN / 'adapter/metadata.json').exists():
    print('Completed adapter already present; not retraining')
else:
    if checkpoints:
        command += ['--resume', str(checkpoints[-1])]
        print('Resuming', checkpoints[-1])
    with (WORK / 'training-console.log').open('a') as log:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        assert process.stdout is not None
        for line in process.stdout:
            print(line, end='')
            log.write(line)
            log.flush()
        assert process.wait() == 0, 'Training failed; preserve log/checkpoints'
print((RUN / 'adapter/metadata.json').read_text())
""",
    )
    add(
        "markdown",
        "## 6 — Identical held-out comparison\nEach subprocess releases its model memory. Raw invalid outputs/failures remain visible.",
    )
    add(
        "code",
        """for mode in ('base', 'finetuned'):
    command = [sys.executable, '-m', 'jobs.finetune.evaluate', str(DATA), str(WORK / (mode + '.json')), '--mode', mode]
    if mode == 'finetuned':
        command += ['--adapter', str(RUN / 'adapter')]
    subprocess.run(command, check=True)
subprocess.run([sys.executable, '-m', 'jobs.finetune.evaluate', str(DATA), str(WORK / 'comparison.json'),
                '--mode', 'report', '--predictions', str(WORK / 'base.json'), str(WORK / 'finetuned.json')], check=True)
print((WORK / 'comparison.md').read_text())
""",
    )
    add(
        "markdown",
        "## 7 — Return artifacts\nNo merging, deployment or StageB integration. Save/download results before releasing runtime.",
    )
    add(
        "code",
        """from huggingface_hub import hf_hub_download
from services.scorer.core import BASE_MODEL, BASE_REVISION

license_file = hf_hub_download(BASE_MODEL, 'LICENSE', revision=BASE_REVISION)
shutil.copy2(license_file, RUN / 'adapter/LICENSE')
subprocess.run([sys.executable, '-m', 'jobs.finetune.artifacts', 'manifest', str(RUN / 'adapter')], check=True)
subprocess.run([sys.executable, '-m', 'jobs.finetune.artifacts', 'verify', str(RUN / 'adapter')], check=True)
RETURN = WORK / 'return'
RETURN.mkdir(exist_ok=True)
shutil.copytree(RUN / 'adapter', RETURN / 'adapter', dirs_exist_ok=True)
for name in ('dataset-validation.json', 'dataset-sha256.txt', 'model-smoke.json', 'training-console.log',
             'base.json', 'finetuned.json', 'comparison.json', 'comparison.md', 'resolved-requirements.txt'):
    if (WORK / name).exists():
        shutil.copy2(WORK / name, RETURN / name)
for name in ('run.json', 'resolved-requirements.txt'):
    if (RUN / name).exists():
        shutil.copy2(RUN / name, RETURN / ('training-' + name))
archive = pathlib.Path(shutil.make_archive(str(WORK / 'p3c-training-results'), 'zip', RETURN))
(WORK / 'p3c-training-results.sha256').write_text(sha256(archive))
print('COMPLETE: results saved in Drive', archive, 'SHA256', sha256(archive))
files.download(str(archive))
files.download(str(WORK / 'p3c-training-results.sha256'))
""",
    )
    add(
        "markdown",
        "## 8 — Release GPU\nAfter downloads finish, run the final cell. Interrupted? Use Runtime → Disconnect and delete runtime instead.",
    )
    add(
        "code",
        """from google.colab import runtime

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


def build(output: Path, dataset: Path | None = None) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=True)
    files: dict[str, bytes] = {}
    tracked = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
    for name in tracked:
        if name and name.startswith(
            ("jobs/finetune/", "schemas/", "services/scorer/", "services/common/", "rubrics/")
        ):
            if Path(name).suffix in {".py", ".json", ".yaml", ".txt", ".md"} and not Path(
                name
            ).name.startswith("test_"):
                files[name] = Path(name).read_bytes()
    for name in ("jobs/__init__.py", "services/__init__.py", "jobs/finetune/colab_package.py"):
        files[name] = Path(name).read_bytes()
    status: dict[str, Any] = {"ready": False, "failures": ["Actual approved dataset not supplied"]}
    if dataset:
        from jobs.finetune.dataset import load

        data = load(dataset)
        status = data.training_gate()
        files["data/" + ("approved.json" if status["ready"] else "prepared-not-approved.json")] = (
            dataset.read_bytes()
        )
    files["data/STATUS.json"] = json.dumps(status, indent=2).encode()
    files["TRAINING_CONFIG.json"] = json.dumps(
        {
            "entrypoint": "jobs.finetune.train",
            "epochs": 2,
            "max_length": 2048,
            "seed": 42,
            "lora_rank": 16,
            "lora_alpha": 32,
            "lora_dropout": 0.05,
            "learning_rate": 0.0002,
            "quantization": "NF4 double quantization, FP16 compute",
            "batch_size": 1,
            "gradient_accumulation_steps": 8,
            "checkpoint_strategy": "epoch",
            "save_total_limit": 2,
            "load_best_model_at_end": True,
            "configuration_source": "jobs/finetune/train.py; notebook CLI epochs/max-length",
        },
        indent=2,
    ).encode()
    document = json.dumps(notebook(), indent=2).encode()
    files["p3c-training.ipynb"] = document
    guide = Path("jobs/finetune/P3C_INSTRUCTIONS.md")
    if guide.exists():
        files["READ_ME_FIRST.md"] = guide.read_bytes()
    manifest = {
        "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip(),
        "dataset_ready": bool(status["ready"]),
        "sha256": {
            name: hashlib.sha256(content).hexdigest() for name, content in sorted(files.items())
        },
    }
    files["MANIFEST.json"] = json.dumps(manifest, indent=2).encode()
    archive = output / "p3c-colab-package.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in sorted(files.items()):
            z.writestr(name, content)
    (output / "p3c-training.ipynb").write_bytes(document)
    (output / "PACKAGE_SHA256.txt").write_text(
        hashlib.sha256(archive.read_bytes()).hexdigest() + "\n"
    )
    (output / "DATASET_STATUS.json").write_text(json.dumps(status, indent=2))
    if guide.exists():
        (output / "READ_ME_FIRST.md").write_bytes(guide.read_bytes())
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--dataset", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.dataset), indent=2))
