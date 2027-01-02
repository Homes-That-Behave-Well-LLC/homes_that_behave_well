"""Whether each Asset's environment is good for it now (DL-331; WP-50; AC-04).

One watch for the home follows the readings of the Rooms its Assets are in: on every change, and
once a minute because time alone changes a status. Each reading has its strain (``asset_strain``),
and the worst reading decides the color. Nothing is averaged and no other room stands in.

- **The readings are the ones the Room uses** (``environment.py``), read for the home and not for a
  person. What is published names a reading and how it stands, never its value.
- **Time nobody watched isn't counted.** While Home Assistant was off, nothing is assumed.
- **The strain is kept by Home Assistant**, with its status entity, across a restart. What the
  status was stays in Home Assistant's own history; BehavesWell keeps no second one (DL-42).
- **Water stays** until somebody confirms that they checked the Asset. That is kept in
  ``htbw.truth``, because forgetting it would show a wet Asset as fine:

.. code-block:: text

    htbw.truth: {"asset_water": {"<asset id>": {
        "at": "<iso>", "checked": {"at": "<iso>", "user": "<user id>"} | null}}}
"""

from __future__ import annotations

import logging
import math
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timedelta
from typing import Any

from homeassistant.const import EVENT_STATE_CHANGED, STATE_ON
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from .asset_care import Care, care_for
from .asset_custody import Away, away
from .asset_duty import Duty, standing
from .asset_limits import NOT_APPLICABLE, PURPOSES, WATER, compared, number
from .asset_strain import Status, Wear, advance, status, without_red, worst
from .assets import ERR_NO_ASSET, Asset, AssetError, assets
from .const import STORE_TRUTH
from .home_resources import home_resources
from .models import HTBWConfigEntry
from .person_setup import household_content
from .room_volumes import truth_section
from .subjects import get_place

SECTION_ASSET_WATER = "asset_water"
ERR_STILL_WET = "asset_still_wet"
ERR_NOT_SAVED = "not_saved"
_EVERY = timedelta(minutes=1)
# The longest time between two looks that is taken as watched.
_WATCHED = 180.0
_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Reason:
    """Why one reading is not green: which, how it stands, and its strain in percent."""

    purpose: str
    status: Status
    why: str  # water, danger, worn, outside, recovering or missing
    strain: int


@dataclass(frozen=True, slots=True)
class AssetStatus:
    """An Asset's color now, and every reading that isn't green, worst first."""

    status: Status
    reasons: tuple[Reason, ...] = ()

    @property
    def because(self) -> list[str]:
        """The readings that give it this color."""
        return [r.purpose for r in self.reasons if r.status is self.status]

    @property
    def strain(self) -> int:
        """The most strained reading."""
        return max((r.strain for r in self.reasons), default=0)


@dataclass(frozen=True, slots=True)
class _Room:
    """What one Area's sources say: each reading with its unit, and whether there is water."""

    readings: Mapping[str, tuple[float | None, str | None]]
    wet: bool
    sources: frozenset[str]


_NO_ROOM = _Room({}, False, frozenset())


def _room(hass: HomeAssistant, entry: HTBWConfigEntry, area_id: str) -> _Room:
    place = get_place(hass, entry, area_id, is_admin=False)
    found = (place or {}).get("environment") or {"purposes": {}, "others": {}}
    readings = {}
    sources: set[str] = set()
    for purpose, detail in {**found["purposes"], **found["others"]}.items():
        if purpose in PURPOSES and (source := detail["selected"]) is not None:
            readings[purpose] = (number(source["value"]), source["unit"])
            sources.add(source["id"])
    # Any of a Room's leak sensors is enough: water under one of them is water in the Room.
    leaks = found["others"].get(WATER, {"candidates": []})["candidates"]
    return _Room(
        readings,
        any(one["value"] == STATE_ON for one in leaks),
        frozenset(sources | {one["id"] for one in leaks}),
    )


def _stored_wear(raw: Any) -> dict[str, Wear]:
    """What Home Assistant kept, or nothing where it isn't what was given to it."""
    if not isinstance(raw, dict):
        return {}
    names = {f.name for f in fields(Wear)}
    return {
        purpose: Wear(**one)
        for purpose, one in raw.items()
        if purpose in PURPOSES
        and isinstance(one, dict)
        and set(one) == names
        and isinstance(one["red"], bool)
        and all(
            isinstance(one[name], int | float) and math.isfinite(one[name]) and one[name] >= 0
            for name in names - {"red"}
        )
    }


