"""Validate retained foundation artifacts; application checks run separately."""
from pathlib import Path
import argparse
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "AGENTS.md", "README.md", ".gitignore", ".env.example", ".dockerignore",
    "AI_COORDINATION/MASTER_PLAN.md", "AI_COORDINATION/ARCHITECTURE.md",
    "AI_COORDINATION/TASK_TRACKER.md", "AI_COORDINATION/REQUIREMENTS_TRACKER.md",
    "AI_COORDINATION/CHATGPT_HANDOFF.md", "schemas/CONTRACTS.md",
    "docs/report/REPORT_DRAFT.md", "docs/SCREENSHOT_TRACKER.md",
    "docs/AI_USAGE_LOG.md", "docs/CONTRIBUTIONS.md", "docs/ENVIRONMENT_AUDIT.md",
    ".github/workflows/foundation.yml", "scripts/audit_environment.ps1",
]
MODULES = {
    "M1": ("1", "services/gateway"), "M2": ("1", "services/profile"),
    "M3": ("2", "services/orchestrator"), "M4": ("1", "services/scouts"),
    "M5": ("1", "services/tools"), "M6": ("1", "services/kb"),
    "M6i": ("1", "jobs/ingestion"), "M7": ("1", "services/analyst"),
    "M8": ("2", "services/ideation"), "M9": ("2", "services/validators"),
    "M10": ("2", "services/scorer"), "M10t": ("2", "jobs/finetune"),
    "M11": ("2", "services/verdict"), "M12": ("2", "services/critic"),
    "M13": ("2", "services/agentops"), "M14": ("1", "k8s"),
}
REPORT = [
    "summary and changes from the architecture above",
    "modules and architecture figure",
    "verdict design (gates, weights, thresholds, rubrics, tuning results with a before and after confusion matrix, one worked example)",
    "knowledge base (sources, card counts, retrieval results)",
    "fine-tuning (data, settings, comparison table, one case where it did not help)",
    "AgenticOps results",
    "platform (pipeline, Kubernetes design, how you measured requests and limits)",
    "known limits and next steps",
]
FAILURES = []

def check(condition, message):
    print(f"{'PASS' if condition else 'FAIL'}: {message}")
    if not condition:
        FAILURES.append(message)

def content(path):
    p = ROOT / path
    return p.read_text(encoding="utf-8-sig") if p.is_file() else ""

