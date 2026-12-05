"""Draft evidence-linked course-project proposals from local MIT-tagged KB records.

This is AI-assisted candidate preparation, not proof of source rights, demand,
student biography, labels, or a released training dataset.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from jobs.finetune.pipeline import Corpus, prepare

CATEGORIES = {
    "learning": ("student", "education", "learn", "course", "tutorial", "quiz", "study"),
    "developer": ("developer", "code", "coding", "git", "api", "programming", "repository"),
    "testing": ("test", "quality", "lint", "debug", "review"),
    "automation": ("automation", "workflow", "agent", "pipeline", "task"),
    "productivity": ("productivity", "organize", "note", "document", "plan"),
    "knowledge": ("knowledge", "search", "research", "retriev", "rag", "memory"),
}
BLOCKED_TERMS = ("scrap", "bypass", "stealth", "exploit", "piracy", "adult")


def capability(card: dict[str, object]) -> str:
    summary = str(card["summary"]).strip().replace("\n", " ")
    summary = re.sub(r"\s+", " ", summary)
    return summary.rstrip(".!?")[:150]


def draft(inventory: Path, output: Path, *, count: int = 70) -> dict[str, object]:
    source = json.loads(inventory.read_text(encoding="utf-8"))
    if source["corpus_version"] != "kb-v50":
        raise ValueError("this Stage A draft is bound to frozen kb-v50")
    provenance = json.loads(inventory.with_suffix(".provenance.json").read_text(encoding="utf-8"))
    cards: dict[str, dict[str, Any]] = {
        card["id"]: card for card in source["cards"]
        if card["source"] == "github"
        and provenance[card["id"]].get("license_id") == "MIT"
        and len(str(card["summary"])) >= 25
        and not any(term in str(card["summary"]).lower() for term in BLOCKED_TERMS)
    }
    chunks: dict[str, list[dict[str, object]]] = {}
    for item in source["evidence"]:
        if item["card_id"] in cards:
            chunks.setdefault(item["card_id"], []).append(item)
    used: set[str] = set()
    selected_cards: dict[str, dict[str, object]] = {}
    selected_evidence: dict[str, dict[str, object]] = {}
    ideas: list[dict[str, Any]] = []
    category_counts: Counter[str] = Counter()
    while len(ideas) < count:
        progressed = False
        for category, words in CATEGORIES.items():
            if len(ideas) >= count:
                break
            pool = [
                card for card in cards.values()
                if card["id"] not in used and chunks.get(card["id"])
                and any(word in (str(card["summary"]) + " " + " ".join(card["niche_tags"])).lower() for word in words)
            ]
            pool.sort(key=lambda card: (-sum(word in str(card["summary"]).lower() for word in words), card["id"]))
            if len(pool) < 2:
                continue
            first, second = pool[:2]
            used.update((first["id"], second["id"]))
            selected_cards[first["id"]] = first
            selected_cards[second["id"]] = second
            citations = [chunks[first["id"]][0], chunks[second["id"]][0]]
            selected_evidence.update({str(entry["evidence_id"]): entry for entry in citations})
            ideas.append({
                "idea_id": f"m10_candidate_{len(ideas) + 1:03d}",
                "idea_text": (
                    f"Develop an eight-week, two-person {category} course-project prototype "
                    f"for student teams that combines the capability illustrated by "
                    f"{first['name']} ({capability(first)}) with the capability illustrated "
                    f"by {second['name']} ({capability(second)}). Scope the prototype to "
                    "local student-created inputs and measure whether both functions work "
                    "together. These references show existing approaches, not verified demand, "
                    "independent evidence, or project feasibility."
                ),
                "profile": {
                    "skills": ["Python", "C++", "JavaScript", "SQL", "Git", "REST APIs", "software testing", "basic machine learning", "web development"],
                    "interests": ["AI", "software engineering", "automation", "developer tools", "education technology", "productivity"],
                    "hours_per_week": 15,
                    "weeks_available": 8,
                    "team_size": 2,
                    "compute": "free_gpu",
                    "goal": "course_project",
                    "user_id": "representative_p3_evaluation_profile",
                    "profile_version": 1,
                },
                "evidence_ids": [entry["evidence_id"] for entry in citations],
            })
            category_counts[category] += 1
            progressed = True
        if not progressed:
            raise ValueError(f"only {len(ideas)} qualifying candidates; requested {count}")
    payload = {
        "format_version": "m10-corpus-v1",
        "corpus_version": source["corpus_version"],
        "source_permissions_confirmed": False,
        "synthetic_test_only": False,
        "cards": list(selected_cards.values()),
        "evidence": list(selected_evidence.values()),
        "ideas": ideas,
        "verdict_tuning_idea_ids": [],
    }
    corpus = Corpus.model_validate(payload)
    unlabeled = prepare(corpus)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unlabeled_path = output.with_name("m10-unlabeled-v1.json")
    unlabeled_path.write_text(unlabeled.model_dump_json(indent=2), encoding="utf-8")
    worksheet = output.with_name("m10-idea-review.md")
    lines = [
        "# M10 candidate proposal and source review",
        "",
        "AI-assisted drafts; no human approval or source-rights attestation is recorded.",
        "The representative profile is coordinator-supplied, not a personal biography.",
        "Check each proposal's meaning, feasibility, source license scope, attribution and quote.",
        "",
    ]
    for idea in ideas:
        lines.extend((f"## {idea['idea_id']}", "", str(idea["idea_text"]), ""))
        for evidence_id in idea["evidence_ids"]:
            item = selected_evidence[evidence_id]
            card = selected_cards[str(item["card_id"])]
            lines.append(
                f"- Evidence `{evidence_id}`: [{card['name']}]({card['url']}); "
                "collected license metadata: MIT (scope unverified)."
            )
        lines.extend(("- Proposal review: PENDING", "- Source-rights review: PENDING", ""))
    worksheet.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "corpus_version": source["corpus_version"],
        "idea_candidates": len(ideas),
        "dimension_rows": len(unlabeled.examples),
        "cards": len(selected_cards),
        "evidence_items": len(selected_evidence),
        "categories": dict(category_counts),
        "source_permissions_confirmed": False,
        "training_authorized": False,
        "label_origin": "unlabeled",
        "corpus_output": str(output),
        "dataset_output": str(unlabeled_path),
        "review_worksheet": str(worksheet),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(draft(args.inventory, args.output), indent=2))
