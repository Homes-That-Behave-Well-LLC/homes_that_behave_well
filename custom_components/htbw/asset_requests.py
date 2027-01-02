"""What the home says about an Asset when it is asked, in Assist or by voice (DL-322; WP-50).

"Tell me about the piano" is answered with what the household wrote about it: the Owner's
description for the Household role and for whoever may change Assets, Guest's for anybody else.
"How is the piano?" and "Why is the piano red?" are answered with its status and the readings that
cause it, "How do I look after the piano?" with what its care profile says (DL-332): what doing
well means for anybody, and the ranges with their reasons for its caretakers, the Household role
and whoever may change Assets. Nothing else of its record is ever said, such as its insurance
description, a serial number or why it matters. "Where is the piano?" is answered with where its
tracker says it is, or where it belongs without one. An Asset that is checked out is said to be;
who has it only to whoever may change Assets (DL-336).

It is known by its own name and by what the Rooms and the home call it. Who may hear about it is
decided as on its page, and by each Room's or the home's own choice for it, whichever asks more.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import date
from functools import partial

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util

from .asset_custody import away
from .asset_duty import Condition, Duty, standing
from .asset_limits import NOT_APPLICABLE, PURPOSES, WATER, limit_words
from .asset_profile import WELL
from .asset_strain import Status
from .asset_trackers import asset_tracker
from .assets import CAPABILITY_ASSETS, Asset, asset_caretakers, assets
from .assist_requests import (
    MAX_VALUES,
    UNKNOWN,
    UNSURE,
    Asker,
    Reply,
    Result,
    allowed,
    async_where,
    native_name,
    readable,
    refused,
    room_of,
    rooms,
    signed_in,
)
from .assist_words import plain, sentence, short_names, stems, the, words_of
from .commissioning import household_records, load_holder
from .const import DOMAIN
from .function_permissions import OPERATION_CONTROL, OPERATION_VIEW
from .home_resources import home_resources
from .household_roles import HOUSEHOLD_ROLE
from .models import HTBWConfigEntry
from .person_setup import household_content, people_setup
from .security_levels import OWNER_HOME, OWNER_PLACE, own_resource
from .tracker_evidence import current_room

_ABOUT = re.compile(
    r"^(?:(?:tell|teach) (?:me|us)(?: something| more| a bit| a little)? about"
    r"|what (?:can you tell (?:me|us)|do you know) about|describe)"
    r"\s+(?P<what>.+?)(?:\s+please)?$"
)
_HOW = re.compile(
    r"^(?:(?:how (?:is|are)) (?P<what>.+?)(?: doing| feeling)?"
    r"|(?:is|are) (?P<fine>.+?) (?:doing (?:well|ok|okay|fine)|ok|okay|fine|all right|alright"
    r"|healthy|safe|at risk|in (?:good|bad) (?:condition|shape))"
    r"|why (?:is|are) (?P<why>.+?) "
    r"(?:red|yellow|gray|grey|at risk|not (?:green|ok|okay|fine|safe)))$"
)
_CARE = re.compile(
    r"^(?:(?:tell (?:me|us) )?how (?:(?:do|should|can|must) (?:i|we|you)|to) "
    r"(?:care for|take care of|look after|protect|preserve) (?P<what>.+?)"
    r"|what (?:does|do) (?P<needs>.+?) need(?: to (?:stay|be) (?:well|healthy|safe))?)$"
)
_LAST = re.compile(
    r"^when (?:(?:was|were) (?P<what>.+?) last (?P<duty>.+)"
    r"|did (?:i|we|somebody|someone|anybody|anyone) last (?P<did>[a-z]+) (?P<thing>.+))$"
)
_NEXT = re.compile(
    r"^when (?:(?:is|are) (?P<what>.+?) (?:next )?due(?: (?:for|to be) (?P<duty>.+?))?(?: next)?"
    r"|(?:does|do|should) (?P<thing>.+?) (?:next )?(?:need|be) (?P<need>.+?)(?: next| again)?)$"
)
_DUE = re.compile(
    r"^what (?:(?:care|maintenance|upkeep|asset care) (?:is|needs to be) (?:due|overdue|done)"
    r"|needs (?:care|maintenance|servicing|looking after|taking care of))"
    r"(?: now| today| soon)?$"
)
_AWAY = re.compile(
    r"^(?:(?:is|are) (?P<what>.+?) (?:checked out|on loan|loaned out|lent out|signed out)"
    r"|who (?:has|have|borrowed|took|is holding) (?P<who>.+)"
    r"|when (?:(?:is|are) (?P<back>.+?) (?:coming|expected|supposed to (?:be|come)) back"
    r"|(?:does|do|will|should) (?P<will>.+?) (?:come|be) back))(?: now| right now)?$"
)
_ALL_AWAY = re.compile(
    r"^what(?: (?:things|assets))? (?:is|are|do we have|have we)"
    r" (?:checked out|on loan|loaned out|lent out)(?: now| right now)?$"
)
# "Tuned", "tuning" and "tune" are about the same duty.
_ENDING = re.compile(r"(?:ement|ation|tion|ion|ing|ed|es|e|s)$")
# How a reading is said aloud, where its own name isn't a word.
_SPOKEN = {
    "illuminance": "light",
    "voc": "chemical vapors",
    "pm1": "fine dust",
    "pm25": "fine dust",
    "pm10": "dust",
    "airq_mold_index": "the mold index",
    WATER: "water",
}
_STANDS = {
    "outside": "{} is outside its limits",
    "danger": "{} is past its danger limit",
    "worn": "{} has been outside its limits for too long",
    "recovering": "{} is good again and it's recovering",
    "missing": "there's no reading for {}",
    "water": "water was detected in its room",
}
# As many as can be listened to; its page has the rest.
_MOST = 3
_START = re.compile(r"^(?:the|my|our|this|that)\s+")
_UNREADABLE = Reply(Result.REFUSED, "BehavesWell can't read its settings right now.")


class _Known:
    """An Asset, every name it has, and where a name for it was given."""

    def __init__(self, asset: Asset, device_id: str | None) -> None:
        self.asset = asset
        self.device_id = device_id
        self.names = {asset.name}
        self.owners: set[str] = set()


def _known(hass: HomeAssistant, entry: HTBWConfigEntry) -> list[_Known]:
    """Every Asset with its names. ``ValueError`` if the household's records can't be read."""
    content = household_content(entry)
    if content is None:
        raise ValueError("Not loaded")
    registry = dr.async_get(hass)
    found: list[_Known] = []
    for asset in assets(content).values():
        device = registry.async_get_device_by_identifier((DOMAIN, asset.asset_id), entry.entry_id)
        found.append(_Known(asset, device.id if device is not None else None))
        # "Where are the keys?" can use what its tracker is called too.
        if (tracker := asset_tracker(hass, asset)) is not None:
            found[-1].names |= short_names(native_name(hass, tracker))
    by_device = {k.device_id: k for k in found if k.device_id is not None}

    def _name(owner: str, device_ids: Iterable[str], names: Iterable[str]) -> None:
        for device_id in device_ids:
            if (one := by_device.get(device_id)) is not None:
                one.names.update(names)
                one.owners.add(owner)

    for record in household_records(entry):
        try:
            groups = load_holder(record.key, record).groups
        except (KeyError, TypeError, ValueError) as err:
            # Its choice of who may hear can't be read either, so nothing is said.
            raise ValueError("A Place can't be read") from err
        for group in groups:
            _name(OWNER_PLACE, group.device_ids, (group.name, *group.also_called))
    for named in home_resources(content).vocabulary:
        _name(OWNER_HOME, named.resources, (named.name, *named.also_called))
    return found


def _may_hear(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, known: _Known) -> bool:
    may = partial(
        allowed, hass, entry, asker, capability=CAPABILITY_ASSETS, operation=OPERATION_VIEW
    )
    return may(owner=OWNER_HOME, resource=own_resource(CAPABILITY_ASSETS, OWNER_HOME)) and all(
        may(owner=owner, resource=known.device_id or "") for owner in known.owners
    )


def _find(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, what: str, *, part: bool
) -> list[_Known]:
    """The Assets called that; ``part`` also takes some of the words of a name.

    One in the Room that was named, or else in the asker's own, comes before the others.
    """
    wanted, area_ids = _START.sub("", plain(what)), None
    places = {plain(n): r for r in reversed(rooms(hass, entry)) for n in r.names}
    for name in sorted(places, key=len, reverse=True):
        if (short := re.sub(rf"\s+(?:in|from|of) (?:the )?{re.escape(name)}$", "", wanted)) != (
            wanted
        ):
            wanted, area_ids = short, places[name].areas
            break
    if not wanted:
        return []
    known = _known(hass, entry)
    hits = [k for k in known if stems(wanted) in {stems(n) for n in k.names}]
    if not hits and part:
        hits = [k for k in known if any(words_of(wanted) <= words_of(n) for n in k.names)]
    if area_ids is not None:
        return [k for k in hits if k.asset.area_id in area_ids]
    here = room_of(hass, entry, asker.area_id)
    near = [k for k in hits if here is not None and k.asset.area_id in here.areas]
    return near or hits


def _permitted(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, hits: list[_Known]
) -> list[_Known] | Reply:
    """Those the asker may hear about, or the refusal when that is none of them."""
    if found := [k for k in hits if _may_hear(hass, entry, asker, k)]:
        return found
    unsure = asker.band is not None and any(
        _may_hear(hass, entry, signed_in(asker), k) for k in hits
    )
    return refused(UNSURE if unsure else "I can't tell you about that.", asker)


def _belongs(hass: HomeAssistant, asset: Asset) -> str | None:
    area = ar.async_get(hass).async_get_area(asset.area_id) if asset.area_id else None
    return f"belongs in {the(area.name)}" if area is not None else None


def _listed(known: list[_Known]) -> str:
    names = sorted((k.asset.name for k in known), key=str.casefold)
    if len(names) > MAX_VALUES:
        return f"{', '.join(names[:MAX_VALUES])} and {len(names) - MAX_VALUES} more"
    return f"{', '.join(names[:-1])} and {names[-1]}"


def _one(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, what: str, *, part: bool
) -> Asset | Reply:
    """The one Asset that is meant and may be heard about, or what to say instead."""
    try:
        hits = _find(hass, entry, asker, what, part=part)
    except ValueError:
        return _UNREADABLE
    if not hits:
        return UNKNOWN
    found = _permitted(hass, entry, asker, hits)
    if isinstance(found, Reply):
        return found
    if len(found) > 1:
        return Reply(
            Result.ANSWERED, f"There's {_listed(found)}. Ask about one of them by its name."
        )
    return found[0].asset


def _owner(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker) -> bool:
    """Whether they are told what the household keeps for itself. ``ValueError`` if unreadable."""
    setup = people_setup(household_content(entry) or {}).get(asker.person_id or "")
    return (setup is not None and setup.effective_role == HOUSEHOLD_ROLE) or _may_change(
        hass, entry, asker
    )


def _may_change(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker) -> bool:
    """Whether they may change Assets, and so see all that is recorded."""
    return allowed(
        hass,
        entry,
        asker,
        owner=OWNER_HOME,
        capability=CAPABILITY_ASSETS,
        resource=own_resource(CAPABILITY_ASSETS, OWNER_HOME),
        operation=OPERATION_CONTROL,
    )


def about_asset(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, what: str, *, part: bool = False
) -> Reply:
    """What the household wrote about it for this asker; ``UNKNOWN`` if nothing is called that."""
    asset = _one(hass, entry, asker, what, part=part)
    if isinstance(asset, Reply):
        return asset
    try:
        owner = _owner(hass, entry, asker)
    except ValueError:
        return _UNREADABLE
    if text := asset.description_for(owner=owner):
        return Reply(Result.ANSWERED, text)
    where = f", but it {belongs}" if (belongs := _belongs(hass, asset)) else ""
    return Reply(Result.ANSWERED, f"Nothing is written about {asset.name} yet{where}.")


def _reading(purpose: str) -> str:
    return _SPOKEN.get(purpose, purpose.replace("_", " "))


def _says(asset: Asset, key: str) -> str:
    """One line of its care profile as a sentence of its own, or nothing."""
    line = (asset.profile or {"says": {}})["says"].get(key)
    text = line["text"] if line else ""
    return f" {text}{'' if text.endswith(('.', '!', '?')) else '.'}" if text else ""


def asset_condition(entry: HTBWConfigEntry, asset: Asset) -> str:
    """Its status in words, with the readings that cause it and why each matters for it."""
    watch = entry.runtime_data.asset_watch
    found = watch.found.get(asset.asset_id) if watch is not None else None
    name = the(asset.name)
    if found is None or (found.status is Status.UNKNOWN and not found.reasons):
        return f"I can't tell how {name} is: no environment limits are set for it."
    if found.status is Status.GREEN:
        return f"{sentence(name)} is green. Every reading is good for it."
    causes = [r for r in found.reasons if r.status is found.status]
    said = [
        sentence(_STANDS[r.why].format(_reading(r.purpose)))
        + "."
        + (_says(asset, r.purpose) if r.why != "missing" else "")
        for r in causes[:_MOST]
    ]
    start = (
        f"I can't tell how {name} is."
        if found.status is Status.UNKNOWN
        else f"{sentence(name)} is {found.status.value}."
    )
    rest = " Its page shows the rest." if len(causes) > _MOST else ""
    return f"{start} {' '.join(said)}{rest}"


def asset_care_text(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, asset: Asset) -> str:
    """What its care profile says for this asker. ``ValueError`` if who they are can't be read."""
    content = household_content(entry) or {}
    well = _says(asset, WELL).strip()
    told = _owner(hass, entry, asker) or asker.person_id in asset_caretakers(
        content, asset.asset_id
    )
    lines = [
        f"{sentence(_reading(p))}: {limit_words(asset.limits[p])}.{_says(asset, p)}"
        for p in PURPOSES
        if told and asset.limits.get(p, NOT_APPLICABLE) != NOT_APPLICABLE
    ]
    if not well and not lines:
        return f"Nothing is written yet about how to care for {the(asset.name)}."
    rest = ["Its page has the rest."] if len(lines) > _MOST else []
    return " ".join([*([well] if well else []), *lines[:_MOST], *rest])


