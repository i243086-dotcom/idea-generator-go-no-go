# Design decision record

**Title:** Trusted engine configuration and deterministic minimum-change search

**Status:** Implemented for Phase 1; human review pending.

**Context:** Request-supplied policy must not replace approved thresholds/weights, and a what-if result must minimize the approved objective rather than the order in which a search queue happens to encounter GO.

**Options:** Accept arbitrary runtime policy; use an unbounded search; load versioned policy and compute an exact bounded search.

**Decision:** M3/M11 load the same versioned JSON file, mounted through a Kubernetes ConfigMap or Compose read-only file. M11 HTTP endpoints reject requests that differ from the trusted goal-selected policy. The pure calculator remains usable for deterministic tests. What-if uses decimal score increments and dynamic programming: minimum total increase, then fewest changed dimensions, then canonical dimension order. Suggestions are explicitly hypothetical, with fixed gates/evidence and recalculated stability; real semantic edits need later rescoring.

**Why:** Preserves the approved three goal vectors, six dimensions, four gates and fourteen sensitivity perturbations. Decimal arithmetic and boundary tolerance avoid binary rounding changing exact thresholds. Worked rubric examples remain illustrative rather than collected evidence.

**Cost:** The what-if search assumes fixed current gate facts and confidence. It cannot promise that a real product change produces the hypothetical score or that a future scorer agrees. Configuration changes require coordinated versioning and service restart.

**AI use:** Codex authored the implementation, regression tests and this record from approved coordinator decisions. Human review is pending; no model evaluation or collected evidence is claimed.
