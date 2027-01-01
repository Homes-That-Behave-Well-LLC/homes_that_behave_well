"""The level, and for a colored light the color, each light comes back to (DL-248, DL-305).

Each light has its own, unlike speakers, which share their Room's. It is what BehavesWell turns
a light on at; a wall switch or another app still turns it on as it always did.

**Learning.** A level or color somebody sets while the light is on, or asks BehavesWell for, is
remembered once it has held for the household's learning time. What an automation sets is not,
and neither is the level BehavesWell itself comes back to.

.. code-block:: text

    htbw.truth: {"light_levels": {"<light>": {
        "level": 1-100, "color": {"hs": [h, s]} | {"kelvin": n} | null,
        "history": [{"at", "user": "<user id>" | null, "was": {"level", "color"} | null,
                     "now": {"level", "color"}}, ...]}}}

``<light>`` is Home Assistant's own identifier for it, so that a new name changes nothing.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_MODE,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_EFFECT,
    ATTR_HS_COLOR,
    EFFECT_OFF,
    ColorMode,
)
from homeassistant.components.light import DOMAIN as LIGHT_DOMAIN
from homeassistant.const import EVENT_STATE_CHANGED, STATE_ON
from homeassistant.core import (
    Context,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later

from .commissioning import load_holder, place_records
from .const import STORE_TRUTH, StoreCondition
from .learned_behavior import learning_for
from .models import HTBWConfigEntry
from .person_setup import household_content
from .room_volumes import truth_section

CAPABILITY = "lighting"
SECTION_LIGHT_LEVELS = "light_levels"
HISTORY_LIMIT = 20
# A light may report a level a little beside the one it was given.
NEAR = 2
_EVENT_AUTOMATION = "automation_triggered"
_REMEMBERED = 100
_COLORED = {ColorMode.HS, ColorMode.XY, ColorMode.RGB, ColorMode.RGBW, ColorMode.RGBWW}


@dataclass(frozen=True, slots=True)
class Look:
    """How a light is on: its level in percent, and its color or how warm its white is."""

    level: int
    hs: tuple[float, float] | None = None
    kelvin: int | None = None

    def near(self, other: Look) -> bool:
        """The same to anybody looking at it."""
        if abs(self.level - other.level) > NEAR or (self.hs is None) != (other.hs is None):
            return False
        if self.hs is not None and other.hs is not None:
            hue = abs(self.hs[0] - other.hs[0]) % 360
            return min(hue, 360 - hue) <= NEAR and abs(self.hs[1] - other.hs[1]) <= NEAR
        return abs((self.kelvin or 0) - (other.kelvin or 0)) <= 50  # noqa: PLR2004

    def stored(self) -> dict[str, Any]:
        """As ``htbw.truth`` keeps it."""
        color: dict[str, Any] | None = None
        if self.hs is not None:
            color = {"hs": list(self.hs)}
        elif self.kelvin is not None:
            color = {"kelvin": self.kelvin}
        return {"level": self.level, "color": color}


@dataclass(slots=True)
class RuntimeLights:
    """Levels waiting to be learned, and whose change a light's new state is."""

    waiting: dict[str, Callable[[], None]] = field(default_factory=dict)
    # Changes BehavesWell was asked for, and ones that are nobody's choice of a level.
    chosen: deque[str] = field(default_factory=lambda: deque(maxlen=_REMEMBERED))
    passing: deque[str] = field(default_factory=lambda: deque(maxlen=_REMEMBERED))

    def forget(self, light: str) -> None:
        """Whatever this light was waiting to have learned."""
        if (cancel := self.waiting.pop(light, None)) is not None:
            cancel()

    def clear(self) -> None:
        """Everything waiting, as the entry unloads."""
        for light in list(self.waiting):
            self.forget(light)


def look(state: State | None) -> Look | None:
    """How a light is on now; None when it is off or has no level."""
    if state is None or state.state != STATE_ON:
        return None
    brightness = state.attributes.get(ATTR_BRIGHTNESS)
    if not isinstance(brightness, int | float) or brightness <= 0:
        return None
    level = max(1, round(brightness * 100 / 255))
    mode, hs = state.attributes.get(ATTR_COLOR_MODE), state.attributes.get(ATTR_HS_COLOR)
    kelvin = state.attributes.get(ATTR_COLOR_TEMP_KELVIN)
    if state.attributes.get(ATTR_EFFECT) not in (None, EFFECT_OFF):
        return Look(level)
    if mode in _COLORED and hs is not None:
        return Look(level, hs=(float(hs[0]), float(hs[1])))
    if mode == ColorMode.COLOR_TEMP and kelvin is not None:
        return Look(level, kelvin=int(kelvin))
    return Look(level)


# --- Stored (htbw.truth) -----------------------------------------------------------------


def light_key(hass: HomeAssistant, entity_id: str) -> str:
    """What a light's level is kept under."""
    found = er.async_get(hass).async_get(entity_id)
    return found.id if found is not None else entity_id


def _number(value: Any, low: float, high: float) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and low <= value <= high


