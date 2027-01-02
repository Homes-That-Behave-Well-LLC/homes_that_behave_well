"""What an Asset should be measured for where nothing measures it, taken under advisement (DL-342).

A care profile's research may recommend a measure that the Asset's place has no sensor for, or
one BehavesWell doesn't know. A limit would only leave the Asset's status unknown, so the
recommendation is kept as advice instead: what it is, the range, why, and its source. It is part of
the Asset's record in ``htbw.household``:

.. code-block:: text

    {"advice": {"<reading>" | "leak" | "other:<name>": {
        "name": "<what to measure>" | null, "limit": <a limit, asset_limits.py> | null,
        "range": "<in words>" | null, "text": "<why>", "source": "<web address>" | null,
        "at": "<iso>", "declined": false}}}

- **A person kept it.** Nothing is recorded because an AI said so.
- **It decides nothing.** No status follows from it, and the page says what isn't measured.
- **The home sees it as one list**, each measure with the Assets it would help
  (``asset_measures.py``). A measure leaves that list where the place has a source for it, or once
  the household says it isn't for them; the advice itself stays on the Asset.

This module is pure.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any

from .asset_limits import (
    NOT_APPLICABLE,
    PURPOSES,
    WATER,
    danger_outside,
    limit_text,
    limit_valid,
    ordered,
)
from .asset_profile import TEXT_MAX, web_address

OTHER = "other:"
NAME_MAX = 60
RANGE_MAX = 100
ADVICE_MAX = 30
_KNOWN = (*PURPOSES, WATER)
_FIELDS = {"name", "limit", "range", "text", "source", "at", "declined"}
_ASKED = {"purpose", "name", "limit", "range", "text", "source"}
# Recommended by name, but a place may have a source for it that isn't compared with a range.
_BY_NAME = {"vibration": "vibration"}


def _words(raw: Any, most: int) -> bool:
    return isinstance(raw, str) and raw == " ".join(raw.split()) and 0 < len(raw) <= most


def other_key(name: str) -> str:
    """One key however its name was written."""
    return f"{OTHER}{name.casefold()}"


def _valid(key: Any, raw: Any) -> bool:
    if not isinstance(raw, dict) or set(raw) != _FIELDS:
        return False
    limit, known = raw["limit"], key in PURPOSES
    return (
        (raw["name"] is None if key in _KNOWN else _words(raw["name"], NAME_MAX))
        and (key in _KNOWN or key == other_key(raw["name"]))
        and (
            limit_valid(limit)
            and limit != NOT_APPLICABLE
            and ordered(limit)
            and danger_outside(limit)
            if known
            else limit is None
        )
        and (raw["range"] is None or (key not in _KNOWN and _words(raw["range"], RANGE_MAX)))
        and _words(raw["text"], TEXT_MAX)
        and (raw["source"] is None or web_address(raw["source"]) == raw["source"])
        and isinstance(raw["at"], str)
        and bool(raw["at"])
        and isinstance(raw["declined"], bool)
    )


def advice_valid(raw: Any) -> bool:
    """Whether an Asset's stored advice is well formed."""
    return (
        isinstance(raw, dict)
        and len(raw) <= ADVICE_MAX
        and all(_valid(key, one) for key, one in raw.items())
    )


def advice_kept(held: Mapping[str, Any], raw: Any, at: str) -> dict[str, Any]:
    """With one more recommendation, or a newer one in its place; ``ValueError`` if malformed."""
    if not isinstance(raw, Mapping) or not set(raw) <= _ASKED or not isinstance(raw, dict):
        raise ValueError("Malformed advice")
    purpose, name = raw.get("purpose"), raw.get("name")
    key = purpose if purpose is not None else other_key(name) if isinstance(name, str) else None
    one = {
        "name": name,
        "limit": raw.get("limit"),
        "range": raw.get("range") or None,
        "text": raw.get("text"),
        "source": raw.get("source"),
        "at": at,
        "declined": False,
    }
    result = {**held, key: one} if isinstance(key, str) else {}
    if not result or not advice_valid(result):
        raise ValueError("Malformed advice")
    return result


def advice_settled(held: Mapping[str, Any], limits: Mapping[str, Any]) -> dict[str, Any]:
    """Without what became a limit: from then on it is watched."""
    return {key: one for key, one in held.items() if "low" not in (limits.get(key) or {})}


def has(here: Collection[str], key: str) -> bool:
    """Whether what a place measures includes this."""
    return _BY_NAME.get(key.removeprefix(OTHER), key) in here


def advice_view(held: Mapping[str, Any], here: Collection[str]) -> list[dict[str, Any]]:
    """An Asset's advice for its page, by what to measure; ``here`` is what its place measures."""
    return [{"key": key, **one, "here": has(here, key)} for key, one in sorted(held.items())]


def advice_texts(held: Mapping[str, Any]) -> dict[str, str | None]:
    """The advice as its history keeps it."""
    return {
        key: "; ".join(
            filter(
                None,
                (
                    limit_text(one["limit"]) or one["range"],
                    one["text"],
                    "declined" if one["declined"] else None,
                ),
            )
        )
        for key, one in held.items()
    }
