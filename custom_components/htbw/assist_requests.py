"""What BehavesWell can do when it is asked, in Assist or by voice (WP-60; DL-285, DL-287).

One place for every operational request, whoever understood it: BehavesWell's own reading of
the words (``assist_words``) or the home's AI source through BehavesWell's tools
(``assist_tools``). Each operation decides permission with the same engine the pages use and
answers from what is true now, so it can never say or do more here than it would there.

- **Who asks.** Somebody signed in, or known by their PIN, needs only their role's permission
  (DL-258). Anybody else is Guest, and what confirms who asks is not for them.
- **Refused is final.** A refusal is never passed to another assistant.
- **Now, then history.** Where something was last seen is always said to be the past.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import StrEnum
from functools import partial

from homeassistant.auth.models import User
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.const import (
    ATTR_FRIENDLY_NAME,
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_HOME,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_translate_state
from homeassistant.util import dt as dt_util

from .assets import CAPABILITY_ASSETS
from .assist_records import assist_records
from .assist_words import (
    Kind,
    plain,
    possessive,
    read,
    sentence,
    short_names,
    stems,
    the,
    words_of,
)
from .authorization import ATTR_PERSON_ID, PERSON_DOMAIN, linked_person_id
from .commissioning import merged_by_area, merged_places, place_records
from .environment import NATIVE_PURPOSES
from .function_permissions import (
    OPERATION_CONTROL,
    OPERATION_VIEW,
    FunctionOutcome,
    evaluate_function,
)
from .home_resources import NamedResources
from .models import HTBWConfigEntry
from .operational_trust_setup import subject_vocabulary
from .person_lifecycle import acts_as_caretaker, trust_content
from .person_setup import household_content
from .placement import integration_name
from .policy_evaluation import CurrentIdentity, IdentityState, Outcome, evaluate_access
from .posture_control import (
    ActingAs,
    PostureControlError,
    async_set_posture,
    current_posture_id,
    household_catalog,
    participating_places,
)
from .room_postures import FUNCTION_ROOM_POSTURE, active_postures
from .security_levels import (
    BAND_HIGH,
    BAND_MODERATE,
    BAND_VERY_HIGH,
    BANDS,
    OWNER_HOME,
    OWNER_PLACE,
    own_capability,
    own_resource,
)
from .tracker_evidence import (
    current_room,
    device_group,
    own_trackers,
    reports_room,
    room_named,
    room_sensor_ids,
)

FUNCTION_SHARED_TRACKERS = "shared_trackers"
# How far back "last seen" looks: what Home Assistant keeps in detail unless told otherwise.
LAST_SEEN_DAYS = 10
MAX_VALUES = 12
_NOBODY = "assist"


class Result(StrEnum):
    """How a request ended."""

    ANSWERED = "answered"
    REFUSED = "refused"  # never passed on
    UNKNOWN = "unknown"  # not something BehavesWell does


@dataclass(frozen=True, slots=True)
class Reply:
    """What to say. ``identify``: knowing who asks could change the answer.

    ``sources`` names what the answer was read from, for whoever asks where it came from.
    ``service`` is the kind of service that answered.
    ``aloud`` is what a voice request hears instead, which may be nothing (DL-302).
    """

    result: Result
    text: str = ""
    identify: bool = False
    which_room: bool = False
    more: bool = False  # It ends with a question, so a voice device listens again.
    sources: tuple[str, ...] = ()
    service: str = ""
    aloud: str | None = None


UNKNOWN = Reply(Result.UNKNOWN)
_WHICH_ROOM = Reply(Result.ANSWERED, "Which room do you mean?", which_room=True)


@dataclass(frozen=True, slots=True)
class Asker:
    """Who is asking and where. ``user`` is their own account, or the shared screen's.

    ``band`` is how sure that is, for somebody recognized by evidence in the Room (DL-289).
    Without it a known Person signed in or gave their PIN, and only their role counts.
    """

    person_id: str | None = None
    user: User | None = None
    voice: bool = False
    area_id: str | None = None
    band: str | None = None
    # What told so, for "Who am I?": their own voice's Match Level, and whether devices did.
    match: str | None = None
    devices: bool = False
    satellite_id: str | None = None
    # Why nobody is known, for a voice request: a code ``speaker`` gives.
    why: str | None = None

    @property
    def identity(self) -> CurrentIdentity:
        """What the evidence established, for the permission engine."""
        if self.person_id is None or self.band is None:
            return CurrentIdentity()
        return CurrentIdentity(IdentityState.KNOWN, self.person_id, self.band)


@dataclass(frozen=True, slots=True)
class Room:
    """A Place as people name it: its own name first, and every Area it stands for."""

    place_id: str
    names: tuple[str, ...]
    areas: tuple[str, ...]


UNSURE = "I'm not sure enough that it's you asking. Please ask in the app, where you're signed in."


def signed_in(asker: Asker) -> Asker:
    """The same Person if nothing had to be confirmed: tells a role's no from being unsure."""
    return replace(asker, band=None)