def _day(day: date) -> str:
    return f"{day:%B} {day.day}, {day.year}"


def _roots(text: str) -> set[str]:
    words = (word for word in plain(text).split() if len(word) > 2)
    return {root for word in words if len(root := _ENDING.sub("", word)) > 2}


def _stands(duty: Duty) -> str:
    """When one duty is due, as a sentence part."""
    if duty.condition is Condition.UNKNOWN or duty.due is None:
        return "nobody has said when it's due"
    if duty.condition is Condition.OVERDUE:
        return f"it's been overdue since {_day(duty.due)}"
    return f"it's due on {_day(duty.due)}"


def asset_duties_text(asset: Asset, asked: str = "", *, last: bool = False) -> str:
    """When care was last given and is due, for the duties asked about or for all.

    Who did it, what it cost and notes stay on its page.
    """
    duties = standing(asset.duties, dt_util.now().date())
    name = the(asset.name)
    if not duties:
        return f"No regular care is set up for {name}."
    wanted = _roots(asked)
    found = [one for one in duties if _roots(one.name) & wanted] if wanted else duties
    missing = f"I have no record of that for {name}. " if not found else ""
    said = []
    for one in (found or duties)[:_MOST]:
        given = f"last done on {_day(one.last)}" if one.last else "never recorded as done"
        due = "" if one.condition is Condition.FINISHED else _stands(one)
        parts = [given, due] if last else [due or "done", given]
        said.append(f"{sentence(one.name)}: {', and '.join(filter(None, parts))}.")
    rest = " Its page has the rest." if len(found or duties) > _MOST else ""
    return f"{missing}{' '.join(said)}{rest}"


