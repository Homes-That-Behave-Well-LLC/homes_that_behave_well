"""BehavesWell Requirements Baseline builder (Issue #226; DL-181, DL-182).

``python scripts/blueprint/blueprint.py requirements`` regenerates:

- ``registers/requirements.json``: the authoritative register of requirement IDs (BW-REQ-NNNN).
  IDs are permanent: a requirement whose source text changes keeps its ID when it can be matched
  (same source section, similar text), and a requirement whose source disappears is kept as
  SUPERSEDED, never deleted or reused.
- ``registers/test-cases.json`` requirement links, ``registers/issue-traceability.json``, the Owner
  view ``requirements-inventory.html`` and the summary in ``requirements-baseline.md``.

Requirements are extracted mechanically from governed sources, so nothing is invented:
canonical contract units, accepted decision-ledger clauses for features no canonical contract
covers, and the official Integration Quality Scale rules as assessed in
``docs/governance/home-assistant-quality.md``. Granularity limits and missing definitions are
recorded on each requirement, never hidden.
"""

# ruff: noqa: E501  (prose register text and the HTML view template are long string literals)

from __future__ import annotations

import difflib
import hashlib
import html
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BLUEPRINT = ROOT / "docs" / "blueprint"
REGISTERS = BLUEPRINT / "registers"
LEDGER = ROOT / "docs" / "governance" / "decision-ledger.md"
QUALITY = ROOT / "docs" / "governance" / "home-assistant-quality.md"
RULE_URL = "https://contributors.home-assistant.io/core/quality-scale/{}/"
BASELINE_SHA = "7c43fd3"

# Canonical contracts (and the Active performance contract that governs CAP-190): default feature,
# then section overrides matched against any heading in the unit's heading path.
CONTRACTS: dict[str, tuple[str, list[tuple[str, str]]]] = {
    # Foundation platform contracts (Owner-approved DEC-03 to DEC-12, DL-191 to DL-196): sections are
    # listed broad first, so a subsection key overrides its section's key.
    "foundation": (
        "CAP-013",
        [
            ("Configuration persistence and consistency", "CAP-112"),
            # DL-239: household settings, capability eligibility and the Permission Change Impact
            # Review are policy obligations of Operational Trust (WP-24), not configuration persistence.
            ("Household settings, capability eligibility and permission changes", "CAP-041"),
            # DL-240: capability availability, integration recovery and household guidance are
            # policy obligations of the same capability (WP-24).
            ("Capability availability, integration recovery and household guidance", "CAP-041"),
            # DL-239 and DL-241: the Framework-aligned object presentation is built and accepted
            # with the packages that own the pages: Places with WP-24 (CAP-041), People with WP-21.
            # DL-242: the catalog from Home Assistant is the same policy capability (WP-24); the
            # Home's and each Person's resource bindings are WP-26 (CAP-012) and WP-25 (CAP-022).
            ("Capability catalog from Home Assistant", "CAP-041"),
            ("Home and Person resources", "CAP-012"),
            ("Home resources and the Home's AI source", "CAP-012"),
            ("Framework-aligned object presentation", "CAP-041"),
            # DL-248: one rule for every page; its first use is the identity level (WP-24).
            ("Rules in Setup, current values in Overview", "CAP-041"),
            ("Framework-aligned People presentation", "CAP-021"),
            ("Recovery adaptation", "CAP-009"),
            ("Removal (DEC-04", "CAP-131"),
            ("People boundary (DEC-08", "CAP-021"),
            ("Explainability evidence memory", "CAP-091"),
            # DL-240: Basic and Advanced Explainability access and research are presentation (WP-32).
            ("Basic and Advanced Explainability, research and capacity", "CAP-092"),
            ("Core reconstruction fallback", "CAP-092"),
            ("Failure policy", "CAP-090"),
            ("Minimum durable evidence", "CAP-090"),
            ("Extended Intelligence interface", "CAP-162"),
            ("Coding AI appliance", "CAP-161"),
            ("Automation interface", "CAP-122"),
        ],
    ),
    "room-configuration": (
        "CAP-003",
        [
            ("Room Interaction defaults", "CAP-007"),
            ("Derived projection", "CAP-005"),
            ("Primary Authority record", "CAP-008"),
            ("Merged Place recovery", "CAP-009"),
            ("Sensors and Composite", "CAP-008"),
        ],
    ),
    "contextual-vocabulary": ("CAP-006", []),
    "truth": (
        "CAP-050",
        [
            ("Location Facts", "CAP-052"),
            ("Engagement Facts", "CAP-052"),
            ("Historical Facts", "CAP-051"),
        ],
    ),
    "continuity": ("CAP-070", [("Scope rules", "CAP-023")]),
    "stewardship": (
        "CAP-064",
        [
            ("Cooperation with the asset model", "CAP-060"),
            ("Assets in BehavesWell Core", "CAP-060"),
        ],
    ),
    "operational-trust": (
        "CAP-041",
        [
            ("Consent, participation", "CAP-021"),
            ("Retention and preservation", "CAP-130"),
            ("Voice Evidence after a restore", "CAP-031"),
        ],
    ),
    "identity": (
        "CAP-030",
        [
            ("Participation and consent", "CAP-021"),
            ("Contract B", "CAP-031"),
            ("Contract C", "CAP-033"),
            ("Contract D", "CAP-031"),
            ("Voice Evidence App boundary", "CAP-032"),
            ("voice evidence provider may", "CAP-032"),
        ],
    ),
    "concierge": (
        "CAP-080",
        [
            ("Delivery outcomes", "CAP-081"),
            ("Acknowledgement", "CAP-081"),
            ("Delivery Retry", "CAP-081"),
            ("Re-Presentation", "CAP-081"),
            ("Presentation Rendering", "CAP-081"),
            ("Compound", "CAP-083"),
            # DL-240: the Person-scoped Knowledge Concierge is General Reasoning (WP-83).
            ("Knowledge Concierge (DL-240)", "CAP-042"),
            ("Personas and conversation agents", "CAP-042"),
        ],
    ),
    "performance": ("CAP-190", []),
}
ALL_CONTRACT_OVERRIDES = [("Explainability contributions", "CAP-090")]
# Owner-approved contract units shorter than the 20-character fragment guard, kept verbatim:
# DL-195 stub acceptance ("Failure isolation") and DL-194 minimum durable evidence (ME-7).
SHORT_APPROVED_UNITS = {"failure isolation;", "ME-7: the purpose;"}
EXCLUDED_HEADINGS = re.compile(
    r"^(\d+\.\s*)?(owning responsibility|open decisions?|related documents|purpose|consumes|"
    r"V2 Governance Consumption|Ownership Boundary Validation|Terminology Alignment|Final Principle)",
    re.I,
)
NORMATIVE = re.compile(
    r"\b(must|shall|never|must not|may not|cannot|is required|are required|only|no longer|always)\b",
    re.I,
)
RECORDING_NOTES = re.compile(r"^\*\*\d+\.\s+Recording notes\b", re.I)
META = re.compile(
    r"(this ledger|no agent decided|notes section|this row|formal acceptance review|records only what|"
    r"remains accepted|second decision|was reopened|reopened|raised on|this correction|precedent|"
    r"grounding in|proven, not assumed|the defect this|remediation record|acceptance review)",
    re.I,
)

# Feature-level native Home Assistant mechanism (master-architecture sections 4 and 20; DL-175).
NATIVE: dict[str, str] = {
    "CAP-001": "Native Area registry (read through supported websocket commands)",
    "CAP-002": "Native admin-only config/area_registry and label_registry commands (DL-149, DL-173)",
    "CAP-003": "Config subentries today; Store proposed (DEC-03)",
    "CAP-004": "Config subentries over native Areas (no native object, DL-68)",
    "CAP-005": "Native device, entity and integration registries (DL-164)",
    "CAP-006": "Native names and aliases first (DL-163); Core vocabulary extension",
    "CAP-007": "Native Assist targeting; Core extension",
    "CAP-008": "Native Area temperature and humidity settings (DL-157)",
    "CAP-009": "Store-backed recovery and native Repairs (DL-179)",
    "CAP-010": "Not assessed (decision pending, DEC-05)",
    "CAP-011": "Native Floor registry",
    "CAP-012": "Native integrations for mailbox and calendar; Core association",
    "CAP-013": "Native registries own objects; Core references stable native IDs (DL-31)",
    "CAP-020": "Native person registry and person/create (DL-149)",
    "CAP-021": "Native person; Core extension records",
    "CAP-022": "Native integrations; Core association",
    "CAP-023": "Core extension of native person",
    "CAP-024": "Core extension of native person",
    "CAP-025": "Native users and admin flag never imply authority (DL-57); Core grants",
    "CAP-030": "Core extension; native Assist pipeline context",
    "CAP-031": "Supervisor App (Wyoming-compatible runtime)",
    "CAP-032": "Supervisor App and Supervisor discovery",
    "CAP-033": "Supervisor App (Wyoming-compatible runtime)",
    "CAP-034": "Not assessed (no implementation authorised)",
    "CAP-040": "Native websocket require_admin and Home Assistant users",
    "CAP-041": "Core policy evaluation (no native equivalent)",
    "CAP-042": "Native conversation agents and LLM APIs",
    "CAP-050": "Native states as evidence; Core Facts",
    "CAP-051": "Native Recorder as evidence; Core temporal records",
    "CAP-052": "Native person, device_tracker and occupancy entities as evidence",
    "CAP-060": "HTBW-owned native Asset Device (DL-158)",
    "CAP-061": "Native entities on the Asset Device",
    "CAP-062": "Connected Storage through native network storage (DL-44)",
    "CAP-063": "Core records",
    "CAP-064": "Core records; native Repairs and notifications as surfaces",
    "CAP-065": "Native Store read of the predecessor integration (one-time)",
    "CAP-070": "Native media players and Assist satellites as targets",
    "CAP-080": "Native Assist and conversation (DL-69)",
    "CAP-081": "Native notify and Assist announce surfaces",
    "CAP-082": "Native devices and entities as Delivery Surfaces",
    "CAP-083": "Not assessed (excluded from V1, DL-80)",
    "CAP-090": "Core library (no native equivalent)",
    "CAP-091": "SQLite in Connected Storage (DL-137 exception; GAP-03)",
    "CAP-092": "Native Assist (DL-140)",
    "CAP-093": "Connected Storage",
    "CAP-100": "Native network storage and media directories (DL-44)",
    "CAP-110": "Native custom panel (panel_custom) and Design System (DL-172)",
    "CAP-112": "Native config entries and subentries",
    "CAP-113": "Native custom panel",
    "CAP-114": "Core artifact",
    "CAP-120": "Native diagnostics platform with async_redact_data",
    "CAP-121": "Native issue registry (Repairs)",
    "CAP-122": "Native entities, events and actions",
    "CAP-125": "Core boundary",
    "CAP-130": "Core export and erasure",
    "CAP-131": "Native config entry removal (async_remove_entry)",
    "CAP-140": "Official Integration Quality Scale",
    "CAP-150": "Not assessed",
    "CAP-151": "Not assessed (excluded from V1, DL-81)",
    "CAP-152": "Not assessed (excluded from V1, DL-83)",
    "CAP-153": "Not assessed (extension point)",
    "CAP-160": "Not assessed (Release 2.0)",
    "CAP-161": "Not assessed",
    "CAP-162": "Not assessed (Release 1.0 interface for Release 2.0)",
    "CAP-163": "Not assessed (exploratory)",
    "CAP-165": "Not assessed (definition required)",
    "CAP-170": "Home Assistant brands and App icon conventions",
    "CAP-180": "Marketplace and App repository conventions",
    "CAP-190": "Not assessed (targets undefined, GAP-04)",
}
RELEASE_OF = {
    "R1-COMMITTED": "1.0",
    "R1-FOUNDATION": "1.0",
    "R2-COMMITTED": "2.0",
    "R2-DEPENDENCY": "1.0",
    "R3-COMMITTED": "3.0",
    "R3-EXTENSION": "3.0",
    "EXPLORATORY": "Exploratory",
    "CONFLICTING": "Unassigned (conflicting evidence)",
    "UNVERIFIED": "Unassigned (unverified)",
    "UNASSIGNED": "Unassigned",
    "NOT-RELEASE-BOUND": "Not release-bound",
}
IMPLEMENTATION_STATES = (
    "NOT STARTED",
    "PARTIAL",
    "IMPLEMENTED",
    "AUTOMATED VERIFIED",
    "OWNER RUNTIME VERIFIED",
    "OWNER ACCEPTED",
    "RELEASE READY",
)


def load(name: str) -> Any:
    return json.loads((REGISTERS / f"{name}.json").read_text(encoding="utf-8"))


