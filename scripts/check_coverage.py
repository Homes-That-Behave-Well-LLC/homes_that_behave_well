"""Fail unless every BehavesWell module is more than 95 % covered (Home Assistant's Silver rule).

Usage: python scripts/check_coverage.py <coverage.json>
https://contributors.home-assistant.io/core/quality-scale/test-coverage/
There are no exceptions (DL-253): a module that falls to the limit needs tests, not a lower limit.
"""

import json
import sys
from pathlib import Path

REQUIRED = 95.0
PACKAGE = Path("custom_components/htbw")


def main(report: str) -> int:
    """Report every module that fails the rule."""
    data = json.loads(Path(report).read_text(encoding="utf-8"))
    files = {Path(name).as_posix(): entry for name, entry in data["files"].items()}
    modules = {path.relative_to(PACKAGE).as_posix() for path in PACKAGE.rglob("*.py")}
    failures = []
    for name in sorted(modules):
        entry = files.get((PACKAGE / name).as_posix())
        if entry is None:
            failures.append(f"{name}: not measured")
            continue
        covered = entry["summary"]["percent_covered"]
        if covered <= REQUIRED:
            missing = ", ".join(str(line) for line in entry["missing_lines"])
            failures.append(f"{name}: {covered:.1f} % (lines {missing})")
    total = data["totals"]["percent_covered"]
    print(f"coverage: {total:.1f} % overall; every module must be above {REQUIRED} %")
    for failure in failures:
        print(f"ERROR coverage {failure}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
