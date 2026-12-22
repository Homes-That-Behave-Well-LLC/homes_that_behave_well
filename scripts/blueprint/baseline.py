"""Release 1.0 Implementation Baseline (DL-198): derived views, never authority.

Builds ``registers/release-1-baseline.json`` and the generated blocks of
``docs/blueprint/release-1-implementation-baseline.md`` from the requirements, work-package,
code-map, capability and decision registers. The requirements register keeps the requirement
IDs (DL-182); this module adds no requirement and changes none. Every value is computed;
nothing is estimated.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BLUEPRINT = ROOT / "docs" / "blueprint"
REGISTERS = BLUEPRINT / "registers"
DOC = BLUEPRINT / "release-1-implementation-baseline.md"
BASELINE_SHA = "def35ef7a1f989b45f565cfd6a923c9ff355ae46"
PLAN_RELEASES = {"R1-FOUNDATION", "R1-COMMITTED", "R2-DEPENDENCY"}
IMPLEMENTED = {
    "IMPLEMENTED",
    "PARTIAL",
    "AUTOMATED VERIFIED",
    "OWNER RUNTIME VERIFIED",
    "OWNER ACCEPTED",
}
CHANGES = {"REFACTOR", "REPLACE", "REMOVE"}
DELIVERY = (
    "IMPLEMENTED - REFACTOR REQUIRED",
    "IMPLEMENTED - RETAIN (RE-VERIFY)",
    "PARTIALLY IMPLEMENTED - COMPLETION REQUIRED",
    "NOT YET IMPLEMENTED",
    "BLOCKED BY DECISION OR DEFINITION",
    "VERIFICATION ONLY",
    "RELEASE 2.0 DEPENDENCY (BUILT IN 1.0)",
    "OWNER ACCEPTED (REQUIREMENT LEVEL)",
)
EXECUTION = ("READY", "IN PROGRESS", "WAITING", "BLOCKED", "COMPLETE")
GENERATED_BLOCK = re.compile(r"(<!-- generated:(\w+) -->\n)(.*?)(<!-- /generated:\2 -->)", re.S)


def load(name: str) -> Any:
    return json.loads((REGISTERS / f"{name}.json").read_text(encoding="utf-8"))


def num(rid: str) -> int:
    return int(rid.split("-")[-1])


def ranges(ids: list[str]) -> str:
    """Compress BW-REQ IDs into ranges: 'BW-REQ-0001 to BW-REQ-0004, BW-REQ-0009'."""
    nums = sorted({num(i) for i in ids})
    out: list[str] = []
    start = prev = None
    for n in nums + [None]:
        if start is None:
            start = prev = n
            continue
        if n is not None and prev is not None and n == prev + 1:
            prev = n
            continue
        out.append(
            f"BW-REQ-{start:04d}" if start == prev else f"BW-REQ-{start:04d} to BW-REQ-{prev:04d}"
        )
        start = prev = n
    return ", ".join(out)


def open_ods() -> set[str]:
    from blueprint import ledger_entries  # noqa: PLC0415 - avoids a circular import

    return {
        r["id"] for r in ledger_entries() if r["id"].startswith("OD-") and r["status"] == "Open"
    }


def decision_open(did: str, decisions: dict[str, dict[str, Any]], ods: set[str]) -> bool:
    if did.startswith("DEC-"):
        return decisions.get(did, {}).get("status") != "OWNER APPROVED"
    return did in ods


def requirement_blockers(r: dict[str, Any]) -> list[str]:
    """Requirement-level blockers only: definition gaps and decision conditions."""
    out: list[str] = []
    gap = r.get("definition_gap") or ""
    out += re.findall(r"open decision ((?:OD|DEC)-\d+)", gap)
    if "CAP-190 is not fully defined" in gap:
        out.append("DEC-02")
    if "No governed source states verifiable obligations" in gap:
        out.append("DEFINITION GAP")
    out += r["architecture"].get("conditions", [])
    return sorted(set(out))


def plan_ids(wps: dict[str, dict[str, Any]]) -> list[str]:
    ids = []
    for wid, wp in wps.items():
        parent = wps.get(wp.get("parent", ""), {})
        if wp["release"] in PLAN_RELEASES or parent.get("release") in PLAN_RELEASES:
            ids.append(wid)
    return ids


def build() -> dict[str, Any]:
    reqs = load("requirements")
    register = load("work-packages")
    wps = {w["id"]: w for w in register["entries"]}
    code = [e for e in load("code-map")["entries"] if e["kind"] == "source"]
    caps = {c["id"]: c for c in load("capabilities")["entries"]}
    decisions = {d["id"]: d for d in load("owner-decisions")["entries"]}
    snapshot = {e["number"]: e for e in load("issues-snapshot")["entries"]}
    ods = open_ods()
    plan = plan_ids(wps)
    in_plan = set(plan)

    # Execution status: COMPLETE needs completion evidence, never code alone.
    status: dict[str, str] = {}

    def exec_status(wid: str, trail: tuple[str, ...] = ()) -> str:
        if wid in status:
            return status[wid]
        wp = wps[wid]
        if wp["status"] == "COMPLETED":
            result = "COMPLETE"
        elif any(decision_open(d, decisions, ods) for d in wp.get("blocking_decisions", [])):
            result = "BLOCKED"
        elif any(
            p in wps and p not in trail and exec_status(p, trail + (wid,)) != "COMPLETE"
            for p in wp["prerequisites"]
        ):
            result = "WAITING"
        elif wp["status"] == "IN_PROGRESS":
            # Authorized and started; still not COMPLETE without acceptance evidence.
            result = "IN PROGRESS"
        else:
            result = "READY"
        status[wid] = result
        return result

    for wid in plan:
        exec_status(wid)

    # Dependency levels and the longest chain (by work-package count, not time).
    depth: dict[str, int] = {}
    best: dict[str, list[str]] = {}

    def chain(wid: str) -> list[str]:
        if wid in best:
            return best[wid]
        longest: list[str] = []
        for p in sorted(wps[wid]["prerequisites"]):
            if p in in_plan:
                c = chain(p)
                if len(c) > len(longest):
                    longest = c
        best[wid] = longest + [wid]
        depth[wid] = len(best[wid])
        return best[wid]

    for wid in plan:
        chain(wid)
    critical = max((best[w] for w in plan), key=lambda c: (len(c), c[-1]))
    sequence = sorted(plan, key=lambda w: (depth[w], w))

    # Legacy reconciliation by module and by capability.
    by_cap_modules: dict[str, list[dict[str, Any]]] = {}
    for e in code:
        for cid in e["capabilities"]:
            by_cap_modules.setdefault(cid, []).append(e)

    def change_pending(m: dict[str, Any]) -> bool:
        """A legacy change is pending until every package that makes it is COMPLETED."""
        rec = m["reconciliation"]
        return rec["disposition"] in CHANGES and any(
            wps[w]["status"] != "COMPLETED" for w in rec["work_packages"] if w in wps
        )

    refactor_caps = {
        cid for cid, mods in by_cap_modules.items() if any(change_pending(m) for m in mods)
    }

    issues_of = {wid: wps[wid]["issues"] for wid in wps}
    rows: list[dict[str, Any]] = []
    active = [r for r in reqs["entries"] if r["status"] == "ACTIVE"]
    r1 = [r for r in active if r["release"] == "1.0"]
    for r in r1:
        blockers = requirement_blockers(r)
        impl = r["implementation"]["status"]
        if r["acceptance_status"].startswith("OWNER ACCEPTED (requirement level"):
            # Accepted in a completed work package (for example WP-13A, DL-200).
            delivery = DELIVERY[7]
        elif r["release_class"] == "R2-DEPENDENCY":
            delivery = DELIVERY[6]
        elif blockers:
            delivery = DELIVERY[4]
        elif r["type"] == "HA-QUALITY" or r["requirement_class"] == "GOVERNANCE OBLIGATION":
            delivery = DELIVERY[5]
        elif impl in IMPLEMENTED and r["feature"] in refactor_caps:
            delivery = DELIVERY[0]
        elif impl == "PARTIAL":
            delivery = DELIVERY[2]
        elif impl in IMPLEMENTED:
            delivery = DELIVERY[1]
        else:
            delivery = DELIVERY[3]
        plan_wps = [w for w in r["work_packages"] if w in in_plan]
        rows.append(
            {
                "id": r["id"],
                "feature": r["feature"],
                "component": r["component"],
                "contract": r.get("contract"),
                "work_packages": plan_wps,
                "issues": sorted({i for w in plan_wps for i in issues_of[w]}),
                "delivery": delivery,
                "cross_cutting": len(plan_wps) > 1,
                "blocking": blockers,
                "existing_tests": r["test_coverage"].split(" (")[0],
                "implementation": impl,
                "verification": [w for w in plan_wps if wps[w].get("tests")],
                "owner_acceptance": r["acceptance_status"],
            }
        )

    reqs_by_wp: dict[str, list[str]] = {}
    for row in rows:
        for w in row["work_packages"]:
            reqs_by_wp.setdefault(w, []).append(row["id"])
    modules_by_wp: dict[str, list[str]] = {}
    for e in code:
        for w in e["reconciliation"]["work_packages"]:
            modules_by_wp.setdefault(w, []).append(e["path"])

    def wp_contracts(wid: str) -> list[str]:
        ids = set(reqs_by_wp.get(wid, []))
        return sorted({r["contract"] for r in r1 if r["id"] in ids and r.get("contract")})

    gate_of: dict[str, list[str]] = {}
    for g in register["release_gates"]:
        for w in g["work_packages"]:
            gate_of.setdefault(w, []).append(g["id"])

    wp_rows = []
    for wid in sequence:
        wp = wps[wid]
        changes = [
            p
            for p in modules_by_wp.get(wid, [])
            if next(e for e in code if e["path"] == p)["reconciliation"]["disposition"] in CHANGES
        ]
        existing = sorted(
            set(modules_by_wp.get(wid, []))
            | {m["path"] for c in wp["capabilities"] for m in by_cap_modules.get(c, [])}
        )
        wp_rows.append(
            {
                "sequence": sequence.index(wid) + 1,
                "level": depth[wid],
                "id": wid,
                "title": wp["title"],
                "track": wp.get("track"),
                "parent": wp.get("parent"),
                "capabilities": wp["capabilities"],
                "release": wp["release"],
                "requirements": len(reqs_by_wp.get(wid, [])),
                "requirement_ids": ranges(reqs_by_wp.get(wid, [])),
                "contracts": wp_contracts(wid),
                "issues": wp["issues"],
                "prerequisites": wp["prerequisites"],
                "blocking_decisions": [
                    d for d in wp.get("blocking_decisions", []) if decision_open(d, decisions, ods)
                ],
                "execution_status": status[wid],
                "existing_code": existing,
                "legacy_changes": changes,
                "gates": gate_of.get(wid, []),
                "critical_chain": wid in critical,
            }
        )

    def cnt(pred: Any) -> int:
        return sum(1 for x in rows if pred(x))

    blocked_wps = [w for w in plan if status[w] == "BLOCKED"]
    metrics = [
        ("Total active requirements", len(active), "requirements.json", "status ACTIVE"),
        (
            "Release 1.0 requirements",
            len(r1),
            "requirements.json",
            "release 1.0 (R1-FOUNDATION, R1-COMMITTED, R2-DEPENDENCY)",
        ),
        (
            "Release 1.0 requirements already implemented (in whole or part)",
            cnt(lambda x: x["implementation"] in IMPLEMENTED),
            "requirements.json implementation.status",
            "implementation status other than NOT STARTED (feature-level evidence). Not a "
            "delivery status and not additive with metrics 4 to 6: it is the sum of REFACTOR "
            "REQUIRED, RETAIN, PARTIALLY IMPLEMENTED and the implemented requirements that are "
            "BLOCKED or VERIFICATION ONLY (see the reconciliation below the delivery table)",
        ),
        (
            "Requirements needing refactoring",
            cnt(lambda x: x["delivery"] == DELIVERY[0]),
            "this register",
            "implemented, and a module of its feature is REFACTOR or REPLACE in code-map.json "
            "while a work package making that change is not COMPLETED (DL-221)",
        ),
        (
            "Requirements not yet implemented",
            cnt(lambda x: x["delivery"] == DELIVERY[3]),
            "this register",
            "delivery NOT YET IMPLEMENTED (excludes blocked, verification-only and R2 dependency)",
        ),
        (
            "Requirements blocked by open decisions or definition",
            cnt(lambda x: x["delivery"] == DELIVERY[4]),
            "this register",
            "a definition gap or a decision condition on the requirement itself",
        ),
        (
            "Cross-cutting or shared requirements",
            cnt(lambda x: x["cross_cutting"]),
            "this register",
            "mapped to more than one Release 1.0 work package",
        ),
        (
            "Requirements without work-package coverage",
            cnt(lambda x: not x["work_packages"]),
            "this register",
            "no Release 1.0 work package",
        ),
        (
            "Requirements without governing issue coverage",
            cnt(lambda x: not x["issues"]),
            "this register",
            "no issue on any of its work packages",
        ),
        (
            "Requirements without a verification path",
            cnt(lambda x: not x["verification"]),
            "this register",
            "no work package with defined tests",
        ),
        (
            "Release 1.0 work packages",
            len(plan),
            "work-packages.json",
            "release R1 or R2-DEPENDENCY, or a sub-package of one",
        ),
        (
            "Work packages READY",
            sum(status[w] == "READY" for w in plan),
            "this register",
            "no open blocking decision; every prerequisite COMPLETE",
        ),
        (
            "Work packages WAITING",
            sum(status[w] == "WAITING" for w in plan),
            "this register",
            "a prerequisite is not COMPLETE",
        ),
        (
            "Work packages BLOCKED by decisions",
            len(blocked_wps),
            "this register",
            "an open blocking decision",
        ),
        (
            "Work packages with existing implementation",
            sum(1 for x in wp_rows if x["existing_code"]),
            "code-map.json",
            "a source module mapped to it or to its capabilities",
        ),
        (
            "Work packages requiring new implementation",
            sum(1 for x in wp_rows if x["track"] in {"T2", "T3"}),
            "work-packages.json",
            "track T2 or T3",
        ),
        (
            "Work packages with Owner acceptance evidence",
            sum(
                1
                for w in plan
                if (wps[w]["status"] == "COMPLETED" and wps[w].get("acceptance"))
                or any(
                    caps[c]["readiness"].get("owner_accepted") == "yes"
                    for c in wps[w]["capabilities"]
                )
            ),
            "work-packages.json; capabilities.json",
            "a COMPLETED package with a recorded Owner acceptance, or a capability with "
            "recorded Owner acceptance (legacy, feature level; re-verified after refactoring)",
        ),
        (
            "Missing or unresolved delivery dependencies",
            sum(1 for w in plan for p in wps[w]["prerequisites"] if p not in in_plan),
            "work-packages.json",
            "a prerequisite outside the Release 1.0 plan or unknown",
        ),
        (
            "Release acceptance gates without defined evidence",
            sum(1 for g in register["release_gates"] if not g["evidence"]),
            "work-packages.json release_gates",
            "gate with no evidence",
        ),
        (
            "Known Release 2.0 dependencies (requirements)",
            cnt(lambda x: x["delivery"] == DELIVERY[6]),
            "this register",
            "R2-DEPENDENCY requirements (CAP-162) built in Release 1.0",
        ),
    ]
    caps_rows = []
    for cid, cap in caps.items():
        if cap["release"] not in PLAN_RELEASES:
            continue
        mods = by_cap_modules.get(cid, [])
        disps = {m["reconciliation"]["disposition"] for m in mods}
        cls = (
            "NOT YET IMPLEMENTED"
            if not mods
            else "REPLACE"
            if "REPLACE" in disps
            else "REFACTOR"
            if "REFACTOR" in disps
            else "RETAIN"
        )
        caps_rows.append(
            {
                "id": cid,
                "name": cap["name"],
                "implemented": cap["readiness"].get("implemented"),
                "owner_accepted": cap["readiness"].get("owner_accepted"),
                "classification": cls,
                "modules": [f"{m['path']} ({m['reconciliation']['disposition']})" for m in mods],
                "work_packages": cap["work_packages"],
                "requirements": sum(1 for x in rows if x["feature"] == cid),
            }
        )
    out = {
        "register": "release-1-baseline",
        "schema_version": 1,
        "generated_by": (
            "scripts/blueprint/baseline.py (python scripts/blueprint/blueprint.py inventory)"
        ),
        "status": (
            "Derived view of the Release 1.0 Implementation Baseline under DEC-24 (DL-198). "
            "Not authority: requirements.json, work-packages.json and code-map.json are the "
            "sources. Implementation of any work package needs the Owner's acceptance of the "
            "baseline and an authorization for that package."
        ),
        "architecture_baseline": BASELINE_SHA,
        "delivery_vocabulary": list(DELIVERY),
        "execution_vocabulary": list(EXECUTION),
        "metrics": [
            {"n": i + 1, "metric": m, "value": v, "source": s, "rule": rule}
            for i, (m, v, s, rule) in enumerate(metrics)
        ],
        "critical_chain": critical,
        "work_packages": wp_rows,
        "capabilities": caps_rows,
        "requirements": rows,
    }
    (REGISTERS / "release-1-baseline.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    write_doc(out, register, code, snapshot)
    return out


def _cell(v: Any) -> str:
    if isinstance(v, list):
        v = ", ".join(str(x) for x in v) or "—"
    return str(v if v not in (None, "") else "—").replace("|", "\\|").replace("\n", " ")


def table(head: list[str], body: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(_cell(c) for c in row) + " |" for row in body]
    return "\n".join(lines)


def issue_refs(nums: list[str]) -> str:
    return ", ".join(nums) or "—"


def write_doc(
    out: dict[str, Any], register: dict[str, Any], code: list[dict[str, Any]], snapshot: dict
) -> None:
    if not DOC.exists():
        return
    rows = out["requirements"]
    wp_rows = out["work_packages"]
    blocks: dict[str, str] = {}
    blocks["metrics"] = table(
        ["#", "Metric", "Value", "Source", "Counting rule"],
        [[m["n"], m["metric"], m["value"], m["source"], m["rule"]] for m in out["metrics"]],
    )
    by_delivery = {d: sum(1 for r in rows if r["delivery"] == d) for d in DELIVERY}
    implemented = {
        d: sum(1 for r in rows if r["delivery"] == d and r["implementation"] in IMPLEMENTED)
        for d in DELIVERY
    }
    blocks["delivery"] = (
        table(
            ["Delivery status", "Requirements", "Of which already implemented (metric 3)"],
            [[d, n, implemented[d]] for d, n in by_delivery.items()]
            + [["**Total (metric 2)**", sum(by_delivery.values()), sum(implemented.values())]],
        )
        + "\n\nDelivery statuses are mutually exclusive and add up to metric 2. Metric 3 counts "
        "implementation evidence, not a delivery status, so it overlaps them as the last "
        "column shows; adding metric 3 to metrics 4 to 6 counts those requirements twice."
    )
    blocks["plan"] = table(
        [
            "Seq",
            "WP",
            "Title",
            "Track",
            "Capabilities",
            "Issue",
            "Reqs",
            "Prerequisites",
            "Blocking",
            "Status",
            "Gates",
        ],
        [
            [
                w["sequence"],
                w["id"] + (f" (of {w['parent']})" if w["parent"] else ""),
                w["title"],
                w["track"],
                w["capabilities"],
                issue_refs(w["issues"]),
                w["requirements"],
                w["prerequisites"],
                w["blocking_decisions"],
                w["execution_status"] + (" (critical chain)" if w["critical_chain"] else ""),
                w["gates"],
            ]
            for w in wp_rows
        ],
    )
    blocks["critical"] = " → ".join(out["critical_chain"]) + (
        f"\n\n{len(out['critical_chain'])} work packages, counted by dependency, "
        "not by time (no durations are recorded)."
    )
    levels: dict[int, list[str]] = {}
    for w in wp_rows:
        levels.setdefault(w["level"], []).append(f"{w['id']} ({w['execution_status']})")
    blocks["parallel"] = table(
        [
            "Dependency level",
            "Work packages that may run in parallel once their prerequisites are complete",
        ],
        [[lvl, ws] for lvl, ws in sorted(levels.items())],
    )
    lines = ["```mermaid", "flowchart LR"]
    for w in wp_rows:
        lines.append(
            f'    {w["id"].replace("-", "")}["{w["id"]} {w["execution_status"]}"]'
            f":::{w['execution_status'].lower().replace(' ', '_')}"
        )
    for w in wp_rows:
        for p in w["prerequisites"]:
            if any(x["id"] == p for x in wp_rows):
                lines.append(f"    {p.replace('-', '')} --> {w['id'].replace('-', '')}")
    lines += [
        "    classDef ready fill:#d8f0d8,stroke:#2e7d32",
        "    classDef in_progress fill:#fff3cd,stroke:#b26a00",
        "    classDef waiting fill:#eeeeee,stroke:#757575",
        "    classDef blocked fill:#fde0dc,stroke:#c62828",
        "    classDef complete fill:#d0e4f7,stroke:#1565c0",
        "```",
    ]
    blocks["graph"] = "\n".join(lines)
    wps = {w["id"]: w for w in register["entries"]}
    blocks["legacy"] = table(
        [
            "Module",
            "Disposition",
            "Discrepancy",
            "Required change",
            "Work packages",
            "Issues",
            "When",
        ],
        [
            [
                e["path"].replace("custom_components/htbw/", ""),
                e["reconciliation"]["disposition"],
                e["reconciliation"]["discrepancy"],
                e["reconciliation"]["required_change"],
                e["reconciliation"]["work_packages"],
                sorted({i for w in e["reconciliation"]["work_packages"] for i in wps[w]["issues"]}),
                e["reconciliation"]["sequence"],
            ]
            for e in code
            if e["reconciliation"]["disposition"] != "RETAIN"
            or not e["path"].startswith(("custom_components/htbw/frontend/", "apps/"))
        ],
    )
    retained = [
        e["path"]
        for e in code
        if e["reconciliation"]["disposition"] == "RETAIN"
        and e["path"].startswith(("custom_components/htbw/frontend/", "apps/"))
    ]
    blocks["legacy"] += (
        f"\n\nAlso RETAIN, re-verified in their work packages: {len(retained)} panel "
        "and Voice Evidence App "
        "modules (code-map.json lists each with its work package)."
    )
    blocks["capabilities"] = table(
        [
            "Capability",
            "Name",
            "Implemented",
            "Owner accepted",
            "Classification",
            "Work packages",
            "Requirements",
        ],
        [
            [
                c["id"],
                c["name"],
                c["implemented"],
                c["owner_accepted"],
                c["classification"],
                c["work_packages"],
                c["requirements"],
            ]
            for c in out["capabilities"]
        ],
    )
    blocks["wp_requirements"] = table(
        ["WP", "Contracts", "Requirements (permanent IDs)", "Existing code", "Legacy changes"],
        [
            [
                w["id"],
                [c.replace("docs/contracts/", "") for c in w["contracts"]],
                w["requirement_ids"]
                or ("see " + w["parent"] if w["parent"] else "none mapped (governance)"),
                len(w["existing_code"]),
                [p.replace("custom_components/htbw/", "") for p in w["legacy_changes"]],
            ]
            for w in wp_rows
        ],
    )
    blocks["wp_detail"] = "\n\n".join(
        f"#### {w['id']} — {w['title']}\n\n"
        f"- **Objective:** {_cell(wps[w['id']].get('objective'))}\n"
        f"- **Deliverables:** {_cell(wps[w['id']].get('deliverables'))}\n"
        f"- **Automated tests:** {_cell(wps[w['id']].get('tests'))}\n"
        f"- **HA-DEV validation:** {_cell(wps[w['id']].get('ha_dev_validation'))}\n"
        f"- **Owner acceptance / definition of done:** "
        f"{_cell(wps[w['id']].get('definition_of_done'))}"
        for w in wp_rows
    )
    blockers: dict[str, list[str]] = {}
    for r in rows:
        for b in r["blocking"]:
            blockers.setdefault(b, []).append(r["id"])
    blocks["blocked"] = table(
        ["Blocker", "Requirements", "Permanent IDs"],
        [[b, len(ids), ranges(ids)] for b, ids in sorted(blockers.items())],
    )
    blocks["gates"] = table(
        ["Gate", "Name", "Evidence required", "Work packages"],
        [
            [g["id"], g["name"], g["evidence"], g["work_packages"]]
            for g in register["release_gates"]
        ],
    )
    blocks["exceptions"] = table(
        ["ID", "Class", "Finding", "Requirements", "Work packages", "Smallest decision", "Blocks"],
        [
            [
                p["id"],
                p["class"],
                p["summary"],
                p["requirements"],
                p["work_packages"],
                p["smallest_decision"],
                p["blocks"],
            ]
            for p in register["planning_exceptions"]
        ],
    )
    text = DOC.read_text(encoding="utf-8")

    def fill(m: re.Match[str]) -> str:
        name = m.group(2)
        if name not in blocks:
            raise SystemExit(f"{DOC.name}: unknown generated block '{name}'")
        return f"{m.group(1)}{blocks[name]}\n{m.group(4)}"

    DOC.write_text(GENERATED_BLOCK.sub(fill, text), encoding="utf-8")


def validate(errors: list[str], warnings: list[str]) -> None:
    """Planning completeness checks (DL-198 directive section 17)."""
    path = REGISTERS / "release-1-baseline.json"
    if not path.exists():
        errors.append("release-1-baseline.json missing (run inventory)")
        return
    base = json.loads(path.read_text(encoding="utf-8"))
    register = load("work-packages")
    wps = {w["id"]: w for w in register["entries"]}
    decisions = {d["id"]: d for d in load("owner-decisions")["entries"]}
    snapshot = {e["number"] for e in load("issues-snapshot")["entries"]}
    plan = {w["id"] for w in base["work_packages"]}
    for r in base["requirements"]:
        if not r["work_packages"]:
            errors.append(f"baseline: {r['id']} has no Release 1.0 work package")
        if not r["issues"]:
            errors.append(f"baseline: {r['id']} has no governing issue")
        if not r["verification"]:
            errors.append(f"baseline: {r['id']} has no verification path")
        if r["delivery"] not in DELIVERY:
            errors.append(f"baseline: {r['id']} unknown delivery {r['delivery']}")
    for w in base["work_packages"]:
        wp = wps[w["id"]]
        if not wp["issues"]:
            errors.append(f"baseline: {w['id']} has no governing issue")
        for i in wp["issues"]:
            if not re.fullmatch(r"#\d+", i) or int(i[1:]) not in snapshot:
                errors.append(f"baseline: {w['id']} issue {i} not in the issues snapshot")
        for p in wp["prerequisites"]:
            if p not in plan:
                errors.append(f"baseline: {w['id']} depends on {p}, outside the Release 1.0 plan")
        for d in wp.get("blocking_decisions", []):
            if d.startswith("DEC-") and decisions.get(d, {}).get("status") == "OWNER APPROVED":
                errors.append(f"baseline: {w['id']} is blocked by {d}, which is approved")
        for field in (
            "objective",
            "deliverables",
            "ha_dev_validation",
            "definition_of_done",
            "track",
        ):
            if not wp.get(field):
                errors.append(f"baseline: {w['id']} has no {field}")
        if wp.get("parent") and wp["parent"] not in wps:
            errors.append(f"baseline: {w['id']} has unknown parent {wp['parent']}")
    for g in register["release_gates"]:
        if not g["evidence"]:
            errors.append(f"baseline: gate {g['id']} has no evidence")
    # Refactoring precedes dependent development: a package touching a capability whose legacy
    # module changes must depend, directly or transitively, on a package that makes the change.
    reach: dict[str, set[str]] = {}

    def ancestors(wid: str) -> set[str]:
        if wid not in reach:
            reach[wid] = set()
            for p in wps[wid]["prerequisites"]:
                reach[wid] |= {p} | ancestors(p)
        return reach[wid]

    for e in load("code-map")["entries"]:
        if e["kind"] != "source":
            continue
        rec = e.get("reconciliation")
        if not rec or rec["disposition"] not in {"RETAIN", *CHANGES}:
            errors.append(f"baseline: {e['path']} has no legacy reconciliation")
            continue
        if rec["disposition"] in CHANGES:
            if not rec["work_packages"] or any(w not in plan for w in rec["work_packages"]):
                errors.append(
                    f"baseline: {e['path']} change not assigned to a Release 1.0 work package"
                )
            owners = set(rec["work_packages"])
            for w in base["work_packages"]:
                wid = w["id"]
                if wid in owners or not set(wps[wid]["capabilities"]) & set(e["capabilities"]):
                    continue
                if wps[wid].get("track") == "G" or owners & (ancestors(wid) | {wid}):
                    continue
                if e["path"] in wps[wid].get("refactor_independent", []):
                    continue
                errors.append(
                    f"baseline: {wid} uses "
                    f"{', '.join(sorted(set(wps[wid]['capabilities']) & set(e['capabilities'])))} "
                    f"before the refactoring of {e['path']} ({', '.join(rec['work_packages'])})"
                )
    # Counting rules (DL-199 planning correction): delivery statuses are mutually exclusive
    # and add up to metric 2; metric 3 overlaps them and equals its split across them.
    values = {m["n"]: m["value"] for m in base["metrics"]}
    reqs = base["requirements"]
    if len(reqs) != values.get(2) or any(r["delivery"] not in DELIVERY for r in reqs):
        errors.append("baseline: delivery statuses do not add up to metric 2")
    if sum(1 for r in reqs if r["implementation"] in IMPLEMENTED) != values.get(3):
        errors.append("baseline: metric 3 differs from its split across delivery statuses")
    for m in base["metrics"]:
        if m["n"] in (8, 9, 10, 18, 19) and m["value"]:
            errors.append(f"baseline: metric {m['n']} ({m['metric']}) is {m['value']}, must be 0")
