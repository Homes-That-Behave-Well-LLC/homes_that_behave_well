"""An Asset's care profile: what doing well means for it, and why each condition matters (DL-332).

A piano, a book collection and a painting are harmed by different things. The profile says so for
one Asset, in words a person approved. The numbers themselves are its limits
(``asset_limits.py``), which fixed rules watch (``asset_strain.py``): nothing here decides a color.
It is part of the Asset's record in ``htbw.household``:

.. code-block:: text

    {"profile": {
        "says": {"well" | "leak" | "<reading>": {
            "text": "<why>", "source": "<web address>" | null, "by": "ai" | "person"}},
        "reviewed": {"at", "actor"},
        "basis": {"area_id", "facts": {...}, "placement": {...}}}}

- **A person always saved it.** ``by`` says who worded a line: the home's AI, unchanged, or a
  person. A source belongs to the AI's own words, so it goes when a person changes them.
- **The basis is what the review was about.** Once the Asset is moved or its details change, its
  page asks for another look; what was approved stays and is watched until then.

This module is pure.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit

from .asset_limits import PURPOSES, WATER

WELL = "well"
SAYS = frozenset({WELL, WATER, *PURPOSES})
BY_AI, BY_PERSON = BY = ("ai", "person")
TEXT_MAX = 1000
ADDRESS_MAX = 2000
# What a review depends on besides the Area.
FACTS = ("type", "maker", "model", "year", "materials")
STANDS = ("near_window", "faces", "light", "sealed")
MOVED, CHANGED = "moved", "changed"


def web_address(raw: Any) -> str | None:
    """A web address, or None for anything else."""
    if not isinstance(raw, str) or len(raw) > ADDRESS_MAX:
        return None
    try:
        parts = urlsplit(raw.strip())
    except ValueError:
        return None
    return raw.strip() if parts.scheme in ("http", "https") and parts.hostname else None


def line_valid(raw: Any) -> bool:
    """Whether one line of a profile is well formed."""
    return (
        isinstance(raw, dict)
        and set(raw) == {"text", "source", "by"}
        and isinstance(raw["text"], str)
        and 0 < len(raw["text"]) <= TEXT_MAX
        and raw["by"] in BY
        and (
            raw["source"] is None
            or (raw["by"] == BY_AI and web_address(raw["source"]) == raw["source"])
        )
    )


def _texts(raw: Any) -> bool:
    return isinstance(raw, dict) and all(
        isinstance(key, str) and isinstance(value, str) for key, value in raw.items()
    )


def says_valid(raw: Any) -> bool:
    """Whether a profile's lines are well formed."""
    return isinstance(raw, dict) and set(raw) <= SAYS and all(map(line_valid, raw.values()))


def profile_valid(raw: Any) -> bool:
    """Whether a stored profile is well formed; an Asset may have none."""
    return raw is None or (
        isinstance(raw, dict)
        and set(raw) == {"says", "reviewed", "basis"}
        and says_valid(raw["says"])
        and isinstance(reviewed := raw["reviewed"], dict)
        and set(reviewed) == {"at", "actor"}
        and all(isinstance(v, str) and v for v in reviewed.values())
        and isinstance(basis := raw["basis"], dict)
        and set(basis) == {"area_id", "facts", "placement"}
        and (basis["area_id"] is None or isinstance(basis["area_id"], str))
        and _texts(basis["facts"])
        and _texts(basis["placement"])
    )


def basis_of(record: Mapping[str, Any]) -> dict[str, Any]:
    """What a review of this Asset's record depends on."""
    known = {"type": record["type"], **record["details"]}
    placement = record.get("placement", {})
    return {
        "area_id": record["area_id"],
        "facts": {key: known[key] for key in FACTS if key in known},
        "placement": {key: placement[key] for key in STANDS if key in placement},
    }


def since_review(profile: Mapping[str, Any], now: Mapping[str, Any]) -> list[str]:
    """What is different since the review: it stands elsewhere, or something else is known."""
    was = profile["basis"]
    moved = any(was[key] != now[key] for key in ("area_id", "placement"))
    return [*([MOVED] if moved else []), *([CHANGED] if was["facts"] != now["facts"] else [])]