def asset_away_text(asset: Asset) -> str:
    """That it is checked out and until when, or nothing. Who has it is never part of it."""
    if (out := away(asset.custody)) is None:
        return ""
    name = sentence(the(asset.name))
    since = f"{name} has been checked out since {_day(out.since)}"
    if out.expected is None:
        return f"{since}. Nobody has said when it's due back."
    late = out.expected < dt_util.now().date()
    return f"{since}, and {'was due' if late else 'is due'} back on {_day(out.expected)}."


def _who_has(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, asset: Asset) -> str:
    """Who it was checked out to, for whoever may change Assets."""
    if not (text := asset_away_text(asset)):
        return f"{sentence(the(asset.name))} isn't checked out."
    if not _may_change(hass, entry, asker):
        return f"{text} I can't tell you who has it."
    holder = next(one["holder"] for one in asset.custody.values() if one["closed"] is None)
    return f"{holder} has it. {text}"


def _all_away(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker) -> Reply:
    """Every Asset that is checked out, of those the asker may hear about."""
    try:
        permitted = _permitted(hass, entry, asker, _known(hass, entry))
    except ValueError:
        return _UNREADABLE
    if isinstance(permitted, Reply):
        return permitted
    said = [text for k in permitted if (text := asset_away_text(k.asset))]
    rest = f" And {len(said) - MAX_VALUES} more." if len(said) > MAX_VALUES else ""
    text = " ".join(said[:MAX_VALUES]) + rest
    return Reply(Result.ANSWERED, text or "None of the home's assets is checked out.")


