"""Turns a Room's lights, shades, fans and the like on, off, up and down (WP-60; DL-305).

For BehavesWell's own reading of the words (``control_words``) and the home's AI source alike.

- **The household's names.** "The lights" is what they named Lights, and "the lamps" what they
  named Lamps. "All the lights" is both.
- **Merged Places.** The name of one of its Rooms means that Room alone. The Merged Place's own
  name, or nobody naming a Room while in it, means every Room of it.
- **Each device by itself.** Permission is decided for every one. What is permitted is done,
  and what is left out is said. Nothing that needs a second approval is done here.
- **Resume levels.** A light that is off comes back to its own level and color
  (``light_levels``). One that is on already is left as it is.

Doors, locks and alarms are never operated from here, and never passed on to be.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from typing import Any

from homeassistant.components.climate import ClimateEntityFeature
from homeassistant.components.cover import CoverEntityFeature
from homeassistant.components.fan import FanEntityFeature
from homeassistant.components.light import (
    ATTR_SUPPORTED_COLOR_MODES,
    brightness_supported,
    color_supported,
    color_temp_supported,
)
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_FRIENDLY_NAME,
    ATTR_SUPPORTED_FEATURES,
    ATTR_TEMPERATURE,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
)
from homeassistant.core import Context, HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er

from .assist_requests import (
    UNKNOWN,
    UNSURE,
    Asker,
    Reply,
    Result,
    Room,
    allowed,
    refused,
    room_of,
    rooms,
    signed_in,
)
from .assist_words import plain, sentence, the, words_of
from .commissioning import load_holder, place_record_for, place_records
from .control_words import COLORS, ControlAsked, Do, protects, read_control
from .function_permissions import OPERATION_CONTROL
from .home_resources import NamedResources
from .light_levels import Look, async_note, look, resume_look
from .models import HTBWConfigEntry
from .operational_trust_setup import shared_resources, subject_vocabulary
from .person_lifecycle import trust_content
from .security_levels import OWNER_PLACE, operation_risk, required_level, split_level
from .vocabulary import RISK_CONVENIENCE

LIGHTING = "lighting"
_MEDIA = "media"
# How long one device has to do it, and how much "dimmer" or "warmer" is.
DEVICE_LIMIT = 10
LIGHT_STEP = 20
DEGREES_STEP = 1
# What anybody calls these, when the household has no such name for them.
_KINDS = {
    LIGHTING: ("light", "lighting"),
    "covers": ("shade", "blind", "curtain", "cover", "drape"),
    "fan": ("fan",),
    "switch": ("switch",),
    "climate": ("thermostat", "heating", "air conditioning", "heat"),
    "humidifier": ("humidifier", "dehumidifier"),
}
_EVERYWHERE = frozenset({"house", "home", "everywhere"})
_WHICH_ROOM = Reply(Result.ANSWERED, "Which room do you mean?", which_room=True)
_UNREADABLE = Reply(Result.REFUSED, "BehavesWell can't read its settings right now.")
_PROTECTED = Reply(Result.REFUSED, "I can't do that yet. Please use its own control.")
_APPROVAL = "That needs a second approval, which isn't available yet, so I left it as it is."


class _CannotError(Exception):
    """The device has no way to do what was asked."""


@dataclass(frozen=True, slots=True)
class _Target:
    """Where: a whole Place, or one Area of a Merged Place."""

    room: Room
    name: str
    area_id: str | None = None


@dataclass(frozen=True, slots=True)
class _Call:
    """One action for one device. ``chosen``: somebody asked for this level or color."""

    domain: str
    service: str
    data: dict[str, Any]
    chosen: bool = False


# --- Where and what -------------------------------------------------------------------------


def _targets(hass: HomeAssistant, entry: HTBWConfigEntry) -> dict[str, _Target]:
    """Every name of a Room or an Area; a Place's own name wins over an Area's."""
    registry = ar.async_get(hass)
    places = rooms(hass, entry)
    result: dict[str, _Target] = {}
    for room in places:
        for area_id in room.areas:
            if (area := registry.async_get_area(area_id)) is None:
                continue
            target = _Target(room, area.name, area_id if len(room.areas) > 1 else None)
            for name in (area.name, *area.aliases):
                result[plain(name).removeprefix("the ")] = target
    for room in places:
        result[plain(room.names[0]).removeprefix("the ")] = _Target(room, room.names[0])
    return result


def _groups(hass: HomeAssistant, entry: HTBWConfigEntry, target: _Target) -> list[NamedResources]:
    """What is set up there. ``ValueError`` if it can't be read."""
    trust = trust_content(entry.runtime_data.stores)
    if trust is None:
        raise ValueError("The household's records cannot be read")
    _, groups = subject_vocabulary(hass, entry, trust, f"place:{target.room.place_id}")
    if target.area_id is None:
        return groups

    # A Merged Place keeps each device with the Room whose Area it is in (``commissioning``).
    try:
        held = load_holder(target.area_id, place_record_for(entry, target.area_id)).groups
    except (KeyError, TypeError) as err:
        raise ValueError("The Room's stored data is invalid") from err
    own = {r for g in shared_resources(hass, held) for r in g.resources}
    return [
        replace(g, resources=there)
        for g in groups
        if (there := tuple(r for r in g.resources if r in own))
    ]


