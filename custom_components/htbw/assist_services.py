"""Calendars, mail, news, weather and lists, when BehavesWell is asked (WP-60; DL-288).

The services are the ones set up for the Entire Home, for the person asking, or for somebody they
look after, by the names the household gave them. As ``assist_requests``: one permission engine,
answers from what is true now, and a refusal that is never passed on.

- **A Person's own** is answered only for that Person, signed in or known by their PIN, and for
  the caretaker looking after them. Nobody else is told that it exists.
- **Home Assistant does it.** Events, forecasts and list items come from and go through Home
  Assistant's own actions, as the account that asked. Nothing is stored here.
- **Mail is a number.** Home Assistant's mail integrations report how many messages there are;
  what is in them is never read.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from typing import Any

import probatio
from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.const import ATTR_FRIENDLY_NAME, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Context, HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_translate_state
from homeassistant.util import dt as dt_util

from .assist_requests import (
    UNKNOWN,
    UNSURE,
    Asker,
    Reply,
    Result,
    allowed,
    clock,
    people_names,
    readable,
    refused,
    rooms,
    signed_in,
    source_of,
    value_in_words,
)
from .assist_service_words import (
    CALENDAR,
    MAIL,
    NEWS,
    SERVICES,
    TODO,
    WEATHER,
    Ask,
    ServiceAsked,
    When,
    read_service,
)
from .assist_words import plain, possessive, sentence, short_names, stems, the
from .function_permissions import OPERATION_CONTROL, OPERATION_VIEW
from .home_resources import NamedResources
from .models import HTBWConfigEntry
from .news_feed import Headline, headlines
from .operational_trust_setup import subject_vocabulary
from .person_connections import connections
from .person_lifecycle import acts_as_caretaker, trust_content
from .security_levels import OWNER_HOME

MAX_EVENTS = 6
MAX_ITEMS = 20
HEADLINES, HEADLINES_EACH = 5, 3
NEXT_DAYS = 30
_WEEK = 7
_FORECASTS = ((1, "daily"), (4, "twice_daily"))
_CREATE_ITEM, _UPDATE_ITEM = 1, 4
_CANNOT_READ = Reply(Result.REFUSED, "BehavesWell can't read its settings right now.")


@dataclass(frozen=True, slots=True)
class Service:
    """One named entry of the Home, the asker, or somebody they look after."""

    owner: str
    group: NamedResources
    label: str
    names: frozenset[tuple[str, ...]]
    own: bool = False
    # The Person whose role counts: the asker, or whom they look after.
    acting: str | None = None


def services(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker) -> list[Service]:
    """Every service this asker could ask about, permitted or not. ``ValueError``."""
    trust = trust_content(entry.runtime_data.stores)
    if trust is None:
        raise ValueError("The household's records cannot be read")
    result: list[Service] = []

    def _add(subject: str, person: str | None, person_id: str | None, *, own: bool) -> None:
        owner, groups = subject_vocabulary(hass, entry, trust, subject)
        for group in groups:
            if group.capability not in SERVICES:
                continue
            called = [group.name, *group.also_called]
            names = {n for one in called for n in short_names(one, person)}
            short = min(short_names(group.name, person), key=len)
            label = the(group.name)
            if person is not None:
                label = f"your {short}" if own else possessive(person, short)
                if not own:
                    first = person.split()[0]
                    names = {possessive(p, n) for p in (person, first) for n in names}
            result.append(
                Service(owner, group, label, frozenset(stems(n) for n in names), own, person_id)
            )

    _add(OWNER_HOME, None, asker.person_id, own=False)
    if asker.person_id is not None:
        for person_id, person in people_names(hass).items():
            own = person_id == asker.person_id
            if own or (
                asker.user is not None and acts_as_caretaker(hass, entry, asker.user, person_id)
            ):
                _add(f"person:{person_id}", person, person_id, own=own)
    return result


def offered(hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker) -> list[str]:
    """The kinds there is something to ask about, for anybody in the home."""
    try:
        found = {s.group.capability for s in services(hass, entry, asker)}
        return [c for c in SERVICES if c in found or _somebody_has(entry, c)]
    except ValueError:
        return []


def _somebody_has(entry: HTBWConfigEntry, capability: str) -> bool:
    trust = trust_content(entry.runtime_data.stores) or {}
    return any(c.active and c.capability == capability for c in connections(trust))


def _chosen(found: list[Service], asked: ServiceAsked) -> list[Service]:
    """Which of them were meant: by name, else the asker's own and the home's."""
    fits = [s for s in found if s.group.capability == asked.capability]
    if asked.name is not None:
        fits = [s for s in fits if asked.name in s.names]
    else:
        fits = [s for s in fits if s.own or s.owner == OWNER_HOME]
    if asked.ours:
        return [s for s in fits if s.owner == OWNER_HOME]
    if asked.mine and (own := [s for s in fits if s.own]):
        return own
    return fits


def _permitted(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    asker: Asker,
    chosen: list[Service],
    operation: str,
) -> list[tuple[Service, State]]:
    """Each entity of these that the asker may use so; one Home Assistant lost is left out."""
    registry = er.async_get(hass)
    result: dict[str, tuple[Service, State]] = {}
    for service in chosen:
        for resource in service.group.resources:
            found = registry.entities.get_entry(resource)
            state = hass.states.get(found.entity_id if found is not None else resource)
            if state is None or state.entity_id in result:
                continue
            may_use = readable(asker, state.entity_id) and (
                operation == OPERATION_VIEW
                or asker.user is None
                or asker.user.permissions.check_entity(state.entity_id, POLICY_CONTROL)
            )
            if may_use and allowed(
                hass,
                entry,
                replace(asker, person_id=service.acting),
                owner=service.owner,
                capability=service.group.capability,
                resource=resource,
                operation=operation,
            ):
                result[state.entity_id] = (service, state)
    return list(result.values())


async def _async_act(
    hass: HomeAssistant,
    asker: Asker,
    domain: str,
    action: str,
    data: dict[str, Any],
    *,
    answer: bool = True,
) -> dict[str, Any] | None:
    """Home Assistant's own action, as the account that asked; None when it failed."""
    context = Context(user_id=asker.user.id if asker.user is not None else None)
    try:
        response = await hass.services.async_call(
            domain, action, data, blocking=True, context=context, return_response=answer
        )
    except HomeAssistantError, ValueError, probatio.Invalid:
        return None
    if not answer:
        return {}
    found = (response or {}).get(data["entity_id"])
    return found if isinstance(found, dict) else None


