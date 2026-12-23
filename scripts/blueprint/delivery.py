"""Release 1.0 Capability Delivery Map: derived views, never authority.

Joins ``registers/delivery-milestones.json`` (the curated milestones) with the requirements,
capability, work-package and Release 1.0 baseline registers into
``registers/release-1-delivery-map.json`` and the generated blocks of
``docs/blueprint/release-1-capability-delivery-map.md``. It adds no requirement and changes none;
every count is computed.
"""

from __future__ import annotations

import json
from typing import Any

from baseline import BLUEPRINT, GENERATED_BLOCK, PLAN_RELEASES, REGISTERS, load, ranges, table

DOC = BLUEPRINT / "release-1-capability-delivery-map.md"
OUT = REGISTERS / "release-1-delivery-map.json"
STATES = ("OWNER ACCEPTED", "VERIFIED", "IMPLEMENTED", "NOT IMPLEMENTED", "BLOCKED", "DEFERRED")


def state(r: dict[str, Any], delivery: str | None) -> str:
    """One delivery state per requirement, from its own records (never from a parent)."""
    if r["acceptance_status"].startswith("OWNER ACCEPTED"):
        return "OWNER ACCEPTED"
    if r["release"] != "1.0":
        return "DEFERRED"
    if delivery == "BLOCKED BY DECISION OR DEFINITION":
        return "BLOCKED"
    status = r["implementation"]["status"]
    if status in {"AUTOMATED VERIFIED", "OWNER RUNTIME VERIFIED"}:
        return "VERIFIED"
    if status in {"IMPLEMENTED", "PARTIAL"}:
        return "IMPLEMENTED"
    return "NOT IMPLEMENTED"


def build() -> dict[str, Any]:
    plan = load("delivery-milestones")
    caps = {c["id"]: c for c in load("capabilities")["entries"]}
    wps = {w["id"]: w for w in load("work-packages")["entries"]}
    reqs = [r for r in load("requirements")["entries"] if r["status"] == "ACTIVE"]
    base = load("release-1-baseline")
    delivery = {r["id"]: r["delivery"] for r in base["requirements"]}
    in_plan = {w["id"] for w in base["work_packages"]}
    milestone_of = {c: m["id"] for m in plan["milestones"] for c in m["capabilities"]}
    # A requirement whose obligation is realized by a later milestone's capability is carried
    # there, with its reason (DL-221); everything else follows its capability.
    carried = {
        rid: (c["milestone"], c["reason"])
        for c in plan.get("carried_requirements", [])
        for rid in c["requirements"]
    }

    rows = []
    for r in sorted(reqs, key=lambda x: x["id"]):
        rows.append(
            {
                "id": r["id"],
                "feature": r["feature"],
                "milestone": carried[r["id"]][0]
                if r["id"] in carried
                else milestone_of.get(r["feature"], "DEFERRED"),
                "carried_from": milestone_of.get(r["feature"]) if r["id"] in carried else None,
                "carried_reason": carried[r["id"]][1] if r["id"] in carried else None,
                "state": state(r, delivery.get(r["id"])),
                "implementation": r["implementation"]["status"],
                "tests": len(r["tests"]),
                "acceptance": r["acceptance_status"],
                "work_packages": r["work_packages"],
            }
        )
    milestones = []
    for m in sorted(plan["milestones"], key=lambda x: x["sequence"]):
        own = [x for x in rows if x["milestone"] == m["id"]]
        packages = sorted(
            {w for c in m["capabilities"] for w in caps[c]["work_packages"] if w in in_plan}
            | set(m["additional_packages"]),
            key=lambda w: (int(w[3:5]), w),
        )
        milestones.append(
            {
                "id": m["id"],
                "name": m["name"],
                "sequence": m["sequence"],
                "capabilities": m["capabilities"],
                "work_packages": packages,
                "completed": [w for w in packages if wps[w]["status"] == "COMPLETED"],
                "remaining_packages": [w for w in packages if wps[w]["status"] != "COMPLETED"],
                "depends_on": m["depends_on"],
                "states": {s: sum(1 for x in own if x["state"] == s) for s in STATES},
                "feature_level_accepted": sum(
                    1 for x in own if x["acceptance"] == "OWNER ACCEPTED (feature level)"
                ),
                "requirement_ranges": {
                    s: ranges([x["id"] for x in own if x["state"] == s])
                    for s in STATES
                    if any(x["state"] == s for x in own)
                },
                "acceptance": m["acceptance"]["milestone"],
                "exceptions": [e["id"] for e in m["acceptance"]["exceptions"]],
                "authorization": m["authorization"],
            }
        )
    # The work-package approach: one Owner acceptance per open package whose completion needs
    # the Owner (its acceptance or definition of done names the Owner).
    open_owner = sorted(
        w
        for w in in_plan
        if wps[w]["status"] != "COMPLETED"
        and "Owner" in f"{wps[w].get('acceptance', '')} {wps[w].get('definition_of_done', '')}"
    )
    deferred_caps = sorted(c for c, cap in caps.items() if cap["release"] not in PLAN_RELEASES)
    out = {
        "register": "release-1-delivery-map",
        "schema_version": 1,
        "generated_by": "scripts/blueprint/blueprint.py inventory (delivery.py)",
        "note": "Derived from delivery-milestones.json and the requirements, capability, "
        "work-package and baseline registers. A requirement's state comes from its own records; "
        "no acceptance is inferred from a capability or work package.",
        "milestones": milestones,
        "comparison": {
            "open_packages_needing_owner": len(open_owner),
            "packages": open_owner,
            "milestones": len(milestones),
            "exceptions": sum(len(m["exceptions"]) for m in milestones),
        },
        "deferred_capabilities": deferred_caps,
        "requirements": rows,
    }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    write_doc(out, plan, caps, wps)
    return out