class AssetWatch:
    """Every Asset's status, kept current while BehavesWell Core runs."""

    def __init__(self, hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
        """Start with nothing known."""
        self._hass = hass
        self._entry = entry
        self._wear: dict[str, dict[str, Wear]] = {}
        self._values: dict[str, dict[str, float | None]] = {}
        # Those whose strain was taken back; it is never taken back over newer strain.
        self._known: set[str] = set()
        self._at: datetime | None = None
        self._sources: frozenset[str] = frozenset()
        self._wet: set[str] = set()
        self._listeners: list[Callable[[], None]] = []
        # Each Asset's name and its care duties as they stand today (DL-334).
        self.care: dict[str, tuple[str, list[Duty]]] = {}
        # Those that are checked out (DL-336).
        self.away: dict[str, Away] = {}
        self.found: dict[str, AssetStatus] = {}

    @callback
    def async_listen(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call ``listener`` after every look; returns what ends that."""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def async_start(self) -> None:
        """Look now, then whenever a followed reading changes and every minute."""

        @callback
        def _followed(data: EventStateChangedData) -> bool:
            return data["entity_id"] in self._sources

        @callback
        def _changed(_event: Event[EventStateChangedData]) -> None:
            self.async_look()

        @callback
        def _tick(_now: datetime) -> None:
            self.async_look()

        self._entry.async_on_unload(
            self._hass.bus.async_listen(EVENT_STATE_CHANGED, _changed, event_filter=_followed)
        )
        self._entry.async_on_unload(async_track_time_interval(self._hass, _tick, _EVERY))
        self.async_look()

    @callback
    def restore(self, asset_id: str, raw: Any) -> None:
        """Take back the strain Home Assistant kept, before its status is first published."""
        content = household_content(self._entry) or {}
        try:
            asset = assets(content).get(asset_id)
            home = home_resources(content).asset_care
        except ValueError:
            return
        if asset is None or asset_id in self._known:
            return
        self._known.add(asset_id)
        self._wear[asset_id] = {**self._wear.get(asset_id, {}), **_stored_wear(raw)}
        room = _room(self._hass, self._entry, asset.area_id) if asset.area_id else _NO_ROOM
        water = truth_section(self._entry, SECTION_ASSET_WATER) or {}
        self.found[asset_id] = self._asset(asset, home, room, 0.0, water)

    def kept(self, asset_id: str) -> dict[str, Any]:
        """The strain to keep across a restart."""
        return {purpose: asdict(wear) for purpose, wear in self._wear.get(asset_id, {}).items()}

    @callback
    def async_look(self) -> None:
        """Count the time since the last look, then read everything again."""
        now = dt_util.utcnow()
        passed = (now - self._at).total_seconds() if self._at is not None else 0.0
        self._at = now
        # A longer gap, or a clock that was set, is time nobody watched.
        seconds = passed if 0 < passed <= _WATCHED else 0.0
        content = household_content(self._entry)
        try:
            held = assets(content or {})
            home = home_resources(content or {}).asset_care
        except ValueError:
            # What can't be read has no status; the strain is kept for when it can.
            held, home = None, {}
        self.found = {} if held is None else self._read(held, home, seconds)
        today = dt_util.now().date()
        self.care = {a.asset_id: (a.name, standing(a.duties, today)) for a in (held or {}).values()}
        self.away = {a.asset_id: out for a in (held or {}).values() if (out := away(a.custody))}
        for listener in list(self._listeners):
            listener()

    def _read(
        self, held: Mapping[str, Asset], home: Mapping[str, Any], seconds: float
    ) -> dict[str, AssetStatus]:
        rooms: dict[str, _Room] = {}
        water = truth_section(self._entry, SECTION_ASSET_WATER) or {}
        found = {}
        for asset in held.values():
            area = asset.area_id
            if area is not None and area not in rooms:
                rooms[area] = _room(self._hass, self._entry, area)
            room = rooms[area] if area is not None else _NO_ROOM
            found[asset.asset_id] = self._asset(asset, home, room, seconds, water)
        for known in (self._wear, self._values):
            for gone in set(known) - set(held):
                del known[gone]
        self._wet &= set(held)
        self._known &= set(held)
        self._sources = frozenset(one for room in rooms.values() for one in room.sources)
        return found

    def _asset(
        self,
        asset: Asset,
        home: Mapping[str, Any],
        room: _Room,
        seconds: float,
        water: Mapping[str, Any],
    ) -> AssetStatus:
        limits = {
            purpose: limit
            for purpose, limit in asset.limits.items()
            if purpose != WATER and limit != NOT_APPLICABLE
        }
        before, wear = self._wear.get(asset.asset_id, {}), {}
        was, now = self._values.get(asset.asset_id, {}), {}
        reasons: list[Reason] = []
        states: list[Status] = []
        for purpose, limit in limits.items():
            care = care_for(home, purpose, limit)
            # What it was until now wore on it; what it is now decides where it stands.
            one = advance(
                before.get(purpose, Wear()),
                was.get(purpose),
                seconds,
                care.limits,
                care.timing,
                weight=care.weight,
                may_be_red=care.may_be_red,
            )
            wear[purpose] = one = one if care.may_be_red else without_red(one)
            value, unit = room.readings.get(purpose, (None, None))
            now[purpose] = value = compared(purpose, limit, value, unit)
            state = status(one, value, care.timing)
            states.append(state)
            if state is not Status.GREEN:
                reasons.append(
                    Reason(purpose, state, _why(one, value, state, care), round(one.strain * 100))
                )
        self._wear[asset.asset_id], self._values[asset.asset_id] = wear, now
        if self._water(asset, room, water):
            states.append(Status.RED)
            reasons.append(Reason(WATER, Status.RED, "water", 100))
        order = list(Status)
        reasons.sort(key=lambda r: (-order.index(r.status), -r.strain, r.purpose))
        return AssetStatus(worst(states), tuple(reasons))

    def _water(self, asset: Asset, room: _Room, stored: Mapping[str, Any]) -> bool:
        """Whether there is water, or there was and nobody has checked the Asset since."""
        if asset.limits.get(WATER) == NOT_APPLICABLE:
            return False
        asset_id = asset.asset_id
        held = stored.get(asset_id)
        waiting = isinstance(held, dict) and held.get("checked") is None
        if room.wet and not waiting and asset_id not in self._wet:
            self._wet.add(asset_id)
            self._entry.async_create_task(
                self._hass, self._async_keep_water(asset_id), "htbw asset water"
            )
        return room.wet or waiting or asset_id in self._wet

    async def _async_keep_water(self, asset_id: str) -> None:
        if await self._async_write(asset_id, {"at": dt_util.utcnow().isoformat(), "checked": None}):
            self._wet.discard(asset_id)
        else:
            # Still red for as long as BehavesWell runs.
            _LOGGER.warning("BehavesWell Core could not record that water reached an asset")

    async def _async_write(self, asset_id: str, event: Mapping[str, Any]) -> bool:
        stores = self._entry.runtime_data.stores
        known = set(self.found) | {asset_id}

        def _apply(content: dict[str, Any]) -> None:
            section = content.get(SECTION_ASSET_WATER, {})
            kept = section if isinstance(section, dict) else {}
            content[SECTION_ASSET_WATER] = {k: v for k, v in kept.items() if k in known} | {
                asset_id: dict(event)
            }

        return bool((await stores.async_commit(STORE_TRUTH, _apply)).verified)

    async def async_checked(self, asset_id: str, user_id: str) -> None:
        """Somebody checked an Asset after water. Who may is the caller's to decide."""
        content = household_content(self._entry) or {}
        if (asset := assets(content).get(asset_id)) is None:
            raise AssetError(ERR_NO_ASSET)
        if asset.area_id and _room(self._hass, self._entry, asset.area_id).wet:
            raise AssetError(ERR_STILL_WET)
        held = self.water(asset_id)
        if held is not None and held["checked"] is not None:
            return
        now = dt_util.utcnow().isoformat()
        event = {"at": held["at"] if held else now, "checked": {"at": now, "user": user_id}}
        if not await self._async_write(asset_id, event):
            raise AssetError(ERR_NOT_SAVED)
        self._wet.discard(asset_id)
        self.async_look()

    def water(self, asset_id: str) -> dict[str, Any] | None:
        """The last water at an Asset, and who checked it since."""
        held = (truth_section(self._entry, SECTION_ASSET_WATER) or {}).get(asset_id)
        if (
            not isinstance(held, dict)
            or set(held) != {"at", "checked"}
            or not isinstance(held["at"], str)
            or not (
                held["checked"] is None
                or (isinstance(held["checked"], dict) and set(held["checked"]) == {"at", "user"})
            )
        ):
            return None
        return held


def _why(wear: Wear, value: float | None, state: Status, care: Care) -> str:
    if state is Status.UNKNOWN:
        return "missing"
    if state is Status.RED and wear.danger >= care.timing.settle:
        return "danger"
    if state is Status.RED and wear.strain >= 1.0:
        return "worn"
    return "recovering" if wear.inside else "outside"


def status_view(entry: HTBWConfigEntry, asset_id: str) -> dict[str, Any] | None:
    """An Asset's status as its page shows it; None while it isn't known."""
    watch: AssetWatch | None = entry.runtime_data.asset_watch
    if watch is None or (found := watch.found.get(asset_id)) is None:
        return None
    return {
        "status": found.status.value,
        "reasons": [
            {"purpose": r.purpose, "status": r.status.value, "why": r.why, "strain": r.strain}
            for r in found.reasons
        ],
    }