def _joined(parts: list[str], word: str = "and") -> str:
    return parts[0] if len(parts) == 1 else f"{', '.join(parts[:-1])} {word} {parts[-1]}"


def _limited(parts: list[str], limit: int) -> str:
    more = f", and {len(parts) - limit} more" if len(parts) > limit else ""
    return f"{', '.join(parts[:limit])}{more}"


def _title(state: State, service: Service, several: bool) -> str:
    """What to call one entity: the household's name, and its own where the name has more."""
    if not several:
        return service.label
    return f"{service.label} ({state.attributes.get(ATTR_FRIENDLY_NAME, state.entity_id)})"


def _sources(hass: HomeAssistant, states: list[State]) -> tuple[str, ...]:
    """The integrations read, each once. Not the entity: a mailbox may be named by its address."""
    found = (source_of(hass, state) for state in states)
    return tuple(dict.fromkeys(s for s in found if s is not None))


# --- Calendar -------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Event:
    start: datetime
    end: datetime
    all_day: bool
    title: str
    place: str


def _moment(raw: Any) -> tuple[datetime, bool]:
    """A calendar's start or end in local time, and whether it is only a date."""
    if (day := dt_util.parse_date(str(raw))) is not None and "T" not in str(raw):
        return dt_util.start_of_local_day(day), True
    at = dt_util.parse_datetime(str(raw), raise_on_error=True)
    return dt_util.as_local(at), False