def write_doc(
    out: dict[str, Any],
    plan: dict[str, Any],
    caps: dict[str, dict[str, Any]],
    wps: dict[str, dict[str, Any]],
) -> None:
    if not DOC.exists():
        return
    curated = {m["id"]: m for m in plan["milestones"]}
    blocks: dict[str, str] = {}
    blocks["summary"] = table(
        [
            "Seq",
            "Milestone",
            "Household experience",
            "Requirements: accepted / verified / implemented / not implemented / blocked",
            "Packages done / open",
            "Depends on",
            "Owner acceptance",
            "Authorization",
        ],
        [
            [
                m["sequence"],
                f"**{m['id']} {m['name']}**",
                curated[m["id"]]["experience"],
                " / ".join(
                    str(m["states"][s])
                    for s in ("OWNER ACCEPTED", "VERIFIED", "IMPLEMENTED", "NOT IMPLEMENTED")
                )
                + f" / {m['states']['BLOCKED']}",
                f"{len(m['completed'])} / {len(m['remaining_packages'])}",
                m["depends_on"] or "—",
                m["acceptance"]
                + (f" (exceptions {', '.join(m['exceptions'])})" if m["exceptions"] else ""),
                m["authorization"],
            ]
            for m in out["milestones"]
        ],
    )
    blocks["packages"] = table(
        ["Milestone", "Capabilities", "Completed packages", "Open packages"],
        [
            [
                m["id"],
                m["capabilities"],
                [f"{w} ({wps[w]['acceptance']['decision']})" for w in m["completed"]],
                [f"{w} {wps[w]['status']}" for w in m["remaining_packages"]],
            ]
            for m in out["milestones"]
        ],
    )
    blocks["ranges"] = "\n\n".join(
        f"**{m['id']} {m['name']}**"
        + (
            f" ({m['feature_level_accepted']} accepted at feature level)"
            if m["feature_level_accepted"]
            else ""
        )
        + "\n\n"
        + table(["State", "Requirements"], [[s, v] for s, v in m["requirement_ranges"].items()])
        for m in out["milestones"]
    )
    blocks["evidence"] = "\n\n".join(
        f"**{m['id']} — {m['acceptance']['milestone']}.** {m['acceptance']['scenario']}"
        + "".join(
            f"\n\n*Exception {e['id']} ({e['boundary']}):* {e['scope']}. {e['reason']}."
            for e in m["acceptance"]["exceptions"]
        )
        + "\n\n"
        + table(
            [
                "Criterion",
                "Class",
                "Existing evidence",
                "Requirements",
                "Owner result",
                "New result required",
            ],
            [
                [
                    e["criterion"],
                    e["classification"],
                    e["evidence"],
                    e["requirements"],
                    e.get("owner_result") or "—",
                    e["new_result"] or "none (reused)",
                ]
                for e in m["evidence"]
            ],
        )
        for m in sorted(plan["milestones"], key=lambda x: x["sequence"])
    )
    blocks["remaining"] = table(
        ["Milestone", "Remaining implementation", "Deferred beyond this milestone or release"],
        [
            [m["id"], "; ".join(m["remaining"]), "; ".join(m["deferred"]) or "—"]
            for m in sorted(plan["milestones"], key=lambda x: x["sequence"])
        ],
    )
    blocks["carried"] = table(
        ["Requirements", "From", "To", "Reason"],
        [
            [
                ranges(c["requirements"]),
                sorted(
                    {x["carried_from"] for x in out["requirements"] if x["id"] in c["requirements"]}
                ),
                c["milestone"],
                c["reason"],
            ]
            for c in plan.get("carried_requirements", [])
        ],
    )
    blocks["deferred"] = table(
        ["Capability", "Release", "Name"],
        [[c, caps[c]["release"], caps[c]["name"]] for c in out["deferred_capabilities"]],
    )
    comp = out["comparison"]
    blocks["comparison"] = (
        f"Work-package approach: **{comp['open_packages_needing_owner']}** open Release 1.0 "
        f"packages each end in an Owner acceptance or decision ({', '.join(comp['packages'])}). "
        f"Consolidated approach: **{comp['milestones']}** integrated Owner acceptance milestones "
        f"plus **{comp['exceptions']}** documented exceptions."
    )
    text = DOC.read_text(encoding="utf-8")

    def fill(m: Any) -> str:
        name = m.group(2)
        if name not in blocks:
            raise SystemExit(f"{DOC.name}: unknown generated block '{name}'")
        return f"{m.group(1)}{blocks[name]}\n{m.group(4)}"

    DOC.write_text(GENERATED_BLOCK.sub(fill, text), encoding="utf-8")


