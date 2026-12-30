"""BehavesWell visual canon conformance (Issue #202).

`scripts/visual_canon/build_visual_canon.py` is the single construction record for
the canonical SVG masters in `docs/visual-canon/`. These checks fail when a committed
SVG drifts from the construction, when a stray or missing file breaks the inventory,
when a derived PNG does not match the size its name declares, or when the Interlock
loses its exact mating. They need only the standard library: the PNG exports and the
wordmark outlines are regenerated on Windows with `--render`, never here.
"""

from __future__ import annotations

import re
import struct
import sys
import xml.dom.minidom
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
CANON = ROOT / "docs" / "visual-canon"
BUILDER_DIR = ROOT / "scripts" / "visual_canon"
FONT_SUFFIXES = {".ttf", ".otf", ".woff", ".woff2", ".ttc", ".eot"}
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".mypy_cache", ".ruff_cache"}


@pytest.fixture(scope="module")
def builder() -> ModuleType:
    sys.path.insert(0, str(BUILDER_DIR))
    try:
        import build_visual_canon
    finally:
        sys.path.remove(str(BUILDER_DIR))
    return build_visual_canon


def _expected_svgs(builder: ModuleType) -> dict[str, str]:
    files: dict[str, str] = builder.masters()
    derived, _stacks = builder.derived_svgs()
    files.update(derived)
    return files


def test_committed_svgs_match_the_construction(builder: ModuleType) -> None:
    for rel, text in _expected_svgs(builder).items():
        # Line endings may follow the checkout's core.autocrlf; content may not drift.
        committed = (CANON / rel).read_text(encoding="utf-8").replace("\r\n", "\n")
        assert committed == text, f"{rel} drifted from build_visual_canon.py"


def test_frontend_icons_module_matches_the_canon(builder: ModuleType) -> None:
    # The panel's icons are generated from the SVG masters, never hand-copied (#226).
    committed = builder.FRONTEND_ICONS.read_text(encoding="utf-8").replace("\r\n", "\n")
    assert committed == builder.frontend_icons_module(), (
        "frontend/icons.js drifted from the canon; run scripts/visual_canon/build_visual_canon.py"
    )


def test_svg_inventory_is_exact(builder: ModuleType) -> None:
    expected = set(_expected_svgs(builder)) | {f"wordmark/{k}.svg" for k in builder.WORDMARKS}
    actual = {p.relative_to(CANON).as_posix() for p in CANON.rglob("*.svg")}
    assert actual == expected


def test_every_canon_svg_is_self_contained_and_accessible() -> None:
    files = sorted(CANON.rglob("*.svg"))
    assert files
    for path in files:
        text = path.read_text(encoding="utf-8")
        root = xml.dom.minidom.parseString(text).documentElement
        assert root.getAttribute("viewBox"), path.name
        assert root.getAttribute("role") == "img", path.name
        assert root.getElementsByTagName("title"), path.name
        assert "<text" not in text, f"{path.name} depends on a font"
        assert not re.search(r'(href|src)="(?!#)', text), f"{path.name} has an external reference"


def test_wordmarks_are_outlined_paths() -> None:
    for name in ("behaveswell", "behaveswell-core"):
        text = (CANON / "wordmark" / f"{name}.svg").read_text(encoding="utf-8")
        assert "<path" in text and "currentColor" in text


def test_core_icon_is_the_wordmarks_own_letters(builder: ModuleType) -> None:
    # DL-274: the approved letters, stacked. No symbol, and never a BW monogram (#202).
    wordmark = (CANON / "wordmark" / "behaveswell.svg").read_text(encoding="utf-8")
    icon = (CANON / "products" / "behaveswell-core-icon.svg").read_text(encoding="utf-8")
    letters = re.findall(r'<path d="[^"]+"/>', wordmark)
    assert re.findall(r'<path d="[^"]+"/>', icon) == letters and len(letters) == 11
    light, dark = (builder.core_icon_on_tile(icon, theme) for theme in ("light", "dark"))
    assert "currentColor" not in light + dark and 'fill="none"' not in light + dark
    assert light != dark


def test_png_exports_match_their_declared_size(builder: ModuleType) -> None:
    pngs = sorted((CANON / "png").rglob("*.png"))
    assert pngs
    for path in pngs:
        width, height = struct.unpack(">II", path.read_bytes()[16:24])
        square = re.search(r"-(\d+)\.png$", path.name)
        tall = re.search(r"-h(\d+)\.png$", path.name)
        if tall:
            assert height == int(tall.group(1)) and width > height, path.name
        else:
            assert square and (width, height) == (int(square.group(1)),) * 2, path.name
            assert int(square.group(1)) in builder.SIZES, path.name


def test_interlock_mates_exactly(builder: ModuleType) -> None:
    _derived, stacks = builder.derived_svgs()
    report = "\n".join(builder.validate_interlock(stacks))
    assert "overlap=0, gap=0" in report
    assert "collisions=0" in report
    assert "(upper bottom edge == lower top edge): True" in report
    assert "free of undercut: True" in report
    assert "identical to the Round 1 profile: True" in report
    assert "every boundary identical: True" in report


def test_no_font_files_are_committed() -> None:
    def walk(folder: Path) -> list[Path]:
        found = []
        for child in folder.iterdir():
            if child.is_dir():
                if child.name not in SKIP_DIRS:
                    found += walk(child)
            elif child.suffix.lower() in FONT_SUFFIXES:
                found.append(child)
        return found

    assert walk(ROOT) == []
