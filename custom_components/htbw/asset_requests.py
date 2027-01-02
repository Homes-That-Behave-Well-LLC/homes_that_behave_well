"""What the home says about an Asset when it is asked, in Assist or by voice (DL-322; WP-50).

"Tell me about the piano" is answered with what the household wrote about it: the Owner's
description for the Household role and for whoever may change Assets, Guest's for anybody else.
Nothing else of its record is ever said, such as its insurance description, a serial number or why
it matters. "Where is the piano?" is answered with where its
tracker says it is, or where it belongs without one.

It is known by its own name and by what the Rooms and the home call it. Who may hear about it is
decided as on its page, and by each Room's or the home's own choice for it, whichever asks more.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from functools import partial

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr

from .asset_trackers import asset_tracker
from .assets import CAPABILITY_ASSETS, Asset, assets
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


def about_asset(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, what: str, *, part: bool = False
) -> Reply:
    """What the household wrote about it for this asker; ``UNKNOWN`` if nothing is called that."""
    try:
        hits = _find(hass, entry, asker, what, part=part)
        content = household_content(entry) or {}
        setup = people_setup(content).get(asker.person_id or "")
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
    asset = found[0].asset
    owner = (setup is not None and setup.effective_role == HOUSEHOLD_ROLE) or allowed(
        hass,
        entry,
        asker,
        owner=OWNER_HOME,
        capability=CAPABILITY_ASSETS,
        resource=own_resource(CAPABILITY_ASSETS, OWNER_HOME),
        operation=OPERATION_CONTROL,
    )
    if text := asset.description_for(owner=owner):
        return Reply(Result.ANSWERED, text)
    where = f", but it {belongs}" if (belongs := _belongs(hass, asset)) else ""
    return Reply(Result.ANSWERED, f"Nothing is written about {asset.name} yet{where}.")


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
            continue
        said.append(await async_where(hass, sentence(the(asset.name)), tracker))
        if belongs is not None and current_room(hass, tracker) != asset.area_id:
            said.append(f"It {belongs}.")
    return Reply(Result.ANSWERED, " ".join(said))


async def async_asset_by_words(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, text: str
) -> Reply:
    """Answer "Tell me about" something the household keeps as an Asset, by its whole name."""
    found = _ABOUT.match(plain(text))
    return about_asset(hass, entry, asker, found["what"]) if found is not None else UNKNOWN


def has_assets(entry: HTBWConfigEntry) -> bool:
    """Whether there is anything to ask about."""
    try:
        return bool(assets(household_content(entry) or {}))
    except ValueError:
        return False
