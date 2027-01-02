"""Who has an Asset while it is away, for how long, and how it came back (DL-49, DL-336; WP-50).

Part of the Asset's record in ``htbw.household``; each is one Custody Period:

.. code-block:: text

    {"custody": {"<id>": {
        "holder": "<who has it>", "purpose", "location", "insured_by", "agreement", "condition",
        "notes": "<text>", "begin": "<date>", "expected": "<date>" | null,
        "opened": {"at", "actor"},
        "closed": {"end": "<date>", "outcome": "returned" | "lost" | "stolen" | "kept",
                   "condition", "notes", "at", "actor"} | null}}}

- **It starts with a check-out and ends only with a check-in** that a person recorded. A tracker
  that sees the Asset at home is not a check-in.
- **It says who answers for the Asset, never where it is** (DL-49). No period doesn't mean that the
  Asset is here; a period doesn't change whose it is, where it belongs or what it is worth.
- **Late is not a state.** A day that passes changes nothing that is recorded.
- **Lost and stolen are how a period ended**, said by a person. Who had it last stays.

This module is pure.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from .asset_worth import INVALID, WorthError, day, text

RETURNED = "returned"
OUTCOMES = (RETURNED, "lost", "stolen", "kept")
HOLDER_MAX = 120
PERIODS_MAX = 200
TEXTS = ("purpose", "location", "insured_by", "agreement", "condition", "notes")
_CLOSING = ("condition", "notes")
_PERIOD = {"holder", "begin", "expected", "opened", "closed"}
_CLOSED = {"end", "outcome", "at", "actor"}


@dataclass(frozen=True, slots=True)
class Away:
    """An Asset that is checked out now."""

    since: date
    expected: date | None


def _day_valid(raw: Any) -> bool:
    try:
        return bool(day(raw) == raw)
    except WorthError:
        return False


def _closed_valid(raw: Any) -> bool:
    return raw is None or (
        isinstance(raw, dict)
        and set(raw) >= _CLOSED
        and set(raw) <= {*_CLOSED, *_CLOSING}
        and all(isinstance(one, str) for one in raw.values())
        and _day_valid(raw["end"])
        and raw["outcome"] in OUTCOMES
    )


def _valid(raw: Any) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) >= _PERIOD
        and set(raw) <= {*_PERIOD, *TEXTS}
        and isinstance(raw["holder"], str)
        and bool(raw["holder"])
        and all(isinstance(raw.get(key, ""), str) for key in TEXTS)
        and _day_valid(raw["begin"])
        and (raw["expected"] is None or _day_valid(raw["expected"]))
        and isinstance(raw["opened"], dict)
        and set(raw["opened"]) == {"at", "actor"}
        and _closed_valid(raw["closed"])
    )


def custody_valid(raw: Any) -> bool:
    """Whether an Asset's stored Custody Periods are well formed; at most one is open."""
    return (
        isinstance(raw, dict)
        and all(isinstance(key, str) and key and _valid(one) for key, one in raw.items())
        and sum(one["closed"] is None for one in raw.values()) <= 1
    )


def _open(custody: Mapping[str, Any]) -> str | None:
    return next((key for key, one in custody.items() if one["closed"] is None), None)


def away(custody: Mapping[str, Any]) -> Away | None:
    """Since when it is checked out, and until when; None while it isn't."""
    if (key := _open(custody)) is None:
        return None
    one = custody[key]
    expected = date.fromisoformat(one["expected"]) if one["expected"] else None
    return Away(date.fromisoformat(one["begin"]), expected)


def _happened(raw: Any, today: date) -> str:
    when = day(text(raw))
    # Somebody can only say what happened. A day is allowed for time zones.
    if date.fromisoformat(when) > today + timedelta(days=1):
        raise WorthError("future")
    return when