def _parse(raw: Any) -> Look:
    if (
        not isinstance(raw, dict)
        or set(raw) != {"level", "color", "history"}
        or not isinstance(raw["history"], list)
        or not _number(raw["level"], 1, 100)
    ):
        raise ValueError("Malformed light level")
    match raw["color"]:
        case None:
            return Look(int(raw["level"]))
        case {"hs": [hue, full], **more} if (
            not more and _number(hue, 0, 360) and _number(full, 0, 100)
        ):
            return Look(int(raw["level"]), hs=(float(hue), float(full)))
        case {"kelvin": kelvin, **more} if not more and _number(kelvin, 1000, 20000):
            return Look(int(raw["level"]), kelvin=int(kelvin))
    raise ValueError("Malformed light color")


def resume_look(hass: HomeAssistant, entry: HTBWConfigEntry, entity_id: str) -> Look | None:
    """What this light comes back to; None while nothing is known, or it can't be read."""
    raw = (truth_section(entry, SECTION_LIGHT_LEVELS) or {}).get(light_key(hass, entity_id))
    try:
        return _parse(raw) if raw is not None else None
    except ValueError:
        return None


async def _async_write(
    hass: HomeAssistant, entry: HTBWConfigEntry, entity_id: str, now: Look, user: str | None
) -> None:
    stores = entry.runtime_data.stores
    store = None if stores is None else stores.stores.get(STORE_TRUTH)
    if stores is None or store is None or store.condition is not StoreCondition.READY:
        return
    key = light_key(hass, entity_id)

    def _apply(content: dict[str, Any]) -> None:
        section = content.setdefault(SECTION_LIGHT_LEVELS, {})
        held: Mapping[str, Any] = section.get(key, {})
        try:
            was = _parse(held).stored() if held else None
        except ValueError:
            return  # What can't be read is never written over.
        event = {
            "at": datetime.now(UTC).isoformat(),
            "user": user,
            "was": was,
            "now": now.stored(),
        }
        section[key] = {
            **now.stored(),
            "history": [*held.get("history", []), event][-HISTORY_LIMIT:],
        }

    await stores.async_commit(STORE_TRUTH, _apply)


# --- Learning -------------------------------------------------------------------------------


def _set_up(hass: HomeAssistant, entry: HTBWConfigEntry, entity_id: str) -> bool:
    """Whether some Place has this light in its vocabulary."""
    wanted = {entity_id, light_key(hass, entity_id)}
    try:
        return any(
            group.capability == CAPABILITY and wanted & set(group.entity_ids)
            for record in place_records(entry)
            for group in load_holder(record.key, record).groups
        )
    except KeyError, TypeError, ValueError:
        return False


@callback
def _learn_later(
    hass: HomeAssistant, entry: HTBWConfigEntry, light: str, level: Look, user: str | None
) -> None:
    runtime: RuntimeLights = entry.runtime_data.lights
    runtime.forget(light)
    learning = learning_for(household_content(entry), CAPABILITY)
    if learning is None or not _set_up(hass, entry, light):
        return
    held = resume_look(hass, entry, light)
    if held is not None and held.near(level):
        return

    async def _held(_now: datetime) -> None:
        runtime.waiting.pop(light, None)
        now = look(hass.states.get(light))
        if (
            now is not None
            and now.near(level)
            and learning_for(household_content(entry), CAPABILITY) is not None
        ):
            await _async_write(hass, entry, light, level, user)

    runtime.waiting[light] = async_call_later(hass, learning.total_seconds(), _held)


@callback
def async_follow_lights(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Learn each light's level from now until the entry unloads."""
    runtime: RuntimeLights = entry.runtime_data.lights

    @callback
    def _is_light(data: EventStateChangedData) -> bool:
        return data["entity_id"].startswith(f"{LIGHT_DOMAIN}.") and (
            look(data["old_state"]) != look(data["new_state"])
        )

    @callback
    def _changed(event: Event[EventStateChangedData]) -> None:
        light = event.data["entity_id"]
        before, now = look(event.data["old_state"]), look(event.data["new_state"])
        new = event.data["new_state"]
        if now is None or new is None:
            runtime.forget(light)
            return
        whose = {new.context.id, new.context.parent_id}
        if whose & set(runtime.passing):
            runtime.forget(light)
            return
        # Turned on as it always is, by a switch or an app: nobody chose this level.
        if before is None and not whose & set(runtime.chosen):
            return
        _learn_later(hass, entry, light, now, new.context.user_id)

    @callback
    def _automation(event: Event[Any]) -> None:
        runtime.passing.append(event.context.id)

    entry.async_on_unload(
        hass.bus.async_listen(EVENT_STATE_CHANGED, _changed, event_filter=_is_light)
    )
    entry.async_on_unload(hass.bus.async_listen(_EVENT_AUTOMATION, _automation))
    entry.async_on_unload(runtime.clear)


@callback
def async_note(entry: HTBWConfigEntry, context: Context, *, chosen: bool) -> None:
    """Tell a level somebody asked for from one a light only comes back to."""
    runtime: RuntimeLights = entry.runtime_data.lights
    (runtime.chosen if chosen else runtime.passing).append(context.id)
