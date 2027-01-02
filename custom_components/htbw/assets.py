"""The household's Assets: what matters in the home and what is known (WP-50, #222; DL-322).

An Asset is BehavesWell Core's own record (asset.md; DL-51, DL-158): a piano, a furnace, a
painting. Home Assistant may have no device for it, one, or several. It is kept in
``htbw.household`` beside the Places it belongs to:

.. code-block:: text

    {"assets": {"asset~<hex>": {
        "name": "<formal name>", "type": "<type>", "area_id": "<area>" | null,
        "descriptions": {"guest" | "owner" | "insurance": "<text>"},
        "details": {"<one of DETAILS>": "<text>"},
        "limits": {"<reading>": {"low", "high", "unit", ...} or {"applies": False}},
        "profile": <its care profile, asset_profile.py> | null,
        "advice": {<what nothing measures yet, asset_advice.py>},
        "duties": <the care it needs regularly and each time it was given, asset_duty.py>,
        "worth": <what was paid and what it was worth, asset_worth.py> | null,
        "icon": "mdi:<name>" | null,
        "matters": {"level": "<level>", "reason": "<reason>"} | null,
        "device_id": "<native device>" | null,
        "created": {"at", "actor"}, "changed": {"at", "actor"}}}}

- **Its identifier never changes** and is never made from its name, so renaming it changes nothing
  that refers to it (DL-104, DL-158). What a Room calls it is Vocabulary and never replaces its
  name. An Asset adopted from Asset Intelligence keeps the identifier it had after ``asset~``.
- **How much it matters is the household's to say**, with why (DL-75). Nothing suggests it from
  what the thing cost, and it never means a risk or how sure the home is.
- **It belongs to one Area, or to the home** (``area_id`` null).
- **It has three descriptions** (DL-323): Guest, Owner and Insurance. They are not Household Roles.
  Without an Owner's, Guest's is used. Insurance is only read on its page, by whoever may change it.
- **Caretakers are Stewardship's records** (``person_setup.relationships``), never copied here.
- **An attached device is only referred to.** Nothing it reports is copied (DL-158).

People and pets are never Assets. This module is pure; ``asset_records.py`` commits changes.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from types import MappingProxyType
from typing import Any

from .asset_advice import advice_kept, advice_settled, advice_valid
from .asset_custody import checked_in, checked_out, custody_dropped, custody_valid
from .asset_documents import (
    CUSTODY,
    belongings,
    document_dropped,
    document_saved,
    documents_valid,
    papers_saved,
)
from .asset_duty import duties_valid, duty_dropped, duty_saved, visit_added, visit_dropped
from .asset_limits import danger_outside, limits_valid, ordered
from .asset_profile import basis_of, profile_valid, says_valid
from .asset_types import OTHER, asset_types
from .asset_worth import WorthError, about_changed, value_added, value_dropped, worth_valid
from .household_roles import HOUSEHOLD_ROLE
from .person_setup import (
    BASIS_REVOKED,
    RELATIONSHIP_ID_PREFIX,
    SECTION_RELATIONSHIPS,
    SUBJECT_ASSET,
    TYPE_CARETAKER_OF,
    RelationshipStatus,
    apply_revocation,
    relationships,
)

SECTION_ASSETS = "assets"
ASSET_ID_PREFIX = "asset~"
CAPABILITY_ASSETS = "assets"

# What is known about the thing itself, in the order it is shown.
DETAILS = (
    "maker",
    "maker_about",
    "model",
    "serial_number",
    "year",
    "materials",
    "placement",
    "installer",
    "service_company",
    "expected_life",
)
# How much it matters, least first, and why (DL-75).
LEVELS = ("routine", "important", "significant", "critical")
REASONS = (
    "household",
    "value",
    "preservation",
    "safety",
    "health",
    "security",
    "cost_of_deferral",
)
GUEST, OWNER, INSURANCE = DESCRIPTIONS = ("guest", "owner", "insurance")
# How it stands in its Place, and what it is kept in (DL-327). Where a few answers are possible,
# they are listed; the others are texts.
YES_NO = ("yes", "no")
PLACEMENT: dict[str, tuple[str, ...] | None] = {
    "near_window": YES_NO,
    "faces": (
        "north",
        "northeast",
        "east",
        "southeast",
        "south",
        "southwest",
        "west",
        "northwest",
    ),
    "light": ("direct", "bright", "shaded"),
    "location": None,
    "enclosure": None,
    "sealed": YES_NO,
}
# Only for whoever may change the Asset.
PRIVATE_DETAILS = frozenset({"serial_number"})
# Told as a text rather than a word or two (DL-325).
LONG_DETAILS = frozenset({"maker_about"})

_ICON = re.compile(r"mdi:[a-z0-9]+(-[a-z0-9]+)*")

NAME_MAX = 120
DETAIL_MAX = 200
DESCRIPTION_MAX = 2000


def detail_max(key: str) -> int:
    """How long one detail may be."""
    return DESCRIPTION_MAX if key in LONG_DETAILS else DETAIL_MAX


_FIELDS = {
    "name",
    "type",
    "area_id",
    "descriptions",
    "details",
    "placement",
    "limits",
    "profile",
    "advice",
    "worth",
    "duties",
    "documents",
    "custody",
    "device_id",
    "tracker_id",
    "icon",
    "matters",
    "created",
    "changed",
}
# Added since the first Assets: an older record has none.
_LATER = {
    "limits",
    "placement",
    "tracker_id",
    "profile",
    "advice",
    "worth",
    "duties",
    "documents",
    "custody",
}
_DUTY_CHANGES = {"duty", "drop_duty", "visit", "drop_visit"}
_DOCUMENT_CHANGES = {"document", "drop_document", "papers"}
PHOTOS = "photos"  # the papers that are photos of the Asset itself (DL-339)
_CUSTODY_CHANGES = {"checkin", "drop_custody"}
_CHANGES = (_FIELDS - {"created", "changed", "duties", "documents"}) | {
    "caretakers",
    "value",
    "drop_value",
    "drop_advice",
    *_DUTY_CHANGES,
    *_DOCUMENT_CHANGES,
    *_CUSTODY_CHANGES,
}

ERR_INVALID = "invalid_asset"
ERR_NAME = "asset_name_required"
ERR_NAME_LONG = "asset_name_too_long"
ERR_NAME_TAKEN = "asset_name_taken"
ERR_TOO_LONG = "asset_text_too_long"
ERR_NO_ASSET = "no_such_asset"
ERR_LIMIT_ORDER = "asset_limit_order"
ERR_DATE_ORDER = "asset_date_order"
ERR_LINK = "asset_link_invalid"
ERR_DANGER_ORDER = "asset_danger_order"
_WORTH_ERRORS = {
    "date": "asset_date_invalid",
    "future": "asset_date_future",
    "amount": "asset_amount_invalid",
    "long": ERR_TOO_LONG,
    "link": ERR_LINK,
    "order": ERR_DATE_ORDER,
}


class AssetError(Exception):
    """An Asset change that is not allowed or not saved; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class Asset:
    """One Asset as it is stored."""

    asset_id: str
    name: str
    type: str
    area_id: str | None
    descriptions: Mapping[str, str]
    details: Mapping[str, str]
    placement: Mapping[str, str]
    limits: Mapping[str, Mapping[str, Any]]
    profile: Mapping[str, Any] | None
    advice: Mapping[str, Any]
    worth: Mapping[str, Any] | None
    duties: Mapping[str, Any]
    documents: Mapping[str, Any]
    custody: Mapping[str, Any]
    device_id: str | None
    tracker_id: str | None
    icon: str | None
    matters: Mapping[str, str] | None

    def description_for(self, *, owner: bool) -> str | None:
        """What somebody is told about it, as one of its owners or as anybody else."""
        return (self.descriptions.get(OWNER) if owner else None) or self.descriptions.get(GUEST)