def _state(hass: HomeAssistant, resource: str) -> State | None:
    found = er.async_get(hass).entities.get_entry(resource)
    return hass.states.get(found.entity_id if found is not None else resource)


def _kind(name: str) -> str | None:
    """The capability a common word stands for."""
    wanted = words_of(name)
    return next((c for c, said in _KINDS.items() if any(wanted == words_of(s) for s in said)), None)


def _exactly(hass: HomeAssistant, groups: list[NamedResources], name: str) -> list[NamedResources]:
    """What has just this name: as the household calls it, or a single device's own."""
    wanted = words_of(name)
    if found := [g for g in groups if wanted in [words_of(n) for n in (g.name, *g.also_called)]]:
        return found
    return [
        NamedResources(name, g.capability, (r,))
        for g in groups
        for r in g.resources
        if (state := _state(hass, r)) is not None
        and words_of(state.attributes.get(ATTR_FRIENDLY_NAME, "")) == wanted
    ]


def _find(
    hass: HomeAssistant, groups: list[NamedResources], name: str, *, everything: bool
) -> list[NamedResources]:
    """What a name means there: the household's own names come before anything else."""
    kind, wanted = _kind(name), words_of(name)
    if not wanted:
        return []
    of_kind = [g for g in groups if g.capability == kind]
    if everything and of_kind:
        return of_kind
    if exact := _exactly(hass, groups, name):
        return exact
    known = [(g, [words_of(n) for n in (g.name, *g.also_called)]) for g in groups]
    if part := [g for g, names in known if any(wanted <= n for n in names)]:
        return part
    return of_kind or [
        NamedResources(name, g.capability, (r,))
        for g in groups
        for r in g.resources
        if (state := _state(hass, r)) is not None
        and wanted <= words_of(state.attributes.get(ATTR_FRIENDLY_NAME, ""))
    ]


# --- What each kind of device does ----------------------------------------------------------


def _has(state: State, feature: int) -> bool:
    return bool(state.attributes.get(ATTR_SUPPORTED_FEATURES, 0) & feature)


def _need(possible: bool) -> None:  # noqa: FBT001
    if not possible:
        raise _CannotError


def _colored(held: Look | None) -> dict[str, Any]:
    if held is None:
        return {}
    if held.hs is not None:
        return {"hs_color": list(held.hs)}
    return {"color_temp_kelvin": held.kelvin} if held.kelvin is not None else {}