def validate(errors: list[str], warnings: list[str]) -> None:
    """Every Release 1.0 capability, requirement and package is mapped exactly once."""
    if not OUT.exists():
        errors.append("release-1-delivery-map.json missing (run inventory)")
        return
    plan = load("delivery-milestones")
    caps = {c["id"]: c for c in load("capabilities")["entries"]}
    wps = {w["id"] for w in load("work-packages")["entries"]}
    base = load("release-1-baseline")
    in_plan = {w["id"] for w in base["work_packages"]}
    ids = [m["id"] for m in plan["milestones"]]
    if len(set(ids)) != len(ids):
        errors.append("delivery: duplicate milestone id")
    seqs = [m["sequence"] for m in plan["milestones"]]
    if len(set(seqs)) != len(seqs):
        errors.append("delivery: duplicate milestone sequence")
    seen: dict[str, str] = {}
    for m in plan["milestones"]:
        for c in m["capabilities"]:
            if c not in caps:
                errors.append(f"delivery: {m['id']} names unknown {c}")
            elif caps[c]["release"] not in PLAN_RELEASES:
                errors.append(f"delivery: {m['id']} holds {c}, outside the Release 1.0 plan")
            if c in seen:
                errors.append(f"delivery: {c} in both {seen[c]} and {m['id']}")
            seen[c] = m["id"]
        order = {x["id"]: x["sequence"] for x in plan["milestones"]}
        for d in m["depends_on"]:
            if d not in order:
                errors.append(f"delivery: {m['id']} depends on unknown {d}")
            elif order[d] >= m["sequence"]:
                errors.append(f"delivery: {m['id']} is sequenced before its dependency {d}")
        for w in m["additional_packages"] + m["enabling_packages"]:
            if w not in wps:
                errors.append(f"delivery: {m['id']} names unknown {w}")
        for e in m["evidence"]:
            if e["classification"] not in plan["evidence_classes"]:
                errors.append(f"delivery: {m['id']} evidence class {e['classification']}")
    order = {x["id"]: x["sequence"] for x in plan["milestones"]}
    reqs = {r["id"]: r for r in load("requirements")["entries"]}
    once: set[str] = set()
    for c in plan.get("carried_requirements", []):
        if c["milestone"] not in order or not c.get("reason"):
            errors.append(f"delivery: carried to {c['milestone']}: unknown milestone or no reason")
            continue
        for rid in c["requirements"]:
            r = reqs.get(rid)
            if r is None or r["status"] != "ACTIVE":
                errors.append(f"delivery: carried {rid} is not an active requirement")
            elif rid in once:
                errors.append(f"delivery: {rid} carried twice")
            elif order[c["milestone"]] <= order.get(seen.get(r["feature"], ""), 0):
                errors.append(f"delivery: {rid} carried to {c['milestone']}, not a later milestone")
            elif r["acceptance_status"].startswith("OWNER ACCEPTED"):
                errors.append(f"delivery: {rid} is accepted; nothing to carry")
            once.add(rid)
    for c, cap in caps.items():
        if cap["release"] in PLAN_RELEASES and c not in seen:
            errors.append(f"delivery: Release 1.0 {c} has no milestone")
    out = json.loads(OUT.read_text(encoding="utf-8"))
    mapped = {w for m in out["milestones"] for w in m["work_packages"]}
    for w in sorted(in_plan - mapped):
        errors.append(f"delivery: Release 1.0 {w} has no milestone")
    for r in out["requirements"]:
        if (
            r["milestone"] == "DEFERRED"
            and r["state"] != "DEFERRED"
            and caps[r["feature"]]["release"] in PLAN_RELEASES
        ):
            errors.append(f"delivery: {r['id']} is Release 1.0 but has no milestone")
