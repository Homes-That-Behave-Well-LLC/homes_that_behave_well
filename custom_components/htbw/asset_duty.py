"""The care an Asset needs again and again, and each time it was given (DL-334; WP-50, WP-53).

Part of the Asset's record in ``htbw.household``:

.. code-block:: text

    {"duties": {"<id>": {
        "name": "<what is done>", "every": {"count": 1, "unit": "years"} | null,
        "first": "<date>" | null, "who": "<text>", "notes": "<text>",
        "done": {"<id>": {
            "date": "<date>", "kind": "attested" | "waived", "by", "condition", "cost",
            "currency", "notes": "<text>", "recorded": {"at", "actor"}}}}}}

- **The next time counts from when it was last done** (DL-116), not from when it was due. Skipping
  one time moves on from the day it was due, and never says that care was given.
- **Nothing known is not "fine".** Without a first date and without a time it was done, nobody
  knows when it is due, and that is what is said (DL-48).
- **A person says that it was done.** A reminder that was dismissed or a day that passed doesn't.
- **Who does it is a text**, such as a tuner's name. Who in the home is responsible are the
  Asset's caretakers.

This module is pure.
"""

from __future__ import annotations

import calendar
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum
from typing import Any

from .asset_worth import CURRENCY, INVALID, WorthError, amount, day, money, text

UNITS = ("days", "weeks", "months", "years")
COUNT_MAX = 999
DONE, SKIPPED = KINDS = ("attested", "waived")
NAME_MAX = 120
DUTIES_MAX = 50
# How long before the day somebody is told it is coming, at most.
_AHEAD = 14
_DUTY = {"name", "every", "first", "who", "notes", "done"}
_VISIT = {"date", "kind", "recorded"}
_VISIT_TEXTS = ("by", "condition", "cost", "notes")


class Condition(StrEnum):
    """How one duty stands today (DL-48)."""

    MET = "met"
    DUE = "due"
    OVERDUE = "overdue"
    UNKNOWN = "unknown"
    FINISHED = "finished"


@dataclass(frozen=True, slots=True)
class Duty:
    """One duty as it stands today."""

    duty_id: str
    name: str
    condition: Condition
    due: date | None
    last: date | None


def _every(raw: Any) -> bool:
    if raw is None:
        return True
    if not isinstance(raw, dict) or set(raw) != {"count", "unit"}:
        return False
    count, unit = raw["count"], raw["unit"]
    if not isinstance(count, int) or isinstance(count, bool):
        return False
    return 0 < count <= COUNT_MAX and unit in UNITS


def _day(raw: Any) -> bool:
    try:
        return bool(day(raw) == raw)
    except WorthError:
        return False


def _visit(raw: Any) -> bool:
    if (
        not isinstance(raw, dict)
        or not set(raw) >= _VISIT
        or not set(raw) <= {*_VISIT, *_VISIT_TEXTS, CURRENCY}
        or not _day(raw["date"])
        or raw["kind"] not in KINDS
        or not isinstance(raw["recorded"], dict)
        or set(raw["recorded"]) != {"at", "actor"}
        or not all(isinstance(raw.get(key, ""), str) for key in (*_VISIT_TEXTS, CURRENCY))
    ):
        return False
    try:
        return "cost" not in raw or (amount(raw["cost"]) == raw["cost"] and CURRENCY in raw)
    except WorthError:
        return False


def duties_valid(raw: Any) -> bool:
    """Whether an Asset's stored duties are well formed."""
    return isinstance(raw, dict) and all(
        isinstance(key, str)
        and key
        and isinstance(one, dict)
        and set(one) == _DUTY
        and isinstance(one["name"], str)
        and one["name"]
        and _every(one["every"])
        and (one["first"] is None or _day(one["first"]))
        and isinstance(one["who"], str)
        and isinstance(one["notes"], str)
        and isinstance(one["done"], dict)
        and all(isinstance(k, str) and k and _visit(v) for k, v in one["done"].items())
        for key, one in raw.items()
    )