def refused(text: str, asker: Asker) -> Reply:
    """A refusal, which a PIN might change while nobody is known."""
    return Reply(Result.REFUSED, text, identify=asker.person_id is None)


# --- Permission -----------------------------------------------------------------------------


def allowed(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    asker: Asker,
    *,
    owner: str,
    capability: str,
    resource: str,
    operation: str,
) -> bool:
    """Whether the asker may do this now, by the one permission engine."""
    household, trust = household_content(entry), trust_content(entry.runtime_data.stores)
    catalog = household_catalog(entry)
    if asker.person_id is not None and asker.band is None:
        return (
            evaluate_function(
                household,
                trust,
                catalog,
                resolved_person_id=asker.person_id,
                function=capability,
                operation=operation,
            ).outcome
            is FunctionOutcome.ROLE_PERMITS
        )
    return (
        evaluate_access(
            household,
            trust,
            catalog,
            who=asker.identity,
            owner=owner,
            capability=capability,
            resource=resource,
            operation=operation,
        ).outcome
        is Outcome.PERMITTED
    )


def readable(asker: Asker, entity_id: str) -> bool:
    """Home Assistant's own permission for the account, where there is one."""
    return asker.user is None or asker.user.permissions.check_entity(entity_id, POLICY_READ)


# --- Rooms ----------------------------------------------------------------------------------


def rooms(hass: HomeAssistant, entry: HTBWConfigEntry) -> list[Room]:
    """Every Place set up in BehavesWell; an Area of a Merged Place means that Place."""
    registry = ar.async_get(hass)

    def _names(area_id: str) -> list[str]:
        area = registry.async_get_area(area_id)
        return [area.name, *sorted(area.aliases)] if area is not None else []

    result = [
        Room(
            merged.merged_id,
            (record.title, *(n for a in merged.area_ids for n in _names(a))),
            tuple(merged.area_ids),
        )
        for record, merged in merged_places(entry)
        if merged is not None
    ]
    members = merged_by_area(entry)
    result += [
        Room(record.key, tuple(names), (record.key,))
        for record in place_records(entry)
        if record.key not in members and (names := _names(record.key))
    ]
    return result


def room_of(hass: HomeAssistant, entry: HTBWConfigEntry, area_id: str | None) -> Room | None:
    """The Place an Area belongs to."""
    return next((r for r in rooms(hass, entry) if area_id in r.areas), None)


# --- A Room's current values ----------------------------------------------------------------


def value_in_words(hass: HomeAssistant, state: State) -> str:
    """A state in words: rounded, translated, and with its unit."""
    if state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        return "not available"
    text = state.state
    if state.domain == "sensor" and "sensor" in hass.config.components:
        from homeassistant.components.sensor import async_rounded_state  # noqa: PLC0415

        text = async_rounded_state(hass, state.entity_id, state)
    if unit := state.attributes.get(ATTR_UNIT_OF_MEASUREMENT):
        return f"{text}{'' if unit == '%' else ' '}{unit}"
    found = er.async_get(hass).async_get(state.entity_id)
    said = async_translate_state(
        hass,
        text,
        state.domain,
        found.platform if found else None,
        found.translation_key if found else None,
        state.attributes.get("device_class"),
    )
    return said.lower() if said.isascii() else said


