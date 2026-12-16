"""BehavesWell Master Blueprint: repository inventory and traceability validation.

Report-only tooling for docs/blueprint (Owner directive 2026-12-15, Issue #226). It changes no
runtime behavior, is not wired into CI, and never fails the repository because historical
artifacts are unreconciled. Standard library only.

Usage (from the repository root):
    python scripts/blueprint/blueprint.py inventory   # rebuild registers/inventory.json
    python scripts/blueprint/blueprint.py validate    # print the validation and coverage report
    python scripts/blueprint/blueprint.py validate --strict   # exit 1 on structural errors
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BLUEPRINT = ROOT / "docs" / "blueprint"
REGISTERS = BLUEPRINT / "registers"
LEDGER = ROOT / "docs" / "governance" / "decision-ledger.md"

ID_PATTERNS = {
    "components": r"CMP-[A-Z]+",
    "interfaces": r"IF-\d{2}",
    "data-categories": r"DAT-\d{2}",
    "capabilities": r"CAP-\d{3}",
    "work-packages": r"WP-\d{2}",
    "gaps": r"GAP-\d{2}",
    "owner-decisions": r"DEC-\d{2}",
    "architecture-decisions": r"ADX-\d{2}",
    "scenarios": r"SCN-\d{2}",
}
RELEASES = {
    "1.0 REQUIRED",
    "1.0 FOUNDATION",
    "2.0 REQUIRED",
    "3.0 EXTENSION",
    "UNASSIGNED",
    "UNRESOLVED",
}
READINESS = {"yes", "no", "partial"}
CLASSIFICATIONS = ("MAPPED", "CONFLICTING", "ORPHANED", "SUPERSEDED", "PROPOSED", "UNVERIFIED")
REF = re.compile(
    r"\b(?:CMP-[A-Z]+|IF-\d{2}|DAT-\d{2}|CAP-\d{3}|WP-\d{2}|GAP-\d{2}|DEC-\d{2}|ADX-\d{2}"
    r"|SCN-\d{2}|PH-\d|VIEW-[A-P])\b"
)
LEDGER_REF = re.compile(r"\b(?:DL|OD)-\d+\b")
ISSUE_REF = re.compile(r"#(\d{1,3})\b")
PATH_REF = re.compile(r"(?<![\w/.:])((?:docs|custom_components|tests|apps|scripts)/[\w./#-]+)")
CROSS_REPO_REF = re.compile(r"\b([a-z_]+)@([0-9a-f]{7}):([\w./-]+)")
WORKSPACE = ROOT.parent


def load(name: str) -> dict:
    return json.loads((REGISTERS / f"{name}.json").read_text(encoding="utf-8"))


def ledger_entries() -> list[dict]:
    rows = []
    for number, line in enumerate(LEDGER.read_text(encoding="utf-8").splitlines(), 1):
        match = re.match(r"^\|\s*\*{0,2}((?:DL|OD)-\d+)\*{0,2}\s*\|(.*)$", line)
        if not match:
            continue
        rid, body = match.group(1), match.group(2)
        status = re.match(r"\W*(Accepted|Resolved|Open|Superseded|Withdrawn|Closed)", body)
        superseded = re.search(r"[Ss]upersed\w* by \*{0,2}((?:DL|OD)-\d+)", body[:400])
        rows.append(
            {
                "id": rid,
                "line": number,
                "status": status.group(1)
                if status
                else "Accepted (constitutional, no status prefix)",
                "superseded_by": superseded.group(1) if superseded else None,
            }
        )
    return rows


def doc_status(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")[:2000]
    match = re.search(r"Document status: ([^*\n]+)", text)
    return match.group(1).strip().rstrip(".") if match else "NONE"


def blueprint_text() -> str:
    parts = [p.read_text(encoding="utf-8") for p in sorted(BLUEPRINT.rglob("*.md"))]
    for name in ID_PATTERNS:
        if (REGISTERS / f"{name}.json").exists():
            parts.append((REGISTERS / f"{name}.json").read_text(encoding="utf-8"))
    parts.append((REGISTERS / "code-map.json").read_text(encoding="utf-8"))
    return "\n".join(parts)


def build_inventory() -> dict:
    text = blueprint_text()
    referenced_ledger = set(LEDGER_REF.findall(text))
    referenced_issues = {int(n) for n in ISSUE_REF.findall(text)}
    referenced_paths = {p.split("#")[0].rstrip(".,;)") for p in PATH_REF.findall(text)}
    for md in BLUEPRINT.rglob("*.md"):
        for link in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", md.read_text(encoding="utf-8")):
            if link.startswith("http"):
                continue
            target = (md.parent / link).resolve()
            if target.is_relative_to(ROOT):
                referenced_paths.add(target.relative_to(ROOT).as_posix())
    conflict_refs: set[str] = set()
    for gap in load("gaps")["entries"]:
        if gap["kind"] == "conflict":
            conflict_refs |= set(LEDGER_REF.findall(gap["evidence"]))
            conflict_refs |= {p.rstrip(".,;)") for p in PATH_REF.findall(gap["evidence"])}
    mapped_code = {e["path"] for e in load("code-map")["entries"]}
    artifacts: list[dict] = []

    md_files = sorted(ROOT.joinpath("docs").rglob("*.md")) + [
        ROOT / n
        for n in ("README.md", "AGENTS.md", "CONTRIBUTING.md", "SECURITY.md", "CLAUDE.md")
        if (ROOT / n).exists()
    ]
    for path in md_files:
        rel = path.relative_to(ROOT).as_posix()
        status = doc_status(path)
        name = path.name
        if rel.startswith("docs/blueprint/"):
            cls = "PROPOSED"
        elif status.startswith("Historical"):
            cls = "SUPERSEDED"
        elif rel in conflict_refs:
            cls = "CONFLICTING"
        elif rel in referenced_paths or any(r.endswith("/" + name) for r in referenced_paths):
            cls = "MAPPED"
        else:
            cls = "UNVERIFIED"
        artifacts.append({"type": "document", "id": rel, "status": status, "classification": cls})

    for row in ledger_entries():
        if row["superseded_by"]:
            cls = "SUPERSEDED"
        elif row["status"] == "Open":
            cls = "PROPOSED"
        elif row["id"] in conflict_refs:
            cls = "CONFLICTING"
        elif row["id"] in referenced_ledger:
            cls = "MAPPED"
        else:
            cls = "UNVERIFIED"
        artifacts.append(
            {
                "type": "decision",
                "id": row["id"],
                "status": row["status"],
                "line": row["line"],
                "classification": cls,
            }
        )

    code_globs = [
        ("source", "custom_components/htbw/*.py"),
        ("source", "custom_components/htbw/frontend/*.js"),
        ("source", "apps/htbw_voice_evidence/htbw_voice_evidence/*.py"),
        ("test", "tests/**/test_*.py"),
        ("test", "tests/frontend/*.test.mjs"),
        ("test", "apps/htbw_voice_evidence/tests/test_*.py"),
    ]
    for kind, pattern in code_globs:
        for path in sorted(ROOT.glob(pattern)):
            rel = path.relative_to(ROOT).as_posix()
            cls = "MAPPED" if rel in mapped_code else "ORPHANED"
            artifacts.append({"type": kind, "id": rel, "status": "present", "classification": cls})

    for issue in load("issues-snapshot")["entries"]:
        number = issue["number"]
        if number in referenced_issues:
            cls = "MAPPED"
        elif issue["state"] == "OPEN":
            cls = "ORPHANED"
        else:
            cls = "UNVERIFIED"
        artifacts.append(
            {"type": "issue", "id": f"#{number}", "status": issue["state"], "classification": cls}
        )

    counts: dict[str, dict[str, int]] = {}
    for art in artifacts:
        counts.setdefault(art["type"], dict.fromkeys(CLASSIFICATIONS, 0))
        counts[art["type"]][art["classification"]] += 1
    return {
        "register": "inventory",
        "schema_version": 1,
        "generated_by": "scripts/blueprint/blueprint.py inventory",
        "baseline_note": "Regenerate after changes; counts are evidence, not completeness claims.",
        "classification_rules": {
            "MAPPED": "Referenced by a blueprint document or register",
            "CONFLICTING": "Party to a reported conflict (named in the evidence of a "
            "conflict-kind GAP entry); not thereby wrong",
            "ORPHANED": "Current code or test with no code-map entry, or open issue with no "
            "blueprint reference",
            "SUPERSEDED": "Historical document, or ledger entry marked superseded",
            "PROPOSED": "Blueprint artifact, or open decision",
            "UNVERIFIED": "Inventoried and current, but not reconciled in this pass (includes "
            "closed issues not cited)",
        },
        "counts": counts,
        "artifacts": artifacts,
    }


def validate(strict: bool) -> int:
    errors: list[str] = []
    warnings: list[str] = []
    ids: dict[str, str] = {}
    registers = {name: load(name) for name in ID_PATTERNS if (REGISTERS / f"{name}.json").exists()}
    for name, reg in registers.items():
        pattern = re.compile(rf"^{ID_PATTERNS[name]}$")
        for entry in reg["entries"]:
            eid = entry["id"]
            if not pattern.match(eid):
                errors.append(f"{name}: invalid identifier {eid}")
            if eid in ids:
                errors.append(f"duplicate identifier {eid} in {name} and {ids[eid]}")
            ids[eid] = name
    phases = {p["id"] for p in registers["work-packages"]["phases"]}
    ids.update(dict.fromkeys(phases, "phases"))
    views = set(
        re.findall(r"\bVIEW-[A-P]\b", (BLUEPRINT / "diagrams.md").read_text(encoding="utf-8"))
    )
    ids.update(dict.fromkeys(views, "views"))

    def check_refs(where: str, value: object) -> None:
        for ref in REF.findall(json.dumps(value)):
            if ref not in ids:
                errors.append(f"{where}: unknown reference {ref}")

    ledger_ids = {r["id"] for r in ledger_entries()}
    issue_numbers = {e["number"] for e in load("issues-snapshot")["entries"]}
    for reg in registers.values():
        for entry in reg["entries"]:
            body = {k: v for k, v in entry.items() if k != "id"}
            check_refs(entry["id"], body)
            blob = json.dumps(body)
            for ref in LEDGER_REF.findall(blob):
                if ref not in ledger_ids:
                    errors.append(f"{entry['id']}: unknown ledger entry {ref}")
            for num in ISSUE_REF.findall(blob):
                if int(num) not in issue_numbers:
                    warnings.append(f"{entry['id']}: issue #{num} not in snapshot")
            for repo, _sha, rel in CROSS_REPO_REF.findall(blob):
                if not (WORKSPACE / repo / rel).exists():
                    warnings.append(
                        f"{entry['id']}: cross-repository artifact not found locally: {repo}/{rel}"
                    )
            for path in PATH_REF.findall(blob):
                clean = path.split("#")[0].rstrip(".,;)")
                if not (ROOT / clean).exists():
                    errors.append(f"{entry['id']}: missing artifact {clean}")
    for cap in registers["capabilities"]["entries"]:
        if cap["release"] not in RELEASES:
            errors.append(f"{cap['id']}: invalid release {cap['release']}")
        for key, val in cap["readiness"].items():
            if val not in READINESS:
                errors.append(f"{cap['id']}: readiness {key}={val}")
        if not cap["governing"] and not cap["open_decisions"]:
            errors.append(f"{cap['id']}: no governing requirement and no open decision")
        if not cap["work_packages"]:
            warnings.append(f"{cap['id']}: no work package")
        if cap["release"] == "UNRESOLVED":
            warnings.append(f"{cap['id']}: release UNRESOLVED (GAP-01)")
    for comp in registers["components"]["entries"]:
        if not comp.get("authority"):
            errors.append(f"{comp['id']}: no authority")
    wps = {w["id"]: w for w in registers["work-packages"]["entries"]}
    for wp in wps.values():
        if wp["phase"] not in phases:
            errors.append(f"{wp['id']}: unknown phase {wp['phase']}")
        if wp["release"] not in RELEASES:
            errors.append(f"{wp['id']}: invalid release {wp['release']}")
    state: dict[str, int] = {}

    def visit(node: str, trail: list[str]) -> None:
        if state.get(node) == 2:
            return
        if state.get(node) == 1:
            errors.append("work-package cycle: " + " -> ".join(trail + [node]))
            return
        state[node] = 1
        for nxt in wps[node]["prerequisites"]:
            if nxt in wps:
                visit(nxt, trail + [node])
        state[node] = 2

    for node in wps:
        visit(node, [])
    for gap in registers["gaps"]["entries"]:
        if gap["decision"] and gap["decision"] not in ids:
            errors.append(f"{gap['id']}: unknown decision {gap['decision']}")
    for dec in registers["owner-decisions"]["entries"]:
        for gid in dec["gaps"]:
            if gid not in ids:
                errors.append(f"{dec['id']}: unknown gap {gid}")
    for row in ledger_entries():
        if row["superseded_by"] and row["superseded_by"] not in ledger_ids:
            errors.append(f"{row['id']}: superseded by unknown {row['superseded_by']}")

    for md in sorted(BLUEPRINT.rglob("*.md")):
        text = md.read_text(encoding="utf-8")
        if "Document status:" not in text[:600]:
            errors.append(f"{md.relative_to(ROOT).as_posix()}: missing status banner")
        for ref in REF.findall(text):
            if ref not in ids:
                errors.append(f"{md.name}: unknown reference {ref}")
        for link in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", text):
            if link.startswith("http"):
                continue
            if not (md.parent / link).resolve().exists():
                errors.append(f"{md.name}: broken link {link}")
        blocks = re.findall(r"```mermaid\n(.*?)```", text, flags=re.S)
        for i, block in enumerate(blocks, 1):
            first = block.strip().splitlines()[0] if block.strip() else ""
            if not re.match(r"^(flowchart|graph|sequenceDiagram|stateDiagram-v2|gantt)\b", first):
                errors.append(f"{md.name}: mermaid block {i} has unknown type '{first}'")
            if block.count("[") != block.count("]") or block.count("(") != block.count(")"):
                errors.append(f"{md.name}: mermaid block {i} has unbalanced brackets")
            if first.startswith("sequenceDiagram"):
                opens = len(re.findall(r"^\s*(alt|opt|loop|par|critical|rect)\b", block, re.M))
                ends = len(re.findall(r"^\s*end\s*$", block, re.M))
                if opens != ends:
                    errors.append(f"{md.name}: mermaid block {i} has {opens} blocks, {ends} ends")

    register_text = (ROOT / "docs/governance/document-register.md").read_text(encoding="utf-8")
    for md in sorted(BLUEPRINT.rglob("*.md")):
        if md.name not in register_text:
            errors.append(f"{md.name}: not in document-register.md")

    inventory_path = REGISTERS / "inventory.json"
    print("BehavesWell Master Blueprint validation (report-only)")
    print(f"  identifiers: {len(ids)}; registers: {', '.join(sorted(registers))}")
    if inventory_path.exists():
        inv = json.loads(inventory_path.read_text(encoding="utf-8"))
        print("  inventory classification counts:")
        for kind, counts in inv["counts"].items():
            total = sum(counts.values())
            row = ", ".join(f"{k} {v}" for k, v in counts.items() if v)
            print(f"    {kind}: {total} ({row})")
    caps = registers["capabilities"]["entries"]
    print(
        f"  capabilities: {len(caps)}; release values: {dict(Counter(c['release'] for c in caps))}"
    )
    print(f"  warnings: {len(warnings)} (first 10 shown)")
    for warning in warnings[:10]:
        print(f"    - {warning}")
    print(f"  errors: {len(errors)}")
    for error in errors:
        print(f"    - {error}")
    return 1 if (strict and errors) else 0


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] not in {"inventory", "validate"}:
        print(__doc__)
        return 2
    if argv[1] == "inventory":
        inventory = build_inventory()
        (REGISTERS / "inventory.json").write_text(
            json.dumps(inventory, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        for kind, counts in inventory["counts"].items():
            print(kind, counts)
        return 0
    return validate("--strict" in argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
