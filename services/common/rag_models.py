"""Local-only pinned ONNX embedding and cross-encoder inference. No network calls."""

from __future__ import annotations

import hashlib
import json
import os
import threading
from pathlib import Path
from typing import Any

import numpy as np
import onnxruntime as ort
from numpy.typing import NDArray
from tokenizers import Tokenizer


class Models:
    def __init__(self, root: Path | None = None):
        self.root = root or Path(os.environ.get("RAG_MODEL_DIR", ".runtime/rag-models"))
        self.manifest = json.loads(Path("config/rag-models.json").read_text())
        self.sessions: dict[str, Any] = {}
        self.tokenizers: dict[str, Any] = {}
        self.lock = threading.Lock()

    def version(self, alias: str) -> str:
        model = self.manifest[alias]
        return str(model["repository"] + "@" + model["revision"])

    def load(self, alias: str) -> None:
        if alias in self.sessions:
            return
        folder = self.root / alias
        model = folder / "model.onnx"
        if hashlib.sha256(model.read_bytes()).hexdigest() != self.manifest[alias]["onnx_sha256"]:
            raise ValueError("Pinned model artifact checksum mismatch")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        session = ort.InferenceSession(
            str(model), sess_options=options, providers=["CPUExecutionProvider"]
        )
        tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        tokenizer.enable_truncation(max_length=self.manifest[alias]["max_tokens"])
        tokenizer.enable_padding()
        self.sessions[alias] = session
        self.tokenizers[alias] = tokenizer

    def inputs(
        self, alias: str, texts: list[str] | list[tuple[str, str]]
    ) -> dict[str, NDArray[np.int64]]:
        encoded = self.tokenizers[alias].encode_batch(texts)
        tensors = {
            "input_ids": np.array([x.ids for x in encoded], dtype=np.int64),
            "attention_mask": np.array([x.attention_mask for x in encoded], dtype=np.int64),
            "token_type_ids": np.array([x.type_ids for x in encoded], dtype=np.int64),
        }
        names = {item.name for item in self.sessions[alias].get_inputs()}
        return {key: value for key, value in tensors.items() if key in names}

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        result = []
        with self.lock:
            self.load("embedding")
            for start in range(0, len(texts), 32):
                inputs = self.inputs("embedding", texts[start : start + 32])
                hidden = self.sessions["embedding"].run(None, inputs)[0]
                mask = inputs["attention_mask"][..., None]
                pooled = (hidden * mask).sum(axis=1) / np.maximum(mask.sum(axis=1), 1)
                pooled = pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)
                result.extend(pooled.astype(np.float32).tolist())
        return result

    def rerank(self, query: str, texts: list[str]) -> list[float]:
        if not texts:
            return []
        result: list[float] = []
        with self.lock:
            self.load("reranker")
            for start in range(0, len(texts), 16):
                inputs = self.inputs(
                    "reranker", [(query, text) for text in texts[start : start + 16]]
                )
                scores = self.sessions["reranker"].run(None, inputs)[0].reshape(-1)
                result.extend(float(value) for value in scores)
        return result

    def ready(self) -> None:
        with self.lock:
            self.load("embedding")
            self.load("reranker")