def source_of(hass: HomeAssistant, state: State, *, named: bool = False) -> str | None:
    """The integration a value comes from; ``named`` adds the device or entity itself.

    An entity that isn't registered has no integration to name, only its own name.
    """
    found = er.async_get(hass).async_get(state.entity_id)
    source = integration_name(hass, found.platform) if found is not None else None
    if not named:
        return source
    return f"{source} ({state.name})" if source else state.name


def capability_label(capability: str) -> str:
    """A capability in plain words, for a sentence."""
    return capability.split(".")[-1].replace("_", " ")


def room_groups(hass: HomeAssistant, entry: HTBWConfigEntry, room: Room) -> list[NamedResources]:
    """What is set up there, and the Area's own temperature and humidity. ``ValueError``."""
    trust = trust_content(entry.runtime_data.stores)
    if trust is None:
        raise ValueError("The household's records cannot be read")
    _, groups = subject_vocabulary(hass, entry, trust, f"place:{room.place_id}")
    held = {r for g in groups for r in g.resources}
    registry = er.async_get(hass)
    for area_id in room.areas:
        area = ar.async_get(hass).async_get_area(area_id)
        for capability, field in NATIVE_PURPOSES.items():
            entity_id = getattr(area, field, None)
            found = registry.async_get(entity_id) if entity_id else None
            key = found.id if found is not None else entity_id
            if key and key not in held:
                held.add(key)
                groups.append(NamedResources("", capability, (key,)))
    return [g for g in groups if not any(own_capability(r) for r in g.resources)]


def _called(hass: HomeAssistant, groups: list[NamedResources], what: str) -> list[NamedResources]:
    """What was asked for: by a name the household gave it or its capability, then by part of one.

    One or several make no difference: "shades" is what the household called "Shade". Last
    comes a single device by its own name, such as "piano shade".
    """
    wanted = words_of(what)
    if not wanted:
        return []
    names = [
        (g, [words_of(n) for n in (g.name, *g.also_called, capability_label(g.capability))])
        for g in groups
    ]
    if exact := [g for g, known in names if wanted in known]:
        return exact
    if part := [g for g, known in names if any(wanted <= name for name in known)]:
        return part
    registry = er.async_get(hass)
    result: list[NamedResources] = []
    for group in groups:
        for resource in group.resources:
            found = registry.entities.get_entry(resource)
            state = hass.states.get(found.entity_id if found is not None else resource)
            name = state.attributes.get(ATTR_FRIENDLY_NAME, "") if state is not None else ""
            if wanted <= words_of(name):
                result.append(NamedResources(name, group.capability, (resource,)))
    return result


def _asset_name(hass: HomeAssistant, device_id: str) -> str | None:
    device = dr.async_get(hass).async_get(device_id)
    return (device.name_by_user or device.name) if device is not None else None


