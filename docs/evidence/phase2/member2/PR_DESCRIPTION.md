## Retrieval evaluation tooling

Closes #12. Adds a corpus-bound evaluator and documented Python adapter for lexical, semantic, hybrid and reranked search. Computes Recall/MRR/precision/nDCG at K, adapter latency, per-query/aggregate reports and a versioned baseline gate that fails on regression or incomparable inputs. No invented production search contract; Member 1 maps its approved canonical client.

Includes 20 blank human-authoring slots and relevance/coverage guidance. These are not completed handwritten queries. Real corpus, human judgments, actual retrieval quality/latency and approved baseline remain pending; all unit fixtures are explicitly synthetic.

Validation: 16 evaluator tests passed; full local suite 186 passed/14 DB-cache integration skips; Ruff eval and mypy eval (5 files) passed; full production type scope (40 files) passed; schemas current; foundation 0 failures; whitespace passed. No core service/schema/CI/Compose/deployment edits.

Usage and integration requirements: eval/retrieval/README.md. Handoff: AI_COORDINATION/handoffs/P2-M2.md. Evidence: docs/evidence/phase2/member2/VERIFICATION.md. Please provide Member 1's personal review, including the canonical search adapter mapping and future real-corpus gate inputs. No own approval/merge.
