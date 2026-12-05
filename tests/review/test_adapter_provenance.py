"""Guard original assertion semantics against accidental weakening during later re-review."""
import ast
import hashlib
import json
from pathlib import Path


def test_other_original_functions_match_historical_ast_digests():
    root = Path(__file__).parent
    metadata = json.loads((root / "adapter-provenance.json").read_text())
    tree = ast.parse((root / "test_phase1_acceptance.py").read_text())
    functions = {node.name: hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()
                 for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and node.name != metadata["authorized_replacement"]}
    assert functions == metadata["unchanged_function_ast_sha256"]
