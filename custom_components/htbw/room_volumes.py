"""A Room's three volumes: Resume, Duck and Announce (DL-248, DL-300).

They are operational state, like the current Room Posture: kept in ``htbw.truth``, shown
on the Place's Overview beside *Spoken response output* and changed there by whoever may
control the speaker. They belong to the Place, not to a speaker. A Merged Place has its own,
which start as the average of its Rooms' and end when it is unmerged (DL-301).

- **Resume Volume** is the level music comes back to. It is unknown until somebody sets it
  or it is learned.
- **Duck** is how far playing music drops, in percent of its current volume.
- **Announce Volume** is the level an answer is spoken at.

**Learning.** A volume somebody sets on the chosen speaker while it plays becomes the
Resume Volume once it has held for the household's learning time. A level BehavesWell sets
for a moment (``RuntimeVolumes.hold``) is never learned, and neither is one that changes
again, or stops playing, before then.

.. code-block:: text

    htbw.truth: {"room_volumes": {"<place_id>": {
        "resume": 0-100 | null, "duck": 0-100, "announce": 0-100,
        "history": [{"at", "user": "<user id>" | null, "learned": bool,
                     "volume": "resume" | "duck" | "announce", "was", "now"}, ...]}},
        "speaker_groups": (``speaker_groups``)}
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from typing import Any

from homeassistant.auth.models import User
from homeassistant.components.media_player import ATTR_MEDIA_VOLUME_LEVEL
from homeassistant.components.media_player import DOMAIN as MEDIA_PLAYER_DOMAIN
from homeassistant.const import EVENT_STATE_CHANGED, STATE_PLAYING
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later

from .authorization import is_household_user, linked_person_id
from .commissioning import (
    Holder,
    MergedPlace,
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
from .interaction import ROLE_SOURCES, project_role, role_together
from .learned_behavior import learning_for
from .models import HTBWConfigEntry
from .music_source import player_named
from .person_lifecycle import trust_content
from .person_setup import household_content
from .placement import placements
from .posture_control import household_catalog
from .room_config import FIELD_REFERENCES
from .vocabulary import SCOPE_PLACE

SECTION_ROOM_VOLUMES = "room_volumes"
SECTION_SPEAKER_GROUPS = "speaker_groups"
# What a speaker is used for (DL-314): music, and spoken answers.
MUSIC = InteractionFunction.MUSIC
SPOKEN = InteractionFunction.SPOKEN_RESPONSE_OUTPUT
CAPABILITY = ROLE_SOURCES[SPOKEN].capability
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
    # Each speaker's own Resume Volume, where a Room uses several together (DL-308).
    speakers: Mapping[str, int] = field(default_factory=dict)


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
        and set(raw) - {"speakers"} == {*VOLUMES, "history"}
        and (raw["resume"] is None or _level(raw["resume"]))
        and _level(raw["duck"])
        and _level(raw["announce"])
        and isinstance(raw["history"], list)
        and all(
            isinstance(e, dict) and set(e) - {"speaker"} == _EVENT_FIELDS for e in raw["history"]
        )
        and isinstance(speakers := raw.get("speakers", {}), dict)
        and all(isinstance(s, str) and _level(n) for s, n in speakers.items())
    ):
        raise ValueError("Malformed Room volumes")
    return Volumes(raw["resume"], raw["duck"], raw["announce"], dict(speakers))


def truth_section(entry: HTBWConfigEntry, name: str) -> Mapping[str, Any] | None:
    """A section of ``htbw.truth``; None when it can't be read."""
    stores = entry.runtime_data.stores
    store = None if stores is None else stores.stores.get(STORE_TRUTH)
    if store is None or not store.readable or store.document is None:
        return None
    section = store.document["content"].get(name, {})
    return section if isinstance(section, dict) else None


def _merged(entry: HTBWConfigEntry, place_id: str) -> MergedPlace | None:
    record = merged_record(entry, place_id)
    return parse_merged(record) if record is not None else None


