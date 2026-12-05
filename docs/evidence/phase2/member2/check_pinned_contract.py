"""Read-only compatibility probe against Member 1's exact published schema revision.

No canonical schema is copied into production; git supplies the reviewed module in memory.
"""
import json
import subprocess
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
commit = "6e49a2cf123b4cce3178730fba572c23d120746d"
source = subprocess.check_output(["git", "show", commit + ":schemas/data.py"], text=True)
module = types.ModuleType("schemas._pinned_contract_review")
module.__package__ = "schemas"
sys.modules[module.__name__] = module
exec(compile(source, "<pinned schemas/data.py>", "exec"), module.__dict__)
draft = json.loads(Path("eval/retrieval/queries.ai-draft-v1.json").read_text())
count = 0
for query in draft["queries"]:
    filters = query["filters"]
    for mode in ("lexical", "semantic", "hybrid", "hybrid_rerank"):
        for k in (1, 20):
            module.SearchRequest.model_validate({"query": query["query"], "mode": mode, "top_k": k,
                "filters": {"sources": filters["sources"], "niches": filters["niches"],
                    "published_from": filters["date_from"], "published_to": filters["date_to"]}})
            count += 1
print(f"PASS: {count} canonical requests; 20 drafts x 4 modes x K 1/20; pinned {commit}")
print("Schema compatibility only; no live corpus retrieval or human approval claimed")