def room_values(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    asker: Asker,
    room: Room,
    what: str | None = None,
    *,
    count: bool = False,
) -> Reply:
    """What the devices of a Room say now: everything, or one name or capability.

    ``count`` also says how many there are, of those the asker may see.
    """
    try:
        groups = room_groups(hass, entry, room)
    except ValueError:
        return Reply(Result.REFUSED, "BehavesWell can't read its settings right now.")
    if what is not None:
        groups = _called(hass, groups, what)
        if not groups:
            return Reply(
                Result.ANSWERED, f"Nothing called {plain(what)} is set up in {the(room.names[0])}."
            )
    if not groups:
        return Reply(Result.ANSWERED, f"Nothing is set up in {the(room.names[0])} yet.")
    registry = er.async_get(hass)
    said: list[str] = []
    each: dict[str, str] = {}
    sources: dict[str, None] = {}
    withheld = unsure = False
    for group in groups:
        things: list[str] = []
        for resource in group.resources:
            found = registry.entities.get_entry(resource)
            state = hass.states.get(found.entity_id if found is not None else resource)
            # An Asset has no value to say: what it is called is the answer.
            thing = _asset_name(hass, resource) if group.capability == CAPABILITY_ASSETS else None
            if state is None and thing is None:
                continue
            may = partial(
                allowed,
                hass,
                entry,
                owner=OWNER_PLACE,
                capability=group.capability,
                resource=resource,
                operation=OPERATION_VIEW,
            )
            if not (may(asker) and (state is None or readable(asker, state.entity_id))):
                withheld = True
                unsure = unsure or (asker.band is not None and may(signed_in(asker)))
                continue
            name = group.name or capability_label(group.capability).capitalize()
            if thing is not None or state is None:
                things.append(thing or name)
                each[resource] = thing or name
                continue
            if len(group.resources) > 1:
                name = f"{name} ({state.attributes.get(ATTR_FRIENDLY_NAME, state.entity_id)})"
            value = value_in_words(hass, state)
            said.append(f"{name}: {value}")
            if (source := source_of(hass, state, named=True)) is not None:
                sources[source] = None
            each[resource] = f"{state.attributes.get(ATTR_FRIENDLY_NAME, name)}: {value}"
        if things:
            others = len(things) - MAX_VALUES
            things = things[:MAX_VALUES] + ([f"{others} more"] if others > 0 else [])
            named = " and ".join(filter(None, (", ".join(things[:-1]), things[-1])))
            said.append(f"{group.name}: {named}")
    place = the(room.names[0])
    if not said:
        if unsure:
            return refused(UNSURE, asker)
        if withheld:
            return refused(f"I can't tell you that about {place}.", asker)
        return Reply(Result.ANSWERED, f"Nothing in {place} is reporting right now.")
    if count:
        said = list(each.values())
    more = f", and {len(said) - MAX_VALUES} more" if len(said) > MAX_VALUES else ""
    if count:
        number = f"There {'is' if len(said) == 1 else 'are'} {len(said)}"
        seen = " that you can see" if withheld else ""
        return Reply(
            Result.ANSWERED,
            f"{number} in {place}{seen}: {', '.join(said[:MAX_VALUES])}{more}.",
            sources=tuple(sources)[:MAX_VALUES],
        )
    return Reply(
        Result.ANSWERED,
        f"In {place}, {', '.join(said[:MAX_VALUES])}{more}.",
        sources=tuple(sources)[:MAX_VALUES],
    )


# --- Room Posture ---------------------------------------------------------------------------


def posture_names(entry: HTBWConfigEntry) -> dict[str, str]:
    """Each posture's name now, by identifier; empty when they can't be read."""
    try:
        return {p.posture_id: p.shown_name for p in active_postures(household_content(entry) or {})}
    except ValueError:
        return {}


def _uses_postures(entry: HTBWConfigEntry, room: Room) -> bool:
    return any(area in participating_places(entry) for area in room.areas)


def _posture_allowed(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, operation: str
) -> bool:
    return allowed(
        hass,
        entry,
        asker,
        owner=OWNER_PLACE,
        capability=FUNCTION_ROOM_POSTURE,
        resource=own_resource(FUNCTION_ROOM_POSTURE, OWNER_PLACE),
        operation=operation,
    )


def room_posture(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, room: Room) -> Reply:
    """The Room's current posture."""
    place = the(room.names[0])
    if not _uses_postures(entry, room):
        return Reply(Result.ANSWERED, sentence(f"{place} doesn't use Room Postures."))
    if not any(
        _posture_allowed(hass, entry, asker, o) for o in (OPERATION_VIEW, OPERATION_CONTROL)
    ):
        return refused(f"I can't tell you {place}'s posture.", asker)
    name = posture_names(entry).get(current_posture_id(entry, room.place_id) or "")
    if name is None:
        return Reply(Result.ANSWERED, sentence(f"{place} has no posture right now."))
    return Reply(Result.ANSWERED, sentence(f"{place} is in {name}."))


async def async_change_posture(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, room: Room, posture_id: str
) -> Reply:
    """Change it, as the Place's Overview does: checked again as it is saved."""
    place = the(room.names[0])
    name = posture_names(entry).get(posture_id)
    if name is None:
        return Reply(Result.ANSWERED, "There's no Room Posture called that.")
    if not _uses_postures(entry, room):
        return Reply(Result.ANSWERED, sentence(f"{place} doesn't use Room Postures."))
    acting = ActingAs(
        asker.person_id,
        asker.user.id if asker.user is not None else _NOBODY,
        lambda: _posture_allowed(hass, entry, asker, OPERATION_CONTROL),
    )
    if not acting.permits():
        return refused(f"You can't change {place}'s posture.", asker)
    if current_posture_id(entry, room.place_id) == posture_id:
        return Reply(Result.ANSWERED, sentence(f"{place} is already in {name}."))
    try:
        await async_set_posture(hass, entry, acting, room.place_id, posture_id)
    except PostureControlError:
        return Reply(Result.REFUSED, f"I couldn't change {place}. Nothing was changed.")
    return Reply(Result.ANSWERED, sentence(f"{place} is now in {name}."))