def _descriptions(raw: Mapping[str, str]) -> dict[str, str]:
    """The three. Core 0.59.0 kept one for each role: Household's is the Owner's."""
    held = {key: raw[key] for key in DESCRIPTIONS if key in raw}
    if OWNER not in held and HOUSEHOLD_ROLE in raw:
        held[OWNER] = raw[HOUSEHOLD_ROLE]
    return held


def _evidence(raw: Any) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == {"at", "actor"}
        and all(isinstance(v, str) and v for v in raw.values())
    )


def _texts(raw: Any, allowed: Collection[str] | None = None) -> bool:
    return isinstance(raw, dict) and all(
        isinstance(k, str) and k and isinstance(v, str) and v and (allowed is None or k in allowed)
        for k, v in raw.items()
    )


def _optional(raw: Any) -> bool:
    return raw is None or (isinstance(raw, str) and bool(raw))


def _icon(raw: Any) -> bool:
    return raw is None or (isinstance(raw, str) and _ICON.fullmatch(raw) is not None)


def _matters(raw: Any) -> bool:
    return raw is None or (
        isinstance(raw, dict)
        and set(raw) == {"level", "reason"}
        and raw["level"] in LEVELS
        and raw["reason"] in REASONS
    )


def _placement(raw: Any) -> bool:
    return _texts(raw, PLACEMENT) and all(
        (choices := PLACEMENT[key]) is None or value in choices for key, value in raw.items()
    )