def _average(levels: list[int]) -> int | None:
    return round(sum(levels) / len(levels)) if levels else None


def _held(entry: HTBWConfigEntry, section: Mapping[str, Any], place_id: str) -> Volumes:
    """What is stored, else what the Place starts with."""
    if place_id in section:
        return _parse(section[place_id])
    if (merged := _merged(entry, place_id)) is None:
        return Volumes()
    # The Rooms' own don't change while they are merged, so this is what they were then.
    rooms = [_held(entry, section, area_id) for area_id in merged.area_ids]
    duck, announce = _average([r.duck for r in rooms]), _average([r.announce for r in rooms])
    if duck is None or announce is None:
        return Volumes()
    return Volumes(_average([r.resume for r in rooms if r.resume is not None]), duck, announce)


def room_volumes(entry: HTBWConfigEntry, place_id: str) -> Volumes:
    """This Place's volumes, or what it starts with. ``ValueError`` if unreadable."""
    section = truth_section(entry, SECTION_ROOM_VOLUMES)
    if section is None:
        raise ValueError("The Room volumes cannot be read")
    return _held(entry, section, place_id)


def volume_history(entry: HTBWConfigEntry, place_id: str) -> list[dict[str, Any]]:
    """What changed this Place's volumes, oldest first. ``ValueError`` if unreadable."""
    section = truth_section(entry, SECTION_ROOM_VOLUMES)
    if section is None:
        raise ValueError("The Room volumes cannot be read")
    if place_id not in section:
        return []
    _parse(section[place_id])
    return list(section[place_id]["history"])


async def _write(
    entry: HTBWConfigEntry,
    place_id: str,
    volume: str,
    value: int | Mapping[str, int],
    *,
    user: str | None,
    learned: bool,
    check: Callable[[], None],
    of: Iterable[str] = (),
) -> None:
    """Save one volume, or Resume Volumes by speaker, whose average is then the Room's.

    ``of``: every speaker the Room uses together.
    """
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
            held = _held(entry, section, place_id)
        except ValueError as err:
            raise RoomVolumeError(ERR_UNAVAILABLE) from err
        # What is different: for which speaker, what it was and is.
        changes: list[tuple[str | None, int | None, int]]
        if isinstance(value, int):
            changes = [(None, getattr(held, volume), value)]
            new = replace(held, **{volume: value})  # type: ignore[arg-type]
        else:
            changes = [(s, held.speakers.get(s, held.resume), n) for s, n in value.items()]
            speakers = {**held.speakers, **value}
            levels = [n for s in of if (n := speakers.get(s, held.resume)) is not None]
            new = replace(held, resume=_average(levels), speakers=speakers)
        changes = [c for c in changes if c[1] != c[2]]
        if not changes:
            return
        event = {"at": datetime.now(UTC).isoformat(), "user": user, "learned": learned}
        events = [
            {**event, "volume": volume, "was": was, "now": now}
            | ({"speaker": speaker} if speaker is not None else {})
            for speaker, was, now in changes
        ]
        history = section[place_id]["history"] if place_id in section else []
        data = asdict(new)
        if not data["speakers"]:
            del data["speakers"]
        section[place_id] = {**data, "history": [*history, *events][-HISTORY_LIMIT:]}

    result = await stores.async_commit(STORE_TRUTH, _apply)
    if not result.verified:
        raise RoomVolumeError(ERR_NOT_SAVED)


# --- The Place's speakers ----------------------------------------------------------------