def _light(state: State, asked: ControlAsked, held: Look | None) -> _Call | None:
    modes = state.attributes.get(ATTR_SUPPORTED_COLOR_MODES)
    now, dims = look(state), brightness_supported(modes)
    is_on = state.state == STATE_ON
    level = asked.level
    if asked.do is Do.OFF or (asked.do is Do.SET and level == 0):
        return _Call("light", "turn_off", {}) if is_on else None
    if asked.do is Do.ON or (asked.do is Do.UP and not is_on):
        if is_on:
            return None
        back = {"brightness_pct": held.level, **_colored(held)} if held and dims else {}
        return _Call("light", "turn_on", back)
    if asked.do is Do.COLOR:
        color = COLORS[asked.color or ""]
        if isinstance(color, int):
            _need(color_temp_supported(modes) or color_supported(modes))
            data: dict[str, Any] = {"color_temp_kelvin": color}
        else:
            _need(color_supported(modes))
            data = {"hs_color": list(color)}
        if not is_on and held is not None:
            data["brightness_pct"] = held.level
        return _Call("light", "turn_on", data, chosen=True)
    _need(dims and asked.do in (Do.SET, Do.UP, Do.DOWN))
    if asked.do is Do.SET:
        back = {} if is_on else _colored(held)
        return _Call("light", "turn_on", {"brightness_pct": level, **back}, chosen=True)
    if now is None:
        return None  # Off already, which is as dim as it gets.
    step = LIGHT_STEP if asked.do is Do.UP else -LIGHT_STEP
    wanted = min(100, max(1, now.level + step))
    if wanted == now.level:
        return None
    return _Call("light", "turn_on", {"brightness_pct": wanted}, chosen=True)


def _cover(state: State, asked: ControlAsked, _held: Look | None) -> _Call | None:
    match asked.do:
        case Do.OPEN | Do.UP:
            _need(_has(state, CoverEntityFeature.OPEN))
            position = state.attributes.get("current_position")
            # One that is partly open still has somewhere to go.
            if state.state == "open" and position in (None, 100):
                return None
            return _Call("cover", "open_cover", {})
        case Do.CLOSE | Do.DOWN:
            _need(_has(state, CoverEntityFeature.CLOSE))
            return None if state.state == "closed" else _Call("cover", "close_cover", {})
        case Do.STOP:
            _need(_has(state, CoverEntityFeature.STOP))
            return _Call("cover", "stop_cover", {})
        case Do.SET:
            _need(_has(state, CoverEntityFeature.SET_POSITION))
            return _Call("cover", "set_cover_position", {"position": asked.level})
    raise _CannotError


def _on_off(state: State, asked: ControlAsked, domain: str) -> _Call | None:
    _need(asked.do in (Do.ON, Do.OFF))
    if (state.state != STATE_OFF) is (asked.do is Do.ON):
        return None
    return _Call(domain, f"turn_{asked.do.value}", {})


def _switch(state: State, asked: ControlAsked, _held: Look | None) -> _Call | None:
    return _on_off(state, asked, "switch")


def _fan(state: State, asked: ControlAsked, _held: Look | None) -> _Call | None:
    if asked.do in (Do.SET, Do.UP, Do.DOWN):
        _need(_has(state, FanEntityFeature.SET_SPEED))
        if asked.do is Do.SET:
            return _Call("fan", "set_percentage", {"percentage": asked.level})
        if asked.do is Do.DOWN and state.state == STATE_OFF:
            return None
        return _Call("fan", f"{'in' if asked.do is Do.UP else 'de'}crease_speed", {})
    return _on_off(state, asked, "fan")


def _climate(state: State, asked: ControlAsked, _held: Look | None) -> _Call | None:
    if asked.do in (Do.ON, Do.OFF):
        feature = (
            ClimateEntityFeature.TURN_ON if asked.do is Do.ON else ClimateEntityFeature.TURN_OFF
        )
        _need(_has(state, feature))
        return _on_off(state, asked, "climate")
    wanted: float | None = asked.level
    if asked.do in (Do.UP, Do.DOWN):
        now = state.attributes.get(ATTR_TEMPERATURE)
        _need(now is not None)
        wanted = float(now or 0) + (DEGREES_STEP if asked.do is Do.UP else -DEGREES_STEP)
    lowest, highest = state.attributes.get("min_temp"), state.attributes.get("max_temp")
    _need(
        wanted is not None
        and _has(state, ClimateEntityFeature.TARGET_TEMPERATURE)
        and (lowest is None or wanted >= lowest)
        and (highest is None or wanted <= highest)
    )
    return _Call("climate", "set_temperature", {ATTR_TEMPERATURE: wanted})


