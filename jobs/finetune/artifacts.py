"""Merge/export genuine adapters and checksum artifacts; never claim unexecuted compatibility."""

from __future__ import annotations

import argparse
import importlib
import json
import re
import subprocess
import sys
from pathlib import Path

from services.scorer.core import BASE_MODEL, BASE_REVISION, sha256


def inventory(directory: Path) -> dict[str, str]:
    return {
        p.relative_to(directory).as_posix(): sha256(p)
        for p in sorted(directory.rglob("*"))
        if p.is_file() and p.name != "checksums.json"
    }


def verify(directory: Path) -> None:
    expected = json.loads((directory / "checksums.json").read_text())
    if not expected or inventory(directory) != expected:
        raise ValueError("artifact inventory/checksums mismatch")


def merge(adapter: Path, output: Path) -> None:
    metadata = json.loads((adapter / "metadata.json").read_text())
    if metadata["base_revision"] != BASE_REVISION or metadata["kind"] != "lora_adapter":
        raise ValueError("adapter provenance mismatch")
    hf, peft = importlib.import_module("transformers"), importlib.import_module("peft")
    torch = importlib.import_module("torch")
    base = hf.AutoModelForCausalLM.from_pretrained(
        BASE_MODEL, revision=BASE_REVISION, torch_dtype=torch.float16, device_map="auto"
    )
    attached = peft.PeftModel.from_pretrained(base, adapter).eval()
    tokenizer = hf.AutoTokenizer.from_pretrained(adapter)
    inputs = tokenizer("JSON scoring model compatibility check", return_tensors="pt").to(
        attached.device
    )
    with torch.no_grad():
        before = attached(**inputs).logits.float().cpu()
    merged = attached.merge_and_unload().eval()
    with torch.no_grad():
        after = merged(**inputs).logits.float().cpu()
    difference = float((before - after).abs().max())
    if not torch.allclose(before, after, atol=0.1, rtol=0.02):
        raise RuntimeError("merged forward logits outside declared FP16 tolerance")
    output.mkdir(parents=True, exist_ok=True)
    merged.save_pretrained(output, safe_serialization=True)
    tokenizer.save_pretrained(output)
    (output / "metadata.json").write_text(
        json.dumps({**metadata, "kind": "merged_hf", "merge_max_logit_error": difference}, indent=2)
    )
    # Download original license/notice using the already-authorized offline Hub channel.
    hub = importlib.import_module("huggingface_hub")
    for name in ("LICENSE",):
        license_path = hub.hf_hub_download(BASE_MODEL, name, revision=BASE_REVISION)
        (output / name).write_bytes(Path(license_path).read_bytes())
    (output / "checksums.json").write_text(json.dumps(inventory(output), indent=2))
    verify(output)


def gguf(merged: Path, output: Path, llama_dir: Path, revision: str) -> None:
    verify(merged)
    if not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("exact reviewed llama.cpp commit required")
    actual = subprocess.check_output(
        ["git", "-C", str(llama_dir), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual != revision:
        raise ValueError("llama.cpp revision mismatch")
    if subprocess.check_output(["git", "-C", str(llama_dir), "status", "--porcelain"], text=True):
        raise ValueError("llama.cpp checkout must be clean")
    output.mkdir(parents=True, exist_ok=True)
    temporary = output / "model-f16.gguf"
    subprocess.run(
        [
            sys.executable,
            str(llama_dir / "convert_hf_to_gguf.py"),
            str(merged),
            "--outfile",
            str(temporary),
            "--outtype",
            "f16",
        ],
        check=True,
    )
    executable = llama_dir / "build" / "bin" / "llama-quantize"
    target = output / "model-q4_k_m.gguf"
    subprocess.run([str(executable), str(temporary), str(target), "Q4_K_M"], check=True)
    metadata = json.loads((merged / "metadata.json").read_text())
    manifest = {
        **metadata,
        "kind": "finetuned_gguf",
        "file": target.name,
        "sha256": sha256(target),
        "llama_cpp_revision": revision,
        "quantization": "Q4_K_M",
        "cpu_inference_verified": False,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2))
    (output / "LICENSE").write_bytes((merged / "LICENSE").read_bytes())
    (output / "checksums.json").write_text(json.dumps(inventory(output), indent=2))
    verify(output)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=["manifest", "verify", "merge", "gguf"])
    p.add_argument("input", type=Path)
    p.add_argument("--output", type=Path)
    p.add_argument("--llama-dir", type=Path)
    p.add_argument("--llama-revision")
    args = p.parse_args()
    if args.operation == "manifest":
        (args.input / "checksums.json").write_text(json.dumps(inventory(args.input), indent=2))
    elif args.operation == "verify":
        verify(args.input)
    elif args.operation == "merge":
        if not args.output:
            p.error("--output required")
        merge(args.input, args.output)
    else:
        if not args.output or not args.llama_dir or not args.llama_revision:
            p.error("--output --llama-dir --llama-revision required")
        gguf(args.input, args.output, args.llama_dir, args.llama_revision)


if __name__ == "__main__":
    main()