def checked_out(
    custody: Mapping[str, Any], raw: Any, *, today: date, actor: str, at: str
) -> dict[str, Any]:
    """Checked out to somebody, or what is said about a period with that ``id`` changed."""
    allowed = {"id", "holder", "begin", "expected", *TEXTS}
    if not isinstance(raw, Mapping) or not set(raw) <= allowed:
        raise WorthError(INVALID)
    held: Mapping[str, Any] | None = None
    if period_id := raw.get("id"):
        held = custody.get(period_id) if isinstance(period_id, str) else None
        if held is None:
            raise WorthError(INVALID)
    elif _open(custody) is not None or len(custody) >= PERIODS_MAX:
        raise WorthError(INVALID)
    holder = " ".join(text(raw.get("holder"), HOLDER_MAX).split())
    if not holder:
        raise WorthError(INVALID)
    begin = _happened(raw.get("begin"), today)
    expected = day(text(raw.get("expected"))) if text(raw.get("expected")) else None
    if expected is not None and expected < begin:
        raise WorthError("order")
    closed = held["closed"] if held else None
    if closed is not None and closed["end"] < begin:
        raise WorthError("order")
    return {
        **custody,
        period_id or uuid.uuid4().hex: {
            "holder": holder,
            **{key: value for key in TEXTS if (value := text(raw.get(key)))},
            "begin": begin,
            "expected": expected,
            "opened": held["opened"] if held else {"at": at, "actor": actor},
            "closed": closed,
        },
    }


def checked_in(
    custody: Mapping[str, Any], raw: Any, *, today: date, actor: str, at: str
) -> dict[str, Any]:
    """The open period ended: it came back, or what happened instead."""
    period_id = _open(custody)
    allowed = {"end", "outcome", *_CLOSING}
    if period_id is None or not isinstance(raw, Mapping) or not set(raw) <= allowed:
        raise WorthError(INVALID)
    outcome = raw.get("outcome") or RETURNED
    if outcome not in OUTCOMES:
        raise WorthError(INVALID)
    period = custody[period_id]
    end = _happened(raw.get("end"), today)
    if end < period["begin"]:
        raise WorthError("order")
    closed = {
        "end": end,
        "outcome": outcome,
        **{key: value for key in _CLOSING if (value := text(raw.get(key)))},
        "at": at,
        "actor": actor,
    }
    return {**custody, period_id: {**period, "closed": closed}}


def custody_dropped(custody: Mapping[str, Any], period_id: Any) -> dict[str, Any]:
    """Without one period that was a mistake."""
    if not isinstance(period_id, str) or period_id not in custody:
        raise WorthError(INVALID)
    return {key: one for key, one in custody.items() if key != period_id}


def custody_view(custody: Mapping[str, Any], today: date, *, full: bool) -> dict[str, Any]:
    """What its page shows. Who has it and the rest are for whoever may change Assets."""
    now = away(custody)
    view: dict[str, Any] = {
        "away": None
        if now is None
        else {
            "since": now.since.isoformat(),
            "expected": now.expected.isoformat() if now.expected else None,
            "late": now.expected is not None and now.expected < today,
        }
    }
    if full:
        periods = [
            {
                "id": key,
                **{name: one[name] for name in one if name not in ("opened", "closed")},
                "closed": {k: v for k, v in one["closed"].items() if k not in ("at", "actor")}
                if one["closed"]
                else None,
            }
            for key, one in reversed(list(custody.items()))
        ]
        view["periods"] = sorted(
            periods, key=lambda p: (p["closed"] is None, p["begin"]), reverse=True
        )
    return view


def custody_texts(custody: Mapping[str, Any]) -> dict[str, str | None]:
    """The periods by holder and first day, as the history compares them."""
    result: dict[str, str | None] = {}
    for one in custody.values():
        closed = one["closed"] or {}
        back = f"back by {one['expected']}" if one["expected"] else None
        ended = f"{closed['outcome']} on {closed['end']}" if closed else "checked out"
        key = f"{one['holder']}|{one['begin']}"
        parts = (ended, back, *(one.get(k) for k in TEXTS), *(closed.get(k) for k in _CLOSING))
        said = ", ".join(filter(None, parts))
        result[key] = "; ".join(filter(None, (result.get(key), said)))
    return result