def _humidifier(state: State, asked: ControlAsked, _held: Look | None) -> _Call | None:
    if asked.do is Do.SET:
        return _Call("humidifier", "set_humidity", {"humidity": asked.level})
    return _on_off(state, asked, "humidifier")


_DEVICES: dict[str, Callable[[State, ControlAsked, Look | None], _Call | None]] = {
    LIGHTING: _light,
    "covers": _cover,
    "switch": _switch,
    "fan": _fan,
    "climate": _climate,
    "humidifier": _humidifier,
}


# --- Doing it -------------------------------------------------------------------------------


async def _async_call(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, entity_id: str, call: _Call
) -> bool:
    """Whether the device took it, as the account that asks where there is one."""
    context = Context(user_id=asker.user.id if asker.user is not None else None)
    if call.domain == "light":
        async_note(entry, context, chosen=call.chosen)
    try:
        async with asyncio.timeout(DEVICE_LIMIT):
            await hass.services.async_call(
                call.domain,
                call.service,
                {ATTR_ENTITY_ID: entity_id, **call.data},
                blocking=True,
                context=context,
            )
    except HomeAssistantError, TimeoutError, ValueError:
        return False
    return True


def _done(asked: ControlAsked, capabilities: set[str], what: str) -> str:
    """What was done, in a sentence without its end."""
    if asked.do is Do.SET:
        unit = " degrees" if capabilities == {"climate"} else "%"
        return f"Set {what} to {asked.level}{unit}"
    if asked.do is Do.COLOR:
        return f"Set {what} to {asked.color}"
    if capabilities == {"covers"}:
        words = {Do.UP: "Opened", Do.DOWN: "Closed"}
    else:
        words = {Do.UP: "Turned up", Do.DOWN: "Turned down"}
    words |= {
        Do.ON: "Turned on",
        Do.OFF: "Turned off",
        Do.OPEN: "Opened",
        Do.CLOSE: "Closed",
        Do.STOP: "Stopped",
    }
    return f"{words[asked.do]} {what}"


def _of_them(count: int, total: int) -> str:
    return "it" if total == 1 else f"{count} of them"


async def _async_do(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    asker: Asker,
    asked: ControlAsked,
    target: _Target,
    found: list[NamedResources],
) -> Reply:
    what = " and ".join(f"the {n}" for n in asked.names or ("lights",))
    where = f"{'all ' if asked.everything else ''}{what} in {the(target.name)}"
    trust = trust_content(entry.runtime_data.stores) or {}
    calls: dict[str, _Call] = {}
    seen: dict[str, str] = {}
    refusals = unsure = approvals = cannot = failed = 0
    for group in found:
        for resource in group.resources:
            if resource in seen or (state := _state(hass, resource)) is None:
                continue
            seen[resource] = group.capability
            asks = {
                "owner": OWNER_PLACE,
                "capability": group.capability,
                "resource": resource,
                "operation": OPERATION_CONTROL,
            }
            by_role = allowed(hass, entry, signed_in(asker), **asks)
            if by_role and split_level(required_level(trust, **asks))[1]:
                approvals += 1
            elif not allowed(hass, entry, asker, **asks):
                refusals += 1
                unsure += by_role and asker.band is not None
            elif state.state == STATE_UNAVAILABLE:
                failed += 1
            else:
                held = resume_look(hass, entry, state.entity_id)
                try:
                    call = _DEVICES[group.capability](state, asked, held)
                except _CannotError:
                    cannot += 1
                    continue
                if call is not None:
                    calls[state.entity_id] = call
    total = len(seen)
    if not total:
        return Reply(Result.ANSWERED, sentence(f"{where} can't be found right now."))
    if approvals == total:
        return refused(_APPROVAL, asker)
    if refusals + approvals == total:
        return refused(UNSURE if unsure else f"You can't control {where}.", asker)
    if cannot == total:
        return Reply(Result.ANSWERED, sentence(f"{where} can't do that."))
    went = await asyncio.gather(
        *(_async_call(hass, entry, asker, entity_id, call) for entity_id, call in calls.items())
    )
    done = sum(went)
    failed += len(went) - done
    said = []
    if done:
        said.append(f"{_done(asked, set(seen.values()), where)}.")
    elif not failed:
        # Nothing had to change, which is said as it is.
        said.append("That's how it is already.")
    for count, why in (
        (failed, "I couldn't reach {}."),
        (cannot, "{} can't do that."),
        (refusals, "You can't control {}."),
        (approvals, "{} needs a second approval, which isn't available yet."),
    ):
        if count:
            said.append(sentence(why.format(_of_them(count, total))))
    return Reply(Result.ANSWERED, " ".join(said))