def assets(content: Mapping[str, Any]) -> dict[str, Asset]:
    """Every Asset by identifier; ``ValueError`` if malformed (fail closed)."""
    stored = content.get(SECTION_ASSETS, {})
    if not isinstance(stored, dict):
        raise ValueError("Malformed assets")
    known_types = asset_types(content)
    result: dict[str, Asset] = {}
    for asset_id, raw in stored.items():
        if (
            not isinstance(asset_id, str)
            or not asset_id.startswith(ASSET_ID_PREFIX)
            or asset_id == ASSET_ID_PREFIX
            or not isinstance(raw, dict)
            or set(raw) | _LATER != _FIELDS
            or not limits_valid(raw.get("limits", {}))
            or not profile_valid(raw.get("profile"))
            or not advice_valid(raw.get("advice", {}))
            or not worth_valid(raw.get("worth"))
            or not duties_valid(raw.get("duties", {}))
            or not documents_valid(raw.get("documents", {}))
            or not custody_valid(raw.get("custody", {}))
            or not isinstance(raw["name"], str)
            or not raw["name"]
            or raw["type"] not in known_types
            or not _optional(raw["area_id"])
            or not _optional(raw["device_id"])
            or not _optional(raw.get("tracker_id"))
            or not _texts(raw["descriptions"])
            or not _texts(raw["details"], DETAILS)
            or not _placement(raw.get("placement", {}))
            or not _icon(raw["icon"])
            or not _matters(raw["matters"])
            or not _evidence(raw["created"])
            or not _evidence(raw["changed"])
        ):
            raise ValueError("Malformed asset")
        result[asset_id] = Asset(
            asset_id,
            raw["name"],
            raw["type"],
            raw["area_id"],
            _descriptions(raw["descriptions"]),
            dict(raw["details"]),
            dict(raw.get("placement", {})),
            dict(raw.get("limits", {})),
            raw.get("profile"),
            raw.get("advice", {}),
            raw.get("worth"),
            raw.get("duties", {}),
            raw.get("documents", {}),
            raw.get("custody", {}),
            raw["device_id"],
            raw.get("tracker_id"),
            raw["icon"],
            dict(raw["matters"]) if raw["matters"] else None,
        )
    return result


def asset_caretakers(content: Mapping[str, Any], asset_id: str) -> list[str]:
    """The Persons who look after it now, in the order they were chosen."""
    return [
        r.caretaker_id
        for r in relationships(content)
        if r.active and r.subject_kind == SUBJECT_ASSET and r.subject_id == asset_id
    ]


def _tidy(raw: Any, limit: int) -> str:
    if raw is None:
        return ""
    if not isinstance(raw, str):
        raise AssetError(ERR_INVALID)
    text = raw.strip()
    if len(text) > limit:
        raise AssetError(ERR_TOO_LONG)
    return text


def _merged(
    held: Mapping[str, str], changes: Any, allowed: Collection[str], limit: Callable[[str], int]
) -> dict[str, str]:
    """Each named text replaced, or removed when it is empty; the others stay."""
    if not isinstance(changes, Mapping) or not set(changes) <= set(allowed):
        raise AssetError(ERR_INVALID)
    result = {**held, **{key: _tidy(value, limit(key)) for key, value in changes.items()}}
    return {key: value for key, value in result.items() if value}


def _limits(held: Mapping[str, Any], changes: Any) -> dict[str, Any]:
    """Each named limit replaced, or removed when it is None; the others stay."""
    if not isinstance(changes, Mapping):
        raise AssetError(ERR_INVALID)
    result = {**held, **changes}
    result = {purpose: limit for purpose, limit in result.items() if limit is not None}
    if not limits_valid(result):
        raise AssetError(ERR_INVALID)
    if not all(ordered(limit) for limit in result.values()):
        raise AssetError(ERR_LIMIT_ORDER)
    if not all(danger_outside(limit) for limit in result.values()):
        raise AssetError(ERR_DANGER_ORDER)
    return result


