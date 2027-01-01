"""A Room's three volumes: Resume, Duck and Announce (DL-248, DL-300).

They are operational state, like the current Room Posture: kept in ``htbw.truth``, shown
on the Place's Overview beside *Spoken response output* and changed there by whoever may
control the speaker. They belong to the Room, not to a speaker. A Merged Place uses the
volumes of one of its Rooms: the one the chosen speaker is in.

- **Resume Volume** is the level music comes back to. It is unknown until somebody sets it
  or it is learned.
- **Duck** is how far playing music drops, in percent of its current volume.
- **Announce Volume** is the level an answer is spoken at.

**Learning.** A volume somebody sets on the chosen speaker while it plays becomes the
Resume Volume once it has held for the household's learning time. A level BehavesWell sets
for a moment (``RuntimeVolumes.hold``) is never learned, and neither is one that changes
again, or stops playing, before then.

.. code-block:: text

    htbw.truth: {"room_volumes": {"<area_id>": {
        "resume": 0-100 | null, "duck": 0-100, "announce": 0-100,
        "history": [{"at", "user": "<user id>" | null, "learned": bool,
                     "volume": "resume" | "duck" | "announce", "was", "now"}, ...]}}}
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from typing import Any

from homeassistant.auth.models import User
from homeassistant.components.media_player import ATTR_MEDIA_VOLUME_LEVEL
from homeassistant.components.media_player import DOMAIN as MEDIA_PLAYER_DOMAIN
from homeassistant.const import EVENT_STATE_CHANGED, STATE_PLAYING
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later

from .authorization import is_household_user, linked_person_id
from .commissioning import (
    Holder,
    load_holder,
    merged_by_area,
    merged_record,
    parse_merged,
    place_holders,
    place_record_for,
    union_groups,
)
from .const import (
    MERGED_ID_PREFIX,
    STORE_TRUTH,
    InteractionFunction,
    ReferenceType,
    StoreCondition,
)
from .function_permissions import (
    OPERATION_CONTROL,
    OPERATION_VIEW,
    FunctionOutcome,
    evaluate_function,
)
from .interaction import ROLE_SOURCES, project_role
from .learned_behavior import learning_for
from .models import HTBWConfigEntry
from .person_lifecycle import trust_content
from .person_setup import household_content
from .placement import placements
from .posture_control import household_catalog
from .room_config import FIELD_REFERENCES
from .vocabulary import SCOPE_PLACE

SECTION_ROOM_VOLUMES = "room_volumes"
CAPABILITY = ROLE_SOURCES[InteractionFunction.SPOKEN_RESPONSE_OUTPUT].capability
HISTORY_LIMIT = 20
VOLUMES = ("resume", "duck", "announce")
_LIMIT = 100
_EVENT_FIELDS = {"at", "user", "learned", "volume", "was", "now"}

ERR_INVALID = "invalid_volume"
ERR_NOT_AUTHORIZED = "not_authorized"
ERR_NOT_FOUND = "not_found"
ERR_NO_SPEAKER = "no_speaker"
ERR_NOT_SAVED = "not_saved"
ERR_UNAVAILABLE = "volumes_unavailable"


class RoomVolumeError(Exception):
    """A volume change that is not allowed or not saved; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class Volumes:
    """One Room's volumes, in percent; what it starts with (DL-300 clause 7)."""

    resume: int | None = None
    duck: int = 50
    announce: int = 40


@dataclass(slots=True)
class RuntimeVolumes:
    """What is going on now: levels waiting to be learned, and speakers changed for a moment."""

    waiting: dict[str, Callable[[], None]] = field(default_factory=dict)
    held: dict[str, int] = field(default_factory=dict)

    def forget(self, speaker: str) -> None:
        """Whatever this speaker was waiting to have learned."""
        if (cancel := self.waiting.pop(speaker, None)) is not None:
            cancel()

    def clear(self) -> None:
        """Everything waiting, as the entry unloads."""
        for speaker in list(self.waiting):
            self.forget(speaker)

    def hold(self, speaker: str) -> None:
        """BehavesWell changes this speaker for a moment, until released: none is learned.

        A level somebody set before then goes on waiting: it is the one it goes back to.
        """
        self.held[speaker] = self.held.get(speaker, 0) + 1

    def release(self, speaker: str) -> None:
        """One such moment is over."""
        self.held[speaker] -= 1
        if not self.held[speaker]:
            del self.held[speaker]


# --- Stored volumes (htbw.truth) --------------------------------------------------------


