"""What Assist needs to know about a Person, kept in ``htbw.trust`` (WP-60; DL-285, DL-287).

.. code-block:: text

    {"assist": {"<person_id>": {
        "pin": {"hash": "<bcrypt>", "at", "actor"} | None,
        "names": {"<tracker registry id>": "<what they call it>"}}}}

- **The PIN** says who is at a shared screen. Only its hash is kept, made the way Home
  Assistant keeps a password, so nobody can read one, administrators included.
- **A name** is what the Person calls one of their trackers, so "where is my watch" means it.

Pure functions over Store content: no I/O, and nothing here decides who may change it.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from typing import Any

SECTION_ASSIST = "assist"


@dataclass(frozen=True, slots=True)
class AssistRecord:
    """One Person's PIN hash, if they have one, and what they call their trackers."""

    pin: str | None = None
    names: Mapping[str, str] = field(default_factory=dict)


def _texts(raw: Any) -> bool:
    return isinstance(raw, dict) and all(
        isinstance(v, str) and v for pair in raw.items() for v in pair
    )


def assist_records(content: Mapping[str, Any]) -> dict[str, AssistRecord]:
    """Every Person's record; ``ValueError`` if any is malformed (fail closed)."""
    stored = content.get(SECTION_ASSIST, {})
    if not isinstance(stored, dict):
        raise ValueError(f"{SECTION_ASSIST} must be a mapping")
    result: dict[str, AssistRecord] = {}
    for person_id, raw in stored.items():
        if (
            not isinstance(person_id, str)
            or not isinstance(raw, dict)
            or set(raw) != {"pin", "names"}
            or not _texts(raw["names"])
            or not (
                raw["pin"] is None
                or (_texts(raw["pin"]) and set(raw["pin"]) == {"hash", "at", "actor"})
            )
        ):
            raise ValueError("Malformed Assist record")
        result[person_id] = AssistRecord(raw["pin"]["hash"] if raw["pin"] else None, raw["names"])
    return result


def _record(content: dict[str, Any], person_id: str) -> dict[str, Any]:
    record: dict[str, Any] = content.setdefault(SECTION_ASSIST, {}).setdefault(
        person_id, {"pin": None, "names": {}}
    )
    return record


def _tidy(content: dict[str, Any], person_id: str) -> None:
    held = content.get(SECTION_ASSIST, {}).get(person_id)
    if held is not None and held["pin"] is None and not held["names"]:
        del content[SECTION_ASSIST][person_id]


def set_pin(
    content: dict[str, Any], person_id: str, hashed: str | None, *, actor: str, at: str
) -> None:
    """Keep the hash of a Person's PIN; None removes it."""
    _record(content, person_id)["pin"] = (
        None if hashed is None else {"hash": hashed, "at": at, "actor": actor}
    )
    _tidy(content, person_id)


def set_name(content: dict[str, Any], person_id: str, tracker: str, name: str | None) -> None:
    """Keep what a Person calls a tracker; None goes back to Home Assistant's name."""
    names = _record(content, person_id)["names"]
    names.pop(tracker, None)
    if name:
        names[tracker] = name
    _tidy(content, person_id)


def forget_people(content: dict[str, Any], people: Collection[str]) -> None:
    """Remove everything held for these People."""
    for person_id in people:
        content.get(SECTION_ASSIST, {}).pop(person_id, None)


def forget_pins(content: dict[str, Any]) -> None:
    """Remove every PIN: a restored backup may hold one that was changed or removed since."""
    for person_id in list(content.get(SECTION_ASSIST, {})):
        content[SECTION_ASSIST][person_id]["pin"] = None
        _tidy(content, person_id)
