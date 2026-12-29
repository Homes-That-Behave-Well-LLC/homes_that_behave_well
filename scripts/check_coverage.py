"""Fail unless every BehavesWell module is more than 95 % covered (Home Assistant's Silver rule).

Usage: python scripts/check_coverage.py <coverage.json>
https://contributors.home-assistant.io/core/quality-scale/test-coverage/

BELOW lists the modules that did not meet the rule when it was first enforced (DL-253), with the
percentage each must keep. An entry is only ever raised or removed; no module may be added.
"""

import json
import sys
from pathlib import Path

REQUIRED = 95.0
PACKAGE = Path("custom_components/htbw")
BELOW = {
    "commissioning.py": 93,
    "conversation_agents.py": 87,
    "delegated_access.py": 93,
    "extensions.py": 94,
    "external_storage.py": 88,
    "household_roles.py": 91,
    "interaction.py": 92,
    "inventory.py": 93,
    "person_lifecycle.py": 85,
    "person_reset.py": 89,
    "person_setup.py": 88,
    "posture_control.py": 89,
    "recovery.py": 86,
    "repairs.py": 86,
    "role_settings.py": 85,
    "room_postures.py": 92,
    "storage.py": 93,
    "vocabulary.py": 93,
    "websocket.py": 83,
}


def main(report: str) -> int:
    """Report every module that fails its limit, and every module still below the rule."""
    data = json.loads(Path(report).read_text(encoding="utf-8"))
    files = {Path(name).as_posix(): entry for name, entry in data["files"].items()}
    modules = {path.relative_to(PACKAGE).as_posix() for path in PACKAGE.rglob("*.py")}
    failures = [f"{name}: listed in BELOW but does not exist" for name in BELOW.keys() - modules]
    for name in sorted(modules):
        entry = files.get((PACKAGE / name).as_posix())
        if entry is None:
            failures.append(f"{name}: not measured")
            continue
        covered = entry["summary"]["percent_covered"]
        if name in BELOW and covered > REQUIRED:
            failures.append(f"{name}: {covered:.1f} % now meets the rule; remove it from BELOW")
        elif covered < BELOW[name] if name in BELOW else covered <= REQUIRED:
            missing = ", ".join(str(line) for line in entry["missing_lines"])
            failures.append(f"{name}: {covered:.1f} % (lines {missing})")
    total = data["totals"]["percent_covered"]
    print(f"coverage: {total:.1f} % overall; {len(BELOW)} module(s) still at or below {REQUIRED} %")
    for failure in failures:
        print(f"ERROR coverage {failure}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