# --- Finding something ----------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Thing:
    label: str
    names: frozenset[str]
    tracker: er.RegistryEntry
    own: bool = False


def people_names(hass: HomeAssistant) -> dict[str, str]:
    """Every Person Home Assistant has, by identifier."""
    return {
        s.attributes[ATTR_PERSON_ID]: s.name
        for s in hass.states.async_all(PERSON_DOMAIN)
        if s.attributes.get(ATTR_PERSON_ID)
    }


def native_name(hass: HomeAssistant, tracker: er.RegistryEntry) -> str:
    state = hass.states.get(tracker.entity_id)
    return state.name if state is not None else (tracker.name or tracker.original_name or "")


def _persons_things(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker) -> list[_Thing]:
    """The asker's own devices, and those of whom they look after."""
    if asker.person_id is None:
        return []
    records = assist_records(trust_content(entry.runtime_data.stores) or {})
    registry = er.async_get(hass)
    result: list[_Thing] = []
    for person_id, person in people_names(hass).items():
        own = person_id == asker.person_id
        if not own and not (
            asker.user is not None and acts_as_caretaker(hass, entry, asker.user, person_id)
        ):
            continue
        given = records[person_id].names if person_id in records else {}
        for entity_id, key in own_trackers(hass, person_id).items():
            if (tracker := registry.async_get(entity_id)) is None:
                continue
            native = native_name(hass, tracker)
            called = given.get(key) or native
            names = short_names(called, person) | short_names(native, person)
            whose = "Your" if own else f"{person}'s"
            short = min(short_names(called, person), key=len)
            result.append(
                _Thing(
                    f"{whose} {short}",
                    names if own else frozenset(possessive(person, n) for n in names) | {native},
                    tracker,
                    own,
                )
            )
    return result


def shared_trackers(hass: HomeAssistant) -> list[er.RegistryEntry]:
    """Trackers on things: on no Person, nor another report of a device that is on one."""
    registry = er.async_get(hass)
    on_people = {
        key
        for person_id in people_names(hass)
        for entity_id in own_trackers(hass, person_id)
        if (tracker := registry.async_get(entity_id)) is not None
        for key in (tracker.id, device_group(hass, tracker))
        if key is not None
    }
    result: dict[str, er.RegistryEntry] = {}
    for tracker in registry.entities.values():
        if tracker.domain != "device_tracker" or tracker.disabled_by is not None:
            continue
        group = device_group(hass, tracker) or tracker.id
        if not {tracker.id, group} & on_people and reports_room(hass, tracker):
            result.setdefault(group, tracker)
    return list(result.values())


def clock(at: datetime) -> str:
    """A local time in words: "9:05 AM"."""
    local = dt_util.as_local(at)
    return f"{local.hour % 12 or 12}:{local.minute:02d} {'AM' if local.hour < 12 else 'PM'}"


def when_was(at: datetime, now: datetime) -> str:
    """A time in the last days in words: "yesterday at 9:05 AM"."""
    local, today = dt_util.as_local(at), dt_util.as_local(now).date()
    days = (today - local.date()).days
    if days == 0:
        return f"at {clock(at)}"
    day = "yesterday" if days == 1 else f"{local:%A, %B} {local.day}"
    return f"{day} at {clock(at)}"