async def _async_events(
    hass: HomeAssistant, asker: Asker, entity_id: str, start: datetime, end: datetime
) -> list[_Event] | None:
    found = await _async_act(
        hass,
        asker,
        CALENDAR,
        "get_events",
        {
            "entity_id": entity_id,
            "start_date_time": start.isoformat(),
            "end_date_time": end.isoformat(),
        },
    )
    if found is None:
        return None
    result = []
    for raw in found.get("events", []):
        begins, all_day = _moment(raw["start"])
        # Its time follows, so a title's own full stop would end the sentence early.
        title = " ".join(str(raw.get("summary") or "").split()).rstrip(". ") or "an untitled event"
        place = " ".join(str(raw.get("location") or "").split())
        result.append(_Event(begins, _moment(raw["end"])[0], all_day, title, place))
    return sorted(result, key=lambda e: e.start)


def _day_name(day: date, today: date) -> str:
    ahead = (day - today).days
    if ahead in (0, 1):
        return ("today", "tomorrow")[ahead]
    if 1 < ahead < _WEEK:
        return f"{day:%A}"
    return f"{day:%A, %B} {day.day}"


def _event_text(event: _Event, first: datetime, *, days: bool, details: bool) -> str:
    """ "Dentist at 9:00 AM", with its day where more than one was asked about."""
    today = dt_util.now().date()
    day = f" {_day_name(max(event.start, first).date(), today)}" if days else ""
    if event.all_day:
        said = f"{event.title}{day} (all day)"
    elif event.start < first:
        said = f"{event.title} until {clock(event.end)}"
    else:
        until = f" to {clock(event.end)}" if details else ""
        said = f"{event.title}{day} at {clock(event.start)}{until}"
    return f"{said}, at {event.place}" if details and event.place else said


async def _async_calendar(
    hass: HomeAssistant,
    asker: Asker,
    entity_id: str,
    label: str,
    asked: ServiceAsked,
    details: bool,
) -> str:
    now = dt_util.now()
    when = asked.when or When(now.date(), 1, "today")
    start = max(now, dt_util.start_of_local_day(when.first))
    end = dt_util.start_of_local_day(when.first + timedelta(days=when.days))
    # Without a day, an empty today is answered with what comes next.
    ahead = asked.ask is Ask.NEXT or asked.when is None
    until = max(end, now + timedelta(days=NEXT_DAYS if asked.ask is Ask.NEXT else _WEEK))
    events = await _async_events(hass, asker, entity_id, start, until if ahead else end)
    if events is None:
        return f"I can't reach {label} right now."
    later = next((e for e in events if e.start > now), None)
    if asked.ask is Ask.NEXT:
        if later is None:
            return f"Nothing is coming up on {label} in the next {NEXT_DAYS} days."
        return f"Next on {label}: {_event_text(later, start, days=True, details=details)}."
    events = [e for e in events if e.start < end]
    if not events:
        nothing = f"Nothing is on {label} {when.said}."
        if ahead and later is not None:
            nothing += f" Next is {_event_text(later, start, days=True, details=details)}."
        return nothing
    said = _limited(
        [_event_text(e, start, days=when.days > 1, details=details) for e in events], MAX_EVENTS
    )
    if asked.ask is Ask.COUNT:
        number = "is 1 event" if len(events) == 1 else f"are {len(events)} events"
        return f"There {number} on {label} {when.said}: {said}."
    return f"On {label} {when.said}: {said}."


# --- Weather --------------------------------------------------------------------------------


def _degrees(value: Any, unit: str) -> str:
    return f"{round(float(value))} {unit}".strip()