def _all_due(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker) -> Reply:
    """Every Asset's care that is due, of those the asker may hear about."""
    try:
        known = _known(hass, entry)
    except ValueError:
        return _UNREADABLE
    permitted = _permitted(hass, entry, asker, known)
    if isinstance(permitted, Reply):
        return permitted
    today = dt_util.now().date()
    due = [
        (one.due or today, k.asset.name, one)
        for k in permitted
        for one in standing(k.asset.duties, today)
        if one.condition in (Condition.DUE, Condition.OVERDUE)
    ]
    if not due:
        return Reply(Result.ANSWERED, "No care is due for the home's assets.")
    due.sort(key=lambda row: row[:2])
    said = [f"{one.name} for {the(name)}: {_stands(one)}." for _, name, one in due[:MAX_VALUES]]
    rest = f" And {len(due) - MAX_VALUES} more." if len(due) > MAX_VALUES else ""
    return Reply(Result.ANSWERED, " ".join(sentence(one) for one in said) + rest)


def asset_facts(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, what: str) -> Reply:
    """All that this asker may hear about an Asset, for the AI to answer from."""
    reply = about_asset(hass, entry, asker, what, part=True)
    asset = _one(hass, entry, asker, what, part=True)
    if reply.result is not Result.ANSWERED or isinstance(asset, Reply):
        return reply
    try:
        care = asset_care_text(hass, entry, asker, asset)
    except ValueError:
        return _UNREADABLE
    duties = f"\nIts care duties: {asset_duties_text(asset)}" if asset.duties else ""
    duties += f"\n{out}" if (out := asset_away_text(asset)) else ""
    return Reply(
        Result.ANSWERED,
        f"{reply.text}\nIts condition now: {asset_condition(entry, asset)}\nIts care: {care}"
        f"{duties}",
    )


