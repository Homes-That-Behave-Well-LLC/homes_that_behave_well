"""What the household paid for an Asset and what it has been worth (DL-333; WP-50).

Part of the Asset's record in ``htbw.household``:

.. code-block:: text

    {"worth": {
        "about": {"<one of ABOUT>": "<text>", "currency": "<of the price>"},
        "values": {"<id>": {"date", "amount", "currency", "method", "by", "notes"}}}}

- **Only for whoever may change Assets.** It is never said in Assist or by voice, never sent to
  an AI, and never on a Home Assistant device or entity.
- **A value is dated and stays.** A later one doesn't replace it; the newest date is what it is
  worth now. Nothing is worked out from a value, such as how much the Asset matters (DL-75).
- **An amount keeps the currency it was written in**, which was Home Assistant's at that time.

This module is pure.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Mapping
from datetime import date
from decimal import Decimal
from typing import Any

ABOUT = ("date", "price", "from", "policy", "notes")
CURRENCY = "currency"
VALUE = ("date", "amount", "method", "by", "notes")
METHODS = ("appraisal", "insurer", "market", "own", "ai", "other")
TEXT_MAX = 500
_AMOUNT = re.compile(r"\d{1,12}(\.\d{1,3})?")

INVALID, BAD_DATE, BAD_AMOUNT, TOO_LONG = "invalid", "date", "amount", "long"


class WorthError(ValueError):
    """Something written here can't be kept; ``reason`` says what is wrong."""

    def __init__(self, reason: str) -> None:
        """Keep the reason."""
        super().__init__(reason)
        self.reason = reason


def day(raw: Any) -> str:
    """A calendar day as it is stored."""
    try:
        if isinstance(raw, str) and len(raw) == len("2027-01-01"):
            return date.fromisoformat(raw).isoformat()
    except ValueError:
        pass
    raise WorthError(BAD_DATE)


def amount(raw: Any) -> str:
    """An amount of money as it is stored: digits, with a point."""
    if not isinstance(raw, str) or not _AMOUNT.fullmatch(raw.strip()):
        raise WorthError(BAD_AMOUNT)
    return f"{Decimal(raw.strip()):f}"


def text(raw: Any, limit: int = TEXT_MAX) -> str:
    """A text without the space around it; empty for none."""
    if raw is None:
        return ""
    if not isinstance(raw, str):
        raise WorthError(INVALID)
    if len(raw.strip()) > limit:
        raise WorthError(TOO_LONG)
    return raw.strip()


def _texts(raw: Any, allowed: tuple[str, ...]) -> bool:
    return isinstance(raw, dict) and all(
        key in allowed and isinstance(value, str) and value for key, value in raw.items()
    )


def _fits(raw: Mapping[str, Any], money: str) -> bool:
    try:
        return ("date" not in raw or day(raw["date"]) == raw["date"]) and (
            money not in raw or (amount(raw[money]) == raw[money] and CURRENCY in raw)
        )
    except WorthError:
        return False


def worth_valid(raw: Any) -> bool:
    """Whether a stored record is well formed; an Asset may have none."""
    return raw is None or (
        isinstance(raw, dict)
        and set(raw) == {"about", "values"}
        and _texts(raw["about"], (*ABOUT, CURRENCY))
        and _fits(raw["about"], "price")
        and isinstance(raw["values"], dict)
        and all(
            isinstance(key, str)
            and key
            and _texts(one, (*VALUE, CURRENCY))
            and {"date", "amount", "method"} <= set(one)
            and one["method"] in METHODS
            and _fits(one, "amount")
            for key, one in raw["values"].items()
        )
    )


def _tidy(about: dict[str, Any], values: dict[str, Any]) -> dict[str, Any] | None:
    return {"about": about, "values": values} if about or values else None


def about_changed(held: Mapping[str, Any] | None, changes: Any, currency: str) -> Any:
    """Each named text replaced, or removed when it is empty; the others stay."""
    if not isinstance(changes, Mapping) or not set(changes) <= set(ABOUT):
        raise WorthError(INVALID)
    about = dict((held or {}).get("about", {}))
    for key, raw in changes.items():
        value = text(raw)
        if value and key == "date":
            value = day(value)
        if value and key == "price":
            value = amount(value)
            about[CURRENCY] = currency
        about[key] = value
    if not about.get("price"):
        about.pop(CURRENCY, None)
    return _tidy(
        {key: value for key, value in about.items() if value}, dict((held or {}).get("values", {}))
    )


def value_added(held: Mapping[str, Any] | None, raw: Any, currency: str) -> Any:
    """With one more dated value."""
    if not isinstance(raw, Mapping) or not set(raw) <= set(VALUE):
        raise WorthError(INVALID)
    one = {key: text(raw.get(key)) for key in VALUE}
    one |= {"date": day(one["date"]), "amount": amount(one["amount"]), CURRENCY: currency}
    if one["method"] not in METHODS:
        raise WorthError(INVALID)
    values = dict((held or {}).get("values", {}))
    values[uuid.uuid4().hex] = {key: value for key, value in one.items() if value}
    return _tidy(dict((held or {}).get("about", {})), values)


def value_dropped(held: Mapping[str, Any] | None, value_id: Any) -> Any:
    """Without one value, such as one that was mistyped."""
    values = dict((held or {}).get("values", {}))
    if not isinstance(value_id, str) or values.pop(value_id, None) is None:
        raise WorthError(INVALID)
    return _tidy(dict((held or {}).get("about", {})), values)


def worth_view(held: Mapping[str, Any] | None) -> dict[str, Any]:
    """What its page shows: the purchase, and every value with the newest first."""
    values = [{"id": key, **one} for key, one in (held or {}).get("values", {}).items()]
    # One that was added later comes first among those of the same day.
    values = sorted(reversed(values), key=lambda one: str(one["date"]), reverse=True)
    return {"about": dict((held or {}).get("about", {})), "values": values}


def money(one: Mapping[str, Any], key: str) -> str | None:
    """An amount with its currency, for the history; None without one."""
    return f"{one[key]} {one[CURRENCY]}" if key in one else None


def about_texts(held: Mapping[str, Any] | None) -> dict[str, str | None]:
    """The purchase as the history compares it."""
    about = (held or {}).get("about", {})
    return {key: money(about, key) if key == "price" else about.get(key) for key in ABOUT}


def value_texts(held: Mapping[str, Any] | None) -> dict[str, str | None]:
    """The values by day, as the history compares them."""
    result: dict[str, str | None] = {}
    for one in (held or {}).get("values", {}).values():
        said = ", ".join(filter(None, (result.get(one["date"]), money(one, "amount"))))
        result[one["date"]] = said
    return result