def _forecast_text(hass: HomeAssistant, days: list[dict[str, Any]], unit: str) -> str:
    """One day in words, from its one entry or from its day and night."""
    said = []
    if condition := days[0].get("condition"):
        said.append(async_translate_state(hass, str(condition), WEATHER, None, None, None).lower())
    highs = [d["temperature"] for d in days if d.get("temperature") is not None]
    lows = [d["templow"] for d in days if d.get("templow") is not None]
    if highs:
        said.append(f"high {_degrees(max(highs), unit)}")
    if lows or len(highs) > 1:
        said.append(f"low {_degrees(min(lows or highs), unit)}")
    chances = [d["precipitation_probability"] for d in days if d.get("precipitation_probability")]
    if chances:
        said.append(f"{round(max(chances))}% chance of rain or snow")
    return ", ".join(said) or "no details"


async def _async_weather(
    hass: HomeAssistant, asker: Asker, state: State, label: str, asked: ServiceAsked
) -> str:
    today = dt_util.now().date()
    when = asked.when or When(today, 1, "today")
    unit = str(state.attributes.get("temperature_unit") or "")
    said = []
    if when.first == today:
        if state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return f"I can't reach {label} right now."
        warmth = state.attributes.get("temperature")
        now = f" and {_degrees(warmth, unit)}" if warmth is not None else ""
        said.append(f"It's {value_in_words(hass, state)}{now} now.")
    kind = next(
        (k for f, k in _FORECASTS if f & int(state.attributes.get("supported_features") or 0)), None
    )
    found = kind and await _async_act(
        hass, asker, WEATHER, "get_forecasts", {"entity_id": state.entity_id, "type": kind}
    )
    by_day: dict[date, list[dict[str, Any]]] = {}
    for raw in (found or {}).get("forecast") or []:
        by_day.setdefault(_moment(raw["datetime"])[0].date(), []).append(raw)
    for ahead in range(when.days):
        day = when.first + timedelta(days=ahead)
        if day in by_day:
            name = _day_name(day, today)
            said.append(f"{sentence(name)}: {_forecast_text(hass, by_day[day], unit)}.")
    return " ".join(said) or f"I don't have a forecast for {when.said.removeprefix('on ')}."


# --- Mail and news --------------------------------------------------------------------------


def _mail(hass: HomeAssistant, state: State, label: str, asked: ServiceAsked) -> str:
    try:
        count = int(float(state.state))
    except ValueError:
        return f"I can't reach {label} right now."
    said = (
        f"{sentence(label)} has {'no' if count == 0 else count} message{'' if count == 1 else 's'}."
    )
    found = er.async_get(hass).async_get(state.entity_id)
    if asked.unread and count and (found is None or found.platform != "imap"):
        said += " Some may already be read: that's the number your mail service gives me."
    return said


def _linked(story: Headline) -> str:
    """The title as the Assist window shows a link; the title alone without one."""
    title = re.sub(r"([\\\[\]*_`<>])", r"\\\1", story.title)
    return f"[{title}]({story.link})" if story.link else title


def _news(
    hass: HomeAssistant, asker: Asker, state: State, label: str, *, details: bool, several: bool
) -> str:
    """The latest headlines: read out for a voice, links where they can be clicked.

    ``details`` is for the AI: every headline kept, with the feed's own summary and link.
    """
    found = [] if state.state == STATE_UNAVAILABLE else headlines(hass, state)
    if not found:
        return f"There's nothing new from {label} yet."
    name = state.attributes.get(ATTR_FRIENDLY_NAME, label)
    if details:
        lines = []
        for number, story in enumerate(found, 1):
            at = dt_util.as_local(story.at) if story.at else None
            when = f" ({at:%A, %B} {at.day}, {clock(at)})" if at else ""
            link = f" Link: {story.link}" if story.link else ""
            summary = f" Summary: {story.summary}" if story.summary else " No summary."
            lines.append(f"{number}. {story.title}{when}.{summary}{link}")
        return f"The latest from {name}, newest first:\n" + "\n".join(lines)
    said = found[: HEADLINES_EACH if several else HEADLINES]
    if asker.voice:
        return f"The latest from {name}: {' '.join(_stop(h.title) for h in said)}"
    if len(said) == 1:
        text = _linked(said[0])
        return f"The latest from {name}: {text if said[0].link else _stop(text)}"
    return f"The latest from {name}:\n" + "\n".join(f"- {_linked(h)}" for h in said) + "\n"