def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-requirements", action="store_true")
    args = parser.parse_args()
    for path in REQUIRED:
        check(bool(content(path).strip()), f"nonempty {path}")
    for directory in ["services", "jobs", "schemas", "rubrics", "config", "eval", "k8s",
                      "scripts", "tests", "docs", "docs/decisions", "docs/evidence",
                      "docs/evidence/phase0", "docs/evidence/phase0/member1"]:
        check(bool(content(directory + "/README.md")), f"documented {directory}")
    architecture = content("AI_COORDINATION/ARCHITECTURE.md")
    tracker = content("AI_COORDINATION/REQUIREMENTS_TRACKER.md")
    for module, (owner, path) in MODULES.items():
        check(f"| {module} | {owner} |" in architecture, f"{module} owned by Member {owner}")
        check(bool(content(path + "/README.md")), f"{module} boundary documented")
        check(f"| {module} |" in tracker, f"{module} requirement tracked")
    expected = [f"U{i}" for i in range(1, 11)] + [f"API-{i:02}" for i in range(1, 27)]
    for prefix, count in [("DATA", 10), ("FLOW", 3), ("RAG", 8), ("FT", 12),
                          ("VE", 19), ("OPS", 9), ("PLAT", 28), ("SUB", 15)]:
        expected += [f"{prefix}-{i:02}" for i in range(1, count + 1)]
    check(all(f"| {rid} |" in tracker for rid in expected), "complete individually keyed requirement inventory")
    requirement_rows = [line for line in tracker.splitlines() if re.match(r"\| (U\d+|M\d+(?:i|t)?|[A-Z]+-\d+) \|", line)]
    statuses = {"NOT STARTED", "IN PROGRESS", "IMPLEMENTED", "VERIFIED", "BLOCKED"}
    check(all(line.split("|")[-3].strip() in statuses for line in requirement_rows), "requirements use allowed traceability statuses")
    shots = content("docs/SCREENSHOT_TRACKER.md")
    check(all(f"| SS-{i:02} |" in shots for i in range(1, 23)), "22 separately tracked required screenshot frames")
    shot_rows = [x for x in shots.splitlines() if x.startswith("| SS-")]
    check(len(shot_rows) == 22 and all(x.split("|")[3].strip() in {"PENDING", "CAPTURED"} and ".png |" in x for x in shot_rows), "screenshots have owners, honest status, filenames, instructions and captions")
    for row in shot_rows:
        fields = [field.strip() for field in row.split("|")]
        if fields[3] == "CAPTURED":
            path = fields[4] if fields[4].startswith("docs/") else "docs/evidence/screenshots/" + fields[4]
            check((ROOT / path).is_file(), "captured screenshot exists: " + fields[1])
    headings = re.findall(r"^## \d+\. (.+)$", content("docs/report/REPORT_DRAFT.md"), re.M)
    check(headings == REPORT, "exact eight source report sections")
    check("10 pages" in content("docs/report/REPORT_DRAFT.md"), "report PDF page limit recorded")
    for filename in ["docs/AI_USAGE_LOG.md", "docs/CONTRIBUTIONS.md"]:
        check("| Area | Member 1 (name, roll no.) | Member 2 (name, roll no.) |" in content(filename)
              if "CONTRIBUTIONS" in filename else "| Date | Tool | What you asked for | What you changed | Why |" in content(filename),
              f"official table template in {filename}")
    decisions = list((ROOT / "docs/decisions").glob("[0-9]*.md"))
    fields = ["Title", "Status", "Context", "Options", "Decision", "Why", "Cost", "AI use"]
    check(len(decisions) >= 3 and all(all(f"**{field}:**" in p.read_text(encoding="utf-8") for field in fields) for p in decisions), "three genuine decisions use complete template")
    contracts = content("schemas/CONTRACTS.md")
    check(all(f"API-{i:02}" in contracts for i in range(1, 27)), "Guide API capabilities all specified for review")
    check(all(record in contracts for record in ["Idea card", "Student profile", "Evidence item", "Dimension score", "Verdict", "Trace record"]), "six minimum Guide records specified")
    handoff = content("AI_COORDINATION/CHATGPT_HANDOFF.md")
    for heading in ["Task Information", "Implementation", "GitHub", "Tests and Verification", "Integration Information", "Issues and Remaining Work", "Suggested Next Task"]:
        check(handoff.count("### " + heading) == 2, f"separate member handoff sections: {heading}")
    try:
        wf = json.loads(content(".github/workflows/foundation.yml"))
        job = wf["jobs"]["foundation-check"]
        check("pull_request" in wf["on"] and wf["permissions"] == {"contents": "read"}
              and job["name"] == "foundation-check"
              and any(step.get("run") == "python scripts/check_foundation.py" for step in job["steps"]),
              "workflow parses as JSON-compatible YAML with real stable PR check and read-only permissions")
    except (ValueError, KeyError) as error:
        check(False, f"workflow syntax/structure: {error}")
    env = content(".env.example")
    check(all(not line.split("=", 1)[1] or line == "APP_ENV=development"
              for line in env.splitlines() if line and not line.startswith("#")), "environment example has empty secret/integration values")
    try:
        paths = set(git("ls-files", "--cached", "--others", "--exclude-standard").splitlines())
        disallowed = []
        suspicious = []
        large = []
        for path in sorted(paths):
            parts = Path(path).parts
            if ((path.startswith("docs/requirements/") and path != "docs/requirements/README.md")
                or any(p in {"node_modules", ".venv", ".aws", ".secrets", "__pycache__"} for p in parts)
                or (Path(path).name.startswith(".env") and path != ".env.example")
                or Path(path).suffix.lower() in {".pem", ".key", ".safetensors", ".gguf", ".pt", ".pth", ".bin", ".ckpt"}):
                disallowed.append(path)
            p = ROOT / path
            if p.is_file() and p.stat().st_size < 2_000_000:
                text = p.read_text(encoding="utf-8-sig", errors="replace")
                if re.search(r"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|sk-[A-Za-z0-9]{32,})", text):
                    suspicious.append(path)
            if p.is_file() and p.stat().st_size >= 2_000_000:
                large.append(path)
        check(not large, "no large artifacts: " + repr(large))
        check(not disallowed, "no disallowed tracked/candidate files: " + repr(disallowed))
        check(not suspicious, "no recognizable credential patterns (heuristic, not exhaustive): " + repr(suspicious))
        originals = ["Project.md", "Project_Guide.md", "Updated_AI_Assisted_Project_Development_and_Coordination_Plan.md", "PHASE1_COORDINATOR_DECISIONS.md"]
        for name in originals:
            path = "docs/requirements/" + name
            result = subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT)
            check(result.returncode == 0, f"original excluded: {name}")
            if args.local_requirements:
                check(bool(content(path)), f"original locally accessible: {name}")
        check(subprocess.run(["git", "diff", "--check"], cwd=ROOT).returncode == 0, "git diff --check")
        check(subprocess.run(["git", "diff", "--cached", "--check"], cwd=ROOT).returncode == 0, "git diff --cached --check")
    except subprocess.CalledProcessError as error:
        check(False, f"git inventory failed: {error}")
    print(f"Foundation result: {len(FAILURES)} failure(s). Application verification is recorded separately by milestone.")
    return bool(FAILURES)

if __name__ == "__main__":
    sys.exit(main())