def _profile(record: Mapping[str, Any], changes: Any, actor: str, at: str) -> dict[str, Any] | None:
    """Each named line replaced, or removed when it is None. Saving it is reviewing it."""
    if not isinstance(changes, Mapping):
        raise AssetError(ERR_INVALID)
    says = {**(record.get("profile") or {"says": {}})["says"], **changes}
    says = {key: line for key, line in says.items() if line is not None}
    if not says_valid(says):
        raise AssetError(ERR_INVALID)
    if not says:
        return None
    return {"says": says, "reviewed": {"at": at, "actor": actor}, "basis": basis_of(record)}


def _advice(held: Mapping[str, Any], changes: Mapping[str, Any], at: str) -> dict[str, Any]:
    """One recommendation kept, or one taken away."""
    try:
        if "advice" in changes:
            held = advice_kept(held, changes["advice"], at)
    except ValueError as err:
        raise AssetError(ERR_INVALID) from err
    gone = changes.get("drop_advice")
    if gone is not None and gone not in held:
        raise AssetError(ERR_INVALID)
    return {key: one for key, one in held.items() if key != gone}


def _worth(held: Mapping[str, Any] | None, changes: Mapping[str, Any], currency: str) -> Any:
    """What was paid, one more value, or one value fewer."""
    try:
        if "worth" in changes:
            held = about_changed(held, changes["worth"], currency)
        if "value" in changes:
            held = value_added(held, changes["value"], currency)
        if "drop_value" in changes:
            held = value_dropped(held, changes["drop_value"])
    except WorthError as err:
        raise AssetError(_WORTH_ERRORS.get(err.reason, ERR_INVALID)) from err
    return held


def _duties(
    held: Mapping[str, Any], changes: Mapping[str, Any], currency: str, actor: str, at: str
) -> Mapping[str, Any]:
    """One duty or one time it was done, added, changed or taken away."""
    try:
        if "duty" in changes:
            held = duty_saved(held, changes["duty"])
        if "visit" in changes:
            today = datetime.fromisoformat(at).date()
            held = visit_added(
                held, changes["visit"], currency=currency, today=today, actor=actor, at=at
            )
        if "drop_visit" in changes:
            held = visit_dropped(held, changes["drop_visit"])
        if "drop_duty" in changes:
            held = duty_dropped(held, changes["drop_duty"])
    except WorthError as err:
        raise AssetError(_WORTH_ERRORS.get(err.reason, ERR_INVALID)) from err
    return held


def _custody(
    held: Mapping[str, Any], changes: Mapping[str, Any], actor: str, at: str
) -> Mapping[str, Any]:
    """Checked out, checked in again, or one period that was a mistake taken away."""
    today = datetime.fromisoformat(at).date()
    try:
        if "custody" in changes:
            held = checked_out(held, changes["custody"], today=today, actor=actor, at=at)
        if "checkin" in changes:
            held = checked_in(held, changes["checkin"], today=today, actor=actor, at=at)
        if "drop_custody" in changes:
            held = custody_dropped(held, changes["drop_custody"])
    except WorthError as err:
        raise AssetError(_WORTH_ERRORS.get(err.reason, ERR_INVALID)) from err
    return held


def _came_with(
    form: str, changes: Mapping[str, Any], before: Mapping[str, Any], record: Mapping[str, Any]
) -> str | None:
    """The care visit or check-out that ``form`` of these changes recorded or changed."""
    held, now = before.get("custody", {}), record.get("custody", {})
    if form == "checkin":
        ended = [
            key
            for key, one in now.items()
            if one["closed"] and not (key in held and held[key]["closed"])
        ]
        return f"{CUSTODY}/{ended[0]}" if ended else None
    if form == "custody" and (changed := changes["custody"].get("id")):
        return f"{CUSTODY}/{changed}"
    new = {
        one
        for one in belongings(record) - belongings(before)
        if one.startswith(f"{CUSTODY}/") == (form == "custody")
    }
    return new.pop() if len(new) == 1 else None