async def _async_last_seen(
    hass: HomeAssistant, tracker: er.RegistryEntry
) -> tuple[str, datetime] | None:
    """The last Room it was in and when it left, from Home Assistant's own history."""
    if "recorder" not in hass.config.components:
        return None
    from homeassistant.components.recorder import get_instance, history  # noqa: PLC0415

    now = dt_util.utcnow()
    found: list[tuple[datetime, str]] = []
    for sensor in room_sensor_ids(hass, tracker):
        changes = await get_instance(hass).async_add_executor_job(
            partial(
                history.state_changes_during_period,
                hass,
                now - timedelta(days=LAST_SEEN_DAYS),
                None,
                sensor,
                no_attributes=True,
                descending=True,
                limit=200,
            )
        )
        left = now
        for state in changes.get(sensor, []):
            if (area := room_named(hass, state)) is not None:
                found.append((left, area))
                break
            left = state.last_changed
    if not found:
        return None
    at, area_id = max(found)
    room = ar.async_get(hass).async_get_area(area_id)
    return (room.name, at) if room is not None else None


async def _async_where(hass: HomeAssistant, thing: _Thing) -> str:
    return await async_where(hass, thing.label, thing.tracker)


async def async_where(hass: HomeAssistant, label: str, tracker: er.RegistryEntry) -> str:
    """Which Room a tracker is in now, else what is known about where it was."""
    room = current_room(hass, tracker)
    area = ar.async_get(hass).async_get_area(room) if room is not None else None
    if area is not None:
        return f"{label} is in {the(area.name)}."
    seen = await _async_last_seen(hass, tracker)
    history = (
        f" It was last seen in {the(seen[0])} {when_was(seen[1], dt_util.utcnow())}."
        if seen
        else ""
    )
    state = hass.states.get(tracker.entity_id)
    if state is not None and state.state == STATE_HOME:
        return f"{label} is at home, but I can't tell which room right now.{history}"
    return f"I can't find {label[0].lower() + label[1:]} right now.{history}"


def _is_called(wanted: str, names: Iterable[str]) -> bool:
    """Whether one of these is its name, for one or several of them alike."""
    return stems(wanted) in {stems(n) for n in names}


async def async_find(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, what: str) -> Reply:
    """Where something with a tracker is.

    A Person's own devices are only for them and their caretaker. Where a Person is isn't
    answered: nobody has decided who may know (it is refused, so nothing else is asked).
    """
    wanted = plain(what)
    mine = wanted.startswith("my ")
    wanted = wanted.removeprefix("my ").removeprefix("the ")
    if not wanted:
        return UNKNOWN
    try:
        things = _persons_things(hass, entry, asker)
    except ValueError:
        return Reply(Result.REFUSED, "BehavesWell can't read its settings right now.")
    hits = [t for t in things if (t.own or not mine) and _is_called(wanted, t.names)]
    if not hits and mine:
        # "My watch" is "Tom's Watch BLE" while nothing else of theirs is a watch.
        words = words_of(wanted)
        near = {
            device_group(hass, t.tracker) or t.tracker.id: t
            for t in things
            if t.own and any(words <= words_of(n) for n in t.names)
        }
        if len(near) > 1:
            named = " or ".join(sorted(t.label[0].lower() + t.label[1:] for t in near.values()))
            return Reply(Result.ANSWERED, f"Do you mean {named}? Please ask with its full name.")
        hits = list(near.values())
    if hits:
        # Where somebody's own devices are is private, like everything else of their own.
        if asker.band is not None and BANDS.index(asker.band) < BANDS.index(BAND_MODERATE):
            return refused(UNSURE, asker)
        return Reply(Result.ANSWERED, " ".join([await _async_where(hass, t) for t in hits]))
    if mine and asker.person_id is None:
        return refused("I need to know who you are to find that.", asker)
    for person in people_names(hass).values():
        first = person.casefold().split()[0]
        if wanted in (person.casefold(), first):
            return Reply(Result.REFUSED, "I don't tell anyone where a person is.")
        if wanted.startswith((possessive(person, "").casefold(), possessive(first, ""))):
            if not any(plain(native_name(hass, t)) == wanted for t in shared_trackers(hass)):
                return refused("A person's own devices are only for them to find.", asker)
    from .asset_requests import async_where_asset  # noqa: PLC0415
    from .asset_trackers import unattached_trackers  # noqa: PLC0415

    try:
        unattached = unattached_trackers(hass, household_content(entry) or {})
    except ValueError:
        return Reply(Result.REFUSED, "BehavesWell can't read its settings right now.")
    shared = [t for t in unattached if _is_called(wanted, short_names(native_name(hass, t)))]
    if shared:
        may = partial(
            allowed,
            hass,
            entry,
            owner=OWNER_HOME,
            capability=FUNCTION_SHARED_TRACKERS,
            resource=own_resource(FUNCTION_SHARED_TRACKERS, OWNER_HOME),
            operation=OPERATION_VIEW,
        )
        if not may(asker):
            unsure = asker.band is not None and may(signed_in(asker))
            return refused(UNSURE if unsure else "You can't use that here.", asker)
        found = [
            _Thing(native_name(hass, t), frozenset(), t)
            for t in shared
            if readable(asker, t.entity_id)
        ]
        if found:
            return Reply(Result.ANSWERED, " ".join([await _async_where(hass, t) for t in found]))
    asset = await async_where_asset(hass, entry, asker, wanted)
    if asset.result is not Result.UNKNOWN:
        return asset
    if mine:
        return Reply(Result.ANSWERED, f"You don't have a tracker called {wanted}.")
    return UNKNOWN