def _stop(title: str) -> str:
    return title if title.endswith((".", "?", "!")) else f"{title}."


# --- Lists ----------------------------------------------------------------------------------


async def _async_items(
    hass: HomeAssistant, asker: Asker, entity_id: str
) -> list[dict[str, Any]] | None:
    found = await _async_act(
        hass, asker, TODO, "get_items", {"entity_id": entity_id, "status": ["needs_action"]}
    )
    return None if found is None else list(found.get("items", []))


async def _async_list(
    hass: HomeAssistant, asker: Asker, entity_id: str, label: str, asked: ServiceAsked
) -> str:
    if (items := await _async_items(hass, asker, entity_id)) is None:
        return f"I can't reach {label} right now."
    if not items:
        return f"Nothing is on {label}."
    said = _limited([str(i.get("summary") or "an untitled item") for i in items], MAX_ITEMS)
    if asked.ask is Ask.COUNT:
        number = "is 1 thing" if len(items) == 1 else f"are {len(items)} things"
        return f"There {number} on {label}: {said}."
    return f"On {label}: {said}."


async def _async_change_list(
    hass: HomeAssistant, asker: Asker, state: State, label: str, asked: ServiceAsked
) -> Reply:
    """Add to it, or check off; what is there already is not added twice."""
    entity_id = state.entity_id
    needed = _CREATE_ITEM if asked.add else _UPDATE_ITEM
    if not needed & int(state.attributes.get("supported_features") or 0):
        return Reply(Result.ANSWERED, sentence(f"{label} can't be changed from here."))
    if (items := await _async_items(hass, asker, entity_id)) is None:
        return Reply(Result.ANSWERED, f"I can't reach {label} right now. Nothing was changed.")
    held = {stems(str(i.get("summary") or "")): i for i in items}
    changed: list[str] = []
    same: list[str] = []
    failed: list[str] = []
    for item in dict.fromkeys(asked.add or asked.done):
        found = held.get(stems(item))
        if (found is not None) == bool(asked.add):
            same.append(item)
            continue
        if found is None:
            action, data = "add_item", {"item": item}
        else:
            uid = found.get("uid") or found["summary"]
            action, data = "update_item", {"item": uid, "status": "completed"}
        done = await _async_act(
            hass, asker, TODO, action, {"entity_id": entity_id, **data}, answer=False
        )
        (failed if done is None else changed).append(item)
        if done is not None and found is None:
            held[stems(item)] = {"summary": item}
    said = []
    if changed:
        what = _joined(changed)
        said.append(
            f"I added {what} to {label}." if asked.add else f"I checked {what} off {label}."
        )
    if same:
        be = "is" if len(same) == 1 else "are"
        be = f"{be} already" if asked.add else f"{be}n't"
        said.append(sentence(f"{_joined(same, 'and' if asked.add else 'or')} {be} on {label}."))
    if failed:
        said.append(f"I couldn't change {label} for {_joined(failed)}.")
    return Reply(Result.ANSWERED, " ".join(said))


# --- One request ----------------------------------------------------------------------------