def _documents(
    record: Mapping[str, Any],
    changes: Mapping[str, Any],
    stored: Mapping[str, Sequence[Mapping[str, Any]]],
    before: Mapping[str, Any],
    actor: str,
    at: str,
) -> Mapping[str, Any]:
    """One document added, changed or taken away, and the papers of what was just recorded.

    ``before`` is the record without these changes.
    """
    held: Mapping[str, Any] = record.get("documents", {})
    try:
        if "document" in changes:
            held = document_saved(
                held,
                changes["document"],
                belongs=belongings(record),
                stored=next(iter(stored.get("document", ())), None),
                actor=actor,
                at=at,
            )
        for form, papers in changes.get("papers", {}).items():
            held = papers_saved(
                held,
                papers,
                visit=None if form == PHOTOS else _came_with(form, changes, before, record),
                loose=form == PHOTOS,
                stored=stored.get(form, ()),
                actor=actor,
                at=at,
            )
        if "drop_document" in changes:
            held = document_dropped(held, changes["drop_document"])
    except WorthError as err:
        raise AssetError(_WORTH_ERRORS.get(err.reason, ERR_INVALID)) from err
    return held


def _named(content: Mapping[str, Any], raw: Any, asset_id: str) -> str:
    name = " ".join(raw.split()) if isinstance(raw, str) else ""
    if not name:
        raise AssetError(ERR_NAME)
    if len(name) > NAME_MAX:
        raise AssetError(ERR_NAME_LONG)
    if any(
        a.name.casefold() == name.casefold() and a.asset_id != asset_id
        for a in assets(content).values()
    ):
        raise AssetError(ERR_NAME_TAKEN)
    return name


def _reference(raw: Any, held: Any, offered: Collection[str]) -> str | None:
    """A reference that exists now, or the one already kept."""
    if raw is not None and raw != held and raw not in offered:
        raise AssetError(ERR_INVALID)
    result: str | None = raw
    return result


def _apply_caretakers(
    content: dict[str, Any],
    asset_id: str,
    chosen: Any,
    people: Collection[str],
    actor: str,
    at: str,
) -> None:
    held = asset_caretakers(content, asset_id)
    if (
        not isinstance(chosen, list)
        or not all(isinstance(p, str) for p in chosen)
        or len(set(chosen)) != len(chosen)
        or not set(chosen) <= {*people, *held}
    ):
        raise AssetError(ERR_INVALID)
    for record in relationships(content):
        if (
            record.active
            and record.subject_kind == SUBJECT_ASSET
            and record.subject_id == asset_id
            and record.caretaker_id not in chosen
        ):
            apply_revocation(content, key=record.key, actor=actor, at=at, basis=BASIS_REVOKED)
    for person_id in chosen:
        if person_id not in held:
            content.setdefault(SECTION_RELATIONSHIPS, {})[
                f"{RELATIONSHIP_ID_PREFIX}{uuid.uuid4().hex}"
            ] = {
                "type": TYPE_CARETAKER_OF,
                "subject": {"kind": SUBJECT_ASSET, "id": asset_id},
                "caretaker": person_id,
                "caretaker_role": None,
                "scopes": [],
                "status": RelationshipStatus.ACTIVE.value,
                "assigned": {"at": at, "actor": actor},
                "revoked": None,
            }


def new_asset_id() -> str:
    """An identifier for an Asset that is being added."""
    return f"{ASSET_ID_PREFIX}{uuid.uuid4().hex}"