# --- BehavesWell's own reading ---------------------------------------------------------------


_MATCHES = {"low": "low", "moderate": "moderate", "high": "high", "very_high": "very high"}


def _recognized(asker: Asker, name: str) -> str:
    """Who somebody recognized by evidence is, and what told so (DL-290, DL-293)."""
    match = _MATCHES.get(asker.match or "")
    if match is None:
        return f"You're probably {name}, going by your devices in this room."
    if asker.match == "low":
        return (
            f"You're probably {name}, going by your devices in this room. "
            "Your voice was only a low match."
        )
    sure = "You're" if asker.band in (BAND_HIGH, BAND_VERY_HIGH) else "You're probably"
    where = ", and you have a device in this room" if asker.devices else ""
    return f"{sure} {name}. Your voice was a {match} match{where}."


def who_is_asking(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker) -> Reply:
    """Who BehavesWell takes the asker for, and why (DL-290). Never anybody else in the Room."""
    from .conversation_agents import called  # noqa: PLC0415

    name = (asker.person_id and called(hass, entry, asker.person_id)) or next(
        iter(people_names(hass).get(asker.person_id or "", "").split()), None
    )
    if name is None:
        text = "I can't tell who's asking."
        if asker.user is not None:
            text = "This screen isn't signed in as a person, so I can't tell who's asking."
        return refused(text, asker)
    if asker.band is not None:
        text = _recognized(asker, name)
    elif asker.user is not None and linked_person_id(hass, asker.user) == asker.person_id:
        text = f"You're {name}. You're signed in."
    else:
        text = f"You're {name}. You gave your PIN."
    return Reply(Result.ANSWERED, text)


async def async_by_words(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, text: str
) -> Reply:
    """Answer what BehavesWell understands by itself; ``UNKNOWN`` for anything else."""
    known = rooms(hass, entry)
    asked = read(
        text,
        {plain(n): r.place_id for r in reversed(known) for n in r.names},
        {plain(n): p for p, n in posture_names(entry).items()},
    )
    if asked is None:
        return UNKNOWN
    if asked.kind is Kind.WHO:
        return who_is_asking(hass, entry, asker)
    if asked.kind is Kind.FIND:
        return await async_find(hass, entry, asker, asked.what)
    room = next((r for r in known if r.place_id == asked.room), None)
    if room is None:
        room = room_of(hass, entry, asker.area_id)
    if asked.kind is Kind.VALUES and asked.what:
        if room is None:
            if asked.what in NATIVE_PURPOSES:
                return _WHICH_ROOM
            return UNKNOWN
        try:
            groups = room_groups(hass, entry, room)
        except ValueError:
            groups = []
        if not _called(hass, groups, asked.what):
            return UNKNOWN
        return room_values(hass, entry, asker, room, asked.what, count=asked.count)
    if room is None:
        return _WHICH_ROOM
    if asked.kind is Kind.VALUES:
        return room_values(hass, entry, asker, room)
    if asked.kind is Kind.POSTURE:
        return room_posture(hass, entry, asker, room)
    return await async_change_posture(hass, entry, asker, room, asked.posture or "")
