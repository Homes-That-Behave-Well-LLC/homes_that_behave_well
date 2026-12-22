"""BehavesWell Master Blueprint: repository inventory and traceability validation.

Report-only tooling for docs/blueprint (Owner directive 2026-12-15, Issue #226). It changes no
runtime behavior, is not wired into CI, and never fails the repository because historical
artifacts are unreconciled. Standard library only.

Usage (from the repository root):
    python scripts/blueprint/blueprint.py inventory   # inventory, then requirements baseline
    python scripts/blueprint/blueprint.py validate    # print the validation and coverage report
    python scripts/blueprint/blueprint.py validate --strict   # exit 1 on structural errors
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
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
    "work-packages": r"WP-\d{2}[A-D]?",
    "gaps": r"GAP-\d{2}",
    "owner-decisions": r"DEC-\d{2}",
    "architecture-decisions": r"ADX-\d{2}",
    "scenarios": r"SCN-\d{2}",
    "foundation": r"FR-\d{2}",
}
RELEASES = {
    "R1-COMMITTED",
    "R1-FOUNDATION",
    "R2-COMMITTED",
    "R2-DEPENDENCY",
    "R3-COMMITTED",
    "R3-EXTENSION",
    "EXPLORATORY",
    "CONFLICTING",
    "UNVERIFIED",
    "UNASSIGNED",
    "NOT-RELEASE-BOUND",
}
OPEN_RELEASES = {"CONFLICTING", "UNVERIFIED", "UNASSIGNED"}
# Request Classification Gate (AGENTS.md; DL-180).
REQUEST_CLASSES = ("PRODUCT", "ENGINEERING", "DEFECT", "RESEARCH", "OPERATIONS", "GOVERNANCE")
RESEARCH_OUTCOMES = ("ANSWERED", "PROMOTED", "DEFERRED", "CLOSED")
TRACE_CATEGORIES = {
    "COMMITTED-REQUIREMENT": "PRODUCT",
    "ENGINEERING-DEPENDENCY": "ENGINEERING",
    "DEFECT": "DEFECT",
    "RESEARCH-FINDING": "RESEARCH",
    "OPERATIONAL-WORK": "OPERATIONS",
    "GOVERNANCE-RECORD": "GOVERNANCE",
    "SUPERSEDED": None,
    "EXPLORATORY-PROPOSAL": "RESEARCH",
    "UNCLASSIFIED": None,
}
REQUIREMENT_DIRS = ("architecture", "contracts", "models", "scenarios", "philosophy")
RELEASE_1_PHASES = {f"PH-{n}" for n in range(8)}
LATER_PHASES = {"PH-8", "PH-9"}
CROSS_REPOSITORIES = {
    "asset_intelligence": "Adopted predecessor product (DL-52, DL-110); absorption source",
    "home_steward": "Independent product: BehavesWell Extended Intelligence (DL-131, DL-153)",
    "voice_identity": "Sunset predecessor (DL-51); evidence only",
    "concierge": "Sunset predecessor (DL-51); evidence only",
}
TEST_DOC_REF = re.compile(r"\b(?:DL|OD)-\d+\b|#\d+\b|\bP-\d{2}\b|\bM-\d\b|\bD\d\b")
READINESS = {"yes", "no", "partial"}
CLASSIFICATIONS = ("MAPPED", "CONFLICTING", "ORPHANED", "SUPERSEDED", "PROPOSED", "UNVERIFIED")
REF = re.compile(
    r"\b(?:CMP-[A-Z]+|IF-\d{2}|DAT-\d{2}|CAP-\d{3}|WP-\d{2}[A-D]?|GAP-\d{2}|DEC-\d{2}|ADX-\d{2}"
    r"|SCN-\d{2}|PH-\d|VIEW-[A-R]|FR-\d{2})\b"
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
    reverse: dict[str, str] = {}
    for number, line in enumerate(LEDGER.read_text(encoding="utf-8").splitlines(), 1):
        match = re.match(r"^\|\s*\*{0,2}((?:DL|OD)-\d+)\*{0,2}\s*\|(.*)$", line)
        if not match:
            continue
        rid, body = match.group(1), match.group(2)
        if rid.startswith("DL-"):
            for od in re.findall(r"Resolves \*{0,2}(OD-\d+)", body[:1500]):
                reverse.setdefault(od, rid)
        status = re.match(r"\W*(Accepted|Resolved|Open|Superseded|Withdrawn|Closed)", body)
        superseded = re.search(r"[Ss]upersed\w* by \*{0,2}((?:DL|OD)-\d+)", body[:400])
        resolved = None
        if rid.startswith("OD-"):
            last = body.rstrip(" |").split(" | ")[-1]
            found = re.search(r"(?:Resolved|Closed|accepted as)[^|]{0,80}?\b((?:DL|OD)-\d+)", last)
            found = found or re.search(r"(?:Resolved|Closed)[^|]{0,80}?\b(DL-\d+)", body[:400])
            resolved = found.group(1) if found else None
        rows.append(
            {
                "id": rid,
                "line": number,
                "status": status.group(1)
                if status
                else (
                    "Accepted (constitutional, no status prefix)"
                    if rid.startswith("DL-")
                    else "No status in row"
                ),
                "superseded_by": superseded.group(1) if superseded else None,
                "resolved_by": resolved,
            }
        )
    for row in rows:
        if row["id"].startswith("OD-") and not row["resolved_by"] and row["id"] in reverse:
            row["resolved_by"] = reverse[row["id"]]
            if row["status"] == "No status in row":
                row["status"] = f"Resolved (per {reverse[row['id']]})"
    return rows


def git_files(repo: Path) -> tuple[str, list[str]]:
    """Return (HEAD sha, tracked files) for a sibling repository, using git when available."""
    try:
        head = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        files = subprocess.run(
            ["git", "-C", str(repo), "ls-files"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.splitlines()
    except OSError:
        return "UNKNOWN", []
    except subprocess.CalledProcessError:
        return "UNKNOWN", []
    return head, files


def build_cross_repository(text: str) -> dict:
    """File-level inventory of the sibling repositories the blueprint depends on (GAP-27)."""
    referenced = {(repo, rel) for repo, _sha, rel in CROSS_REPO_REF.findall(text)}
    repositories = []
    artifacts: list[dict] = []
    for repo, role in CROSS_REPOSITORIES.items():
        path = WORKSPACE / repo
        if not path.exists():
            repositories.append({"repository": repo, "role": role, "head": "UNAVAILABLE"})
            continue
        head, files = git_files(path)
        repositories.append({"repository": repo, "role": role, "head": head, "files": len(files)})
        for rel in sorted(files):
            suffix = Path(rel).suffix.lower()
            kind = (
                "document"
                if suffix == ".md"
                else "test"
                if "/tests/" in f"/{rel}" or Path(rel).name.startswith("test_")
                else "source"
                if suffix in {".py", ".js", ".ts", ".mjs", ".yaml", ".yml", ".json"}
                else "other"
            )
            status = "n/a"
            if kind == "document":
                head_text = (path / rel).read_text(encoding="utf-8", errors="replace")[:1500]
                found = re.search(r"(?:Document status|Status):\**\s*([^\n]+)", head_text)
                status = found.group(1).strip(" *>.") if found else "NONE"
            lowered = status.lower()
            if (repo, rel) in referenced:
                cls = "MAPPED"
            elif "historical" in lowered or "superseded" in lowered:
                cls = "SUPERSEDED"
            elif any(word in lowered for word in ("propos", "vision", "awaiting", "draft")):
                cls = "PROPOSED"
            else:
                cls = "UNVERIFIED"
            artifacts.append(
                {
                    "repository": repo,
                    "path": rel,
                    "kind": kind,
                    "status": status,
                    "classification": cls,
                }
            )
    counts: dict[str, dict[str, int]] = {}
    for art in artifacts:
        counts.setdefault(art["repository"], dict.fromkeys(CLASSIFICATIONS, 0))
        counts[art["repository"]][art["classification"]] += 1
    return {
        "register": "cross-repository",
        "schema_version": 1,
        "generated_by": "scripts/blueprint/blueprint.py inventory",
        "note": "Tracked files (git ls-files) of each sibling repository at the recorded HEAD. "
        "MAPPED means cited by the blueprint as repository@sha:path; UNVERIFIED means "
        "inventoried, not reconciled. Inventory is not reconciliation (GAP-27).",
        "repositories": repositories,
        "counts": counts,
        "artifacts": artifacts,
    }


def build_test_cases() -> dict:
    """Individual test cases with stable identifiers (GAP-33).

    Mapping is inherited from the file.
    """
    code_map = {e["path"]: e for e in load("code-map")["entries"]}
    cases: list[dict] = []
    python_tests = sorted(ROOT.glob("tests/**/test_*.py")) + sorted(
        ROOT.glob("apps/htbw_voice_evidence/tests/test_*.py")
    )
    for path in python_tests:
        rel = path.relative_to(ROOT).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        owners = {
            id(child): node.name
            for node in ast.walk(tree)
            if isinstance(node, ast.ClassDef)
            for child in node.body
        }
        for node in ast.walk(tree):
            if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            if not node.name.startswith("test"):
                continue
            owner = owners.get(id(node))
            node_id = f"{rel}::{owner + '::' if owner else ''}{node.name}"
            doc = ast.get_docstring(node) or ""
            cases.append(_case(node_id, rel, "pytest", doc, node.name, code_map))
    for path in sorted(ROOT.glob("tests/frontend/*.test.mjs")):
        rel = path.relative_to(ROOT).as_posix()
        source = path.read_text(encoding="utf-8")
        for match in re.finditer(r"^\s*(?:test|it)\(\s*(['\"`])(.+?)\1", source, re.M):
            name = match.group(2)
            cases.append(_case(f"{rel}::{name}", rel, "node:test", "", name, code_map))
    linked = sum(1 for c in cases if c["requirement_link"] == "CITED")
    return {
        "register": "test-cases",
        "schema_version": 1,
        "generated_by": "scripts/blueprint/blueprint.py inventory",
        "note": "One entry per test function or node:test case (parametrized pytest cases count "
        "once). Components and capabilities are inherited from the file (mapping_level 'file'); "
        "requirement_link is CITED only where the test's own docstring or name cites a ledger "
        "entry, issue or checkpoint. Automated verification is not HA-DEV runtime verification "
        "and not Owner acceptance.",
        "counts": {"cases": len(cases), "cited": linked, "file_level_only": len(cases) - linked},
        "entries": cases,
    }


def _case(node_id: str, rel: str, runner: str, doc: str, name: str, code_map: dict) -> dict:
    mapped = code_map.get(rel, {})
    refs = sorted(set(TEST_DOC_REF.findall(f"{doc} {name}")))
    return {
        "id": node_id,
        "file": rel,
        "runner": runner,
        "behaviour": (doc.strip().splitlines()[0] if doc.strip() else name)[:200],
        "cites": refs,
        "components": mapped.get("components", []),
        "capabilities": mapped.get("capabilities", []),
        "mapping_level": "file",
        "requirement_link": "CITED" if refs else "FILE-LEVEL ONLY",
        "verification": "automated",
        "ha_dev_runtime": "not recorded",
        "owner_acceptance": "not recorded",
    }


def doc_status(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")[:2000]
    match = re.search(r"Document status: ([^*\n]+)", text)
    return match.group(1).strip().rstrip(".") if match else "NONE"


def doc_category(rel: str, status: str) -> str:
    """Traceability category of a document, from its path and banner only (no review)."""
    parts = rel.split("/")
    if status.startswith("Historical"):
        return "SUPERSEDED"
    if len(parts) == 1 or parts[1] in {"governance", "blueprint"}:
        return "GOVERNANCE-RECORD"
    if parts[1] == "reference-home":
        return "OPERATIONAL-WORK"
    if parts[1] in {"patterns", "development"}:
        return "ENGINEERING-DEPENDENCY"
    canonical = status.startswith(("Canonical", "Accepted ADR", "Active \u2014 Canonical"))
    if parts[1] in REQUIREMENT_DIRS and canonical:
        return "COMMITTED-REQUIREMENT"
    return "UNCLASSIFIED"


def issue_category(issue: dict) -> str:
    """Traceability category of an issue, from its labels and title only (no review)."""
    if "bug" in issue["labels"]:
        return "DEFECT"
    if "(non-decision research)" in issue["title"]:
        return "RESEARCH-FINDING"
    if "open-decision" in issue["labels"]:
        return "GOVERNANCE-RECORD"
    return "UNCLASSIFIED"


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
    ledger_docs: dict[str, str] = {}
    ledger_issues: dict[int, str] = {}
    for line in LEDGER.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\|\s*\*{0,2}(DL-\d+)\*{0,2}\s*\|", line)
        if not match or match.group(1) not in referenced_ledger:
            continue
        for link in re.findall(r"\]\(([^)#]+\.md)", line):
            target = (LEDGER.parent / link).resolve()
            if target.is_relative_to(ROOT):
                ledger_docs.setdefault(target.relative_to(ROOT).as_posix(), match.group(1))
        for num in re.findall(r"Issue #(\d{1,3})\b", line[:600]):
            ledger_issues.setdefault(int(num), match.group(1))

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
        elif rel in ledger_docs:
            cls = "MAPPED"
        else:
            cls = "UNVERIFIED"
        doc_entry = {
            "type": "document",
            "id": rel,
            "status": status,
            "classification": cls,
            "traceability_category": doc_category(rel, status),
        }
        if cls == "MAPPED" and rel in ledger_docs and rel not in referenced_paths:
            doc_entry["mapped_via"] = ledger_docs[rel]
        artifacts.append(doc_entry)

    for row in ledger_entries():
        via = None
        if row["superseded_by"]:
            cls = "SUPERSEDED"
        elif row["status"] == "Open":
            cls = "PROPOSED"
        elif row["id"] in conflict_refs:
            cls = "CONFLICTING"
        elif row["id"] in referenced_ledger:
            cls = "MAPPED"
        elif row["resolved_by"] and row["resolved_by"] in referenced_ledger:
            cls, via = "MAPPED", row["resolved_by"]
        else:
            cls = "UNVERIFIED"
        entry = {
            "type": "decision",
            "id": row["id"],
            "status": row["status"],
            "line": row["line"],
            "classification": cls,
            "traceability_category": "SUPERSEDED" if row["superseded_by"] else "GOVERNANCE-RECORD",
        }
        if via:
            entry["mapped_via"] = via
        artifacts.append(entry)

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
        issue_via = None
        if number in referenced_issues:
            cls = "MAPPED"
        elif number in ledger_issues:
            cls, issue_via = "MAPPED", ledger_issues[number]
        elif issue["state"] == "OPEN":
            cls = "ORPHANED"
        else:
            cls = "UNVERIFIED"
        issue_entry = {
            "type": "issue",
            "id": f"#{number}",
            "status": issue["state"],
            "classification": cls,
            "traceability_category": issue_category(issue),
        }
        if issue_via:
            issue_entry["mapped_via"] = issue_via
        artifacts.append(issue_entry)

    counts: dict[str, dict[str, int]] = {}
    for art in artifacts:
        counts.setdefault(art["type"], dict.fromkeys(CLASSIFICATIONS, 0))
        counts[art["type"]][art["classification"]] += 1
    category_counts: dict[str, dict[str, int]] = {}
    for art in artifacts:
        if "traceability_category" in art:
            category_counts.setdefault(art["type"], dict.fromkeys(TRACE_CATEGORIES, 0))
            category_counts[art["type"]][art["traceability_category"]] += 1
    return {
        "register": "inventory",
        "schema_version": 1,
        "generated_by": "scripts/blueprint/blueprint.py inventory",
        "baseline_note": "Regenerate after changes; counts are evidence, not completeness claims.",
        "classification_rules": {
            "MAPPED": "Referenced by a blueprint document or register (a resolved open decision "
            "is mapped via the ledger entry that resolved it, recorded as mapped_via)",
            "CONFLICTING": "Party to a reported conflict (named in the evidence of a "
            "conflict-kind GAP entry); not thereby wrong",
            "ORPHANED": "Current code or test with no code-map entry, or open issue with no "
            "blueprint reference",
            "SUPERSEDED": "Historical document, or ledger entry marked superseded",
            "PROPOSED": "Blueprint artifact, or open decision",
            "UNVERIFIED": "Inventoried and current, but not reconciled in this pass (includes "
            "closed issues not cited)",
        },
        "traceability_categories": {
            "note": "Request Classification Gate (AGENTS.md; DL-180): every artifact is accounted "
            "for, but not every artifact belongs to a product release. Categories are derived "
            "mechanically from path, banner, labels and title; UNCLASSIFIED means not yet "
            "classified and blocks nothing. Source and test files are traced by code-map instead.",
            "primary_class": TRACE_CATEGORIES,
            "rules": {
                "document": "Historical banner -> SUPERSEDED; root files, docs/governance, "
                "docs/blueprint -> GOVERNANCE-RECORD; docs/reference-home -> OPERATIONAL-WORK; "
                "docs/patterns, docs/development -> ENGINEERING-DEPENDENCY; Canonical or accepted "
                "documents in architecture, contracts, models, scenarios, philosophy -> "
                "COMMITTED-REQUIREMENT; otherwise UNCLASSIFIED",
                "decision": "Superseded ledger entry -> SUPERSEDED; otherwise GOVERNANCE-RECORD",
                "issue": "Label bug -> DEFECT; title '(non-decision research)' -> "
                "RESEARCH-FINDING; label open-decision -> GOVERNANCE-RECORD; otherwise "
                "UNCLASSIFIED (new issues are classified at intake)",
            },
        },
        "counts": counts,
        "category_counts": category_counts,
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
        re.findall(r"\bVIEW-[A-R]\b", (BLUEPRINT / "diagrams.md").read_text(encoding="utf-8"))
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
    cap_register = registers["capabilities"]
    cap_release = {c["id"]: c["release"] for c in cap_register["entries"]}
    if set(cap_register.get("release_vocabulary", [])) != RELEASES:
        errors.append("capabilities: release_vocabulary differs from the validator's vocabulary")
    for name in RELEASES - set(cap_register.get("release_vocabulary_definitions", {})):
        errors.append(f"capabilities: release {name} has no definition")
    if tuple(cap_register.get("research_outcomes", ())) != RESEARCH_OUTCOMES:
        errors.append("capabilities: research_outcomes differ from the Request Classification Gate")
    for name in ("capabilities", "gaps"):
        for entry in registers[name]["entries"]:
            outcome = entry.get("research_outcome")
            if outcome is not None and outcome not in RESEARCH_OUTCOMES:
                errors.append(f"{entry['id']}: invalid research_outcome {outcome}")
    for kind, cls in registers["gaps"].get("request_class_by_kind", {}).items():
        if cls not in REQUEST_CLASSES:
            errors.append(f"gaps: kind {kind} maps to unknown class {cls}")
    for gap in registers["gaps"]["entries"]:
        if gap["kind"] not in registers["gaps"].get("request_class_by_kind", {}):
            errors.append(f"{gap['id']}: kind {gap['kind']} has no request class")
    inventory_path = REGISTERS / "inventory.json"
    if inventory_path.exists():
        for art in load("inventory")["artifacts"]:
            category = art.get("traceability_category")
            if category is not None and category not in TRACE_CATEGORIES:
                errors.append(f"inventory: {art['id']} has unknown category {category}")
    exclusions = cap_register.get("r1_exclusions", {})
    for cap in cap_register["entries"]:
        cid, release = cap["id"], cap["release"]
        if release not in RELEASES:
            errors.append(f"{cid}: invalid release {release}")
        for key, val in cap["readiness"].items():
            if val not in READINESS:
                errors.append(f"{cid}: readiness {key}={val}")
        if not cap["governing"] and not cap["open_decisions"]:
            errors.append(f"{cid}: no governing requirement and no open decision")
        evidence = cap.get("release_evidence", [])
        if not evidence:
            errors.append(f"{cid}: release has no source evidence")
        for item in evidence:
            if item.get("rank") not in range(1, 8) or not item.get("source"):
                errors.append(f"{cid}: malformed release evidence {item}")
            if item.get("rank") == 1 and "Owner" not in item.get("source", ""):
                errors.append(f"{cid}: rank-1 evidence must cite an Owner decision")
        if release == "NOT-RELEASE-BOUND":
            errors.append(f"{cid}: a capability is a product deliverable, not NOT-RELEASE-BOUND")
        if release == "EXPLORATORY" and "research_outcome" not in cap:
            errors.append(f"{cid}: EXPLORATORY capability needs research_outcome (null while open)")
        if release in {"R2-COMMITTED", "R3-COMMITTED"} and not any(
            item.get("rank") in {1, 2, 3} for item in evidence
        ):
            errors.append(f"{cid}: {release} requires an explicit release decision (rank 1-3)")
        if release.startswith("R1-"):
            for dl in cap["governing"]:
                if dl in exclusions:
                    errors.append(f"{cid}: {release} but governed by {dl} ({exclusions[dl]})")
        if release == "R2-DEPENDENCY" and not any(
            cap_release.get(t) == "R2-COMMITTED" for t in cap.get("enables", [])
        ):
            errors.append(f"{cid}: R2-DEPENDENCY must enable an R2-COMMITTED capability")
        if cap["readiness"].get("owner_accepted") == "yes" and not cap.get(
            "owner_acceptance_evidence"
        ):
            errors.append(f"{cid}: owner_accepted=yes without owner_acceptance_evidence")
        if "owner_accepted_requirements" in cap and cap["readiness"].get("owner_accepted") != "yes":
            errors.append(f"{cid}: owner_accepted_requirements without owner_accepted=yes")
        if not cap["work_packages"]:
            warnings.append(f"{cid}: no work package")
        if release in OPEN_RELEASES:
            warnings.append(f"{cid}: release {release} (needs Owner decision or evidence)")
        for conflict in cap.get("release_conflicts", []):
            if release.startswith("R1-") and re.search(
                r"Post-launch|North Star", conflict["class"]
            ):
                warnings.append(f"{cid}: {release} differs from Season 1 class (GAP-31)")
    for comp in registers["components"]["entries"]:
        if not comp.get("authority"):
            errors.append(f"{comp['id']}: no authority")
    wps = {w["id"]: w for w in registers["work-packages"]["entries"]}
    for wp in wps.values():
        if wp["phase"] not in phases:
            errors.append(f"{wp['id']}: unknown phase {wp['phase']}")
        if wp["release"] not in RELEASES:
            errors.append(f"{wp['id']}: invalid release {wp['release']}")
        for cid in wp["capabilities"]:
            rel = cap_release.get(cid, "")
            if (rel.startswith("R1-") or rel == "R2-DEPENDENCY") and wp[
                "phase"
            ] not in RELEASE_1_PHASES:
                errors.append(f"{wp['id']}: Release 1.0 capability {cid} in {wp['phase']}")
            if (
                rel in {"R2-COMMITTED", "R3-COMMITTED", "R3-EXTENSION"}
                and wp["phase"] not in LATER_PHASES
            ):
                errors.append(f"{wp['id']}: later-release capability {cid} in {wp['phase']}")
        for cid in wp["capabilities"]:
            if wp["id"] not in next(
                (c["work_packages"] for c in cap_register["entries"] if c["id"] == cid), []
            ):
                errors.append(f"{wp['id']}: lists {cid}, which does not list it back")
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

    validate_requirements(registers, errors, warnings)
    import baseline  # noqa: PLC0415

    baseline.validate(errors, warnings)
    import delivery  # noqa: PLC0415

    delivery.validate(errors, warnings)
    validate_foundation(registers, errors, warnings)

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
    for extra in ("test-cases", "cross-repository"):
        extra_path = REGISTERS / f"{extra}.json"
        if extra_path.exists():
            data = json.loads(extra_path.read_text(encoding="utf-8"))
            print(f"  {extra}: {json.dumps(data['counts'])}")
    print(f"  warnings: {len(warnings)}")
    for warning in warnings:
        print(f"    - {warning}")
    print(f"  errors: {len(errors)}")
    for error in errors:
        print(f"    - {error}")
    return 1 if (strict and errors) else 0


FOUNDATION_DECISION_FIELDS = (
    "title", "features", "native_mechanism", "alternatives", "recommendation", "rationale",
    "tradeoffs", "failure", "security", "quality", "release_1", "release_2", "release_3",
    "verification", "approval_required", "group", "current", "proposed_change", "native_first",
    "tests", "unknowns",
)  # fmt: skip
RESOLUTION_KEYS = (
    "stores", "store_alternatives", "consistency_rules", "consistency_questions", "operations",
    "corruption", "removal_matrix", "removal_rules", "recovery", "not_restorable",
    "people_boundary", "durability", "owner_targets", "explainability_policy", "if11",
    "if11_release_1_contracts", "automation_catalog", "amendments", "gold_platinum", "readiness",
    "contradictions", "work_package", "unknowns",
)  # fmt: skip
REMOVAL_FIELDS = (
    "category", "owner", "storage", "removal", "retention_authority", "notice", "cleanup",
    "verification", "residual",
)  # fmt: skip
CATALOG_FIELDS = (
    "output", "entity", "governing", "native", "authority", "meaning", "freshness", "unknown",
    "authorization", "explainability", "gold", "lifecycle", "status",
)  # fmt: skip
PACKAGE_DOCS = ("foundation-architecture.md", "foundation-decision-package.md")
LIFECYCLE_FIELDS = (
    "category", "data", "authority", "ownership", "persistence", "durability", "retention",
    "authorization", "backup", "recovery", "failure", "removal", "status",
)  # fmt: skip
RELEASE_ROLES = {"R1 home", "R2 Foundation interface", "R3 extension point"}


def validate_foundation(registers: dict, errors: list[str], warnings: list[str]) -> None:
    """Foundation architecture checks (directive of 2026-12-16, section 39).

    Coverage, provenance, release consistency and no approval claims; a zero-error result is
    not architecture approval."""
    fnd = registers.get("foundation")
    if fnd is None:
        return
    caps = {c["id"]: c for c in registers["capabilities"]["entries"]}
    decisions = {d["id"] for d in registers["owner-decisions"]["entries"]}
    ledger_ids = {r["id"] for r in ledger_entries()}
    statuses = set(fnd["status_vocabulary"])
    classes = set(fnd["failure_classes"])
    primary: dict[str, list[str]] = {}
    letters: set[str] = set()
    for fr in fnd["entries"]:
        fid = fr["id"]
        letters.update(fr["checklist"])
        for cid in fr["features"]:
            primary.setdefault(cid, []).append(fid)
        for cid in fr["features"] + fr["secondary_features"]:
            if cid not in caps:
                errors.append(f"{fid}: unknown feature {cid}")
        if fr["status"] not in statuses:
            errors.append(f"{fid}: status {fr['status']} not in the status vocabulary")
        if fr["release_role"] not in RELEASE_ROLES:
            errors.append(f"{fid}: release_role {fr['release_role']} unknown")
        for scenario in fnd["required_scenarios"]:
            if scenario not in fr["failure"]:
                errors.append(f"{fid}: failure behaviour for {scenario} not defined")
        for scenario, value in fr["failure"].items():
            if scenario not in fnd["failure_scenarios"]:
                errors.append(f"{fid}: unknown failure scenario {scenario}")
            if value.split(":")[0] not in classes:
                errors.append(f"{fid}: {scenario} does not start with a failure class")
        for dec in fr["decisions"]:
            if dec not in decisions:
                errors.append(f"{fid}: unknown decision {dec}")
        if fr["status"] == "OWNER ACCEPTED" and not any(
            caps[c]["readiness"].get("owner_accepted") == "yes" for c in fr["features"]
        ):
            errors.append(f"{fid}: OWNER ACCEPTED without an Owner-accepted feature")
        if not fr["removal"] or not fr["owns"]:
            errors.append(f"{fid}: ownership or removal not defined")
    for cid, cap in caps.items():
        homes = primary.get(cid, [])
        if len(homes) != 1:
            errors.append(f"{cid}: {len(homes)} primary Foundation responsibilities (must be 1)")
            continue
        role = next(fr["release_role"] for fr in fnd["entries"] if fr["id"] == homes[0])
        if cap["release"].startswith("R2") and role != "R2 Foundation interface":
            errors.append(f"{cid}: Release 2.0 feature not behind a Release 2.0 boundary")
        if cap["release"].startswith("R3") and role != "R3 extension point":
            errors.append(f"{cid}: Release 3.0 feature not at an extension point")
        if cap["release"].startswith("R1") and role != "R1 home":
            errors.append(f"{cid}: Release 1.0 feature without a Release 1.0 home")
    missing = {chr(c) for c in range(ord("A"), ord("Y"))} - letters
    if missing:
        errors.append(f"foundation: checklist items without a home: {sorted(missing)}")
    sources = fnd["native_sources"]
    for nf in fnd["native_findings"]:
        if nf["source"] not in sources:
            errors.append(f"foundation: {nf['id']} cites unknown source {nf['source']}")
    for d in fnd["decisions"]:
        did = d["id"]
        if did not in decisions:
            errors.append(f"foundation: decision {did} not in owner-decisions")
        for field in FOUNDATION_DECISION_FIELDS:
            if not d.get(field):
                errors.append(f"foundation: {did} has no {field}")
        if len(d["alternatives"]) < 2:
            errors.append(f"foundation: {did} considers fewer than two alternatives")
        # Only the Owner approves: OWNER APPROVED needs the ledger entry recording the approval.
        approved = d.get("status") == "OWNER APPROVED" and d.get("approved_by") in ledger_ids
        if d.get("status") != "PROPOSED" and not approved:
            errors.append(f"foundation: {did} status {d.get('status')} (only the Owner approves)")
        for dl in d["amends"]:
            if dl not in ledger_ids:
                errors.append(f"foundation: {did} amends unknown ledger entry {dl}")
        for cid in d["features"]:
            if cid not in caps:
                errors.append(f"foundation: {did} unknown feature {cid}")
    cats = {lc["category"] for lc in fnd["lifecycles"]}
    if len(cats) != 10:
        errors.append(f"foundation: {len(cats)} data lifecycle categories (directive lists 10)")
    for lc in fnd["lifecycles"]:
        for field in LIFECYCLE_FIELDS:
            if not lc.get(field):
                errors.append(f"foundation: {lc['id']} has no {field}")
    fams = fnd["impact"]["families"]
    for row in fnd["impact"]["rows"]:
        for fam in fams:
            if fam not in row["verdicts"]:
                errors.append(f"foundation: impact of {row['decision']} on {fam} not assessed")
    fr_ids = {fr["id"] for fr in fnd["entries"]}
    reqs_path = REGISTERS / "requirements.json"
    if reqs_path.exists():
        reqs = json.loads(reqs_path.read_text(encoding="utf-8"))
        rules = {
            r["quality"]["rule"]
            for r in reqs["entries"]
            if r.get("quality") and r["status"] == "ACTIVE"
        }
        homes = fnd["quality_rule_homes"]
        for rule in sorted(rules - set(homes)):
            errors.append(f"foundation: Quality Scale rule {rule} has no architectural home")
        for rule, home in homes.items():
            if home not in fr_ids:
                errors.append(f"foundation: rule {rule} homed in unknown {home}")
        active = [r for r in reqs["entries"] if r["status"] == "ACTIVE"]
        for r in active:
            known = r.get("requirement_class") in reqs["requirement_classes"]
            if not r.get("architecture") or not known:
                errors.append(f"{r['id']}: no architecture coverage or class")
                break
        r1 = [r for r in active if r["release"] == "1.0"]
        uncovered = [r["id"] for r in r1 if r["architecture"]["coverage"] == "NOT COVERED"]
        if uncovered:
            warnings.append(f"foundation: {len(uncovered)} Release 1.0 requirements NOT COVERED")
        arch = reqs["counts"]["architecture"]
        warnings.append(
            "foundation: Release 1.0 coverage "
            + ", ".join(f"{k} {v}" for k, v in arch["release_1_by_coverage"].items())
            + " (foundation-architecture.md section 18)"
        )
    validate_resolution(fnd, errors)
    # A decision whose Owner approval is recorded in the ledger may be stated as approved.
    approved_decisions = {
        d["id"]
        for d in fnd["decisions"]
        if d.get("status") == "OWNER APPROVED" and d.get("approved_by") in ledger_ids
    }
    for doc_name in PACKAGE_DOCS:
        doc = BLUEPRINT / doc_name
        if not doc.exists():
            errors.append(f"{doc_name}: missing")
            continue
        text = doc.read_text(encoding="utf-8")
        banner = re.sub(r"[\s>]+", " ", text[:900])
        # DEC-24 (DL-198) makes these documents the Owner-approved design basis; until then they
        # must say they are not Owner-approved.
        if "DEC-24" in approved_decisions:
            if "OWNER APPROVED DESIGN BASIS" not in banner or "DL-198" not in banner:
                errors.append(f"{doc_name}: banner must state the DEC-24 design basis (DL-198)")
        elif "not Owner-approved" not in banner:
            errors.append(f"{doc_name}: banner must state not Owner-approved")
        for name, body in re.findall(
            r"<!-- generated:(\w+) -->\n(.*?)<!-- /generated:\1 -->", text, flags=re.S
        ):
            if not body.strip():
                errors.append(f"{doc_name}: generated block {name} is empty")
        claims = re.findall(
            r"(?i)\b(?:architecture|foundation|DEC-\d{2}) (?:is|has been) (?:owner[- ])?approved\b",
            text,
        )
        allowed = set(approved_decisions)
        if "DEC-24" in approved_decisions:
            allowed |= {"ARCHITECTURE", "FOUNDATION"}
        claims = [c for c in claims if c.split()[0].upper() not in allowed]
        if claims:
            errors.append(f"{doc_name}: unsupported approval claim {claims[0]!r}")


def validate_resolution(fnd: dict, errors: list[str]) -> None:
    """Group A/B/C resolution checks (directive of 2026-12-16, consequential questions)."""
    res = fnd.get("resolution")
    if res is None:
        errors.append("foundation: resolution section missing")
        return
    for key in RESOLUTION_KEYS:
        if not res.get(key):
            errors.append(f"foundation: resolution has no {key}")
    letters = [q["id"] for q in res["consistency_questions"]]
    if letters != [chr(c) for c in range(ord("A"), ord("O"))]:
        errors.append("foundation: consistency questions must be A to N in order")
    letters = [q["id"] for q in res["durability"]]
    if letters != [chr(c) for c in range(ord("A"), ord("Q"))]:
        errors.append("foundation: durability questions must be A to P in order")
    required = {
        "Active configuration", "Recovery evidence", "Operational entities",
        "Explainability history and governed records", "Connected Storage archives",
        "Separately owned App data", "Separately owned appliance data",
    }  # fmt: skip
    cats = {row["category"] for row in res["removal_matrix"]}
    if required - cats:
        errors.append(f"foundation: removal matrix lacks {sorted(required - cats)}")
    for row in res["removal_matrix"]:
        for field in REMOVAL_FIELDS:
            if not row.get(field):
                errors.append(f"foundation: {row['id']} has no {field}")
    homes = set(res["people_homes"])
    if len(res["people_boundary"]) < 12:
        errors.append("foundation: People boundary must assign at least the 12 directive items")
    for row in res["people_boundary"]:
        if row["home"] not in homes:
            errors.append(f"foundation: People item {row['item']} has unknown home {row['home']}")
    words = res["policy_words"]
    if len(res["explainability_policy"]) != 6:
        errors.append("foundation: Explainability failure policy must cover 6 action classes")
    for row in res["explainability_policy"]:
        for col in ("local_capture_unavailable", "archive_unavailable", "window_full"):
            if not any(w in row[col] for w in words):
                errors.append(f"foundation: policy {row['class']}/{col} uses no policy word")
    if len(res["if11"]) != 12:
        errors.append("foundation: IF-11 review must cover 12 topics")
    for row in res["automation_catalog"]:
        for field in CATALOG_FIELDS:
            if not row.get(field):
                errors.append(f"foundation: {row['id']} has no {field}")
    dec_ids = {d["id"] for d in fnd["decisions"]}
    for row in res["gold_platinum"]:
        if row["decision"] not in dec_ids:
            errors.append(f"foundation: Gold/Platinum row for unknown {row['decision']}")
    missing_gp = dec_ids - {row["decision"] for row in res["gold_platinum"]} - {"DEC-24"}
    if missing_gp:
        errors.append(f"foundation: no Gold/Platinum assessment for {sorted(missing_gp)}")
    reqs_path = REGISTERS / "requirements.json"
    if reqs_path.exists():
        reqs = json.loads(reqs_path.read_text(encoding="utf-8"))
        flagged = {
            r["id"]
            for r in reqs["entries"]
            if r["status"] == "ACTIVE" and r["architecture"]["coverage"] == "AMENDMENT REQUIRED"
        }
        # An Owner-approved amendment is applied (DL-191, DL-194), so it is no longer flagged.
        listed = {
            a["requirement"]
            for a in res["amendments"]
            if not str(a.get("approval_status", "")).startswith("OWNER APPROVED")
        }
        if flagged != listed:
            errors.append(
                "foundation: amendment table differs from AMENDMENT REQUIRED requirements: "
                f"missing {sorted(flagged - listed)}, extra {sorted(listed - flagged)}"
            )
        for a in res["amendments"]:
            # A Foundation decision, or an accepted ledger decision the amendment applies (DL-221).
            known = a["decision"] in dec_ids or re.fullmatch(r"DL-\d+", a["decision"])
            if not known or not a["proposed"] or not a["approval"]:
                errors.append(f"foundation: amendment {a['requirement']} incomplete")


def validate_requirements(registers: dict, errors: list[str], warnings: list[str]) -> None:
    """Requirements Baseline checks (DL-181, DL-182).

    Counts are reported; a zero-error result is not a completeness claim."""
    path = REGISTERS / "requirements.json"
    if not path.exists():
        errors.append("requirements.json missing: run blueprint.py inventory")
        return
    reqs = json.loads(path.read_text(encoding="utf-8"))
    caps = {c["id"]: c for c in registers["capabilities"]["entries"]}
    functions = load("functions")["entries"]
    placed = [f for fn in functions for f in fn["features"]]
    for cid in caps:
        if placed.count(cid) != 1:
            errors.append(
                f"functions: feature {cid} placed {placed.count(cid)} times (must be once)"
            )
        if not caps[cid].get("description"):
            errors.append(f"{cid}: feature has no description")
    for fid in placed:
        if fid not in caps:
            errors.append(f"functions: unknown feature {fid}")
    seen: set[str] = set()
    numbers = set()
    for r in reqs["entries"]:
        rid = r["id"]
        if not re.match(r"^BW-REQ-\d{4}$", rid):
            errors.append(f"requirements: invalid identifier {rid}")
            continue
        if rid in seen:
            errors.append(f"requirements: duplicate identifier {rid}")
        seen.add(rid)
        numbers.add(int(rid[7:]))
        if r.get("status") == "SUPERSEDED":
            continue
        if r["feature"] not in caps:
            errors.append(f"{rid}: unknown feature {r['feature']}")
            continue
        if not (ROOT / r["source"]["path"]).exists():
            errors.append(f"{rid}: source {r['source']['path']} missing")
        if r["type"] == "PRODUCT" and r["release"] == "Not release-bound":
            errors.append(f"{rid}: a product requirement cannot be NOT-RELEASE-BOUND")
        if r["release_class"] != caps[r["feature"]]["release"]:
            errors.append(f"{rid}: release differs from its feature without a recorded decision")
        if r["release"] == "1.0" and not caps[r["feature"]]["work_packages"]:
            errors.append(f"{rid}: Release 1.0 requirement whose feature has no work package")
    missing = [n for n in range(1, reqs["next_number"]) if n not in numbers]
    if missing:
        errors.append(f"requirements: identifiers deleted instead of superseded: {missing[:10]}")
    if len({r["key"] for r in reqs["entries"]}) != len(reqs["entries"]):
        errors.append("requirements: duplicate source keys")
    active = {r["id"] for r in reqs["entries"] if r.get("status") == "ACTIVE"}
    case_ids = {c["id"] for c in load("test-cases")["entries"]}
    for link in load("test-requirement-map")["entries"]:
        if link["test"] not in case_ids:
            errors.append(f"test-requirement-map: unknown test {link['test']}")
        for rid in link["requirements"]:
            if rid not in active:
                errors.append(
                    f"test-requirement-map: {link['test']} links inactive or unknown {rid}"
                )
    counts = reqs["counts"]
    warnings.append(
        f"requirements: {counts['definition_gaps']} with a definition gap, "
        f"{counts['compound']} compound, "
        f"{counts['by_extraction_confidence'].get('LOW', 0)} LOW-confidence decision sentences "
        "to check "
        "(requirements-baseline.md)"
    )
    warnings.append(
        f"requirements: {counts['active'] - counts['with_requirement_level_tests']} "
        f"of {counts['active']} "
        "have no requirement-level test link (WP-03)"
    )


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] not in {"inventory", "requirements", "validate"}:
        print(__doc__)
        return 2
    if argv[1] in {"inventory", "requirements"}:
        inventory = build_inventory()
        generated = {
            "inventory": inventory,
            "test-cases": build_test_cases(),
            "cross-repository": build_cross_repository(blueprint_text()),
        }
        for name, data in generated.items():
            (REGISTERS / f"{name}.json").write_text(
                json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
            )
        for kind, counts in inventory["counts"].items():
            print(kind, counts)
        print("test-cases", generated["test-cases"]["counts"])
        for repo, counts in generated["cross-repository"]["counts"].items():
            print(repo, counts)
        # The requirements baseline enriches test-cases.json, so it always follows the inventory.
        import requirements  # noqa: PLC0415

        baseline = requirements.build()
        print("requirements", json.dumps(baseline["counts"]))
        import baseline as release_baseline  # noqa: PLC0415

        plan = release_baseline.build()
        print("release-1-baseline", json.dumps({m["n"]: m["value"] for m in plan["metrics"]}))
        import delivery  # noqa: PLC0415

        print("release-1-delivery-map", json.dumps(delivery.build()["comparison"]))
        return 0
    return validate("--strict" in argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