def later(start: date, every: Mapping[str, Any]) -> date:
    """That long after a day; a month without that day ends on its last one."""
    count, unit = every["count"], every["unit"]
    try:
        if unit in ("days", "weeks"):
            return start + timedelta(days=count * (7 if unit == "weeks" else 1))
        months = start.month - 1 + count * (12 if unit == "years" else 1)
        year, month = start.year + months // 12, months % 12 + 1
        return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))
    except OverflowError, ValueError:
        return date.max


def stands(duty_id: str, duty: Mapping[str, Any], today: date) -> Duty:
    """When it is due next, and how that stands today."""
    every = duty["every"]
    days = sorted(date.fromisoformat(one["date"]) for one in duty["done"].values())
    given = [
        date.fromisoformat(one["date"]) for one in duty["done"].values() if one["kind"] == DONE
    ]
    last = max(given, default=None)
    first = date.fromisoformat(duty["first"]) if duty["first"] else None
    if days and every is None:
        return Duty(duty_id, duty["name"], Condition.FINISHED, None, last)
    due = later(days[-1], every) if days else first
    if due is None:
        return Duty(duty_id, duty["name"], Condition.UNKNOWN, None, last)
    span = (later(due, every) - due).days if every and due < date.max else _AHEAD * 4
    if today > due:
        condition = Condition.OVERDUE
    elif (due - today).days <= min(_AHEAD, span // 4):
        condition = Condition.DUE
    else:
        condition = Condition.MET
    return Duty(duty_id, duty["name"], condition, due, last)


def _held(duties: Mapping[str, Any], duty_id: Any) -> dict[str, Any]:
    if not isinstance(duty_id, str) or duty_id not in duties:
        raise WorthError(INVALID)
    return dict(duties[duty_id])


def duty_saved(duties: Mapping[str, Any], raw: Any) -> dict[str, Any]:
    """One duty added, or the one with that ``id`` changed; what was done stays."""
    allowed = {"id", "name", "count", "unit", "first", "who", "notes"}
    if not isinstance(raw, Mapping) or not set(raw) <= allowed:
        raise WorthError(INVALID)
    duty_id = raw.get("id") or uuid.uuid4().hex
    held = _held(duties, duty_id) if raw.get("id") else {"done": {}}
    name = " ".join(text(raw.get("name"), NAME_MAX).split())
    count = text(raw.get("count"), 4)
    every = {"count": int(count), "unit": raw.get("unit")} if count.isdecimal() else None
    if not name or (count and every is None) or not _every(every) or len(duties) >= DUTIES_MAX:
        raise WorthError(INVALID)
    first = text(raw.get("first"))
    return {
        **duties,
        duty_id: {
            "name": name,
            "every": every,
            "first": day(first) if first else None,
            "who": text(raw.get("who")),
            "notes": text(raw.get("notes")),
            "done": held["done"],
        },
    }


def duty_dropped(duties: Mapping[str, Any], duty_id: Any) -> dict[str, Any]:
    """Without one duty and what was recorded for it."""
    _held(duties, duty_id)
    return {key: one for key, one in duties.items() if key != duty_id}


def visit_added(
    duties: Mapping[str, Any], raw: Any, *, currency: str, today: date, actor: str, at: str
) -> dict[str, Any]:
    """One time it was done, or skipped; a skipped time has the day it was due.

    Without a ``duty``, the ``name``, ``count`` and ``unit`` of care that wasn't planned yet are
    given: it is planned with its first visit, and whoever did it is who does it (DL-337).
    """
    allowed = {"duty", "date", "skip", *_VISIT_TEXTS}
    new = {"name", "count", "unit"}
    if not isinstance(raw, Mapping) or not set(raw) <= allowed | new:
        raise WorthError(INVALID)
    duty_id = raw.get("duty")
    if duty_id is None:
        planned = {key: raw[key] for key in new & set(raw)}
        held = set(duties)
        duties = duty_saved(duties, {**planned, "who": raw.get("by")})
        (duty_id,) = set(duties) - held
    elif not new.isdisjoint(raw):
        raise WorthError(INVALID)
    duty = _held(duties, duty_id)
    recorded = {"at": at, "actor": actor}
    if raw.get("skip") is True:
        due = stands(duty_id, duty, today).due
        if due is None:
            raise WorthError(INVALID)
        visit: dict[str, Any] = {"date": due.isoformat(), "kind": SKIPPED, "recorded": recorded}
    else:
        when = day(text(raw.get("date")))
        # Somebody can only say what happened, not what will. A day is allowed for time zones.
        if date.fromisoformat(when) > today + timedelta(days=1):
            raise WorthError("future")
        visit = {"date": when, "kind": DONE, "recorded": recorded}
        visit |= {key: value for key in _VISIT_TEXTS if (value := text(raw.get(key)))}
        if "cost" in visit:
            visit |= {"cost": amount(visit["cost"]), CURRENCY: currency}
    return {**duties, duty_id: {**duty, "done": {**duty["done"], uuid.uuid4().hex: visit}}}


def visit_dropped(duties: Mapping[str, Any], raw: Any) -> dict[str, Any]:
    """Without one record that was a mistake; ``raw`` is "<duty>/<record>"."""
    duty_id, _, visit_id = raw.partition("/") if isinstance(raw, str) else ("", "", "")
    duty = _held(duties, duty_id)
    if visit_id not in duty["done"]:
        raise WorthError(INVALID)
    done = {key: one for key, one in duty["done"].items() if key != visit_id}
    return {**duties, duty_id: {**duty, "done": done}}


def standing(duties: Mapping[str, Any], today: date) -> list[Duty]:
    """Every duty as it stands, the soonest first; those without a day last."""
    return sorted(
        (stands(key, one, today) for key, one in duties.items()),
        key=lambda d: (d.due or date.max, d.name.casefold()),
    )


def duties_view(duties: Mapping[str, Any], today: date, *, full: bool) -> list[dict[str, Any]]:
    """What its page shows. Who did it, what it cost and notes are for who may change it."""
    shown = []
    for one in standing(duties, today):
        duty = duties[one.duty_id]
        row = {
            "id": one.duty_id,
            "name": one.name,
            "every": duty["every"],
            "condition": one.condition.value,
            "due": one.due.isoformat() if one.due else None,
            "last": one.last.isoformat() if one.last else None,
        }
        if full:
            done = [
                {"id": key, **{k: v for k, v in visit.items() if k != "recorded"}}
                for key, visit in duty["done"].items()
            ]
            row |= {
                "first": duty["first"],
                "who": duty["who"],
                "notes": duty["notes"],
                "done": sorted(reversed(done), key=lambda v: str(v["date"]), reverse=True),
            }
        shown.append(row)
    return shown


def duty_texts(duties: Mapping[str, Any]) -> dict[str, str | None]:
    """The duties by name, as the history compares them."""
    result: dict[str, str | None] = {}
    for one in duties.values():
        every = one["every"]
        parts = (
            f"every {every['count']} {every['unit']}" if every else "once",
            one["first"],
            one["who"],
            one["notes"],
        )
        result[one["name"]] = ", ".join(filter(None, parts))
    return result


_KIND_TEXTS = {DONE: "Done", SKIPPED: "Skipped"}


def visit_texts(duties: Mapping[str, Any]) -> dict[str, str | None]:
    """What was done, by duty and day, as the history compares it."""
    result: dict[str, str | None] = {}
    for one in duties.values():
        for visit in one["done"].values():
            key = f"{one['name']}|{visit['date']}"
            parts = (visit.get("by"), visit.get("condition"), money(visit, "cost"))
            said = ", ".join(filter(None, (_KIND_TEXTS[visit["kind"]], *parts)))
            result[key] = "; ".join(filter(None, (result.get(key), said)))
    return result
