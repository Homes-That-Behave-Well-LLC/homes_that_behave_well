"""The Area modal's bounded icon catalog matches its curated list (Issue #226, DL-173).

``scripts/mdi_icons/build_area_icons.py`` writes ``area-icons.js`` from
``scripts/mdi_icons/area-icons.json``. These checks need no network: they fail when the
generated module drifts from the list (an icon added, removed or renamed without
regenerating), when the pinned source is not recorded, or when the catalog stops being
bounded.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIST = ROOT / "scripts" / "mdi_icons" / "area-icons.json"
MODULE = ROOT / "custom_components" / "htbw" / "frontend" / "area-icons.js"
ENTRY_RE = re.compile(r'name: "([a-z0-9-]+)", keywords: ("(?:[^"\\]|\\.)*"), path: "([^"]+)"')
MAX_ICONS = 400


def _entries() -> list[tuple[str, str, str]]:
    return [
        (name, json.loads(words), path)
        for name, words, path in ENTRY_RE.findall(MODULE.read_text(encoding="utf-8"))
    ]


def test_module_matches_the_curated_list() -> None:
    data = json.loads(LIST.read_text(encoding="utf-8"))
    entries = _entries()
    assert [name for name, _, _ in entries] == list(data["icons"])
    for name, words, path in entries:
        assert words == " ".join(data["icons"][name]), name
        assert re.fullmatch(r"[MmLlHhVvCcSsQqTtAaZz0-9 .,\-eE]+", path), name


def test_pinned_source_is_recorded_and_credited() -> None:
    source = json.loads(LIST.read_text(encoding="utf-8"))["source"]
    text = MODULE.read_text(encoding="utf-8")
    assert re.fullmatch(r"[0-9a-f]{40}", source["commit"])
    assert source["commit"] in text
    assert f'AREA_ICON_SOURCE = "{source["version"]}"' in text
    assert "area-icons.js" in (ROOT / "NOTICE").read_text(encoding="utf-8")


def test_catalog_is_bounded_and_unique() -> None:
    names = [name for name, _, _ in _entries()]
    assert 0 < len(names) <= MAX_ICONS
    assert len(set(names)) == len(names)