def save(name: str, data: Any) -> None:
    (REGISTERS / f"{name}.json").write_text(
        json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def clean(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = text.replace("**", "").replace("`", "").replace("\\|", "|")
    return re.sub(r"\s+", " ", text).strip()


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", clean(text).lower()).strip()


def title_of(text: str, peer: bool = False) -> str:
    # A peer-column row keeps every labelled cell: splitting at ";" would drop all but the first.
    first = clean(text) if peer else re.split(r"(?<=[.;])\s", clean(text), maxsplit=1)[0]
    return first if len(first) <= 110 else first[:107].rstrip() + "..."


# --------------------------------------------------------------------------- source extraction


def markdown_units(text: str) -> list[dict[str, Any]]:
    """Bullets (with nested children), table rows (with their header) and paragraphs."""
    out: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    heads: list[tuple[int, str]] = []
    header: list[str] = []
    lines = text.split("\n")

    def flush() -> None:
        nonlocal cur
        if cur:
            out.append(cur)
        cur = None

    for i, raw in enumerate(lines, 1):
        h = re.match(r"^(#+)\s+(.*)", raw)
        if h:
            flush()
            level = len(h.group(1))
            heads = [x for x in heads if x[0] < level] + [(level, h.group(2).strip())]
            header = []
            continue
        s = raw.strip()
        if not s or s.startswith(">") or s == "---":
            flush()
            if not s.startswith("|"):
                header = [] if not s else header
            continue
        if re.match(r"^\|[-: |]+\|$", s):
            continue
        if s.startswith("|"):
            flush()
            cells = [c.strip() for c in s.strip("|").split(" | ")]
            nxt = lines[i].strip() if i < len(lines) else ""
            if re.match(r"^\|[-: |]+\|$", nxt):
                header = cells
                continue
            out.append(
                {
                    "line": i,
                    "text": s,
                    "cells": cells,
                    "header": list(header),
                    "heads": [x[1] for x in heads],
                    "kind": "row",
                }
            )
            continue
        m = re.match(r"^([-*]|\d+\.)\s+(.*)", raw)
        if m and (len(raw) - len(raw.lstrip())) <= 1:
            flush()
            cur = {"line": i, "text": m.group(2), "heads": [x[1] for x in heads], "kind": "bullet"}
            continue
        if cur and (raw.startswith("  ") or cur["kind"] == "para"):
            child = re.match(r"^\s+([-*]|\d+\.)\s+(.*)", raw)
            cur["text"] += (" • " + child.group(2)) if child else (" " + s)
            continue
        flush()
        cur = {"line": i, "text": s, "heads": [x[1] for x in heads], "kind": "para"}
    flush()
    return out


# Tables whose columns are peer lists, not a key column followed by attributes. Each cell is
# labelled with its own header, so no cell loses its classification. Bounded to the verified
# cases (GAP-35): continuity-contract.md "Scope rules" (DL-100 / DL-112 clause 7;
# BW-REQ-0327..0333) and the two identity-contract boundary tables.
PEER_COLUMN_HEADERS: frozenset[tuple[str, ...]] = frozenset(
    {
        ("Person-scoped", "Room-scoped"),
        ("The provider returns", "The provider never returns"),
        (
            "HTBW Integration (acting for Identity) owns",
            "The App owns, as authoritative technical store and lifecycle executor",
        ),
    }
)


# Owner-approved split of the peer-column rows (DL-186, Issue #226; mapping in
# foundation-decision-package.md section 17). Each peer row yields one requirement per non-empty
# cell: the existing ID keeps the first cell and the second cell takes the pinned new ID. Pinned
# explicitly, never by fuzzy matching, so the mapping cannot drift.
SPLIT_IDS: dict[str, str] = {
    **{f"BW-REQ-{327 + i:04d}": f"BW-REQ-{1984 + i:04d}" for i in range(7)},
    **{f"BW-REQ-{642 + i:04d}": f"BW-REQ-{1991 + i:04d}" for i in range(5)},
    **{f"BW-REQ-{663 + i:04d}": f"BW-REQ-{1996 + i:04d}" for i in range(9)},
}
SPLIT_DECISION = "DL-186"


def approved_amendments(
    cands: list[dict[str, Any]], previous: dict[str, Any]
) -> list[dict[str, Any]]:
    """Owner-approved requirement amendments (DL-191, DL-194; DL-182 rule 6).

    Ledger rows are never rewritten, so the amended text from the Foundation amendment table
    replaces the extracted statement of the ledger unit it amends; an amended contract paragraph
    is matched by its new text. Each keeps its ID through a pin, never by fuzzy matching."""
    old = {r["id"]: r for r in previous.get("entries", [])}
    pinned = []
    for a in load("foundation")["resolution"]["amendments"]:
        if not str(a.get("approval_status", "")).startswith(OWNER_APPROVED):
            continue
        source = old[a["requirement"]]["source"]
        ledger = source["path"] == "docs/governance/decision-ledger.md"
        target = norm(a["amended_statement"])
        matches = [
            c
            for c in cands
            if c["source"]["path"] == source["path"]
            and c["source"]["section"] == source["section"]
            and (ledger or norm(c["statement"]) == target)
        ]
        if len(matches) != 1:
            raise SystemExit(f"approved amendment {a['requirement']}: {len(matches)} source units")
        cand = matches[0]
        cand["statement"] = clean(a["amended_statement"])
        cand["pinned"] = {"id": a["requirement"], "decision": a["approved_by"]}
        pinned.append(cand)
    return pinned


def peer_cells(unit: dict[str, Any]) -> list[str]:
    """One labelled statement per non-empty cell of a PEER_COLUMN_HEADERS row, else []."""
    cells, header = unit["cells"], unit["header"]
    if tuple(header) in PEER_COLUMN_HEADERS and len(header) == len(cells):
        return [f"{h}: {c}" for h, c in zip(header, cells, strict=True) if c]
    return []


def row_statement(unit: dict[str, Any]) -> str:
    cells, header = unit["cells"], unit["header"]
    if tuple(header) in PEER_COLUMN_HEADERS and len(header) == len(cells):
        return "; ".join(f"{h}: {c}" for h, c in zip(header, cells, strict=True) if c)
    if header and len(header) == len(cells):
        parts = [cells[0]] + [f"{h}: {c}" for h, c in zip(header[1:], cells[1:], strict=True) if c]
        return " — ".join([parts[0], "; ".join(parts[1:])]) if len(parts) > 1 else parts[0]
    return " | ".join(cells)


def is_peer_row(statement: str) -> bool:
    """Whether a statement was extracted from a PEER_COLUMN_HEADERS table row."""
    return any(statement.startswith(f"{c}: ") for h in PEER_COLUMN_HEADERS for c in h)


def contract_candidates() -> list[dict[str, Any]]:
    out = []
    for name, (default, overrides) in CONTRACTS.items():
        rel = f"docs/contracts/{name}-contract.md"
        text = (ROOT / rel).read_text(encoding="utf-8")
        status = re.search(r"Document status: ([^.*]+)", text)
        for unit in markdown_units(text):
            heads = unit["heads"]
            if not heads or "Historical" in heads[0]:
                continue
            path = heads[1:]
            if not path or any(EXCLUDED_HEADINGS.match(h) for h in path):
                continue
            statement = row_statement(unit) if unit["kind"] == "row" else unit["text"]
            short = len(clean(statement)) < 20 and clean(statement) not in SHORT_APPROVED_UNITS
            if statement.rstrip().endswith(":") or short:
                continue
            parts = peer_cells(unit) if unit["kind"] == "row" else []
            if unit["kind"] == "para" and not NORMATIVE.search(statement) and "**" not in statement:
                continue
            feature = default
            for key, cap in overrides + ALL_CONTRACT_OVERRIDES:
                if any(key.lower() in h.lower() for h in path):
                    feature = cap
            for part, cell in enumerate(parts or [statement]):
                cand = contract_candidate(cell, feature, rel, path, unit, status)
                if len(parts) > 1:
                    cand["split_from"] = clean(statement)
                    cand["split_part"] = part
                out.append(cand)
    return out


def contract_candidate(
    statement: str,
    feature: str,
    rel: str,
    path: list[str],
    unit: dict[str, Any],
    status: re.Match[str] | None,
) -> dict[str, Any]:
    return {
        "statement": clean(statement),
        "feature": feature,
        "type": "PRODUCT",
        "source": {
            "repository": "homes_that_behave_well",
            "path": rel,
            "section": " > ".join(path),
            "line": unit["line"],
            "existing_id": None,
            "decision_status": status.group(1).strip() if status else "unknown",
            "revision": BASELINE_SHA,
            "kind": f"contract {unit['kind']}",
        },
        "contract": rel,
        "extraction_confidence": "HIGH (contract unit)",
    }


def ledger_rows() -> dict[str, tuple[int, str]]:
    rows = {}
    for i, line in enumerate(LEDGER.read_text(encoding="utf-8").split("\n"), 1):
        m = re.match(r"^\|\s*\*{0,2}(DL-\d+)\*{0,2}\s*\|(.*)", line)
        if m:
            rows[m.group(1)] = (i, m.group(2).split(" | ")[0])
    return rows


def dl_units(text: str) -> list[tuple[str, str]]:
    """(clause label, text) for a decision cell: numbered clauses, else normative sentences."""
    text = re.sub(r"^\s*\*\*(Accepted|Amended|Resolved|Closed)[^*]*\*\*\s*", "", text)
    marks = list(re.finditer(r"\*\*(\d+)\.\s", text))
    if len(marks) >= 2:
        units = []
        intro = text[: marks[0].start()].strip()
        if intro and NORMATIVE.search(intro) and not META.search(intro):
            units.append(("intro", intro))
        for n, m in enumerate(marks):
            end = marks[n + 1].start() if n + 1 < len(marks) else len(text)
            clause = text[m.start() : end].strip()
            # A "Recording notes" clause records provenance, never an obligation (DL-218).
            if not RECORDING_NOTES.match(clause):
                units.append((f"clause {m.group(1)}", clause))
        return units
    sentences = re.split(r"(?<=[.;])\s+(?=[A-Z*(])", text)
    return [
        (f"sentence {n}", s.strip())
        for n, s in enumerate(sentences, 1)
        if NORMATIVE.search(s) and not META.search(s) and len(clean(s)) >= 25
    ]


def keyword_score(text: str, cap: dict[str, Any]) -> int:
    words = {w for w in norm(cap["name"] + " " + cap.get("description", "")).split() if len(w) > 4}
    body = set(norm(text).split())
    return len(words & body)


def carried(feature: str, dl: str, covered: dict[str, set[str]]) -> bool:
    """A contract carries a decision for a feature when the contract is that feature's primary
    source, or when the feature's contract section cites the decision in its heading."""
    dls = covered.get(feature)
    return dls is not None and ("ALL" in dls or dl in dls)


# A decision clause whose feature the keyword match gets wrong, checked by hand: the clause's
# subject decides, and the requirement keeps its identifier (DL-237 clause 6 (c)).
CLAUSE_FEATURES: dict[tuple[str, str], str] = {
    ("DL-85", "sentence 2"): "CAP-061",  # Home duties, with the Asset work (DL-311).
    ("DL-93", "sentence 9"): "CAP-162",
    ("DL-107", "sentence 10"): "CAP-114",  # Reassessment (DL-311).
    ("DL-107", "sentence 18"): "CAP-114",
    ("DL-235", "clause 2"): "CAP-041",
    ("DL-235", "clause 4"): "CAP-041",
    ("DL-237", "clause 1"): "CAP-041",
    ("DL-237", "clause 2"): "CAP-041",
    ("DL-237", "clause 3"): "CAP-041",
    ("DL-237", "clause 4"): "CAP-025",
    ("DL-237", "clause 5"): "CAP-041",
}


def ledger_candidates(
    caps: dict[str, dict[str, Any]], covered: dict[str, set[str]]
) -> list[dict[str, Any]]:
    rows = ledger_rows()
    by_dl: dict[str, list[str]] = {}
    for cid, cap in caps.items():
        for ref in cap["governing"]:
            if ref.startswith("DL-"):
                by_dl.setdefault(ref, []).append(cid)
    out = []
    for dl in sorted(by_dl, key=lambda d: int(d[3:])):
        candidates = by_dl[dl]
        if dl not in rows or all(carried(c, dl, covered) for c in candidates):
            continue
        line, cell = rows[dl]
        for label, text in dl_units(cell):
            if (dl, label) in CLAUSE_FEATURES:
                feature = CLAUSE_FEATURES[(dl, label)]
                basis = f"assigned by hand among {', '.join(candidates)} (DL-237 clause 6 (c))"
            elif len(candidates) == 1:
                feature, basis = candidates[0], "sole feature governed by " + dl
            else:
                scored = sorted(candidates, key=lambda c: -keyword_score(text, caps[c]))
                feature = scored[0]
                basis = f"keyword match among {', '.join(candidates)} (all governed by {dl})"
            # A clause assigned by hand is its own obligation, never carried by the contract.
            if (dl, label) not in CLAUSE_FEATURES and carried(feature, dl, covered):
                CARRIED.append(f"{dl} {label} -> {feature}")
                continue
            out.append(
                {
                    "statement": clean(text),
                    "feature": feature,
                    "type": "PRODUCT",
                    "assignment_basis": basis,
                    "source": {
                        "repository": "homes_that_behave_well",
                        "path": "docs/governance/decision-ledger.md",
                        "section": f"{dl} {label}",
                        "line": line,
                        "existing_id": dl,
                        "decision_status": "Accepted",
                        "revision": BASELINE_SHA,
                        "kind": "decision clause"
                        if label.startswith(("clause", "intro"))
                        else "decision sentence",
                    },
                    "contract": None,
                    "extraction_confidence": "MEDIUM (decision clause)"
                    if label.startswith(("clause", "intro"))
                    else "LOW (decision sentence; verify that it states an obligation)",
                }
            )
    return out


CARRIED: list[str] = []


def quality_candidates() -> list[dict[str, Any]]:
    text = QUALITY.read_text(encoding="utf-8")
    addendum = re.search(r"Addendum 2026-12-01 \(DL-158.*?(?=\n\n)", text, re.S)
    reassess = set(re.findall(r"`([a-z][a-z0-9-]+)`", addendum.group(0))) if addendum else set()
    out = []
    tier = None
    for i, line in enumerate(text.split("\n"), 1):
        h = re.match(r"^###\s+(Bronze|Silver|Gold|Platinum)", line)
        if h:
            tier = h.group(1)
            continue
        if line.startswith("## ") and tier:
            tier = None
        m = re.match(
            r"^\|\s*([a-z][a-z0-9-]+)\s*\|\s*(PASS|EXEMPT|FAIL|BLOCKED)\s*\|\s*(.*)\|\s*$", line
        )
        if not (tier and m):
            continue
        rule, status, evidence = m.group(1), m.group(2), m.group(3).strip()
        gate = "NORTH STAR (not release-blocking)" if tier == "Platinum" else "GOLD GATE"
        if tier == "Platinum":
            blocking = "NO (north star)"
        elif status in {"FAIL", "BLOCKED"}:
            blocking = f"YES (assessed {status})"
        elif re.search(r"re-assess|depends on", evidence, re.I):
            blocking = "AT RISK (the assessed evidence is conditional; see assessment_evidence)"
        elif rule in reassess and status == "EXEMPT":
            blocking = (
                "OPEN FOR RELEASE 1.0 (EXEMPT only while no entities or devices exist; the "
                "Release 1.0 Asset Device CAP-060 and automation interfaces CAP-122 end the "
                "exemption, DL-158 addendum)"
            )
        elif rule in reassess:
            blocking = (
                "RE-ASSESS FOR RELEASE 1.0 (PASS today; scope grows with CAP-060 and CAP-122, "
                "DL-158 addendum)"
            )
        else:
            blocking = "NO (assessed " + status + ")"
        out.append(
            {
                "statement": f"Integration Quality Scale rule '{rule}' ({tier}) is satisfied or validly "
                "exempt, with evidence against the official rule.",
                "feature": "CAP-140",
                "type": "HA-QUALITY",
                "quality": {
                    "rule": rule,
                    "tier": tier,
                    "official_reference": RULE_URL.format(rule),
                    "assessed_status": status,
                    "assessment_evidence": clean(evidence)[:600],
                    "gate": gate,
                    "release_blocking": blocking,
                    "responsible_component": "CMP-CORE",
                },
                "source": {
                    "repository": "homes_that_behave_well",
                    "path": "docs/governance/home-assistant-quality.md",
                    "section": f"6. Integration Quality Scale > {tier} > {rule}",
                    "line": i,
                    "existing_id": rule,
                    "decision_status": "Canonical governance (DL-155)",
                    "revision": BASELINE_SHA,
                    "kind": "quality rule",
                },
                "contract": None,
                "extraction_confidence": "HIGH (official rule)",
            }
        )
    return out


def placeholder(
    feature: str,
    statement: str,
    path: str,
    section: str,
    existing: str | None,
    status: str,
    gap: str,
) -> dict[str, Any]:
    return {
        "statement": statement,
        "feature": feature,
        "type": "PRODUCT",
        "definition_gap": gap,
        "source": {
            "repository": "homes_that_behave_well",
            "path": path,
            "section": section,
            "line": None,
            "existing_id": existing,
            "decision_status": status,
            "revision": BASELINE_SHA,
            "kind": "feature-level placeholder",
        },
        "contract": None,
        "extraction_confidence": "NOT APPLICABLE (placeholder)",
    }


# --------------------------------------------------------------------------- ID assignment


def key_of(cand: dict[str, Any]) -> str:
    basis = (
        cand["source"]["kind"].split()[0] + "|" + cand["feature"] + "|" + norm(cand["statement"])
    )
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()[:16]


def assign_ids(
    cands: list[dict[str, Any]], previous: dict[str, Any]
) -> tuple[list[dict[str, Any]], int]:
    old = {r["key"]: r for r in previous.get("entries", [])}
    old_by_id = {r["id"]: r for r in previous.get("entries", [])}
    used: set[str] = set()
    next_n = previous.get("next_number", 1)
    pending = []
    seen: dict[str, int] = {}
    for cand in cands:
        base = key_of(cand)
        seen[base] = seen.get(base, 0) + 1
        cand["key"] = base if seen[base] == 1 else f"{base}#{seen[base]}"
        if cand["key"] in old and old[cand["key"]]["id"] not in used:
            cand["id"] = old[cand["key"]]["id"]
            # Amendment history persists across rebuilds (DL-182 rule 6; id_rules).
            if old[cand["key"]].get("amendments"):
                cand["amendments"] = old[cand["key"]]["amendments"]
            used.add(cand["id"])
        else:
            pending.append(cand)
    unmatched = [r for r in old.values() if r["id"] not in used and r.get("status") != "SUPERSEDED"]
    by_statement = {(r["source"]["path"], norm(r["statement"])): r for r in unmatched}
    for cand in [c for c in pending if "split_from" in c]:
        source = by_statement.get((cand["source"]["path"], norm(cand["split_from"])))
        if source is None or source["id"] not in SPLIT_IDS:
            raise SystemExit(f"split row without an approved mapping: {cand['split_from'][:80]}")
        cand["id"] = source["id"] if cand["split_part"] == 0 else SPLIT_IDS[source["id"]]
        if cand["id"] in used:
            raise SystemExit(f"split mapping reuses {cand['id']}")
        cand["amendments"] = list(source.get("amendments", [])) if cand["split_part"] == 0 else []
        cand["amendments"].append(
            {
                "previous_statement": source["statement"],
                "split": f"{source['id']} -> {source['id']} + {SPLIT_IDS[source['id']]}",
                "decision": SPLIT_DECISION,
            }
        )
        used.add(cand["id"])
        next_n = max(next_n, int(SPLIT_IDS[source["id"]][7:]) + 1)
    for cand in [c for c in pending if "pinned" in c and "id" not in c]:
        source = old_by_id[cand["pinned"]["id"]]
        if source["id"] in used:
            raise SystemExit(f"approved amendment reuses {source['id']}")
        cand["id"] = source["id"]
        cand["amendments"] = list(source.get("amendments", []))
        cand["amendments"].append(
            {"previous_statement": source["statement"], "decision": cand["pinned"]["decision"]}
        )
        used.add(cand["id"])
    # A feature-level placeholder whose feature now has a governed source keeps its ID on the
    # feature's first new requirement: the source defines the obligation the placeholder held open.
    placeholders = {
        r["feature"]: r
        for r in unmatched
        if r["source"]["kind"] == "feature-level placeholder" and r["id"] not in used
    }
    for cand in pending:
        source = placeholders.get(cand["feature"])
        if "id" in cand or source is None or source["id"] in used:
            continue
        if cand["source"]["kind"] == "feature-level placeholder":
            continue
        cand["id"] = source["id"]
        cand["amendments"] = list(source.get("amendments", []))
        cand["amendments"].append(
            {"previous_statement": source["statement"], "definition": "placeholder resolved"}
        )
        used.add(cand["id"])
    pending = [c for c in pending if "id" not in c]
    for cand in cands:
        cand.pop("split_from", None)
        cand.pop("split_part", None)
        cand.pop("pinned", None)
    for cand in pending:
        best, ratio = None, 0.0
        for r in unmatched:
            if r["id"] in used or r["source"]["path"] != cand["source"]["path"]:
                continue
            if r["source"]["section"] != cand["source"]["section"]:
                continue
            # Without autojunk: it misjudges statements of more than 200 characters.
            score = difflib.SequenceMatcher(
                None, norm(r["statement"]), norm(cand["statement"]), autojunk=False
            ).ratio()
            if score > ratio:
                best, ratio = r, score
        if best and ratio >= 0.6:
            cand["id"] = best["id"]
            cand["amendments"] = list(best.get("amendments", []))
            cand["amendments"].append(
                {"previous_statement": best["statement"], "similarity": round(ratio, 2)}
            )
            used.add(best["id"])
        else:
            cand["id"] = f"BW-REQ-{next_n:04d}"
            next_n += 1
            used.add(cand["id"])
    for r in old.values():
        if r["id"] not in used:
            r = dict(r)
            r["status"] = "SUPERSEDED"
            r.setdefault(
                "superseded_reason", "Source text no longer present in the governed source"
            )
            cands.append(r)
    return cands, next_n


# --------------------------------------------------------------------------- enrichment


def feature_accepted(cap: dict[str, Any], rid: str) -> bool:
    """Whether a feature-level Owner acceptance covers this requirement.

    A feature accepted as a whole may list the requirements its acceptance covered
    (owner_accepted_requirements). A requirement minted under it later is then not accepted
    through the feature: it needs its own requirement-level acceptance (WP-11, DL-218)."""
    if cap["readiness"].get("owner_accepted") != "yes":
        return False
    covered = cap.get("owner_accepted_requirements")
    return covered is None or rid in covered


def feature_runtime_verified(cap: dict[str, Any], rid: str) -> bool:
    """Whether a feature-level HA-DEV runtime verification covers this requirement.

    As for feature_accepted: a feature may list the requirements its runtime evidence covered
    (runtime_verified_requirements); a requirement minted under it later is not runtime verified
    through the feature (DL-236)."""
    if cap["readiness"].get("ha_dev_runtime_verified") != "yes":
        return False
    covered = cap.get("runtime_verified_requirements")
    return covered is None or rid in covered


def implementation_status(
    cap: dict[str, Any], req: dict[str, Any], tests: list[str]
) -> tuple[str, str]:
    r = cap["readiness"]
    quality = req.get("quality")
    if quality:
        if quality["assessed_status"] in {"FAIL", "BLOCKED"}:
            return "NOT STARTED", f"rule assessed {quality['assessed_status']}"
        if tests:
            return (
                "AUTOMATED VERIFIED",
                f"rule assessed {quality['assessed_status']}; named tests linked",
            )
        return (
            "IMPLEMENTED",
            f"rule assessed {quality['assessed_status']} in home-assistant-quality.md",
        )
    if r.get("release_ready") == "yes":
        return "RELEASE READY", "feature readiness"
    if r["implemented"] == "no":
        return "NOT STARTED", "feature not implemented"
    if feature_accepted(cap, req["id"]):
        return "OWNER ACCEPTED", "feature-level Owner acceptance (" + cap.get(
            "owner_acceptance_evidence", ""
        ) + ")"
    if feature_runtime_verified(cap, req["id"]):
        return (
            "OWNER RUNTIME VERIFIED",
            "feature-level HA-DEV runtime evidence; not verified per requirement",
        )
    if tests:
        return "AUTOMATED VERIFIED", "requirement-level test link"
    if r["implemented"] == "partial":
        return "PARTIAL", "feature partially implemented; not verified per requirement"
    return "IMPLEMENTED", "feature implemented; not verified per requirement"


def enrich(
    entries: list[dict[str, Any]],
    caps: dict[str, dict[str, Any]],
    functions: dict[str, str],
    test_links: dict[str, list[str]],
) -> None:
    from blueprint import ledger_entries  # noqa: PLC0415 - avoids a circular import

    ledger = {row["id"]: row["status"] for row in ledger_entries()}
    modules: dict[str, list[str]] = {}
    for entry in load("code-map")["entries"]:
        if entry.get("kind") == "source":
            for cid in entry.get("capabilities", []):
                modules.setdefault(cid, []).append(entry["path"])
    product = load("functions")["products"]
    feature_test_counts: dict[str, int] = {}
    for case in load("test-cases")["entries"]:
        for cid in case.get("capabilities", []):
            feature_test_counts[cid] = feature_test_counts.get(cid, 0) + 1
    wps = {w["id"]: w for w in load("work-packages")["entries"]}
    # Requirement-level Owner acceptance: a COMPLETED work package lists the permanent
    # requirements its acceptance covers (for example WP-13A, DL-200). An interim
    # checkpoint accepted inside a work package that is not complete lists its own
    # (for example IC-2 of WP-13, DL-202); the work package stays as it is.
    # A requirement accepted more than once (for example amended after an earlier
    # acceptance, then accepted again) reports its latest acceptance; the order in which
    # work packages are listed never decides it.
    accepted_by: dict[str, tuple[str, dict[str, Any]]] = {}

    def _accept(rid: str, package_id: str, acceptance: dict[str, Any]) -> None:
        current = accepted_by.get(rid)
        if current is None or str(acceptance.get("date", "")) >= str(current[1].get("date", "")):
            accepted_by[rid] = (package_id, acceptance)

    for w in wps.values():
        for interim in w.get("interim_acceptances", []):
            for rid in interim.get("accepted_requirements", []):
                _accept(rid, w["id"], interim)
        if w.get("status") == "COMPLETED" and w.get("acceptance"):
            for rid in w.get("accepted_requirements", []):
                _accept(rid, w["id"], w["acceptance"])
    # A feature-level acceptance lists only requirements of that feature (feature_accepted).
    known = {(r["id"], r["feature"]) for r in entries}
    unknown = sorted(
        f"{cid}: {rid}"
        for cid, cap in caps.items()
        for rid in cap.get("owner_accepted_requirements", [])
        if (rid, cid) not in known
    )
    if unknown:
        raise SystemExit("owner_accepted_requirements not of that feature: " + ", ".join(unknown))
    for r in entries:
        if r.get("status") == "SUPERSEDED":
            continue
        cap = caps[r["feature"]]
        r["status"] = "ACTIVE"
        r["title"] = title_of(r["statement"], peer=is_peer_row(r["statement"]))
        r["function"] = functions[r["feature"]]
        r["product"] = product["by_component"].get(cap["component"], product["default"])
        r["release_class"] = cap["release"]
        r["release"] = RELEASE_OF[cap["release"]]
        r["component"] = cap["component"]
        refs = set(re.findall(r"\b(?:DL|OD)-\d+\b", r["statement"] + " " + r["source"]["section"]))
        if r["source"].get("existing_id", "") and str(r["source"]["existing_id"]).startswith("DL-"):
            refs.add(r["source"]["existing_id"])
        r["decisions"] = sorted(refs, key=lambda x: (x[:2], int(x[3:])))
        open_ods = [d for d in r["decisions"] if d.startswith("OD-") and ledger.get(d) == "Open"]
        gaps = [r["definition_gap"]] if r.get("definition_gap") else []
        if open_ods:
            gaps.append("Depends on open decision " + ", ".join(open_ods))
        if cap["readiness"].get("defined") == "no":
            gaps.append(f"Feature {cap['id']} is not fully defined (readiness.defined = no)")
        r["definition_gap"] = "; ".join(gaps) or None
        r["granularity"] = "COMPOUND (decompose)" if len(r["statement"]) > 900 else "SINGLE"
        r["issues"] = sorted(
            {int(n) for n in re.findall(r"#(\d{2,3})\b", r["statement"])}
            | {int(i[1:]) for i in cap.get("issues", []) if re.match(r"^#\d+$", i)}
        )
        r["work_packages"] = list(cap["work_packages"])
        r["native_ha"] = NATIVE.get(cap["id"], "Not assessed") + (
            " (feature level; requirement-level assessment at implementation, DL-175)"
        )
        r["tests"] = sorted(test_links.get(r["id"], []))
        feature_tests = feature_test_counts.get(cap["id"], 0)
        r["test_coverage"] = (
            "REQUIREMENT-LEVEL"
            if r["tests"]
            else f"FEATURE-LEVEL ONLY ({feature_tests} feature test cases; mapping pending, WP-03)"
            if feature_tests
            else "NONE"
        )
        if cap["readiness"]["implemented"] in {"yes", "partial"} and not feature_runtime_verified(
            cap, r["id"]
        ):
            r["runtime_verification"] = "AWAITING HA-DEV RUNTIME VERIFICATION"
        else:
            r["runtime_verification"] = (
                "FEATURE-LEVEL HA-DEV RUNTIME VERIFIED"
                if feature_runtime_verified(cap, r["id"])
                else "NOT APPLICABLE (not implemented)"
            )
        status, basis = implementation_status(cap, r, r["tests"])
        r["implementation"] = {
            "status": status,
            "basis": basis,
            "modules": sorted(modules.get(cap["id"], [])),
        }
        r["owner_runtime_evidence"] = cap.get("owner_acceptance_evidence") or (
            "feature-level HA-DEV runtime verified"
            if feature_runtime_verified(cap, r["id"])
            else None
        )
        r["acceptance_status"] = (
            "OWNER ACCEPTED (feature level)" if feature_accepted(cap, r["id"]) else "NOT ACCEPTED"
        )
        if (accepted := accepted_by.get(r["id"])) is not None:
            package_id, acceptance = accepted
            reference = f"{package_id}, {acceptance['decision']}, {acceptance['checkpoint']}"
            r["implementation"]["status"] = "OWNER ACCEPTED"
            r["implementation"]["basis"] = f"requirement-level Owner acceptance ({reference})"
            r["runtime_verification"] = f"OWNER RUNTIME VERIFIED ({acceptance['checkpoint']})"
            r["owner_runtime_evidence"] = (
                f"{acceptance['disposition']} {acceptance['date']} on "
                f"{acceptance['commit'][:7]} ({reference}): {acceptance['evidence']}"
            )
            r["acceptance_status"] = f"OWNER ACCEPTED (requirement level: {reference})"
        elif (target := cap.get("carried_by_requirement")) and target in accepted_by:
            # The Owner decided that this feature's obligation is satisfied through another
            # requirement (for example PE-04, DL-207): it carries that requirement's acceptance,
            # never one of its own.
            package_id, acceptance = accepted_by[target]
            reference = f"{package_id}, {acceptance['decision']}, {acceptance['checkpoint']}"
            via = f"through {target}, {cap.get('carried_by_decision', 'Owner decision')}"
            r["implementation"]["status"] = "OWNER ACCEPTED"
            r["implementation"]["basis"] = f"satisfied {via} ({reference})"
            r["acceptance_status"] = f"OWNER ACCEPTED ({via}; requirement level: {reference})"
            r["runtime_verification"] = (
                f"OWNER RUNTIME VERIFIED ({via}; {acceptance['checkpoint']})"
            )
            r["definition_gap"] = None
        r["required_decisions"] = (
            sorted({d for w in r["work_packages"] for d in wps[w]["decisions"]})
            if r["work_packages"]
            else []
        )


# --------------------------------------------------------------------------- tests and issues


def link_tests(entries: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Requirement-level links only from explicit evidence: a BW-REQ reference in the test source, or
    a test function named in the Quality Scale assessment of a rule."""
    cases = load("test-cases")
    links: dict[str, list[str]] = {}
    texts: dict[str, str] = {}
    curated = {e["test"]: e["requirements"] for e in load("test-requirement-map")["entries"]}
    by_rule = {r["quality"]["rule"]: r for r in entries if r.get("quality")}
    for case in cases["entries"]:
        if case["file"] not in texts:
            path = ROOT / case["file"]
            texts[case["file"]] = path.read_text(encoding="utf-8") if path.exists() else ""
        text = texts[case["file"]]
        name = case["id"].split("::")[-1]
        start = text.find(name)
        refs: list[str] = []
        if start >= 0:
            rest = text[start + len(name) :]
            end = re.search(r"\n\s*(?:async def |def |test\(|it\()", rest)
            refs = re.findall(r"BW-REQ-\d{4}", rest[: end.start() if end else len(rest)])
        refs += curated.get(case["id"], [])
        for _rule, req in by_rule.items():
            if re.search(rf"\b{re.escape(name)}\b", req["quality"]["assessment_evidence"]):
                refs.append(req["id"])
        case["requirements"] = sorted(set(refs))
        for ref in case["requirements"]:
            links.setdefault(ref, []).append(case["id"])
        words = name.replace("test_", "").split("_")
        if case["requirements"]:
            case["requirement_link"] = "REQUIREMENT"
        elif case.get("capabilities"):
            case["requirement_link"] = "FEATURE-LEVEL ONLY (requirement mapping pending, WP-03)"
        else:
            case["requirement_link"] = "UNRESOLVED"
        case["purpose_flag"] = (
            "UNCLEAR (name does not state the behaviour)"
            if len(words) < 3 and case["runner"] == "pytest"
            else None
        )
        case["latest_result"] = f"PASS (CI, commit {BASELINE_SHA}; all collected tests passed)"
        case["evidence_source"] = "GitHub Actions CI and App workflows"
        case["test_level"] = (
            "frontend unit (Node)"
            if case["runner"] != "pytest"
            else (
                "App unit (pytest)"
                if case["file"].startswith("apps/")
                else "integration (Home Assistant pytest harness)"
            )
        )
    counts: dict[str, int] = {}
    for case in cases["entries"]:
        counts[case["requirement_link"].split(" (")[0]] = (
            counts.get(case["requirement_link"].split(" (")[0], 0) + 1
        )
    cases["requirement_counts"] = counts
    save("test-cases", cases)
    return links


# Open issues with no feature link, classified from their titles under the Request Classification
# Gate (AGENTS.md; DL-180). The Owner may correct any of these.
ISSUE_CLASSIFICATION = {
    158: ("GOVERNANCE", "Portfolio refinement register: planning record"),
    176: ("GOVERNANCE", "Places the Home Architecture Workbook under repository governance"),
    178: (
        "GOVERNANCE",
        "Recurring Home Assistant release architecture-governance review (quality evidence)",
    ),
    180: ("GOVERNANCE", "Public-contract alignment of website, blog, store and workbook"),
    224: (
        "OPERATIONS",
        "Engineering-agent access to Production Home Assistant (environment: PRODUCTION)",
    ),
}


def issue_traceability(
    entries: list[dict[str, Any]], caps: dict[str, dict[str, Any]], functions: dict[str, str]
) -> dict[str, Any]:
    snapshot = load("issues-snapshot")["entries"]
    inventory = {a["id"]: a for a in load("inventory")["artifacts"] if a["type"] == "issue"}
    trace = load("inventory")["traceability_categories"]["primary_class"]
    wps = load("work-packages")["entries"]
    req_by_issue: dict[int, list[str]] = {}
    for r in entries:
        if r.get("status") == "ACTIVE":
            for n in r["issues"]:
                req_by_issue.setdefault(n, []).append(r["id"])
    out = []
    for issue in snapshot:
        n = issue["number"]
        feats = sorted({c for c, cap in caps.items() if f"#{n}" in cap.get("issues", [])})
        wp_ids = sorted(
            {w["id"] for w in wps if f"#{n}" in w.get("issues", [])}
            | {w for c in feats for w in caps[c]["work_packages"]}
        )
        category = inventory.get(f"#{n}", {}).get("traceability_category", "UNCLASSIFIED")
        reqs = sorted(set(req_by_issue.get(n, [])))
        override = ISSUE_CLASSIFICATION.get(n)
        if feats or reqs:
            relation = "PRODUCT DELIVERY"
        elif override:
            relation = f"OUTSIDE PRODUCT DELIVERY ({override[0]}: {override[1]})"
        elif category in {
            "GOVERNANCE-RECORD",
            "RESEARCH-FINDING",
            "OPERATIONAL-WORK",
            "SUPERSEDED",
            "EXPLORATORY-PROPOSAL",
        }:
            relation = f"OUTSIDE PRODUCT DELIVERY ({category})"
        else:
            relation = "UNMAPPED (classification pending)"
        releases = sorted({RELEASE_OF[caps[c]["release"]] for c in feats})
        out.append(
            {
                "issue": f"#{n}",
                "title": issue["title"],
                "state": issue["state"],
                "primary_classification": (override[0] if override and not feats else None)
                or trace.get(category)
                or ("PRODUCT" if feats else "UNCLASSIFIED"),
                "traceability_category": category,
                "product": "BehavesWell Core",
                "release_relationship": ", ".join(releases)
                if releases
                else ("Not release-bound" if relation.startswith("OUTSIDE") else "Unassigned"),
                "relation": relation,
                "functions": sorted({functions[c] for c in feats}),
                "features": feats,
                "requirements": reqs,
                "work_packages": wp_ids,
            }
        )
    return {
        "register": "issue-traceability",
        "schema_version": 1,
        "generated_by": "scripts/blueprint/blueprint.py requirements",
        "note": "Issues are execution records, never requirement identities (DL-182). Feature links come "
        "from the capability register; requirement links from issue numbers cited in requirement "
        "sources. No issue was created or closed.",
        "entries": out,
    }


# --------------------------------------------------------------------------- build


# --------------------------------------------------------------------------- architecture coverage
# Directive of 2026-12-16 (Foundation architecture): requirements are a coverage instrument. Every
# requirement gets a mechanical class (section 4) and an architectural home from the Foundation
# register (docs/blueprint/registers/foundation.json). Homes are assigned per feature by the
# architecture; nothing here invents a mapping per requirement.
REQUIREMENT_CLASSES = (
    "CONFIRMED REQUIREMENT",
    "ARCHITECTURAL CONSTRAINT",
    "QUALITY OBLIGATION",
    "GOVERNANCE OBLIGATION",
    "DEFINITION GAP",
    "SOURCE REQUIRING REVIEW",
    "DUPLICATE STATEMENT",
    "SUPERSEDED",
)
CONSTRAINT = re.compile(
    r"\b(never|must not|may not|shall not|cannot|is not|are not|does not|do not|no longer|only "
    r"(?:through|by|when|if|after|within))\b",
    re.I,
)
NEGATIVE_SECTION = re.compile(r"\bnever\b|\bnot\b|\bwithout\b|\bprohibit|\bforbid", re.I)
GOVERNANCE_TEXT = re.compile(
    r"\b(Owner (?:approval|decision|acceptance|authori[sz]ation)|decision ledger|ledger (?:row|entry)"
    r"|acceptance review|formal review|document status|banner|issue #\d+|recorded as DL-\d+)\b",
    re.I,
)
# Statements whose current text the recommended Foundation would amend (flagged, never hidden).
AMENDED_BY = [
    (re.compile(r"\bsubentr", re.I), "DEC-03"),
    (
        re.compile(
            r"Connected Storage.{0,200}(Decision Trace|Explainability)|"
            r"(Decision Trace|Explainability).{0,200}Connected Storage",
            re.I | re.S,
        ),
        "DEC-09",
    ),
]
# Decisions that change where or how a requirement is satisfied; others (targets, evidence,
# sequencing) leave the architectural home unchanged.
OWNER_APPROVED = "OWNER APPROVED"
SHAPING_DECISIONS = {
    "DEC-03",
    "DEC-04",
    "DEC-05",
    "DEC-08",
    "DEC-09",
    "DEC-10",
    "DEC-12",
    "DEC-13",
    "DEC-17",
    "DEC-20",
    "DEC-23",
}
COVERAGE_STATES = (
    "HOME",
    "HOME, CONDITIONAL ON A DECISION",
    "AMENDMENT REQUIRED",
    "INTERFACE DEFINED (PROPOSED)",
    "NO INTERFACE DERIVABLE",
    "EXTENSION POINT",
    "NOT ASSESSABLE (DEFINITION GAP)",
    "NOT COMMITTED (HOME AVAILABLE)",
    "NOT COVERED",
)


def requirement_class(r: dict[str, Any], duplicate_of: str | None) -> str:
    if r["status"] != "ACTIVE":
        return "SUPERSEDED"
    if r["type"] == "HA-QUALITY":
        return "QUALITY OBLIGATION"
    if duplicate_of:
        return "DUPLICATE STATEMENT"
    if r["definition_gap"]:
        return "DEFINITION GAP"
    if r["granularity"].startswith("COMPOUND") or r.get("extraction_confidence", "").startswith(
        "LOW"
    ):
        return "SOURCE REQUIRING REVIEW"
    if GOVERNANCE_TEXT.search(r["statement"]):
        return "GOVERNANCE OBLIGATION"
    if CONSTRAINT.search(r["statement"]) or NEGATIVE_SECTION.search(r["source"]["section"]):
        return "ARCHITECTURAL CONSTRAINT"
    return "CONFIRMED REQUIREMENT"


def architecture_coverage(entries: list[dict[str, Any]]) -> dict[str, Any]:
    """Attach requirement_class and architecture to every requirement; return the counts."""
    foundation = load("foundation")
    primary: dict[str, str] = {}
    secondary: dict[str, list[str]] = {}
    for fr in foundation["entries"]:
        for cid in fr["features"]:
            primary[cid] = fr["id"]
        for cid in fr["secondary_features"]:
            secondary.setdefault(cid, []).append(fr["id"])
    roles = {fr["id"]: fr["release_role"] for fr in foundation["entries"]}
    rule_home = foundation["quality_rule_homes"]
    # A decision the Owner has approved (recorded in the ledger) no longer conditions coverage,
    # whether its record is a foundation decision or only an owner-decisions entry (DEC-13).
    approved = {d["id"] for d in foundation["decisions"] if d.get("status") == OWNER_APPROVED}
    approved |= {
        d["id"]
        for d in load("owner-decisions")["entries"]
        if d.get("status") == OWNER_APPROVED and d.get("approved_by")
    }
    shaping = SHAPING_DECISIONS - approved
    first_seen: dict[str, str] = {}
    for r in entries:
        if r["status"] != "ACTIVE" or r["type"] == "HA-QUALITY":
            continue
        first_seen.setdefault(norm(r["statement"]), r["id"])
    for r in entries:
        key = norm(r["statement"])
        dup = first_seen.get(key) if first_seen.get(key) not in (None, r["id"]) else None
        r["requirement_class"] = requirement_class(r, dup)
        if r["status"] != "ACTIVE":
            r["architecture"] = None
            continue
        home = rule_home.get((r.get("quality") or {}).get("rule", "")) or primary.get(r["feature"])
        homes = [h for h in [home, *secondary.get(r["feature"], [])] if h]
        homes = list(dict.fromkeys(homes))
        # An approved decision's amendments are applied (DL-191, DL-194), so it flags nothing.
        amend = sorted(
            {dec for pat, dec in AMENDED_BY if dec in shaping and pat.search(r["statement"])}
        )
        conditions = sorted(set(r.get("required_decisions") or []) & shaping)
        role = roles.get(home or "", "")
        if not home:
            coverage = "NOT COVERED"
        elif r["requirement_class"] == "DEFINITION GAP":
            coverage = "NOT ASSESSABLE (DEFINITION GAP)"
        elif r["release"] == "2.0":
            coverage = (
                "NO INTERFACE DERIVABLE"
                if r["feature"] == "CAP-165"
                else "INTERFACE DEFINED (PROPOSED)"
            )
        elif r["release"] == "3.0":
            coverage = "EXTENSION POINT"
        elif r["release"] != "1.0":
            coverage = "NOT COMMITTED (HOME AVAILABLE)"
        elif amend:
            coverage = "AMENDMENT REQUIRED"
        elif conditions:
            coverage = "HOME, CONDITIONAL ON A DECISION"
        else:
            coverage = "HOME"
        r["architecture"] = {
            "responsibility": home,
            "responsibilities": homes,
            "role": role,
            "coverage": coverage,
            "conditions": conditions,
            "amended_by": amend,
            "duplicate_of": dup,
            "basis": "Foundation register feature assignment (foundation.json); requirement-level "
            "design is confirmed at implementation (DL-182)",
        }
    active = [r for r in entries if r["status"] == "ACTIVE"]
    r1 = [r for r in active if r["release"] == "1.0"]
    return {
        "by_requirement_class": count(active, "requirement_class"),
        "by_coverage": count(active, lambda r: r["architecture"]["coverage"]),
        "release_1_by_coverage": count(r1, lambda r: r["architecture"]["coverage"]),
        "by_responsibility": count(active, lambda r: r["architecture"]["responsibility"] or "none"),
        "amendments": count(
            [r for r in active if r["architecture"]["amended_by"]],
            lambda r: ", ".join(r["architecture"]["amended_by"]),
        ),
        "release_1_conditions": count(
            [c for r in r1 for c in r["architecture"]["conditions"]], lambda c: c
        ),
    }


FOUNDATION_DOC = BLUEPRINT / "foundation-architecture.md"
GENERATED_BLOCK = re.compile(r"(<!-- generated:(\w+) -->\n)(.*?)(<!-- /generated:\2 -->)", re.S)


def _cell(value: Any) -> str:
    text = ", ".join(value) if isinstance(value, list) else str(value)
    return text.replace("|", "/").replace("\n", " ") or "—"


def foundation_blocks(register: dict[str, Any]) -> dict[str, str]:
    """Markdown tables for foundation-architecture.md, generated from foundation.json."""
    fnd = load("foundation")
    caps = {c["id"]: c for c in load("capabilities")["entries"]}
    active = [r for r in register["entries"] if r["status"] == "ACTIVE"]
    by_fr: dict[str, list[dict[str, Any]]] = {}
    for r in active:
        by_fr.setdefault(r["architecture"]["responsibility"] or "none", []).append(r)
    blocks: dict[str, str] = {}
    blocks["responsibilities"] = md_table(
        [
            "ID",
            "Responsibility",
            "Checklist",
            "Owns",
            "Placement",
            "Features",
            "Requirements (R1)",
            "Status",
        ],
        [
            [
                f["id"],
                f["name"],
                " ".join(f["checklist"]),
                f["owns"],
                f["store"],
                " ".join(f["features"]),
                f"{len(by_fr.get(f['id'], []))} "
                f"({sum(1 for r in by_fr.get(f['id'], []) if r['release'] == '1.0')})",
                f"**{f['status']}** — {f['status_note']}",
            ]
            for f in fnd["entries"]
        ],
    )
    blocks["native"] = md_table(
        ["ID", "Mechanism", "Finding", "Source"],
        [
            [n["id"], n["mechanism"], n["finding"], fnd["native_sources"][n["source"]]]
            for n in fnd["native_findings"]
        ],
    )
    scen = fnd["failure_scenarios"]
    blocks["failure"] = (
        md_table(
            ["Responsibility", *[f"{k} {v}" for k, v in scen.items()]],
            [
                [f"{f['id']} {f['name']}"]
                + [f["failure"].get(k, "NOT AFFECTED").split(":")[0] for k in scen]
                for f in fnd["entries"]
            ],
        )
        + "\n\n"
        + "\n".join(
            f"- **{f['id']}** "
            + "; ".join(f"{k}: {v}" for k, v in f["failure"].items() if ":" in v)
            for f in fnd["entries"]
            if any(":" in v for v in f["failure"].values())
        )
    )
    blocks["lifecycle"] = md_table(
        [
            "ID",
            "Category",
            "Data",
            "Authority",
            "Persistence",
            "Durability",
            "Retention",
            "Authorization",
            "Backup",
            "Recovery",
            "Failure",
            "Removal",
            "Status",
        ],
        [
            [
                lc["id"],
                lc["category"],
                " ".join(lc["data"]),
                lc["authority"],
                lc["persistence"],
                lc["durability"],
                lc["retention"],
                lc["authorization"],
                lc["backup"],
                lc["recovery"],
                lc["failure"],
                lc["removal"],
                lc["status"],
            ]
            for lc in fnd["lifecycles"]
        ],
    )
    fams = fnd["impact"]["families"]
    blocks["impact"] = md_table(
        ["Decision", *fams],
        [
            [row["decision"], *[row["verdicts"].get(f, "—") for f in fams]]
            for row in fnd["impact"]["rows"]
        ],
    )
    blocks["reuse"] = md_table(
        ["Responsibility", "Reuse", "Refactor", "Retire"],
        [
            [
                f"{f['id']} {f['name']}",
                _cell(f["reuse"]["reuse"]),
                _cell(f["reuse"]["refactor"]),
                _cell(f["reuse"]["retire"]),
            ]
            for f in fnd["entries"]
        ],
    )
    arch = register["counts"]["architecture"]
    r1 = [r for r in active if r["release"] == "1.0"]
    gap_features = count([r for r in r1 if r["requirement_class"] == "DEFINITION GAP"], "feature")
    amended = [r for r in active if r["architecture"]["amended_by"]]
    lines = [
        md_table(
            ["Requirement class (section 4)", "Requirements"],
            [[k, v] for k, v in arch["by_requirement_class"].items()],
        ),
        "",
        md_table(
            ["Release 1.0 architecture coverage", "Requirements"],
            [[k, v] for k, v in arch["release_1_by_coverage"].items()],
        ),
        "",
        md_table(
            ["All releases: coverage", "Requirements"],
            [[k, v] for k, v in arch["by_coverage"].items()],
        ),
        "",
        md_table(
            ["Release 1.0 requirements conditional on", "Requirements", "Decision"],
            [
                [
                    k,
                    v,
                    next(
                        (d["title"] for d in fnd["decisions"] if d["id"] == k),
                        "existing Owner decision (owner-decision-package.md)",
                    ),
                ]
                for k, v in arch["release_1_conditions"].items()
            ],
        ),
        "",
        "**Requirements the recommended Foundation would amend** (their governing text must change "
        "if the Owner approves the decision; flagged, not hidden):",
        "",
        md_table(
            ["ID", "Feature", "Decision", "Statement (start)"],
            [
                [
                    r["id"],
                    r["feature"],
                    " ".join(r["architecture"]["amended_by"]),
                    r["statement"][:160],
                ]
                for r in amended
            ],
        ),
        "",
        "**Release 1.0 definition gaps by feature** (no architectural assessment is possible until "
        "the obligation is defined): "
        + ", ".join(f"{k} ({v})" for k, v in gap_features.items())
        + ".",
        "",
        f"**NOT COVERED:** {arch['by_coverage'].get('NOT COVERED', 0)} requirements. "
        "No requirement lacks an architectural home at feature level; requirement-level design is "
        "confirmed when each requirement is implemented (DL-182).",
    ]
    blocks["coverage"] = "\n".join(lines)
    dec_lines: list[str] = []
    for d in fnd["decisions"]:
        governing = sorted(r["id"] for r in active if r["feature"] in d["features"])
        dec_lines += [
            f"### {d['id']} — {d['title']}",
            "",
            f"- **Status:** {d['status']} (not Owner-approved)",
            f"- **Governing requirements:** {len(governing)} requirements of "
            + ", ".join(f"{c} ({caps[c]['name']})" for c in d["features"])
            + (f"; first IDs {', '.join(governing[:8])}" if governing else "")
            + " (full list: requirements.json, filter by feature)",
            f"- **Native Home Assistant mechanism:** {d['native_mechanism']}",
            "- **Alternatives considered:**",
            *[f"  - {a['option']}: {a['assessment']}" for a in d["alternatives"]],
            f"- **Recommended approach:** {d['recommendation']}",
            f"- **Rationale:** {d['rationale']}",
            f"- **Trade-offs:** {d['tradeoffs']}",
            f"- **Failure behaviour:** {d['failure']}",
            f"- **Security:** {d['security']}",
            f"- **Quality Scale:** {d['quality']}",
            f"- **Release 1.0:** {d['release_1']} · **Release 2.0:** {d['release_2']} · "
            f"**Release 3.0:** {d['release_3']}",
            f"- **Verification obligations:** {d['verification']}",
            f"- **Ledger entries amended if approved:** {', '.join(d['amends']) or 'none'}",
            f"- **Exact Owner approval required:** {d['approval_required']}",
            "",
        ]
    blocks["decisions"] = "\n".join(dec_lines).rstrip()
    od_lines: list[str] = []
    for d in sorted(load("owner-decisions")["entries"], key=lambda e: e["order"]):
        od_lines += [f"### {d['order']}. {d['id']} — {d['title']}", ""]
        if d.get("status_note"):
            od_lines += [f"> **Status note.** {d['status_note']}", ""]
        od_lines += [
            f"- **Timing:** {d['timing']} · **Gaps:** {', '.join(d['gaps']) or 'none'}",
            f"- **Governing requirement:** {d['governing']}",
            f"- **Alternatives:** {'; '.join(d['alternatives'])}",
            f"- **Recommendation:** {d['recommendation']}",
            f"- **Dependencies:** {', '.join(d['dependencies']) or 'none'}",
            f"- **Release impact:** {d['release_impact']}",
            f"- **Consequence of deferral:** {d['deferral_consequence']}",
            f"- **Critical-path impact:** {d['critical_path']}",
            f"- **Exact Owner approval required:** {d['approval_required']}",
            "",
        ]
    blocks["owner_decisions"] = "\n".join(od_lines).rstrip()
    blocks.update(package_blocks(fnd, active, caps, arch))
    return blocks


def package_blocks(
    fnd: dict[str, Any],
    active: list[dict[str, Any]],
    caps: dict[str, dict[str, Any]],
    arch: dict[str, Any],
) -> dict[str, str]:
    """Tables for foundation-decision-package.md, generated from foundation.json resolution."""
    res = fnd["resolution"]
    by_id = {r["id"]: r for r in active}
    blocks: dict[str, str] = {}

    def table(key: str, cols: list[tuple[str, str]]) -> str:
        return md_table(
            [c[0] for c in cols], [[_cell(row[c[1]]) for c in cols] for row in res[key]]
        )

    blocks["pkg_summary"] = md_table(
        ["Decision", "Group", "Title", "Proposed change", "Owner choice inside", "Status"],
        [
            [
                d["id"],
                d["group"],
                d["title"],
                d["proposed_change"],
                "yes" if "[" in d["approval_required"] else "no",
                f"**{d['status']}**",
            ]
            for d in fnd["decisions"]
        ],
    )
    lines: list[str] = []
    for d in fnd["decisions"]:
        governing = sorted(r["id"] for r in active if r["feature"] in d["features"])
        amended = [a["requirement"] for a in res["amendments"] if a["decision"] == d["id"]]
        lines += [
            f"### {d['id']} — {d['title']} (Group {d['group']}, {d['status']})",
            "",
            f"- **A. Title:** {d['title']}",
            f"- **B. Governing requirements:** {len(governing)} active requirements of "
            + ", ".join(f"{c} ({caps[c]['name']})" for c in d["features"])
            + (f"; amended: {', '.join(amended)}" if amended else "")
            + "; ledger: "
            + (", ".join(d["amends"]) or "no ledger entry amended"),
            *(
                [f"- **Owner direction:** {d['owner_direction']}"]
                if d.get("owner_direction")
                else []
            ),
            f"- **C. Current approved architecture:** {d['current']}",
            f"- **D. Proposed change:** {d['proposed_change']}",
            f"- **E. Native mechanism and Native-First assessment:** {d['native_mechanism']} "
            f"{d['native_first']}",
            "- **F. Alternatives:**",
            *[f"  - {a['option']}: {a['assessment']}" for a in d["alternatives"]],
            f"- **G. Recommendation:** {d['recommendation']}",
            f"- **H. Trade-offs:** {d['tradeoffs']}",
            f"- **I. Failure and removal:** {d['failure']} Security: {d['security']}",
            f"- **J. Release 1.0:** {d['release_1']}",
            f"- **K. Release 2.0:** {d['release_2']} Release 3.0: {d['release_3']}",
            f"- **L. Gold/Platinum:** {d['quality']}",
            f"- **M. Exact approval statement (for the Owner to make or amend):** "
            f'"{d["approval_required"]}"',
            "- **N. Required implementation tests:** "
            + "; ".join(s.rstrip(".") for s in d["tests"])
            + ".",
            "- **O. Open assumptions:** " + "; ".join(s.rstrip(".") for s in d["unknowns"]) + ".",
            "",
        ]
    blocks["pkg_decisions"] = "\n".join(lines).rstrip()
    blocks["pkg_stores"] = (
        table(
            "stores",
            [
                ("Store", "key"),
                ("Owner", "owner"),
                ("Holds", "holds"),
                ("Why this boundary", "boundary"),
                ("File mode", "private"),
                ("Recovery", "recovery"),
                ("Removal", "removal"),
            ],
        )
        + "\n\n**Rejected storage alternatives:**\n\n"
        + table("store_alternatives", [("Alternative", "option"), ("Assessment", "assessment")])
    )
    blocks["pkg_consistency"] = (
        table("consistency_rules", [("Rule", "id"), ("Name", "rule"), ("Contract", "text")])
        + "\n\n"
        + table(
            "consistency_questions", [("Q", "id"), ("Question", "question"), ("Answer", "answer")]
        )
        + "\n\n"
        + table(
            "operations",
            [
                ("ID", "id"),
                ("Operation", "operation"),
                ("Stores", "stores"),
                ("Commit point", "commit"),
                ("Follow-up", "follow_up"),
                ("Partial failure", "failure"),
            ],
        )
    )
    blocks["pkg_corruption"] = table(
        "corruption",
        [
            ("ID", "id"),
            ("Condition", "condition"),
            ("Response", "response"),
            ("Writes", "writes"),
            ("Repairs", "repairs"),
            ("Recovery", "recovery"),
        ],
    )
    blocks["pkg_removal"] = (
        table(
            "removal_matrix",
            [
                ("ID", "id"),
                ("Category", "category"),
                ("Owner", "owner"),
                ("Physical storage", "storage"),
                ("Removal", "removal"),
                ("Retention authority", "retention_authority"),
                ("Notice or consent", "notice"),
                ("Cleanup", "cleanup"),
                ("Verification", "verification"),
                ("Residual data", "residual"),
            ],
        )
        + "\n\n"
        + "\n".join(f"- {rule}" for rule in res["removal_rules"])
    )
    blocks["pkg_recovery"] = (
        table("recovery", [("Subject", "subject"), ("P-09", "p09"), ("Behaviour", "behaviour")])
        + "\n\n**Never restored by configuration recovery:** "
        + "; ".join(res["not_restorable"])
        + "."
    )
    blocks["pkg_people"] = table(
        "people_boundary",
        [
            ("Item", "item"),
            ("Home", "home"),
            ("Authority", "authority"),
            ("Writer", "writer"),
            ("Note", "note"),
        ],
    )
    blocks["pkg_durability"] = (
        md_table(
            ["Q", "Question", "Answer", "Owner target"],
            [
                [q["id"], q["question"], q["answer"], "yes" if q["owner_target"] else "—"]
                for q in res["durability"]
            ],
        )
        + "\n\n**Numeric targets the Owner sets (none invented):** "
        + "; ".join(res["owner_targets"])
        + "."
    )
    blocks["pkg_policy"] = table(
        "explainability_policy",
        [
            ("Action class", "class"),
            ("Evidence cannot be durably committed (either mode)", "local_capture_unavailable"),
            ("App unavailable or recovering, or backup unavailable", "archive_unavailable"),
            ("Outbox backlog full (Mode B)", "window_full"),
            ("Afterwards", "recovery"),
            ("Basis", "basis"),
        ],
    )
    blocks["pkg_if11"] = (
        table(
            "if11",
            [
                ("Topic", "topic"),
                ("Current IF-11", "current"),
                ("Finding", "finding"),
                ("Addition", "addition"),
            ],
        )
        + "\n\n**Release 1.0 contracts needed before Release 2.0:**\n\n"
        + "\n".join(f"{i}. {c}" for i, c in enumerate(res["if11_release_1_contracts"], 1))
        + f"\n\n**Coding AI appliance:** {res['coding_ai_appliance']}"
    )
    blocks["pkg_catalog"] = table(
        "automation_catalog",
        [
            ("ID", "id"),
            ("Output", "output"),
            ("Native shape", "entity"),
            ("Governing", "governing"),
            ("Mechanism", "native"),
            ("Data authority", "authority"),
            ("State meaning", "meaning"),
            ("Freshness", "freshness"),
            ("Unknown / unavailable", "unknown"),
            ("Authorization", "authorization"),
            ("Explainability", "explainability"),
            ("Gold rules", "gold"),
            ("Lifecycle and removal", "lifecycle"),
            ("Status", "status"),
        ],
    )
    amend_lines: list[str] = []
    for a in res["amendments"]:
        r = by_id[a["requirement"]]
        src = r["source"]
        amend_lines += [
            f"#### {a['requirement']} — {a['kind']} ({a['decision']})",
            "",
            f"- **Source:** {src['path']}, {src['section']}",
            f"- **Current text:** {r['statement']}",
            f"- **Proposed text:** {a['proposed']}",
            f"- **Rationale:** {a['rationale']}",
            *([f"- **Disposition:** {a['disposition']}"] if a.get("disposition") else []),
            *(
                [f"- **Approval status:** {a['approval_status']}"]
                if a.get("approval_status")
                else []
            ),
            f'- **Owner approval:** "{a["approval"]}"',
            "",
        ]
    blocks["pkg_amendments"] = "\n".join(amend_lines).rstrip()
    blocks["pkg_ledger_amendments"] = table(
        "ledger_amendments",
        [
            ("ID", "id"),
            ("Ledger entry", "entry"),
            ("Decision", "decision"),
            ("Current wording", "current"),
            ("Proposed wording", "proposed"),
            ("Rationale", "rationale"),
            ("Requirements", "requirements"),
            ("Approval status", "approval_status"),
            ("Remaining contradiction", "contradiction"),
        ],
    )
    blocks["pkg_gold"] = table(
        "gold_platinum",
        [
            ("Decision", "decision"),
            ("Current compliance", "current"),
            ("Release 1.0 applicability", "release_1"),
            ("Future applicability", "future"),
            ("Blocking deficiency", "blocking"),
            ("Valid exemptions", "exemptions"),
        ],
    )
    blocks["pkg_readiness"] = (
        table("readiness", [("Area", "area"), ("Integrated support", "support")])
        + "\n\n**Remaining contradictions and open choices:**\n\n"
        + table(
            "contradictions",
            [("ID", "id"), ("Contradiction", "text"), ("Resolution", "resolution")],
        )
    )
    wp = res["work_package"]
    blocks["pkg_work_package"] = "\n".join(
        [
            f"**{wp['id']} {wp['title']}** — only after {wp['after']}.",
            "",
            *[f"- {s}" for s in wp["scope"]],
            f"- **Reuse:** {wp['reuse']}",
            f"- **Excludes:** {wp['excludes']}",
            f"- **Verification:** {wp['verification']}",
            f"- **Owner runtime acceptance:** {wp['owner_acceptance']}",
        ]
    )
    blocks["pkg_unknowns"] = "\n".join(f"- {u}" for u in res["unknowns"])
    # DEC-24 integrated approval package (DL-186): the seven statements, in decision order.
    blocks["pkg_approval_statements"] = "\n".join(
        f'{n}. **{d["id"]}** ({d["status"]}): "{d["approval_required"]}"'
        for n, d in enumerate((d for d in fnd["decisions"] if d["id"] != "DEC-24"), 1)
    )
    r1 = arch["release_1_by_coverage"]
    blocks["pkg_coverage"] = md_table(
        ["Release 1.0 coverage", "Requirements"], [[k, v] for k, v in r1.items()]
    ) + (
        f"\n\nTotal Release 1.0: {sum(r1.values())}. Amendments by decision: "
        + ", ".join(f"{k} {v}" for k, v in arch["amendments"].items())
        + ". Every AMENDMENT REQUIRED requirement appears in the amendment table above "
        "(checked by blueprint.py validate)."
    )
    return blocks


def write_foundation_sections(register: dict[str, Any]) -> None:
    """Rebuild every generated block in the Foundation document and the Owner decision package."""
    blocks = foundation_blocks(register)
    for doc in (
        FOUNDATION_DOC,
        BLUEPRINT / "foundation-decision-package.md",
        BLUEPRINT / "owner-decision-package.md",
    ):
        if not doc.exists():
            continue
        text = doc.read_text(encoding="utf-8")

        def fill(m: re.Match[str], doc: Path = doc) -> str:
            name = m.group(2)
            if name not in blocks:
                raise SystemExit(f"{doc.name}: unknown generated block '{name}'")
            return f"{m.group(1)}{blocks[name]}\n{m.group(4)}"

        doc.write_text(GENERATED_BLOCK.sub(fill, text), encoding="utf-8")


def build() -> dict[str, Any]:
    caps = {c["id"]: c for c in load("capabilities")["entries"]}
    functions = {f: fn["id"] for fn in load("functions")["entries"] for f in fn["features"]}
    previous = load("requirements") if (REGISTERS / "requirements.json").exists() else {}
    cands = contract_candidates()
    defaults = {default for default, _overrides in CONTRACTS.values()}
    covered: dict[str, set[str]] = {}
    for cand in cands:
        dls = covered.setdefault(cand["feature"], set())
        if cand["feature"] in defaults:
            dls.add("ALL")
        dls.update(re.findall(r"DL-\d+", cand["source"]["section"]))
    cands += ledger_candidates(caps, covered)
    cands += quality_candidates()
    approved_amendments(cands, previous)
    have = {c["feature"] for c in cands}
    for cid, cap in caps.items():
        if cid in have:
            continue
        refs = ", ".join(cap["governing"]) or "an Owner statement"
        cands.append(
            placeholder(
                cid,
                f"{cap['name']}: {cap['description']}",
                "docs/blueprint/registers/capabilities.json",
                cid,
                cid,
                cap["release_evidence"][0]["source"] if cap.get("release_evidence") else "unknown",
                f"No governed source states verifiable obligations for this feature ({refs}); "
                "define them before implementation",
            )
        )
    entries, next_n = assign_ids(cands, previous)
    entries.sort(key=lambda r: r["id"])
    test_links = link_tests(entries)
    enrich(entries, caps, functions, test_links)
    architecture = architecture_coverage(entries)
    active = [r for r in entries if r["status"] == "ACTIVE"]
    register = {
        "register": "requirements",
        "schema_version": 1,
        "blueprint_version": "0.3.0-proposed",
        "status": "Requirements Baseline (DL-181): the authoritative source of requirement IDs (DL-182). "
        "Release values apply the Owner's Release 1.0 planning baseline; architecture stays PROPOSED.",
        "id_rules": "BW-REQ-NNNN, permanent and never reused. An ID survives file moves, implementation "
        "changes and release changes. A changed source keeps its ID when matched (same source section, "
        "similarity >= 0.6, recorded in amendments). A requirement whose source disappears stays as "
        "SUPERSEDED. A row of a peer-column table yields one requirement per cell; the Owner-approved "
        "split (DL-186) keeps the existing ID on the first cell and pins the new ID of the second "
        "(SPLIT_IDS), recorded in amendments. Issue numbers, ledger IDs, component IDs, test names and phases are related "
        "references, not requirement IDs.",
        "extraction_rules": {
            "contracts": "Every bullet, table row and normative paragraph under the normative sections of "
            "the canonical contracts (and the Active performance contract governing CAP-190). Excluded: "
            "Owning responsibility, Open decisions, Related documents, Purpose, Consumes, the Concierge "
            "Historical appendix, and meta sections. Feature by contract and section.",
            "decisions": "For features no contract covers: each accepted governing DL row split into its "
            "numbered clauses, otherwise into its normative sentences (meta sentences dropped). Each unit "
            "is one requirement; a unit shared by several features is assigned once, by keyword match "
            "(assignment_basis records it).",
            "quality": "Every Bronze, Silver, Gold and Platinum rule assessed in "
            "docs/governance/home-assistant-quality.md section 6.",
            "placeholders": "A feature with no source obligations gets one requirement carrying a "
            "DEFINITION GAP; nothing is invented.",
        },
        "implementation_states": list(IMPLEMENTATION_STATES),
        "next_number": next_n,
        "counts": {
            "active": len(active),
            "superseded": len(entries) - len(active),
            "by_release": count(active, "release"),
            "by_type": count(active, "type"),
            "by_source_kind": count(active, lambda r: r["source"]["kind"]),
            "definition_gaps": sum(1 for r in active if r["definition_gap"]),
            "compound": sum(1 for r in active if r["granularity"].startswith("COMPOUND")),
            "by_extraction_confidence": count(
                active, lambda r: r.get("extraction_confidence", "").split(" (")[0]
            ),
            "decision_units_carried_by_contracts": len(CARRIED),
            "with_requirement_level_tests": sum(1 for r in active if r["tests"]),
            "by_test_coverage": count(active, lambda r: r["test_coverage"].split(" (")[0]),
            "by_runtime_verification": count(active, "runtime_verification"),
            "release_1_by_implementation": count(
                [r for r in active if r["release"] == "1.0"],
                lambda r: r["implementation"]["status"],
            ),
            "release_1_by_test_coverage": count(
                [r for r in active if r["release"] == "1.0"],
                lambda r: r["test_coverage"].split(" (")[0],
            ),
            "by_implementation": count(active, lambda r: r["implementation"]["status"]),
            "architecture": architecture,
        },
        "requirement_classes": list(REQUIREMENT_CLASSES),
        "coverage_states": list(COVERAGE_STATES),
        "entries": entries,
    }
    save("requirements", register)
    issues = issue_traceability(entries, caps, functions)
    save("issue-traceability", issues)
    write_views(register, caps, issues)
    write_foundation_sections(register)
    return register


def count(items: list[dict[str, Any]], key: Any) -> dict[str, int]:
    out: dict[str, int] = {}
    for item in items:
        k = key(item) if callable(key) else item[key]
        out[k] = out.get(k, 0) + 1
    return dict(sorted(out.items()))


# --------------------------------------------------------------------------- Owner views


def write_views(
    register: dict[str, Any], caps: dict[str, dict[str, Any]], issues: dict[str, Any]
) -> None:
    fns = load("functions")["entries"]
    wps = load("work-packages")
    tests = load("test-cases")
    decisions = load("owner-decisions")["entries"]
    active = [r for r in register["entries"] if r["status"] == "ACTIVE"]
    by_feature: dict[str, list[dict[str, Any]]] = {}
    for r in active:
        by_feature.setdefault(r["feature"], []).append(r)
    features = []
    for fn in fns:
        for cid in fn["features"]:
            cap = caps[cid]
            reqs = by_feature.get(cid, [])
            features.append(
                {
                    "function": fn["id"],
                    "function_name": fn["name"],
                    "id": cid,
                    "name": cap["name"],
                    "description": cap["description"],
                    "release": RELEASE_OF[cap["release"]],
                    "release_class": cap["release"],
                    "component": cap["component"],
                    "requirements": len(reqs),
                    "dependencies": cap.get("depends_on", []),
                    "implemented": cap["readiness"]["implemented"],
                    "acceptance": "Owner accepted"
                    if cap["readiness"].get("owner_accepted") == "yes"
                    else "Not accepted",
                    "work_packages": cap["work_packages"],
                    "open_issues": [
                        i["issue"]
                        for i in issues["entries"]
                        if cid in i["features"] and i["state"] == "OPEN"
                    ],
                    "gaps": sum(1 for r in reqs if r["definition_gap"]),
                    "untested": sum(1 for r in reqs if not r["tests"]),
                }
            )
    data = {
        "features": features,
        "requirements": [
            {
                k: r.get(k)
                for k in (
                    "id",
                    "title",
                    "statement",
                    "type",
                    "feature",
                    "function",
                    "product",
                    "release",
                    "release_class",
                    "component",
                    "decisions",
                    "definition_gap",
                    "granularity",
                    "issues",
                    "work_packages",
                    "native_ha",
                    "tests",
                    "acceptance_status",
                )
            }
            | {
                "source": f"{r['source']['path']} § {r['source']['section']}"
                + (f" (line {r['source']['line']})" if r["source"]["line"] else ""),
                "implementation": r["implementation"]["status"],
                "gold": (r.get("quality") or {}).get("gate"),
                "blocking": (r.get("quality") or {}).get("release_blocking"),
                "test_coverage": r["test_coverage"],
                "runtime": r["runtime_verification"],
                "rule_status": (r.get("quality") or {}).get("assessed_status"),
                "rule_url": (r.get("quality") or {}).get("official_reference"),
                "responsibility": r["architecture"]["responsibility"] or "none",
                "class": r["requirement_class"],
                "coverage": r["architecture"]["coverage"],
                "conditions": r["architecture"]["conditions"] + r["architecture"]["amended_by"],
            }
            for r in active
        ],
        "decisions": [
            {
                "id": d["id"],
                "title": d["title"],
                "timing": d["timing"],
                "critical_path": d["critical_path"],
            }
            for d in decisions
        ],
        "work_packages": [
            {
                "id": w["id"],
                "phase": w["phase"],
                "title": w["title"],
                "release": w["release"],
                "capabilities": w["capabilities"],
                "prerequisites": w["prerequisites"],
                "decisions": w["decisions"],
                "status": w["status"],
                "requirements": sum(len(by_feature.get(c, [])) for c in w["capabilities"]),
            }
            for w in wps["entries"]
        ],
        "phases": wps["phases"],
        "tests": {
            "total": len(tests["entries"]),
            "counts": tests["requirement_counts"],
            "unclear": sum(1 for c in tests["entries"] if c.get("purpose_flag")),
        },
        "counts": register["counts"],
    }
    page = HTML_TEMPLATE.replace("__DATA__", json.dumps(data).replace("</", "<\\/"))
    page = page.replace("__SHA__", html.escape(BASELINE_SHA))
    (BLUEPRINT / "requirements-inventory.html").write_text(page, encoding="utf-8")
    write_markdown(register, caps, issues, features, data, fns)


def md_table(head: list[str], rows: list[list[Any]]) -> str:
    def cell(v: Any) -> str:
        return str(v).replace("|", "\\|").replace("\n", " ")

    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in rows]
    return "\n".join(lines)


def write_markdown(
    register: dict[str, Any],
    caps: dict[str, dict[str, Any]],
    issues: dict[str, Any],
    features: list[dict[str, Any]],
    data: dict[str, Any],
    fns: list[dict[str, Any]],
) -> None:
    c = register["counts"]
    active = [r for r in register["entries"] if r["status"] == "ACTIVE"]
    quality = [r for r in active if r.get("quality")]
    blockers = [r for r in quality if not r["quality"]["release_blocking"].startswith("NO")]
    tests = load("test-cases")
    out: list[str] = []
    add = out.append
    add("# BehavesWell Requirements Baseline and Release Delivery Inventory\n")
    add(
        "> **Document status: Operational — generated.** Written by `python scripts/blueprint/blueprint.py "
        "inventory` from the blueprint registers; do not edit by hand. The authoritative requirement IDs are in "
        "[registers/requirements.json](registers/requirements.json) (DL-182); the decision ledger, contracts and "
        "accepted ADRs prevail over this summary ([authority order](../governance/authority-order.md)). Release "
        "values apply the Owner's Release 1.0 planning baseline (DL-181). The architecture stays PROPOSED and the "
        "blueprint INCOMPLETE ([README.md](README.md)). Filterable view: "
        "[requirements-inventory.html](requirements-inventory.html). Baseline commit `"
        + BASELINE_SHA
        + "`.\n"
    )
    add("## 1. How to read it\n")
    add(
        "**Product → Function → Feature → Requirement.** Functions (`BW-FN-NN`, "
        "[registers/functions.json](registers/functions.json)) group features. Features keep their existing "
        "capability IDs (`CAP-NNN`, [registers/capabilities.json](registers/capabilities.json)). Each requirement "
        "has a permanent ID `BW-REQ-NNNN` that is never reused. Issue numbers, ledger IDs, components, test names "
        "and phases are related references, not requirement IDs.\n"
    )
    add("Requirements were extracted mechanically from governed sources, so none is invented:\n")
    add(
        "- **Contract units:** every bullet, table row and normative paragraph of the canonical contracts "
        "(the Concierge historical appendix is excluded)."
    )
    add(
        "- **Decision clauses:** for features or decisions no contract carries, the accepted decision-ledger "
        "rows split into numbered clauses, otherwise into normative sentences."
    )
    add(
        "- **Quality rules:** every Integration Quality Scale rule assessed in "
        "[home-assistant-quality.md](../governance/home-assistant-quality.md)."
    )
    add(
        "- **Placeholders:** a feature with no source obligations gets one requirement marked DEFINITION GAP.\n"
    )
    add(
        "Each requirement records its extraction confidence. Contract units and rules are HIGH; decision "
        "clauses are MEDIUM; decision sentences are LOW, meaning check that the wording states an obligation. "
        "Long compound units are marked for decomposition.\n"
    )
    add("## 2. Totals\n")
    add(
        md_table(
            ["Measure", "Count"],
            [
                ["Functions", len(fns)],
                ["Features", len(features)],
                ["Numbered requirements (active)", c["active"]],
                ["Release 1.0", c["by_release"].get("1.0", 0)],
                ["Release 2.0", c["by_release"].get("2.0", 0)],
                ["Release 3.0", c["by_release"].get("3.0", 0)],
                ["Exploratory", c["by_release"].get("Exploratory", 0)],
                [
                    "Unassigned (open release, see section 9)",
                    sum(v for k, v in c["by_release"].items() if k.startswith("Unassigned")),
                ],
                ["Product requirements", c["by_type"].get("PRODUCT", 0)],
                ["Home Assistant quality requirements", c["by_type"].get("HA-QUALITY", 0)],
                ["Definition gaps", c["definition_gaps"]],
                ["Compound (decompose)", c["compound"]],
                [
                    "Extraction confidence HIGH / MEDIUM / LOW",
                    f"{c['by_extraction_confidence'].get('HIGH', 0)} / "
                    f"{c['by_extraction_confidence'].get('MEDIUM', 0)} / {c['by_extraction_confidence'].get('LOW', 0)}",
                ],
                [
                    "Decision units carried by contracts (not duplicated)",
                    c["decision_units_carried_by_contracts"],
                ],
            ],
        )
        + "\n"
    )
    add("## 3. Functions and features (view A)\n")
    add(
        md_table(
            [
                "Function",
                "Feature",
                "Release",
                "Requirements",
                "Gaps",
                "Implemented",
                "Acceptance",
                "Open issues",
            ],
            [
                [
                    f"{f['function']} {f['function_name']}",
                    f"{f['id']} {f['name']}",
                    f["release"],
                    f["requirements"],
                    f["gaps"],
                    f["implemented"],
                    f["acceptance"],
                    " ".join(f["open_issues"]) or "—",
                ]
                for f in features
            ],
        )
        + "\n"
    )
    add("## 4. Release 1.0 implementation and verification (views B, D, E)\n")
    add(
        "Implementation status comes from the feature's readiness unless a requirement has its own evidence; "
        "the basis is recorded on every requirement. Green CI is never treated as acceptance.\n"
    )
    add(
        md_table(
            ["Release 1.0 status", "Requirements"],
            [[k, v] for k, v in c["release_1_by_implementation"].items()],
        )
        + "\n"
    )
    add(
        md_table(
            ["Release 1.0 test coverage", "Requirements"],
            [[k, v] for k, v in c["release_1_by_test_coverage"].items()],
        )
        + "\n"
    )
    add(
        md_table(
            ["Runtime verification (all releases)", "Requirements"],
            [[k, v] for k, v in c["by_runtime_verification"].items()],
        )
        + "\n"
    )
    accepted = [r for r in active if r["acceptance_status"].startswith("OWNER ACCEPTED")]
    add(
        f"**Owner-accepted requirements: {len(accepted)}**, all through feature-level acceptance: "
        + ", ".join(sorted({r["feature"] for r in accepted}))
        + ".\n"
    )
    add("## 5. Release 2.0 and its Release 1.0 Foundation dependencies (views C, J)\n")
    add(
        md_table(
            ["ID", "Feature", "Release", "Requirement", "Gap"],
            [
                [
                    r["id"],
                    r["feature"],
                    f"{r['release']} ({r['release_class']})",
                    r["title"],
                    r["definition_gap"] or "—",
                ]
                for r in active
                if r["release"] == "2.0" or r["release_class"] == "R2-DEPENDENCY"
            ],
        )
        + "\n"
    )
    add(
        "Extended Intelligence's own design lives in the separate `home_steward` repository and awaits Owner "
        "acceptance, so it is not a governed source here; only the accepted decisions are. Advanced Analytics has "
        "no governing record (GAP-29).\n"
    )
    add("## 6. Release 3.0\n")
    add(
        md_table(
            ["ID", "Feature", "Requirement"],
            [[r["id"], r["feature"], r["title"]] for r in active if r["release"] == "3.0"],
        )
        + "\n"
    )
    add("## 7. Gold release blockers (view G)\n")
    add(
        f"{len(blockers)} of {sum(1 for r in quality if r['quality']['tier'] != 'Platinum')} Bronze, Silver and Gold "
        "rules are open for Release 1.0. The assessment is the existing rule-by-rule record; no rule is invented and "
        "no tier is claimed.\n"
    )
    add(
        md_table(
            ["ID", "Tier", "Rule", "Assessed", "Release-blocking status"],
            [
                [
                    r["id"],
                    r["quality"]["tier"],
                    f"[{r['quality']['rule']}]({r['quality']['official_reference']})",
                    r["quality"]["assessed_status"],
                    r["quality"]["release_blocking"],
                ]
                for r in blockers
            ],
        )
        + "\n"
    )
    add("## 8. Tests (section 10 of the directive)\n")
    tc = tests["requirement_counts"]
    add(
        md_table(
            ["Test cases", "Count"],
            [[k, v] for k, v in tc.items()]
            + [
                ["Total", len(tests["entries"])],
                [
                    "Unclear purpose (name does not state the behaviour)",
                    sum(1 for t in tests["entries"] if t.get("purpose_flag")),
                ],
            ],
        )
        + "\n"
    )
    add(
        "No test cites a requirement yet. Requirement-level links come only from explicit evidence: tests named "
        "in the Quality Scale assessment, and the curated map "
        "[registers/test-requirement-map.json](registers/test-requirement-map.json) (Merged Place recovery and "
        "diagnostics). Every other test is linked to its feature only. Annotating tests with `BW-REQ` references "
        "is work package WP-03; the builder picks them up automatically. Test files were not modified.\n"
    )
    add("## 9. Definition gaps and open releases (views F, K)\n")
    gap_rows: dict[str, int] = {}
    for r in active:
        if r["definition_gap"]:
            gap_rows[r["feature"]] = gap_rows.get(r["feature"], 0) + 1
    add(
        md_table(
            ["Feature", "Requirements with a definition gap"],
            [[f"{k} {caps[k]['name']}", v] for k, v in sorted(gap_rows.items())],
        )
        + "\n"
    )
    add(
        md_table(
            ["Open-release feature", "Release class", "Requirements"],
            [
                [f"{f['id']} {f['name']}", f["release_class"], f["requirements"]]
                for f in features
                if f["release"].startswith("Unassigned")
            ],
        )
        + "\n"
    )
    add(
        "Owner decisions that remain open are in [owner-decision-package.md](owner-decision-package.md).\n"
    )
    add("## 10. Open issues by feature (view J of the report)\n")
    rows = []
    for i in issues["entries"]:
        if i["state"] == "OPEN":
            rows.append(
                [
                    i["issue"],
                    i["title"][:90],
                    " ".join(i["features"]) or "—",
                    i["relation"],
                    " ".join(i["work_packages"]) or "—",
                ]
            )
    add(md_table(["Issue", "Title", "Features", "Relation", "Work packages"], rows) + "\n")
    rel = {}
    for i in issues["entries"]:
        k = i["relation"].split(" (")[0]
        rel[k] = rel.get(k, 0) + 1
    add(
        "All issues: "
        + ", ".join(f"{k} {v}" for k, v in rel.items())
        + " ([registers/issue-traceability.json]"
        "(registers/issue-traceability.json)). Closed unmapped issues are historical and block nothing.\n"
    )
    add("## 11. Development order (view H)\n")
    add(
        "Work packages in phase order with the requirements their features carry. The critical path and decision "
        "timing are in [development-plan.md](development-plan.md) section 5.\n"
    )
    add(
        md_table(
            ["Phase", "WP", "Title", "Release", "Features", "Requirements", "Decisions", "Status"],
            [
                [
                    w["phase"],
                    w["id"],
                    w["title"],
                    w["release"],
                    " ".join(w["capabilities"]) or "—",
                    w["requirements"],
                    " ".join(w["decisions"]) or "—",
                    w["status"],
                ]
                for w in sorted(data["work_packages"], key=lambda w: (w["phase"], w["id"]))
            ],
        )
        + "\n"
    )
    add("## 12. Asset Intelligence absorption (view I)\n")
    add(
        md_table(
            ["Feature", "Release", "Requirements", "Implemented"],
            [
                [f"{f['id']} {f['name']}", f["release"], f["requirements"], f["implemented"]]
                for f in features
                if f["function"] == "BW-FN-17"
            ],
        )
        + "\n"
    )
    add(
        "Migration of Asset Intelligence records needs its own governed migration, verification, rollback and "
        "retirement plan ([asset-intelligence-migration.md](asset-intelligence-migration.md)); nothing is migrated.\n"
    )
    add("## 13. Coverage limits\n")
    add(
        "- Sources not decomposed into requirements: canonical models, ADR text beyond the ledger rows, the "
        "consolidation review's acceptance procedures, and proposed documents in other repositories. Their "
        "obligations reach the baseline through the contracts and decisions that govern them."
    )
    add(
        "- Decision-sentence requirements (LOW confidence) may include rationale wording; each needs a check "
        "before it is used as acceptance criteria."
    )
    add(
        "- A decision shared by several features is assigned by keyword match; the basis is recorded on each "
        "requirement."
    )
    add("- Requirement-level test coverage is minimal until WP-03.\n")
    (BLUEPRINT / "requirements-baseline.md").write_text("\n".join(out), encoding="utf-8")


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BehavesWell Requirements and Feature Inventory</title>
<style>
:root{--bg:#fafaf8;--fg:#1d1d1b;--muted:#5f5f5a;--line:#d9d8d2;--card:#fff;--accent:#1f5f99;--warn:#8a4b00;--ok:#2d6a2d}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--fg:#ecebe6;--muted:#a9a8a1;--line:#34332f;--card:#1f1f1d;--accent:#7fb3e6;--warn:#e0a458;--ok:#8fcf8f}}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--bg);color:var(--fg)}
header{padding:20px 24px 8px;max-width:1400px;margin:auto}h1{font-size:22px;margin:0 0 4px}p.note{color:var(--muted);margin:4px 0}
nav{display:flex;flex-wrap:wrap;gap:6px;padding:8px 24px;max-width:1400px;margin:auto}
nav button{border:1px solid var(--line);background:var(--card);color:var(--fg);padding:6px 10px;border-radius:6px;cursor:pointer;font:inherit;font-size:13px}
nav button[aria-pressed=true]{border-color:var(--accent);color:var(--accent);font-weight:600}
main{max-width:1400px;margin:auto;padding:8px 24px 40px}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;margin:8px 0 16px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px}.tile b{display:block;font-size:22px}.tile span{color:var(--muted);font-size:12px}
.filters{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}.filters input,.filters select{font:inherit;padding:5px 8px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--fg)}
table{width:100%;border-collapse:collapse;background:var(--card);font-size:13px}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{position:sticky;top:0;background:var(--card)}td.id{white-space:nowrap;font-family:ui-monospace,monospace}.gap{color:var(--warn)}.muted{color:var(--muted)}
details summary{cursor:pointer}.count{color:var(--muted);margin:6px 0}
</style>
</head>
<body>
<header>
<h1>BehavesWell Requirements and Feature Inventory</h1>
<p class="note">Generated from the repository registers (docs/blueprint/registers/requirements.json and related registers) by
<code>scripts/blueprint/blueprint.py requirements</code> at baseline __SHA__. This page is a read-only view and is not an authority;
the registers and the decision ledger prevail. Release values apply the Owner's Release 1.0 planning baseline (DL-181).
The architecture remains PROPOSED.</p>
</header>
<nav id="views"></nav>
<main><div id="tiles" class="tiles"></div><div id="filters" class="filters"></div><div id="count" class="count"></div><div id="out"></div></main>
<script>
const D=__DATA__;
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const R=D.requirements;
const views={
 A:{t:'A. Functions and features',kind:'features',f:()=>true},
 B:{t:'B. Release 1.0 requirements',f:r=>r.release==='1.0'},
 C:{t:'C. Release 2.0 requirements',f:r=>r.release==='2.0'},
 D:{t:'D. Implemented, not accepted',f:r=>['IMPLEMENTED','PARTIAL','AUTOMATED VERIFIED','OWNER RUNTIME VERIFIED'].includes(r.implementation)&&!r.acceptance_status.startsWith('OWNER ACCEPTED')},
 E:{t:'E. Release 1.0 requirements without requirement-level tests',f:r=>!r.tests.length&&r.release==='1.0'},
 M:{t:'Awaiting HA-DEV runtime verification',f:r=>r.runtime.startsWith('AWAITING')},
 F:{t:'F. Open decisions',kind:'decisions'},
 G:{t:'G. Gold release blockers',f:r=>r.gold==='GOLD GATE'&&r.blocking&&!r.blocking.startsWith('NO')},
 H:{t:'H. Development dependency order',kind:'wps'},
 I:{t:'I. Asset Intelligence absorption',f:r=>r.function==='BW-FN-17'},
 J:{t:'J. Release 2.0 Foundation dependencies',f:r=>r.release_class==='R2-DEPENDENCY'},
 K:{t:'Definition gaps',f:r=>!!r.definition_gap},
 N:{t:'N. Architecture coverage flags',f:r=>r.coverage!=='HOME'},
 L:{t:'All requirements',f:()=>true},
};
let cur='A';
function tiles(){const c=D.counts;const t=[['Requirements',c.active],['Release 1.0',c.by_release['1.0']||0],['Release 2.0',c.by_release['2.0']||0],['Release 3.0',c.by_release['3.0']||0],['Definition gaps',c.definition_gaps],['With requirement-level tests',c.with_requirement_level_tests],['Features',D.features.length],['Test cases',D.tests.total]];
 document.getElementById('tiles').innerHTML=t.map(([k,v])=>`<div class="tile"><b>${v}</b><span>${esc(k)}</span></div>`).join('')}
function nav(){document.getElementById('views').innerHTML=Object.entries(views).map(([k,v])=>`<button aria-pressed="${k===cur}" data-k="${k}">${esc(v.t)}</button>`).join('');
 document.querySelectorAll('#views button').forEach(b=>b.onclick=()=>{cur=b.dataset.k;render()})}
function opts(name,vals){return `<select data-f="${name}"><option value="">${name}: all</option>${[...new Set(vals)].sort().map(v=>`<option>${esc(v)}</option>`).join('')}</select>`}
function filters(){document.getElementById('filters').innerHTML=`<input id="q" placeholder="Search text, ID, feature" size="32">`+opts('function',R.map(r=>r.function))+opts('release',R.map(r=>r.release))+opts('type',R.map(r=>r.type))+opts('implementation',R.map(r=>r.implementation))+opts('responsibility',R.map(r=>r.responsibility))+opts('class',R.map(r=>r.class))+opts('coverage',R.map(r=>r.coverage));
 document.querySelectorAll('#filters input,#filters select').forEach(e=>e.oninput=render)}
function fval(n){const e=document.querySelector(`[data-f="${n}"]`);return e?e.value:''}
function render(){nav();const v=views[cur];const out=document.getElementById('out');const q=(document.getElementById('q').value||'').toLowerCase();
 if(v.kind==='features'){const fs=D.features.filter(f=>!q||JSON.stringify(f).toLowerCase().includes(q));document.getElementById('count').textContent=fs.length+' features';
  out.innerHTML='<table><thead><tr><th>Function</th><th>Feature</th><th>Description</th><th>Release</th><th>Reqs</th><th>Gaps</th><th>Untested</th><th>Implemented</th><th>Acceptance</th><th>Open issues</th><th>WPs</th></tr></thead><tbody>'+fs.map(f=>`<tr><td>${esc(f.function)} ${esc(f.function_name)}</td><td class="id">${esc(f.id)}</td><td><b>${esc(f.name)}</b><br><span class="muted">${esc(f.description)}</span></td><td>${esc(f.release)}<br><span class="muted">${esc(f.release_class)}</span></td><td>${f.requirements}</td><td>${f.gaps}</td><td>${f.untested}</td><td>${esc(f.implemented)}</td><td>${esc(f.acceptance)}</td><td>${esc(f.open_issues.join(' '))}</td><td>${esc(f.work_packages.join(' '))}</td></tr>`).join('')+'</tbody></table>';return}
 if(v.kind==='decisions'){document.getElementById('count').textContent=D.decisions.length+' Owner decisions';out.innerHTML='<table><thead><tr><th>ID</th><th>Decision</th><th>Timing</th><th>Critical path</th></tr></thead><tbody>'+D.decisions.map(d=>`<tr><td class="id">${esc(d.id)}</td><td>${esc(d.title)}</td><td>${esc(d.timing)}</td><td>${esc(d.critical_path)}</td></tr>`).join('')+'</tbody></table>';return}
 if(v.kind==='wps'){document.getElementById('count').textContent=D.work_packages.length+' work packages, in phase order';out.innerHTML='<table><thead><tr><th>Phase</th><th>WP</th><th>Title</th><th>Release</th><th>Features</th><th>Reqs</th><th>Prerequisites</th><th>Decisions</th><th>Status</th></tr></thead><tbody>'+D.work_packages.slice().sort((a,b)=>a.phase.localeCompare(b.phase)||a.id.localeCompare(b.id)).map(w=>`<tr><td>${esc(w.phase)}</td><td class="id">${esc(w.id)}</td><td>${esc(w.title)}</td><td>${esc(w.release)}</td><td>${esc(w.capabilities.join(' '))}</td><td>${w.requirements}</td><td>${esc(w.prerequisites.join(' '))}</td><td>${esc(w.decisions.join(' '))}</td><td>${esc(w.status)}</td></tr>`).join('')+'</tbody></table>';return}
 let rs=R.filter(v.f).filter(r=>(!q||(r.id+' '+r.statement+' '+r.feature+' '+r.source).toLowerCase().includes(q))&&['function','release','type','implementation','responsibility','class','coverage'].every(n=>!fval(n)||r[n]===fval(n)));
 document.getElementById('count').textContent=rs.length+' requirements'+(rs.length>600?' (first 600 shown; narrow with the filters)':'');
 out.innerHTML='<table><thead><tr><th>ID</th><th>Requirement</th><th>Feature</th><th>Release</th><th>Implementation</th><th>Tests</th><th>Source</th></tr></thead><tbody>'+rs.slice(0,600).map(r=>`<tr><td class="id">${esc(r.id)}</td><td><details><summary>${esc(r.title)}</summary>${esc(r.statement)}${r.definition_gap?`<p class="gap">Definition gap: ${esc(r.definition_gap)}</p>`:''}${r.rule_url?`<p><a href="${esc(r.rule_url)}">Official rule</a> · assessed ${esc(r.rule_status)} · ${esc(r.gold)} · release-blocking: ${esc(r.blocking)}</p>`:''}<p class="muted">Tests: ${esc(r.test_coverage)} · Runtime: ${esc(r.runtime)}</p><p class="muted">Architecture: ${esc(r.responsibility)} · ${esc(r.coverage)}${r.conditions.length?' ('+esc(r.conditions.join(', '))+')':''} · ${esc(r.class)}</p><p class="muted">Decisions: ${esc(r.decisions.join(', ')||'none')} · Native: ${esc(r.native_ha)}</p></details></td><td class="id">${esc(r.feature)}<br><span class="muted">${esc(r.function)}</span></td><td>${esc(r.release)}</td><td>${esc(r.implementation)}</td><td>${r.tests.length?esc(r.tests.length+' linked'):'<span class="gap">none at requirement level</span>'}</td><td class="muted">${esc(r.source)}</td></tr>`).join('')+'</tbody></table>'}
tiles();filters();render();
</script>
</body>
</html>
"""