async def async_where_asset(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, what: str
) -> Reply:
    """Where its tracker says it is, and where it belongs when that is somewhere else.

    Without a tracker, only where it belongs, which isn't a claim that it is there now.
    """
    try:
        hits = _find(hass, entry, asker, what, part=False)
    except ValueError:
        return _UNREADABLE
    if not hits:
        return UNKNOWN
    found = _permitted(hass, entry, asker, hits)
    if isinstance(found, Reply):
        return found
    said = []
    for known in found[:MAX_VALUES]:
        asset, belongs = known.asset, _belongs(hass, known.asset)
        tracker = asset_tracker(hass, asset)
        if tracker is None or not readable(asker, tracker.entity_id):
            said.append(f"{sentence(asset.name)} {belongs or 'has no room of its own'}.")
            said.append(asset_away_text(asset))
            continue
        said.append(await async_where(hass, sentence(the(asset.name)), tracker))
        if belongs is not None and current_room(hass, tracker) != asset.area_id:
            said.append(f"It {belongs}.")
        said.append(asset_away_text(asset))
    return Reply(Result.ANSWERED, " ".join(filter(None, said)))


async def async_asset_by_words(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, text: str
) -> Reply:
    """Answer how an Asset is, how to care for it and what it is, by its whole name."""
    said = plain(text)
    if found := _ABOUT.match(said):
        return about_asset(hass, entry, asker, found["what"])
    if _DUE.match(said):
        return _all_due(hass, entry, asker)
    if _ALL_AWAY.match(said):
        return _all_away(hass, entry, asker)
    if out := _AWAY.match(said):
        groups = out.groupdict()
        asked = next(one for one in groups.values() if one)
        asset = _one(hass, entry, asker, asked, part=False)
        if isinstance(asset, Reply):
            return asset
        if groups["who"]:
            return Reply(Result.ANSWERED, _who_has(hass, entry, asker, asset))
        none = f"{sentence(the(asset.name))} isn't checked out."
        return Reply(Result.ANSWERED, asset_away_text(asset) or none)
    last = _LAST.match(said)
    if match := last or _NEXT.match(said):
        groups = match.groupdict()
        asset = _one(hass, entry, asker, groups["what"] or groups["thing"], part=False)
        if isinstance(asset, Reply):
            return asset
        duty = next((groups[k] for k in ("duty", "did", "need") if groups.get(k)), "")
        return Reply(Result.ANSWERED, asset_duties_text(asset, duty, last=last is not None))
    how, care = _HOW.match(said), _CARE.match(said)
    if (match := how or care) is None:
        return UNKNOWN
    what = next(group for group in match.groups() if group)
    asset = _one(hass, entry, asker, what, part=False)
    if isinstance(asset, Reply):
        return asset
    if how:
        return Reply(Result.ANSWERED, asset_condition(entry, asset))
    try:
        return Reply(Result.ANSWERED, asset_care_text(hass, entry, asker, asset))
    except ValueError:
        return _UNREADABLE


def has_assets(entry: HTBWConfigEntry) -> bool:
    """Whether there is anything to ask about."""
    try:
        return bool(assets(household_content(entry) or {}))
    except ValueError:
        return False