def _level(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= _LIMIT


def _parse(raw: Any) -> Volumes:
    if not (
        isinstance(raw, dict)
        and set(raw) == {*VOLUMES, "history"}
        and (raw["resume"] is None or _level(raw["resume"]))
        and _level(raw["duck"])
        and _level(raw["announce"])
        and isinstance(raw["history"], list)
        and all(isinstance(e, dict) and set(e) == _EVENT_FIELDS for e in raw["history"])
    ):
        raise ValueError("Malformed Room volumes")
    return Volumes(raw["resume"], raw["duck"], raw["announce"])


def _section(entry: HTBWConfigEntry) -> Mapping[str, Any] | None:
    stores = entry.runtime_data.stores
    store = None if stores is None else stores.stores.get(STORE_TRUTH)
    if store is None or not store.readable or store.document is None:
        return None
    section = store.document["content"].get(SECTION_ROOM_VOLUMES, {})
    return section if isinstance(section, dict) else None


def room_volumes(entry: HTBWConfigEntry, area_id: str) -> Volumes:
    """This Room's volumes, or what every Room starts with. ``ValueError`` if unreadable."""
    section = _section(entry)
    if section is None:
        raise ValueError("The Room volumes cannot be read")
    return _parse(section[area_id]) if area_id in section else Volumes()


def volume_history(entry: HTBWConfigEntry, area_id: str) -> list[dict[str, Any]]:
    """What changed this Room's volumes, oldest first. ``ValueError`` if unreadable."""
    section = _section(entry)
    if section is None:
        raise ValueError("The Room volumes cannot be read")
    if area_id not in section:
        return []
    _parse(section[area_id])
    return list(section[area_id]["history"])


async def _write(
    entry: HTBWConfigEntry,
    area_id: str,
    volume: str,
    value: int,
    *,
    user: str | None,
    learned: bool,
    check: Callable[[], None],
) -> None:
    stores = entry.runtime_data.stores
    store = None if stores is None else stores.stores.get(STORE_TRUTH)
    if stores is None or store is None or store.condition is not StoreCondition.READY:
        raise RoomVolumeError(ERR_UNAVAILABLE)

    def _apply(content: dict[str, Any]) -> None:
        check()
        section = content.setdefault(SECTION_ROOM_VOLUMES, {})
        if not isinstance(section, dict):
            raise RoomVolumeError(ERR_UNAVAILABLE)
        try:
            held = _parse(section[area_id]) if area_id in section else Volumes()
        except ValueError as err:
            raise RoomVolumeError(ERR_UNAVAILABLE) from err
        was = getattr(held, volume)
        if was == value:
            return
        history = section[area_id]["history"] if area_id in section else []
        event = {
            "at": datetime.now(UTC).isoformat(),
            "user": user,
            "learned": learned,
            "volume": volume,
            "was": was,
            "now": value,
        }
        section[area_id] = {
            **asdict(replace(held, **{volume: value})),
            "history": [*history, event][-HISTORY_LIMIT:],
        }

    result = await stores.async_commit(STORE_TRUTH, _apply)
    if not result.verified:
        raise RoomVolumeError(ERR_NOT_SAVED)


# --- The Place's speaker ----------------------------------------------------------------


def _holders(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> list[Holder]:
    if (record := merged_record(entry, place_id)) is not None:
        members, overlay = place_holders(hass, entry, parse_merged(record))
        return [*members, overlay]
    if (record := place_record_for(entry, place_id)) is not None:
        return [load_holder(place_id, record)]
    return []


def place_speaker(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> str | None:
    """The speaker in use for spoken answers there, by entity_id; None when there is none.

    Unreadable setup has no speaker.
    """
    try:
        holders = _holders(hass, entry, place_id)
        placed = placements(household_content(entry) or {})
    except KeyError, TypeError, ValueError:
        return None
    if placed.get(CAPABILITY, SCOPE_PLACE) != SCOPE_PLACE:
        return None
    _, selected = project_role(
        hass,
        InteractionFunction.SPOKEN_RESPONSE_OUTPUT,
        union_groups(holders),
        [a for holder in holders for a in holder.assignments],
    )
    if selected is None:
        return None
    name, reference = selected
    if FIELD_REFERENCES[name][1] is not ReferenceType.DEVICE_ID:
        return reference
    players = [
        e.entity_id
        for e in er.async_entries_for_device(er.async_get(hass), reference)
        if e.domain == MEDIA_PLAYER_DOMAIN
    ]
    return players[0] if len(players) == 1 else None


def volume_room(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str, speaker: str
) -> str | None:
    """Whose volumes a Place uses: its own, or for a Merged Place the speaker's Room.

    None when a Merged Place's speaker is in none of its Rooms.
    """
    if not place_id.startswith(MERGED_ID_PREFIX):
        return place_id
    found = er.async_get(hass).async_get(speaker)
    area_id = found.area_id if found is not None else None
    if found is not None and area_id is None and found.device_id is not None:
        device = dr.async_get(hass).async_get(found.device_id)
        area_id = device.area_id if device is not None else None
    merged = merged_by_area(entry).get(area_id) if area_id is not None else None
    return area_id if merged is not None and merged.merged_id == place_id else None


def active_place(entry: HTBWConfigEntry, area_id: str) -> str:
    """The Place an Area is used as now: its Merged Place, else itself."""
    merged = merged_by_area(entry).get(area_id)
    return merged.merged_id if merged is not None else area_id


# --- Seeing and changing them -----------------------------------------------------------


def _may(hass: HomeAssistant, entry: HTBWConfigEntry, user: User, operation: str) -> bool:
    person_id = linked_person_id(hass, user)
    if not is_household_user(user) or person_id is None:
        return False
    stores = entry.runtime_data.stores
    decision = evaluate_function(
        household_content(entry),
        trust_content(stores) if stores is not None else None,
        household_catalog(entry),
        resolved_person_id=person_id,
        function=CAPABILITY,
        operation=operation,
    )
    return decision.outcome is FunctionOutcome.ROLE_PERMITS


def volumes_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str, user: User
) -> dict[str, Any] | None:
    """A Place's volumes for this user; None where it has no speaker, or they may not see it."""
    speaker = place_speaker(hass, entry, place_id)
    if speaker is None or (area_id := volume_room(hass, entry, place_id, speaker)) is None:
        return None
    can_control = _may(hass, entry, user, OPERATION_CONTROL)
    if not can_control and not _may(hass, entry, user, OPERATION_VIEW):
        return None
    try:
        volumes = room_volumes(entry, area_id)
    except ValueError:
        return {"available": False}
    return {
        "available": True,
        "can_control": can_control,
        "area_id": area_id,
        **asdict(volumes),
    }


async def async_set_volume(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    place_id: str,
    volume: str,
    value: int,
) -> None:
    """Change one of a Place's volumes (control of the speaker). ``RoomVolumeError``."""
    if volume not in VOLUMES or not _level(value):
        raise RoomVolumeError(ERR_INVALID)

    def _check() -> str:
        if not _may(hass, entry, user, OPERATION_CONTROL):
            raise RoomVolumeError(ERR_NOT_AUTHORIZED)
        speaker = place_speaker(hass, entry, place_id)
        area_id = volume_room(hass, entry, place_id, speaker) if speaker is not None else None
        if area_id is None:
            raise RoomVolumeError(ERR_NO_SPEAKER)
        return area_id

    room = _check()

    def _still() -> None:
        # Asked again as it is saved: the speaker or the permission may have changed.
        if _check() != room:
            raise RoomVolumeError(ERR_NO_SPEAKER)

    await _write(entry, room, volume, value, user=user.id, learned=False, check=_still)


# --- Learning ---------------------------------------------------------------------------


def _percent(state: State | None) -> int | None:
    level = state.attributes.get(ATTR_MEDIA_VOLUME_LEVEL) if state is not None else None
    return round(level * 100) if isinstance(level, int | float) else None


def _room_of(hass: HomeAssistant, entry: HTBWConfigEntry, speaker: str) -> str | None:
    """The one Room whose volumes this speaker uses now; None when none or several do."""
    stores = entry.runtime_data.stores
    if stores is None:
        return None
    rooms = set()
    for record in entry.runtime_data.records:
        place_id = active_place(entry, record.key)
        if place_speaker(hass, entry, place_id) == speaker:
            rooms.add(volume_room(hass, entry, place_id, speaker))
    return rooms.pop() if len(rooms) == 1 else None


@callback
def async_follow_volumes(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Learn the Resume Volume of each Room from now until the entry unloads."""
    runtime: RuntimeVolumes = entry.runtime_data.volumes

    @callback
    def _volume_or_playing(data: EventStateChangedData) -> bool:
        old, new = data["old_state"], data["new_state"]
        return data["entity_id"].startswith(f"{MEDIA_PLAYER_DOMAIN}.") and (
            _percent(old) != _percent(new)
            or (old.state if old else None) != (new.state if new else None)
        )

    @callback
    def _changed(event: Event[EventStateChangedData]) -> None:
        speaker = event.data["entity_id"]
        if speaker in runtime.held:
            return
        old, new = event.data["old_state"], event.data["new_state"]
        level = _percent(new)
        if new is None or new.state != STATE_PLAYING or level is None:
            runtime.forget(speaker)
            return
        # Only a change somebody made while it played: not the level it started with.
        if old is None or old.state != STATE_PLAYING or _percent(old) in (None, level):
            return
        runtime.forget(speaker)
        learning = learning_for(household_content(entry), CAPABILITY)
        if learning is None:
            return
        if _room_of(hass, entry, speaker) is None:
            return
        user = new.context.user_id

        async def _held(_now: datetime) -> None:
            runtime.waiting.pop(speaker, None)
            # It may have stopped while BehavesWell was changing it.
            if (now := hass.states.get(speaker)) is None or now.state != STATE_PLAYING:
                return
            await _async_learn(hass, entry, speaker, level, user)

        runtime.waiting[speaker] = async_call_later(hass, learning.total_seconds(), _held)

    entry.async_on_unload(
        hass.bus.async_listen(EVENT_STATE_CHANGED, _changed, event_filter=_volume_or_playing)
    )
    entry.async_on_unload(runtime.clear)


async def _async_learn(
    hass: HomeAssistant, entry: HTBWConfigEntry, speaker: str, level: int, user: str | None
) -> None:
    area_id = _room_of(hass, entry, speaker)
    if area_id is None or learning_for(household_content(entry), CAPABILITY) is None:
        return
    try:
        await _write(entry, area_id, "resume", level, user=user, learned=True, check=lambda: None)
    except RoomVolumeError:
        # Nothing was learned; the Resume Volume stays as it was and the next change counts.
        return
