"""GPU-only QLoRA with assistant-only loss, fail-closed data gate and resumable Trainer."""

from __future__ import annotations

import argparse
import importlib
import importlib.metadata
import json
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

from jobs.finetune.dataset import load
from jobs.finetune.io import prompt_hash
from jobs.finetune.pipeline import request_for
from services.scorer.core import BASE_MODEL, BASE_REVISION, prompt, sha256


def encode(tokenizer: Any, messages: list[dict[str, str]], maximum: int) -> dict[str, list[int]]:
    prefix = tokenizer.apply_chat_template(messages[:-1], tokenize=True, add_generation_prompt=True)
    full = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=False)
    if full[: len(prefix)] != prefix or len(full) <= len(prefix):
        raise ValueError("chat-template assistant boundary mismatch")
    if len(full) > maximum:
        raise ValueError(
            "oversized example: shorten evidence explicitly; never silently truncate labels"
        )
    return {
        "input_ids": full,
        "attention_mask": [1] * len(full),
        "labels": [-100] * len(prefix) + full[len(prefix) :],
    }


class Collator:
    def __init__(self, pad: int):
        self.pad = pad

    def __call__(self, rows: list[dict[str, list[int]]]) -> Any:
        torch = importlib.import_module("torch")
        size = max(len(r["input_ids"]) for r in rows)
        return {
            key: torch.tensor([r[key] + [padding] * (size - len(r[key])) for r in rows])
            for key, padding in (("input_ids", self.pad), ("attention_mask", 0), ("labels", -100))
        }


def run(
    dataset: Path,
    output: Path,
    *,
    resume: str | None = None,
    max_length: int = 2048,
    epochs: float = 2,
    seed: int = 42,
) -> None:
    data = load(dataset)
    if not data.training_gate()["ready"]:
        raise ValueError("genuine authorized dataset release gate failed")
    torch = importlib.import_module("torch")
    hf = importlib.import_module("transformers")
    peft = importlib.import_module("peft")
    datasets = importlib.import_module("datasets")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU required; no expensive laptop training")
    hf.set_seed(seed)
    output.mkdir(parents=True, exist_ok=True)
    identity = {
        "base_model": BASE_MODEL,
        "base_revision": BASE_REVISION,
        "dataset_sha256": sha256(dataset),
        "prompt_sha256": prompt_hash(data),
        "max_length": max_length,
        "epochs": epochs,
        "seed": seed,
        "lora_rank": 16,
        "lora_alpha": 32,
        "learning_rate": 0.0002,
    }
    runfile = output / "run.json"
    if runfile.exists() and json.loads(runfile.read_text()) != identity:
        raise ValueError("output already belongs to different data/configuration")
    if resume and (
        Path(resume).resolve().parent != output.resolve()
        or not (Path(resume) / "trainer_state.json").is_file()
    ):
        raise ValueError("resume requires actual Trainer checkpoint")
    runfile.write_text(json.dumps(identity, indent=2), encoding="utf-8")
    tokenizer = hf.AutoTokenizer.from_pretrained(BASE_MODEL, revision=BASE_REVISION)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    encoded: dict[str, list[dict[str, list[int]]]] = {"train": [], "validation": []}
    for e in data.examples:
        if e.split not in encoded:
            continue
        msgs = prompt(request_for(e), Path("rubrics"))
        msgs.append({"role": "assistant", "content": e.label.model_dump_json()})
        encoded[e.split].append(encode(tokenizer, msgs, max_length))
    # Forward smoke and loss are real on the authorized inputs, never fixtures.
    quantization = hf.BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.float16,
    )
    model = hf.AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        revision=BASE_REVISION,
        quantization_config=quantization,
        device_map={"": torch.cuda.current_device()},
        attn_implementation="eager",
    )
    model.config.use_cache = False
    model = peft.prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    model = peft.get_peft_model(
        model,
        peft.LoraConfig(
            task_type="CAUSAL_LM",
            r=16,
            lora_alpha=32,
            lora_dropout=0.05,
            bias="none",
            target_modules=[
                "q_proj",
                "k_proj",
                "v_proj",
                "o_proj",
                "gate_proj",
                "up_proj",
                "down_proj",
            ],
        ),
    )
    collator = Collator(tokenizer.pad_token_id)
    batch = {k: v.to(model.device) for k, v in collator([encoded["train"][0]]).items()}
    with torch.no_grad():
        smoke_loss = float(model(**batch).loss)
    args = hf.TrainingArguments(
        output_dir=str(output),
        num_train_epochs=epochs,
        per_device_train_batch_size=1,
        per_device_eval_batch_size=1,
        gradient_accumulation_steps=8,
        gradient_checkpointing=True,
        learning_rate=0.0002,
        fp16=True,
        eval_strategy="epoch",
        save_strategy="epoch",
        logging_steps=5,
        save_total_limit=2,
        load_best_model_at_end=True,
        report_to=[],
        seed=seed,
        optim="adamw_torch",
        remove_unused_columns=False,
    )
    trainer = hf.Trainer(
        model=model,
        args=args,
        train_dataset=datasets.Dataset.from_list(encoded["train"]),
        eval_dataset=datasets.Dataset.from_list(encoded["validation"]),
        data_collator=collator,
    )
    result = trainer.train(resume_from_checkpoint=resume)
    adapter = output / "adapter"
    trainer.save_model(str(adapter))
    tokenizer.save_pretrained(str(adapter))
    metadata = {
        **identity,
        "kind": "lora_adapter",
        "license": "Apache-2.0",
        "gpu": torch.cuda.get_device_name(0),
        "python": platform.python_version(),
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "peak_gpu_bytes": torch.cuda.max_memory_allocated(),
        "smoke_loss": smoke_loss,
        "train_metrics": result.metrics,
        "history": trainer.state.log_history,
    }
    (adapter / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (output / "resolved-requirements.txt").write_text(
        subprocess.check_output([sys.executable, "-m", "pip", "freeze"], text=True),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, nargs="?")
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--check", action="store_true", help="verify offline image packaging without a GPU")
    parser.add_argument("--resume")
    parser.add_argument("--max-length", type=int, default=2048)
    parser.add_argument("--epochs", type=float, default=2)
    args = parser.parse_args()
    if args.check:
        if args.dataset is not None or args.output is not None:
            parser.error("--check does not accept a dataset or output")
        for package in ("torch", "transformers", "peft", "accelerate", "datasets", "bitsandbytes"):
            importlib.metadata.version(package)
        for module in ("torch", "transformers", "peft", "accelerate", "datasets"):
            importlib.import_module(module)
        from jobs.finetune.pipeline import Corpus
        from services.scorer.contracts import ScoreRequest

        if not Corpus.model_json_schema() or not ScoreRequest.model_json_schema():
            raise RuntimeError("canonical scorer schema packaging failed")
        print("PASS: offline training dependency imports and canonical schemas; GPU/training not asserted")
        return
    if args.dataset is None or args.output is None:
        parser.error("dataset and output are required unless --check is used")
    if not 128 <= args.max_length <= 8192 or not 0 < args.epochs <= 5:
        parser.error("bounded sequence length 128..8192 and epochs >0..5 required")
    run(
        args.dataset,
        args.output,
        resume=args.resume,
        max_length=args.max_length,
        epochs=args.epochs,
    )


if __name__ == "__main__":
    main()