def _everywhere(names: Iterable[str]) -> bool:
    return any(
        _EVERYWHERE & words_of(n) and any(_kind(w) is not None for w in n.split()) for n in names
    )


async def async_control(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, asked: ControlAsked
) -> Reply:
    """Do it, or say why not. ``UNKNOWN`` when no such thing is set up."""
    targets = _targets(hass, entry)
    names = asked.names or ("lights",)
    if asked.level is not None and asked.level > 100:  # noqa: PLR2004
        return UNKNOWN
    if _everywhere(names):
        return Reply(Result.ANSWERED, "I can do that one room at a time. Please name the room.")
    target: _Target | None
    try:
        if asked.room is not None:
            target = targets[asked.room]
        else:
            here = room_of(hass, entry, asker.area_id)
            target = _Target(here, here.names[0]) if here is not None else None
            if target is None or not all(
                _find(hass, _groups(hass, entry, target), n, everything=asked.everything)
                for n in names
            ):
                # Something with a name of its own needs no Room when only one has it.
                places = [_Target(r, r.names[0]) for r in rooms(hass, entry)]
                having = [
                    p
                    for p in places
                    if all(_exactly(hass, _groups(hass, entry, p), n) for n in names)
                ]
                if len(having) == 1:
                    target = having[0]
                elif target is None:
                    known = having or any(_kind(n) is not None for n in names)
                    return _WHICH_ROOM if known else UNKNOWN
        groups = _groups(hass, entry, target)
    except ValueError:
        return _UNREADABLE
    found: list[NamedResources] = []
    for name in names:
        if not (meant := _find(hass, groups, name, everything=asked.everything)):
            if _kind(name) is None:
                return UNKNOWN
            return Reply(Result.ANSWERED, f"Nothing called {name} is set up in {the(target.name)}.")
        found += meant
    other = {g.capability for g in found if g.capability not in _DEVICES}
    # Another assistant might do these without asking anybody, so they are never passed on.
    if any(c != _MEDIA and operation_risk(c, OPERATION_CONTROL) != RISK_CONVENIENCE for c in other):
        return _PROTECTED
    if other:
        return UNKNOWN
    return await _async_do(hass, entry, asker, asked, target, found)


async def async_control_by_words(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, text: str
) -> Reply:
    """Do what BehavesWell understands by itself; ``UNKNOWN`` for anything else."""
    asked = read_control(text, {name: name for name in _targets(hass, entry)})
    reply = await async_control(hass, entry, asker, asked) if asked is not None else UNKNOWN
    return _PROTECTED if reply.result is Result.UNKNOWN and protects(text) else reply


async def async_control_named(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    asker: Asker,
    asked: ControlAsked,
    room: str | None,
) -> Reply:
    """As the home's AI source asks, with the Room by its name."""
    if room:
        name = plain(room).removeprefix("the ")
        if name not in _targets(hass, entry):
            return Reply(Result.ANSWERED, f"There's no room called {room}.")
        asked = replace(asked, room=name)
    return await async_control(hass, entry, asker, asked)


def offered(entry: HTBWConfigEntry) -> bool:
    """Whether any Place has something to control."""
    try:
        return any(
            group.capability in _DEVICES
            for record in place_records(entry)
            for group in load_holder(record.key, record).groups
        )
    except KeyError, TypeError, ValueError:
        return False


__all__ = ["async_control", "async_control_by_words", "async_control_named", "offered"]