def apply_asset(
    content: dict[str, Any],
    *,
    asset_id: str | None,
    changes: Mapping[str, Any],
    areas: Collection[str],
    devices: Collection[str],
    people: Collection[str],
    actor: str,
    at: str,
    trackers: Collection[str] = (),
    currency: str = "",
    stored: Mapping[str, Sequence[Mapping[str, Any]]] = MappingProxyType({}),
    new_id: str | None = None,
) -> str:
    """Add an Asset (``asset_id`` None) or change what ``changes`` names; returns its identifier.

    ``areas``, ``devices``, ``people`` and ``trackers`` are the ones it may have now, and
    ``currency`` is what amounts are written in. ``stored`` are the files that were just put
    on Connected Storage (``asset_files.py``), of ``document`` and of each form in ``papers``;
    those of an Asset that is being added are already under ``new_id``.
    Raises ``AssetError``; the caller discards the content then.
    """
    if not changes or not set(changes) <= _CHANGES:
        raise AssetError(ERR_INVALID)
    held = assets(content)
    section = dict(content.get(SECTION_ASSETS, {}))
    if asset_id is None:
        asset_id = new_id or new_asset_id()
        record: dict[str, Any] = {
            "name": "",
            "type": OTHER,
            "area_id": None,
            "descriptions": {},
            "details": {},
            "placement": {},
            "limits": {},
            "profile": None,
            "advice": {},
            "worth": None,
            "duties": {},
            "documents": {},
            "custody": {},
            "device_id": None,
            "tracker_id": None,
            "icon": None,
            "matters": None,
            "created": {"at": at, "actor": actor},
        }
        changes = {"name": None, **changes}
    elif asset_id in held:
        record = dict(section[asset_id])
    else:
        raise AssetError(ERR_NO_ASSET)
    if "name" in changes:
        record["name"] = _named(content, changes["name"], asset_id)
    if "type" in changes:
        chosen = asset_types(content).get(changes["type"])
        if chosen is None or chosen.removed:
            raise AssetError(ERR_INVALID)
        record["type"] = changes["type"]
    for field, valid in (("icon", _icon), ("matters", _matters)):
        if field in changes:
            if not valid(changes[field]):
                raise AssetError(ERR_INVALID)
            record[field] = changes[field]
    if "area_id" in changes:
        record["area_id"] = _reference(changes["area_id"], record["area_id"], areas)
    if "device_id" in changes:
        record["device_id"] = _reference(changes["device_id"], record["device_id"], devices)
    if "tracker_id" in changes:
        record["tracker_id"] = _reference(changes["tracker_id"], record.get("tracker_id"), trackers)
    if "details" in changes:
        record["details"] = _merged(record["details"], changes["details"], DETAILS, detail_max)
    if "placement" in changes:
        placed = _merged(
            record.get("placement", {}), changes["placement"], PLACEMENT, lambda _: DETAIL_MAX
        )
        if not _placement(placed):
            raise AssetError(ERR_INVALID)
        record["placement"] = placed
    if "limits" in changes:
        record["limits"] = _limits(record.get("limits", {}), changes["limits"])
        record["advice"] = advice_settled(record.get("advice", {}), record["limits"])
    if not {"advice", "drop_advice"}.isdisjoint(changes):
        record["advice"] = _advice(record.get("advice", {}), changes, at)
    if not {"worth", "value", "drop_value"}.isdisjoint(changes):
        record["worth"] = _worth(record.get("worth"), changes, currency)
    before = dict(record)
    if not _DUTY_CHANGES.isdisjoint(changes):
        record["duties"] = _duties(record.get("duties", {}), changes, currency, actor, at)
    if not {"custody", *_CUSTODY_CHANGES}.isdisjoint(changes):
        record["custody"] = _custody(record.get("custody", {}), changes, actor, at)
    # After what a document can belong to.
    if not _DOCUMENT_CHANGES.isdisjoint(changes):
        record["documents"] = _documents(record, changes, stored, before, actor, at)
    # After the rest: it depends on where the Asset stands and what is known about it.
    if "profile" in changes:
        record["profile"] = _profile(record, changes["profile"], actor, at)
    if "descriptions" in changes:
        record["descriptions"] = _merged(
            _descriptions(record["descriptions"]),
            changes["descriptions"],
            DESCRIPTIONS,
            lambda _: DESCRIPTION_MAX,
        )
    record["changed"] = {"at": at, "actor": actor}
    content[SECTION_ASSETS] = {**section, asset_id: record}
    if "caretakers" in changes:
        _apply_caretakers(content, asset_id, changes["caretakers"], people, actor, at)
    return asset_id


def apply_declined(content: dict[str, Any], *, key: str, declined: bool) -> None:
    """Say for every Asset that a recommended measure isn't for this household, or is after all."""
    section = dict(content.get(SECTION_ASSETS, {}))
    found = [asset_id for asset_id, asset in assets(content).items() if key in asset.advice]
    if not found:
        raise AssetError(ERR_INVALID)
    for asset_id in found:
        advice = section[asset_id]["advice"]
        section[asset_id] = {
            **section[asset_id],
            "advice": {**advice, key: {**advice[key], "declined": declined}},
        }
    content[SECTION_ASSETS] = section


def apply_removal(content: dict[str, Any], *, asset_id: str, actor: str, at: str) -> None:
    """Remove an Asset and end its caretakers' responsibility; their records stay as evidence."""
    if asset_id not in assets(content):
        raise AssetError(ERR_NO_ASSET)
    _apply_caretakers(content, asset_id, [], (), actor, at)
    content[SECTION_ASSETS] = {k: v for k, v in content[SECTION_ASSETS].items() if k != asset_id}
