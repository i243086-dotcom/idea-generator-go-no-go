# Separate verdict-tuning review (pending actual human labels)

Do not copy scorer training/validation/test ideas. Member1 supplies the actual scorer dataset for
idea-ID exclusion. Select independent real proposals and canonical profiles/evidence; keep source
permissions/provenance and frozen inputs. Each reviewer reads evidence and all four gates/six
dimensions before recording a label, actual name, aware timestamp and specific >=20-character
reason. Discuss disagreements; preserve original labels/corrections. No AI labels count as human.

Cover GO, NO-GO, borderline stability and thin evidence; include PIVOT where warranted. BORDERLINE
is a stability classification, not a new M11 verdict. The report separates it while preserving
the actual verdict. False GO means actual engine GO against human NO-GO/PIVOT/thin evidence;
human BORDERLINE is not automatically a false GO. Do not adjust labels to improve the matrix.

Create JSON matching TuningSet/Case in __main__.py: version,provenance=human_verified,
purpose=verdict_tuning,cases[]. Each case contains case_id,canonical request,human_label,
reviewer,reviewed_at,reasoning. Until actual records exist, no confusion matrix is claimed.

Run from repo root using the working project Python:

```
python -m eval.verdict .runtime/p4/verdict-human.json --scorer-dataset .runtime/p3/m10-unlabeled-v1.json --after-config config/engine-v1.json --justification "Unchanged approved configuration as the honest initial baseline" --output .runtime/p4/verdict-before-after.json
```

The first comparison may use unchanged config. Only propose changes supported by observed errors,
report false GO separately and retain the original configuration/checksums. This command never
edits runtime weights/thresholds or fine-tuning examples. Human approval is required for a justified
new final configuration; no threshold change is fabricated merely to show improvement.
