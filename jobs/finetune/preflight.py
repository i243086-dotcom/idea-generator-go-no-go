"""Standalone public-base preflight. Never imports Trainer, datasets or training labels."""

from __future__ import annotations

import argparse
import gc
import hashlib
import importlib
import json
import platform
import shutil
import time
from pathlib import Path
from typing import Any

MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"


def run(mode: str, cache: Path) -> dict[str, Any]:
    hf = importlib.import_module("transformers")
    result: dict[str, Any] = {
        "mode": mode,
        "model": MODEL,
        "revision": REVISION,
        "python": platform.python_version(),
        "transformers": hf.__version__,
        "training_started": False,
    }
    config = hf.AutoConfig.from_pretrained(
        MODEL, revision=REVISION, cache_dir=cache, token=False, trust_remote_code=False
    )
    tokenizer = hf.AutoTokenizer.from_pretrained(
        MODEL, revision=REVISION, cache_dir=cache, token=False, trust_remote_code=False
    )
    if config.model_type != "qwen2" or not tokenizer.chat_template:
        raise ValueError("unexpected model/tokenizer configuration")
    messages = [
        {
            "role": "system",
            "content": "This is a synthetic loading smoke test, not scoring or training.",
        },
        {"role": "user", "content": "Reply with a JSON object containing smoke_test true."},
    ]
    prefix = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True)
    full = tokenizer.apply_chat_template(
        messages + [{"role": "assistant", "content": '{"smoke_test":true}'}],
        tokenize=True,
        add_generation_prompt=False,
    )
    if full[: len(prefix)] != prefix or len(full) <= len(prefix):
        raise ValueError("assistant-only training mask boundary incompatible")
    result.update(
        model_type=config.model_type,
        prompt_tokens=len(prefix),
        assistant_boundary_verified=True,
        tokenizer_class=type(tokenizer).__name__,
    )
    if mode == "download":
        if shutil.disk_usage(cache.parent).free < 10 * 1024**3:
            raise RuntimeError("reserve at least 10GiB for public-base cache")
        hub = importlib.import_module("huggingface_hub")
        snapshot = Path(
            hub.snapshot_download(
                MODEL,
                revision=REVISION,
                cache_dir=cache,
                token=False,
                allow_patterns=["*.safetensors", "*.json", "*.txt", "*.model", "LICENSE"],
            )
        )
        weights = list(snapshot.glob("*.safetensors"))
        if not weights:
            raise RuntimeError("base weights not downloaded")
        hashes = {}
        info = hub.HfApi().model_info(MODEL, revision=REVISION, files_metadata=True, token=False)
        expected = {f.rfilename: f.lfs.sha256 for f in info.siblings if f.lfs}
        for path in weights:
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            hashes[path.name] = {"bytes": path.stat().st_size, "sha256": digest.hexdigest()}
            if expected.get(path.name) != digest.hexdigest():
                raise RuntimeError("downloaded weight SHA256 differs from pinned Hub inventory")
        result.update(snapshot=str(snapshot), downloaded_weights=hashes)
    elif mode == "gpu":
        torch = importlib.import_module("torch")
        if not torch.cuda.is_available():
            raise RuntimeError("no CUDA GPU allocated; no CPU weight-loading fallback")
        model = None
        try:
            torch.cuda.reset_peak_memory_stats()
            quant = hf.BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
                bnb_4bit_compute_dtype=torch.float16,
            )
            model = hf.AutoModelForCausalLM.from_pretrained(
                MODEL,
                revision=REVISION,
                cache_dir=cache,
                token=False,
                trust_remote_code=False,
                quantization_config=quant,
                device_map={"": torch.cuda.current_device()},
                attn_implementation="eager",
            ).eval()
            inputs = torch.tensor([prefix], device=model.device)
            started = time.perf_counter()
            with torch.inference_mode():
                logits = model(inputs).logits
                if not torch.isfinite(logits).all():
                    raise RuntimeError("nonfinite forward-pass logits")
                output = model.generate(
                    inputs, max_new_tokens=32, do_sample=False, pad_token_id=tokenizer.eos_token_id
                )
            torch.cuda.synchronize()
            result.update(
                gpu=torch.cuda.get_device_name(0),
                torch=torch.__version__,
                cuda=torch.version.cuda,
                forward_pass_verified=True,
                generated_tokens=int(output.shape[1] - inputs.shape[1]),
                smoke_output=tokenizer.decode(
                    output[0, inputs.shape[1] :], skip_special_tokens=True
                ),
                elapsed_ms=(time.perf_counter() - started) * 1000,
                peak_gpu_bytes=torch.cuda.max_memory_allocated(),
            )
        finally:
            del model
            gc.collect()
            torch.cuda.empty_cache()
    return result


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["tokenizer", "download", "gpu"])
    p.add_argument("--cache", type=Path, default=Path(".runtime/preflight-hf"))
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    try:
        report = run(args.mode, args.cache)
        code = 0
    except Exception as exc:
        # Failure class only; raw third-party exceptions may contain authenticated URLs.
        report = {
            "mode": args.mode,
            "verified": False,
            "error_type": type(exc).__name__,
            "training_started": False,
        }
        code = 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