async def async_answer(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    asker: Asker,
    asked: ServiceAsked,
    *,
    details: bool = False,
) -> Reply:
    """Answer or do it, for the services that were meant and may be used.

    ``UNKNOWN`` when nothing of the kind is set up for this asker, so the home's AI source or
    the household's other assistant may still know. ``details`` adds what the AI may need.
    """
    try:
        chosen = _chosen(services(hass, entry, asker), asked)
        theirs = asker.person_id is None and _somebody_has(entry, asked.capability)
    except ValueError:
        return _CANNOT_READ
    # "My calendar" on a shared screen is somebody's own, unless that is what the home's is called.
    if theirs and (not chosen or (asked.mine and asked.name is None)):
        return refused("I need to know who you are for that.", asker)
    if not chosen:
        return UNKNOWN
    changes = bool(asked.add or asked.done)
    operation = OPERATION_CONTROL if changes else OPERATION_VIEW
    found = _permitted(hass, entry, asker, chosen, operation)
    if not found:
        registry = er.async_get(hass)
        if not any(
            hass.states.get(e.entity_id if (e := registry.entities.get_entry(r)) else r)
            for s in chosen
            for r in s.group.resources
        ):
            return Reply(Result.ANSWERED, f"I can't reach {chosen[0].label} right now.")
        if asker.band is not None and _permitted(hass, entry, signed_in(asker), chosen, operation):
            return refused(UNSURE, asker)
        verb = "change" if changes else "look at"
        return refused(f"You can't {verb} {_joined([s.label for s in chosen])}.", asker)
    several = {s.label: sum(o is s for o, _ in found) > 1 for s, _ in found}
    named = [(state, _title(state, service, several[service.label])) for service, state in found]
    if changes:
        if len(named) > 1:
            which = _joined([label for _, label in named], "or")
            return Reply(Result.ANSWERED, f"Do you mean {which}? Please say which list.")
        done = await _async_change_list(hass, asker, *named[0], asked)
        return replace(done, sources=_sources(hass, [named[0][0]]))
    said = []
    for state, label in named:
        if asked.capability == CALENDAR:
            said.append(await _async_calendar(hass, asker, state.entity_id, label, asked, details))
        elif asked.capability == WEATHER:
            said.append(await _async_weather(hass, asker, state, label, asked))
        elif asked.capability == MAIL:
            said.append(_mail(hass, state, label, asked))
        elif asked.capability == NEWS:
            said.append(_news(hass, asker, state, label, details=details, several=len(named) > 1))
        else:
            said.append(await _async_list(hass, asker, state.entity_id, label, asked))
    return Reply(
        Result.ANSWERED,
        ("\n" if asked.capability == NEWS and not asker.voice else " ").join(said).strip(),
        sources=_sources(hass, [state for state, _ in named]),
        service=asked.capability,
    )


async def async_service_by_words(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, text: str
) -> Reply:
    """Answer what BehavesWell understands by itself; ``UNKNOWN`` for anything else."""
    try:
        found = services(hass, entry, asker)
    except ValueError:
        found = []
    asked = read_service(
        text,
        {name: s.group.capability for s in found for name in s.names if name},
        {plain(n) for r in rooms(hass, entry) for n in r.names},
        dt_util.now().date(),
    )
    if asked is None:
        return UNKNOWN
    return await async_answer(hass, entry, asker, asked)


async def async_named(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    asker: Asker,
    asked: ServiceAsked,
    name: str | None,
) -> Reply:
    """As the home's AI source asks: a kind, and perhaps which one by its name."""
    if name:
        try:
            found = services(hass, entry, asker)
        except ValueError:
            return _CANNOT_READ
        wanted = stems(name)
        kind = [s for s in found if s.group.capability == asked.capability]
        if any(wanted in s.names for s in kind):
            asked = replace(asked, name=wanted)
        elif asker.person_id is None and _somebody_has(entry, asked.capability):
            return refused("I need to know who you are for that.", asker)
        elif kind:
            there = _joined([s.label for s in kind])
            return Reply(Result.ANSWERED, f"Nothing is called {name}. There is {there}.")
    return await async_answer(hass, entry, asker, asked, details=True)


__all__ = ["async_answer", "async_named", "async_service_by_words", "offered", "services"]