def _holders(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> list[Holder]:
    if (record := merged_record(entry, place_id)) is not None:
        members, overlay = place_holders(hass, entry, parse_merged(record))
        return [*members, overlay]
    if (record := place_record_for(entry, place_id)) is not None:
        return [load_holder(place_id, record)]
    return []


def _speaker(
    hass: HomeAssistant, holders: list[Holder], function: InteractionFunction
) -> str | None:
    """The one speaker in use for music or for spoken answers, by entity_id."""
    _, selected = project_role(
        hass,
        function,
        union_groups(holders),
        [a for holder in holders for a in holder.assignments],
    )
    return _entity(hass, *selected) if selected is not None else None


def _entity(hass: HomeAssistant, name: str, reference: str) -> str | None:
    return speaker_entity(hass, FIELD_REFERENCES[name][1], reference)


def speaker_entity(hass: HomeAssistant, kind: ReferenceType, reference: str) -> str | None:
    """A speaker's entity, by it or by its device; None where a device has none, or several."""
    if kind is not ReferenceType.DEVICE_ID:
        return reference
    players = [
        e.entity_id
        for e in er.async_entries_for_device(er.async_get(hass), reference)
        if e.domain == MEDIA_PLAYER_DOMAIN
    ]
    return players[0] if len(players) == 1 else None


def _chosen(hass: HomeAssistant, holder: Holder, function: InteractionFunction) -> list[str]:
    """The speaker a Room uses, or those it uses together (DL-308).

    Music uses those for spoken answers until the household chooses some for it (DL-314).
    """
    both = role_together(hass, function, union_groups([holder]), holder.assignments)
    speakers = [s for name, reference in both if (s := _entity(hass, name, reference))]
    if speakers:
        return list(dict.fromkeys(speakers))
    one = _speaker(hass, [holder], function)
    if one is None and function is MUSIC:
        return _chosen(hass, holder, SPOKEN)
    return [one] if one is not None else []


def chosen_speakers(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    place_id: str,
    *,
    grouped: bool = True,
    function: InteractionFunction = MUSIC,
) -> dict[str, str]:
    """Every speaker the household chose for a Place, each with whose level it has.

    A Merged Place uses those chosen in each of its Rooms (DL-301). ``grouped`` False leaves
    out all but the first of those a Room uses together: apart they would echo.
    ``ValueError`` and its like where the setup is unreadable.
    """
    holders = _holders(hass, entry, place_id)
    if placements(household_content(entry) or {}).get(CAPABILITY, SCOPE_PLACE) != SCOPE_PLACE:
        return {}
    found: dict[str, str] = {}
    for holder in holders:
        speakers = _chosen(hass, holder, function)
        for speaker in speakers if grouped else speakers[:1]:
            found.setdefault(speaker, holder.key)
    if not found and (one := _speaker(hass, holders, function)) is not None:
        found[one] = place_id
    return found


def place_speakers(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> dict[str, str]:
    """Every speaker a Place plays music on now, each with whose level it has.

    That is a Room's, or the Place's. Those one Room uses together are all used once their
    group works. Unreadable setup has no speaker.
    """
    try:
        return chosen_speakers(
            hass, entry, place_id, grouped=speaker_group(hass, entry, place_id) is not None
        )
    except KeyError, TypeError, ValueError:
        return {}


def answer_speakers(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str
) -> tuple[list[str], str | None]:
    """The speakers that say a Place's answers, and their group where it has just those."""
    try:
        speakers = list(chosen_speakers(hass, entry, place_id, function=SPOKEN))
        group = speaker_group(hass, entry, place_id)
        if (
            group is not None
            and len(speakers) > 1
            and set(speakers) == set(group_speakers(hass, entry, place_id))
        ):
            return speakers, group[1]
        return list(chosen_speakers(hass, entry, place_id, grouped=False, function=SPOKEN)), None
    except KeyError, TypeError, ValueError:
        return [], None


def room_together(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    place_id: str,
    function: InteractionFunction = MUSIC,
) -> list[str]:
    """The speakers one Room uses together (DL-308); empty where it uses one, or none."""
    if place_id.startswith(MERGED_ID_PREFIX):
        return []
    try:
        speakers = list(chosen_speakers(hass, entry, place_id, function=function))
    except KeyError, TypeError, ValueError:
        return []
    return speakers if len(speakers) > 1 else []


def group_speakers(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> list[str]:
    """The speakers a Place's group is for: a Room's, used together for music or for answers."""
    if place_id.startswith(MERGED_ID_PREFIX):
        return list(chosen_speakers(hass, entry, place_id))
    return room_together(hass, entry, place_id) or room_together(hass, entry, place_id, SPOKEN)


def resume_of(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str, speaker: str
) -> int | None:
    """One speaker's Resume Volume: its own where its Room uses several, else the Room's."""
    volumes = room_volumes(entry, place_id)
    if speaker in volumes.speakers and speaker in room_together(hass, entry, place_id):
        return volumes.speakers[speaker]
    return volumes.resume


def vocabulary_speakers(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> list[str]:
    """Every speaker in a Place's vocabulary, chosen for something or not."""
    try:
        holders = _holders(hass, entry, place_id)
        if placements(household_content(entry) or {}).get(CAPABILITY, SCOPE_PLACE) != SCOPE_PLACE:
            return []
        found, _ = project_role(hass, SPOKEN, union_groups(holders), [])
    except KeyError, TypeError, ValueError:
        return []
    speakers = [s for name, reference in found if (s := _entity(hass, name, reference))]
    return list(dict.fromkeys(speakers))


def other_speakers(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> list[str]:
    """The speakers in a Place's vocabulary that aren't the ones it plays music on."""
    used = place_speakers(hass, entry, place_id)
    return [s for s in vocabulary_speakers(hass, entry, place_id) if s not in used]


def speaker_group(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str
) -> tuple[str, str] | None:
    """BehavesWell's own group for a Place: its identifier and its entity, while it works."""
    for group_id, held in (truth_section(entry, SECTION_SPEAKER_GROUPS) or {}).items():
        if isinstance(held, dict) and held.get("place") == place_id:
            player = player_named(hass, group_id)
            return (group_id, player) if player is not None else None
    return None


def place_speaker(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> str | None:
    """What a Place's music is heard on, by entity_id: its speaker, or its speakers' group."""
    speakers = place_speakers(hass, entry, place_id)
    if len(speakers) > 1 and (group := speaker_group(hass, entry, place_id)) is not None:
        return group[1]
    return next(iter(speakers), None)


def active_place(entry: HTBWConfigEntry, area_id: str) -> str:
    """The Place an Area is used as now: its Merged Place, else itself."""
    merged = merged_by_area(entry).get(area_id)
    return merged.merged_id if merged is not None else area_id


# --- Seeing and changing them -----------------------------------------------------------


def may_use(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, capability: str, operation: str
) -> bool:
    """Whether a signed-in household account's role permits this here."""
    person_id = linked_person_id(hass, user)
    if not is_household_user(user) or person_id is None:
        return False
    stores = entry.runtime_data.stores
    decision = evaluate_function(
        household_content(entry),
        trust_content(stores) if stores is not None else None,
        household_catalog(entry),
        resolved_person_id=person_id,
        function=capability,
        operation=operation,
    )
    return decision.outcome is FunctionOutcome.ROLE_PERMITS


def _may(hass: HomeAssistant, entry: HTBWConfigEntry, user: User, operation: str) -> bool:
    return may_use(hass, entry, user, CAPABILITY, operation)


def volumes_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str, user: User
) -> dict[str, Any] | None:
    """A Place's volumes for this user; None where it has no speaker, or they may not see it."""
    if place_speaker(hass, entry, place_id) is None:
        return None
    can_control = _may(hass, entry, user, OPERATION_CONTROL)
    if not can_control and not _may(hass, entry, user, OPERATION_VIEW):
        return None
    try:
        volumes = room_volumes(entry, place_id)
    except ValueError:
        return {"available": False}
    view = {
        "available": True,
        "can_control": can_control,
        **{name: getattr(volumes, name) for name in VOLUMES},
    }
    if together := room_together(hass, entry, place_id):
        view["speakers"] = [
            {
                "id": s,
                "name": state.name if (state := hass.states.get(s)) is not None else s,
                "resume": volumes.speakers.get(s, volumes.resume),
            }
            for s in together
        ]
    return view


async def async_set_volume(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    place_id: str,
    volume: str,
    value: int,
    speaker: str | None = None,
) -> None:
    """Change one of a Place's volumes (control of the speaker). ``RoomVolumeError``.

    ``speaker``: the one whose own Resume Volume it is, where a Room uses several together.
    """
    if volume not in VOLUMES or not _level(value) or (speaker and volume != "resume"):
        raise RoomVolumeError(ERR_INVALID)

    def _check() -> None:
        if not _may(hass, entry, user, OPERATION_CONTROL):
            raise RoomVolumeError(ERR_NOT_AUTHORIZED)
        if place_speaker(hass, entry, place_id) is None or (
            speaker is not None and speaker not in room_together(hass, entry, place_id)
        ):
            raise RoomVolumeError(ERR_NO_SPEAKER)

    _check()
    # Asked again as it is saved: the speaker or the permission may have changed.
    await _write(
        entry,
        place_id,
        volume,
        value if speaker is None else {speaker: value},
        user=user.id,
        learned=False,
        check=_check,
        of=room_together(hass, entry, place_id),
    )


# --- Learning ---------------------------------------------------------------------------


def _percent(state: State | None) -> int | None:
    level = state.attributes.get(ATTR_MEDIA_VOLUME_LEVEL) if state is not None else None
    return round(level * 100) if isinstance(level, int | float) else None


def _place_of(hass: HomeAssistant, entry: HTBWConfigEntry, speaker: str) -> str | None:
    """The one Place whose volumes this speaker uses now; None when none or several do."""
    if entry.runtime_data.stores is None:
        return None
    places = {active_place(entry, record.key) for record in entry.runtime_data.records}
    found = [p for p in places if place_speaker(hass, entry, p) == speaker]
    return found[0] if len(found) == 1 else None


@callback
def async_learn_later(
    hass: HomeAssistant, entry: HTBWConfigEntry, speaker: str, level: int, user: str | None
) -> None:
    """Learn this level once it has held, where the household lets it be learned."""
    runtime: RuntimeVolumes = entry.runtime_data.volumes
    runtime.forget(speaker)
    learning = learning_for(household_content(entry), CAPABILITY)
    if learning is None or _place_of(hass, entry, speaker) is None:
        return

    async def _held(_now: datetime) -> None:
        runtime.waiting.pop(speaker, None)
        # It may have stopped while BehavesWell was changing it.
        if (now := hass.states.get(speaker)) is None or now.state != STATE_PLAYING:
            return
        await _async_learn(hass, entry, speaker, level, user)

    runtime.waiting[speaker] = async_call_later(hass, learning.total_seconds(), _held)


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
        async_learn_later(hass, entry, speaker, level, new.context.user_id)

    entry.async_on_unload(
        hass.bus.async_listen(EVENT_STATE_CHANGED, _changed, event_filter=_volume_or_playing)
    )
    entry.async_on_unload(runtime.clear)


async def _async_learn(
    hass: HomeAssistant, entry: HTBWConfigEntry, speaker: str, level: int, user: str | None
) -> None:
    place_id = _place_of(hass, entry, speaker)
    if place_id is None or learning_for(household_content(entry), CAPABILITY) is None:
        return
    # Speakers used together keep the balance they have now, each its own level.
    together = room_together(hass, entry, place_id)
    levels = {s: n for s in together if (n := _percent(hass.states.get(s))) is not None}
    try:
        await _write(
            entry,
            place_id,
            "resume",
            levels or level,
            user=user,
            learned=True,
            check=lambda: None,
            of=together,
        )
    except RoomVolumeError:
        # Nothing was learned; the Resume Volume stays as it was and the next change counts.
        return
