"""Offline package integrity and fail-closed dataset release regression tests."""

import ast
import hashlib
import json
import zipfile
from pathlib import Path

from jobs.finetune.colab_package import build, notebook


def test_notebook_compiles_and_gates_training() -> None:
    cells = [c for c in notebook()["cells"] if c["cell_type"] == "code"]
    assert len(cells) == 8
    for cell in cells:
        ast.parse("".join(cell["source"]))
        assert cell["outputs"] == [] and cell["execution_count"] is None
    assert "assert gate['ready']" in "".join(cells[2]["source"])
    assert "jobs.finetune.train" in "".join(cells[4]["source"])
    assert "--resume" in "".join(cells[4]["source"])


def test_missing_dataset_package_integrity(tmp_path: Path) -> None:
    manifest = build(tmp_path)
    assert manifest["dataset_ready"] is False
    with zipfile.ZipFile(tmp_path / "p3c-colab-package.zip") as archive:
        names = archive.namelist()
        assert "data/approved.json" not in names
        assert json.loads(archive.read("data/STATUS.json"))["ready"] is False
        assert "schemas/models.py" in names
        assert "jobs/finetune/requirements-training.txt" in names
        assert "TRAINING_CONFIG.json" in names
        for name, digest in manifest["sha256"].items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest
        assert not any(".env" in n or n.endswith(".safetensors") for n in names)
        assert not any(Path(n).name.startswith("test_") for n in names)
    assert (tmp_path / "PACKAGE_SHA256.txt").read_text().strip() == hashlib.sha256(
        (tmp_path / "p3c-colab-package.zip").read_bytes()
    ).hexdigest()


def test_synthetic_data_remains_blocked(tmp_path: Path) -> None:
    from jobs.finetune.test_dataset import fixture

    dataset = tmp_path / "synthetic.json"
    dataset.write_text(json.dumps(fixture()), encoding="utf-8")
    manifest = build(tmp_path / "output", dataset)
    assert manifest["dataset_ready"] is False
    with zipfile.ZipFile(tmp_path / "output/p3c-colab-package.zip") as archive:
        assert "data/approved.json" not in archive.namelist()
        assert "data/prepared-not-approved.json" in archive.namelist()
        assert json.loads(archive.read("data/STATUS.json"))["ready"] is False
