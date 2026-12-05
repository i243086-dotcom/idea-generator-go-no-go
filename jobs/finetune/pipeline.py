"""Portable genuine-corpus import, grouped splits, human corrections and JSONL export."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Self

from pydantic import Field, model_validator

from jobs.finetune.dataset import Example, PortableDataset, load
from schemas.models import (
    DIMENSIONS,
    Contract,
    Dimension,
    DimensionAbstention,
    EvidenceItem,
    IdeaCard,
    StudentProfile,
    Text,
)
from services.scorer.contracts import ScoreRequest
from services.scorer.core import prompt


class IdeaInput(Contract):
    idea_id: Text
    idea_text: Text
    profile: StudentProfile
    evidence_ids: list[str] = Field(min_length=1)


class Corpus(Contract):
    format_version: str = Field(pattern="^m10-corpus-v1$")
    corpus_version: Text
    source_permissions_confirmed: bool
    synthetic_test_only: bool = False
    cards: list[IdeaCard]
    evidence: list[EvidenceItem]
    ideas: list[IdeaInput]
    verdict_tuning_idea_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def integrity(self) -> Self:
        cards = {c.id: c for c in self.cards}
        ids = {e.evidence_id for e in self.evidence}
        if len(cards) != len(self.cards) or len(ids) != len(self.evidence):
            raise ValueError("duplicate corpus identities")
        if len({i.idea_id for i in self.ideas}) != len(self.ideas):
            raise ValueError("duplicate idea IDs")
        for e in self.evidence:
            c = cards.get(e.card_id)
            if c is None or e.quote not in c.text or e.source != c.source or e.url != c.url:
                raise ValueError("evidence does not match original card")
        for idea in self.ideas:
            if not set(idea.evidence_ids) <= ids:
                raise ValueError("unresolved idea evidence")
            if idea.idea_id in self.verdict_tuning_idea_ids:
                raise ValueError("verdict-tuning idea excluded")
        return self


def prepare(corpus: Corpus) -> PortableDataset:
    # Split by normalized content, then balanced assignment. Renamed copies stay together.
    keys = sorted(
        {" ".join(i.idea_text.casefold().split()) for i in corpus.ideas},
        key=lambda s: hashlib.sha256(s.encode()).hexdigest(),
    )
    split = {
        key: ("test" if n % 7 == 0 else "validation" if n % 7 == 1 else "train")
        for n, key in enumerate(keys)
    }
    evidence = {e.evidence_id: e for e in corpus.evidence}
    examples = []
    seen: set[tuple[str, Dimension]] = set()
    for idea in corpus.ideas:
        key = " ".join(idea.idea_text.casefold().split())
        for dimension in DIMENSIONS:
            if (key, dimension) in seen:
                continue
            seen.add((key, dimension))
            label = DimensionAbstention(
                dimension=dimension,
                rubric_version="r1",
                missing_evidence=["Label awaiting review"],
                reason="Unlabeled",
            )
            examples.append(
                Example.model_validate(
                    {
                        "example_id": idea.idea_id + ":" + dimension,
                        "idea_id": idea.idea_id,
                        "idea_text": idea.idea_text,
                        "profile": idea.profile,
                        "dimension": dimension,
                        "rubric_version": "r1",
                        "corpus_version": corpus.corpus_version,
                        "evidence": [evidence[e] for e in idea.evidence_ids],
                        "draft_label": label,
                        "label": label,
                        "label_origin": "synthetic_test_only"
                        if corpus.synthetic_test_only
                        else "unlabeled",
                        "split": split[key],
                    }
                )
            )
    return PortableDataset(
        format_version="scorer-dataset-proposal-v1",
        corpus_version=corpus.corpus_version,
        source_permissions_confirmed=corpus.source_permissions_confirmed,
        training_authorized=False,
        evidence_inventory={
            e.evidence_id: hashlib.sha256(e.quote.encode()).hexdigest() for e in corpus.evidence
        },
        rubric_versions={d: "r1" for d in DIMENSIONS},
        examples=examples,
    )


def request_for(e: Example) -> ScoreRequest:
    return ScoreRequest(
        run_id="offline",
        idea_id=e.idea_id,
        version=1,
        idea_text=e.idea_text,
        profile=e.profile,
        dimension=e.dimension,
        rubric_version=e.rubric_version,
        evidence=e.evidence,
        features=e.features,
    )


def export(data: PortableDataset, output: Path, rubric_dir: Path) -> None:
    if not data.training_gate()["ready"]:
        raise ValueError("dataset release gate failed")
    output.mkdir(parents=True, exist_ok=True)
    for split in ("train", "validation", "test"):
        with (output / f"{split}.jsonl").open("w", encoding="utf-8") as stream:
            for e in data.examples:
                if e.split == split:
                    row = {
                        "example_id": e.example_id,
                        "messages": prompt(request_for(e), rubric_dir)
                        + [{"role": "assistant", "content": e.label.model_dump_json()}],
                    }
                    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    (output / "dataset.json").write_text(data.model_dump_json(indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["prepare", "export", "review", "review-template"])
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--corrections", type=Path)
    args = parser.parse_args()
    if args.operation == "prepare":
        data = prepare(Corpus.model_validate_json(args.input.read_text(encoding="utf-8")))
    else:
        data = load(args.input)
    if args.operation == "review-template":
        # Blank human fields deliberately cannot pass review validation as-is.
        template = {
            e.example_id: {
                "label": e.label.model_dump(mode="json"),
                "human_reviewer": None,
                "reviewed_at": None,
                "review_notes": None,
            }
            for e in data.examples
            if e.split == "test"
        }
        args.output.write_text(json.dumps(template, indent=2), encoding="utf-8")
        args.output.with_suffix(".md").write_text(
            "\n\n".join(
                f"## {e.example_id}\nIdea: {e.idea_text}\nDimension: {e.dimension}\n"
                f"Profile: {e.profile.model_dump_json()}\nEvidence:\n"
                + "\n".join(f"- [{i.evidence_id}] {i.quote}" for i in e.evidence)
                + f"\nProposed label: {e.label.model_dump_json()}\nHuman fields remain pending."
                for e in data.examples
                if e.split == "test"
            ),
            encoding="utf-8",
        )
        return
    if args.operation == "export":
        export(data, args.output, Path("rubrics"))
        return
    if args.operation == "review":
        if args.corrections is None:
            parser.error("review requires --corrections with actual human records")
        corrections = json.loads(args.corrections.read_text(encoding="utf-8"))
        ids = {e.example_id for e in data.examples}
        if not set(corrections) <= ids:
            raise ValueError("unknown correction ID")
        updated = data.model_dump(mode="json")
        for item in updated["examples"]:
            correction = corrections.get(item["example_id"])
            if correction is not None:
                if set(correction) != {"label", "human_reviewer", "reviewed_at", "review_notes"}:
                    raise ValueError("correction requires label and all actual human review fields")
                item.update(correction)
        data = PortableDataset.model_validate(updated)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(data.model_dump_json(indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
