"""Music lowered while somebody speaks to the home, and answers on the Room's speaker (DL-300).

When a voice assistant starts listening in a Place, every speaker in its vocabulary that plays
drops by the Duck volume (DL-314), a television's too. The answer is played on the speaker for
spoken answers at the Announce Volume, and the voice assistant is given an empty answer, so that
it stays quiet. Then each speaker goes back to the volume it had. None of it is ever learned
(``room_volumes``). In a Merged Place all its speakers do the same: through the group BehavesWell
made of them, or else each by itself (DL-301).

**When the speaker can't be used** (none is chosen, it is off or unavailable, or it can't play
over what is playing), the voice assistant answers itself.

**A question** is played there too, to its end. A voice device listens again only after it said
something itself, so it is then given a few words of its own, heard or not (DL-321).

**Nothing stays low.** Listening lowers the music for 12 seconds at most, working out an
answer for 45, and an answer for about as long as it takes to say. A volume somebody changes
meanwhile is left as they set it.

An empty answer is Home Assistant's own behavior, not a documented promise (DL-300 clause 6):
``test_room_volumes`` watches it. Everything else here is a documented action.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime
from time import monotonic
from typing import Any

from homeassistant.components.media_player import (
    ATTR_GROUP_MEMBERS,
    ATTR_MEDIA_ANNOUNCE,
    ATTR_MEDIA_CONTENT_ID,
    ATTR_MEDIA_CONTENT_TYPE,
    ATTR_MEDIA_EXTRA,
    ATTR_MEDIA_VOLUME_LEVEL,
    SERVICE_PLAY_MEDIA,
    MediaPlayerEntityFeature,
)
from homeassistant.components.media_player import DOMAIN as MEDIA_PLAYER_DOMAIN
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_SUPPORTED_FEATURES,
    EVENT_STATE_CHANGED,
    SERVICE_VOLUME_SET,
    STATE_OFF,
    STATE_PLAYING,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later

from .assist_setup import assistants, own_agent, preferred_assistant
from .models import HTBWConfigEntry
from .music_source import player_id
from .room_volumes import (
    RuntimeVolumes,
    Volumes,
    active_place,
    answer_speakers,
    async_learn_later,
    place_speakers,
    resume_of,
    room_volumes,
    speaker_group,
    vocabulary_speakers,
)

_LOGGER = logging.getLogger(__name__)

SATELLITE_DOMAIN = "assist_satellite"
_LISTENING, _PROCESSING, _RESPONDING = "listening", "processing", "responding"
LISTEN_LIMIT = 12
PROCESS_LIMIT = 45
RESPOND_LIMIT = 120
PLAY_LIMIT = 15
# How long a speaker has to report the volume it had, once it has said an answer.
SAID = 0.5
# A change a speaker reports late is still BehavesWell's own, so it isn't learned.
SETTLE = 5
_NEAR = 0.015
_SILENT = (STATE_OFF, STATE_UNAVAILABLE, STATE_UNKNOWN)


@dataclass(slots=True)
class _Changed:
    """One speaker changed for a moment: what it had, and what it was last set to."""

    before: float
    now: float


@dataclass(slots=True)
class PlaceAudio:
    """One Place, while its speakers are changed."""

    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    speakers: dict[str, _Changed] = field(default_factory=dict)
    answering: bool = False
    cancel: Callable[[], None] | None = None

    def stop_waiting(self) -> None:
        """The end that was planned, if any."""
        if self.cancel is not None:
            self.cancel()
            self.cancel = None


def _level(hass: HomeAssistant, speaker: str) -> float | None:
    state = hass.states.get(speaker)
    level = state.attributes.get(ATTR_MEDIA_VOLUME_LEVEL) if state is not None else None
    return float(level) if isinstance(level, int | float) else None


def _with_it(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str, speaker: str) -> set[str]:
    """The speaker, and those playing with it in the same Place (never another Place's)."""
    state = hass.states.get(speaker)
    members = state.attributes.get(ATTR_GROUP_MEMBERS) if state is not None else None
    return {speaker} | {
        m
        for m in members or []
        if isinstance(m, str)
        and (area_id := _area(hass, m)) is not None
        and active_place(entry, area_id) == place_id
    }


def speakers_now(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> list[str]:
    """What a Place's music is heard on now: its group once that plays, else each speaker."""
    speakers = place_speakers(hass, entry, place_id)
    if len(speakers) > 1 and (group := speaker_group(hass, entry, place_id)) is not None:
        state = hass.states.get(group[1])
        if state is not None and state.state == STATE_PLAYING:
            return [group[1]]
    return list(speakers)


def _to_lower(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str, lowered: Iterable[str]
) -> list[tuple[str, float]]:
    """Every speaker playing in the Place's vocabulary, and those playing with one, with its level.

    Each once: a group lowers its own, and one speaker may be both its brand's entity and Music
    Assistant's. Not those already ``lowered``.
    """

    def _itself(speaker: str) -> str:
        return player_id(hass, speaker) or speaker

    used = place_speakers(hass, entry, place_id)
    now = speakers_now(hass, entry, place_id)
    taken = {_itself(s) for s in lowered}
    grouped = [s for s in now if s not in used]
    if grouped:
        taken |= {_itself(s) for s in used}
    found = []
    for speaker in [*now, *vocabulary_speakers(hass, entry, place_id)]:
        alone = speaker in grouped
        for one in [speaker] if alone else sorted(_with_it(hass, entry, place_id, speaker)):
            state, level = hass.states.get(one), _level(hass, one)
            if state is None or state.state != STATE_PLAYING or level is None:
                continue
            if _itself(one) not in taken:
                taken.add(_itself(one))
                found.append((one, level))
    return found


def _area(hass: HomeAssistant, entity_id: str) -> str | None:
    found = er.async_get(hass).async_get(entity_id)
    if found is None or found.area_id or found.device_id is None:
        return found.area_id if found is not None else None
    device = dr.async_get(hass).async_get(found.device_id)
    return device.area_id if device is not None else None


def _volumes(entry: HTBWConfigEntry, place_id: str) -> Volumes | None:
    try:
        return room_volumes(entry, place_id)
    except ValueError:
        return None


def _audio(entry: HTBWConfigEntry, place_id: str) -> PlaceAudio:
    held: PlaceAudio = entry.runtime_data.audio.setdefault(place_id, PlaceAudio())
    return held


async def _async_set(
    hass: HomeAssistant, entry: HTBWConfigEntry, audio: PlaceAudio, speaker: str, level: float
) -> None:
    """Set a speaker for a moment, remembering what it had. Called with the lock held."""
    if speaker not in audio.speakers:
        before = _level(hass, speaker)
        if before is None:
            return
        volumes: RuntimeVolumes = entry.runtime_data.volumes
        volumes.hold(speaker)
        audio.speakers[speaker] = _Changed(before, before)
    audio.speakers[speaker].now = level
    await _async_volume(hass, speaker, level)


async def _async_volume(hass: HomeAssistant, speaker: str, level: float) -> None:
    try:
        await hass.services.async_call(
            MEDIA_PLAYER_DOMAIN,
            SERVICE_VOLUME_SET,
            {ATTR_ENTITY_ID: speaker, ATTR_MEDIA_VOLUME_LEVEL: level},
            blocking=True,
        )
    except HomeAssistantError, ValueError:
        _LOGGER.debug("The volume of %s couldn't be set", speaker)


@callback
def _end_after(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str, audio: PlaceAudio, seconds: float
) -> None:
    audio.stop_waiting()

    async def _end(_now: datetime) -> None:
        audio.cancel = None
        await async_restore(hass, entry, place_id)

    audio.cancel = async_call_later(hass, seconds, _end)


async def _async_lower(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> None:
    """Lower what is playing in a Place by its Duck volume."""
    if (volumes := _volumes(entry, place_id)) is None or not volumes.duck:
        return
    audio = _audio(entry, place_id)
    async with audio.lock:
        # What an earlier question lowered is never lowered twice.
        for player, level in _to_lower(hass, entry, place_id, audio.speakers):
            await _async_set(hass, entry, audio, player, round(level * (1 - volumes.duck / 100), 2))


async def async_restore(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> None:
    """Put back every volume changed for a moment, unless somebody has changed it since."""
    audio = _audio(entry, place_id)
    async with audio.lock:
        audio.stop_waiting()
        audio.answering = False
        speakers, audio.speakers = audio.speakers, {}
        volumes: RuntimeVolumes = entry.runtime_data.volumes
        for speaker, changed in speakers.items():
            if hass.states.get(speaker) is None:
                volumes.release(speaker)  # It was removed meanwhile.
                continue
            level = _level(hass, speaker)
            # A speaker may not have reported the change yet, and so still show what it had.
            if level is None or min(abs(level - changed.now), abs(level - changed.before)) <= _NEAR:
                await _async_volume(hass, speaker, changed.before)
            async_call_later(hass, SETTLE, _release(volumes, speaker))


def _release(volumes: RuntimeVolumes, speaker: str) -> Callable[[datetime], None]:
    @callback
    def _now(_at: datetime) -> None:
        volumes.release(speaker)

    return _now


@callback
def async_follow_listening(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Lower and restore as voice assistants listen, from now until the entry unloads."""

    @callback
    def _voice_assistant(data: EventStateChangedData) -> bool:
        return data["entity_id"].startswith(f"{SATELLITE_DOMAIN}.")

    @callback
    def _heard(event: Event[EventStateChangedData]) -> None:
        new, old = event.data["new_state"], event.data["old_state"]
        state = new.state if new is not None else None
        if old is not None and old.state == state:
            return
        if (area_id := _area(hass, event.data["entity_id"])) is None:
            return
        place_id = active_place(entry, area_id)
        audio = _audio(entry, place_id)
        if state == _LISTENING:
            audio.answering = False
            _end_after(hass, entry, place_id, audio, LISTEN_LIMIT)
            entry.async_create_task(hass, _async_lower(hass, entry, place_id), "htbw lower")
        elif audio.answering:
            # The answer is on the speaker: its own end is planned.
            return
        elif state == _PROCESSING:
            _end_after(hass, entry, place_id, audio, PROCESS_LIMIT)
        elif state == _RESPONDING:
            _end_after(hass, entry, place_id, audio, RESPOND_LIMIT)
        else:
            entry.async_create_task(hass, async_restore(hass, entry, place_id), "htbw restore")

    @callback
    def _unload() -> None:
        for place_id, audio in entry.runtime_data.audio.items():
            audio.stop_waiting()
            if audio.speakers:
                hass.async_create_task(async_restore(hass, entry, place_id), "htbw restore")

    entry.async_on_unload(
        hass.bus.async_listen(EVENT_STATE_CHANGED, _heard, event_filter=_voice_assistant)
    )
    entry.async_on_unload(_unload)


# --- The answer -------------------------------------------------------------------------


def _assistant(hass: HomeAssistant, entry: HTBWConfigEntry, satellite_id: str) -> Any | None:
    """The Home Assistant assistant this device uses, for its voice."""
    found = er.async_get(hass).async_get(satellite_id)
    chosen = set()
    if found is not None and found.device_id is not None:
        for e in er.async_entries_for_device(er.async_get(hass), found.device_id):
            if e.domain == "select" and (e.translation_key or "").startswith("pipeline"):
                state = hass.states.get(e.entity_id)
                chosen.add(state.state if state is not None else None)
    mine = [p for p in assistants(hass) if p.conversation_engine == own_agent(hass, entry)]
    preferred = preferred_assistant(hass)
    for assistant in mine:
        if assistant.name in chosen or (
            "preferred" in chosen and preferred is not None and preferred.id == assistant.id
        ):
            return assistant
    return mine[0] if mine else None


def _speech(hass: HomeAssistant, assistant: Any, text: str) -> str:
    """What to play, as Home Assistant's own text-to-speech in the assistant's voice."""
    from homeassistant.components.tts import (  # noqa: PLC0415
        ATTR_VOICE,
        generate_media_source_id,
    )

    return generate_media_source_id(
        hass,
        text,
        engine=assistant.tts_engine,
        language=assistant.tts_language,
        options={ATTR_VOICE: assistant.tts_voice} if assistant.tts_voice else {},
    )


def _seconds(text: str) -> float:
    """About how long it takes to fetch and say."""
    return 3 + len(text) / 13


async def async_answer_in_place(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    *,
    area_id: str | None,
    satellite_id: str | None,
    text: str,
) -> bool:
    """Play an answer on the Place's speaker; False when the voice assistant must say it."""
    left = await _async_answer(hass, entry, area_id=area_id, satellite_id=satellite_id, text=text)
    return left is not None


async def _async_answer(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    *,
    area_id: str | None,
    satellite_id: str | None,
    text: str,
) -> float | None:
    """Play it, and plan the music's return; the seconds left until it's over, None if not said.

    Music Assistant's players report back once it has been said, so the music returns then.
    Others may report back at once: what it takes to say is estimated, less the time spent.
    """
    if area_id is None or satellite_id is None or not text.strip():
        return None
    place_id = active_place(entry, area_id)
    speakers = _can_say(hass, entry, place_id)
    volumes = _volumes(entry, place_id)
    assistant = _assistant(hass, entry, satellite_id)
    if not speakers or volumes is None or assistant is None or assistant.tts_engine is None:
        return None
    audio = _audio(entry, place_id)
    audio.answering = True
    began = monotonic()
    # Music Assistant's players report back only once all of it has been said.
    limit = PLAY_LIMIT + _seconds(text)
    _end_after(hass, entry, place_id, audio, limit)
    try:
        media = _speech(hass, assistant, text)
    except HomeAssistantError, ValueError:
        said = [False] * len(speakers)
    else:
        said = await asyncio.gather(
            *(_async_say(hass, entry, audio, s, media, volumes.announce, limit) for s in speakers)
        )
    if not any(said):
        audio.answering = False
        # The voice assistant says it now, and its own states end this.
        _end_after(hass, entry, place_id, audio, PROCESS_LIMIT)
        return None
    heard = [s for s, ok in zip(speakers, said, strict=True) if ok]
    over = all(_platform(hass, s) == "music_assistant" for s in heard)
    left = SAID if over else max(SAID, _seconds(text) - (monotonic() - began))
    _end_after(hass, entry, place_id, audio, left)
    return left


def _platform(hass: HomeAssistant, speaker: str) -> str:
    found = er.async_get(hass).async_get(speaker)
    return found.platform if found is not None else ""


def _can_say(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> list[str]:
    """The speakers that can say something over what they play: the group, or each by itself."""
    speakers, group = answer_speakers(hass, entry, place_id)
    # A group nobody plays on is off, and Music Assistant wakes it to speak.
    tries = [([group], _SILENT[1:])] if group is not None else []
    for players, silent in [*tries, (speakers, _SILENT)]:
        able = [
            p
            for p in players
            if (state := hass.states.get(p)) is not None
            and state.state not in silent
            and MediaPlayerEntityFeature.MEDIA_ANNOUNCE
            in MediaPlayerEntityFeature(state.attributes.get(ATTR_SUPPORTED_FEATURES, 0))
        ]
        if able:
            return able
    return []


async def _async_say(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    audio: PlaceAudio,
    speaker: str,
    media: str,
    announce: int,
    limit: float,
) -> bool:
    # Where an announcement has a volume of its own, the music keeps its lowered one.
    extra: dict[str, Any] | None = {
        "sonos": {"volume": announce},
        "music_assistant": {"announce_volume": announce, "use_pre_announce": False},
    }.get(_platform(hass, speaker))
    try:
        if extra is None:
            async with audio.lock:
                await _async_set(hass, entry, audio, speaker, announce / 100)
        async with asyncio.timeout(limit):
            await hass.services.async_call(
                MEDIA_PLAYER_DOMAIN,
                SERVICE_PLAY_MEDIA,
                {
                    ATTR_ENTITY_ID: speaker,
                    ATTR_MEDIA_CONTENT_ID: media,
                    ATTR_MEDIA_CONTENT_TYPE: "music",
                    ATTR_MEDIA_ANNOUNCE: True,
                    ATTR_MEDIA_EXTRA: extra or {},
                },
                blocking=True,
            )
    except HomeAssistantError, TimeoutError, ValueError:
        _LOGGER.debug("The answer couldn't be played on %s", speaker)
        return False
    return True


async def _async_wait(seconds: float) -> None:
    await asyncio.sleep(seconds)


async def async_say_first(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    *,
    area_id: str | None,
    satellite_id: str | None,
    text: str,
) -> bool:
    """Say something on the Place's speaker and wait until it's over, before music starts there.

    False when it couldn't be said there.
    """
    left = await _async_answer(hass, entry, area_id=area_id, satellite_id=satellite_id, text=text)
    if left is None:
        return False
    await _async_wait(left)
    if area_id is not None:
        await async_restore(hass, entry, active_place(entry, area_id))
    return True


async def async_ask_in_place(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    *,
    area_id: str | None,
    satellite_id: str | None,
    text: str,
) -> bool:
    """Ask something on the Place's speaker and wait until it's over, so the reply can be heard.

    The music stays lowered: the voice assistant listens next, and its own states end this.
    False when it must ask itself.
    """
    left = await _async_answer(hass, entry, area_id=area_id, satellite_id=satellite_id, text=text)
    if left is None or area_id is None:
        return False
    place_id = active_place(entry, area_id)
    audio = _audio(entry, place_id)
    # Its end is planned anew first, so that the music isn't raised before the reply.
    _end_after(hass, entry, place_id, audio, left + PROCESS_LIMIT)
    await _async_wait(left)
    audio.answering = False
    await _async_lower_again(hass, entry, place_id, audio)
    return True


async def _async_lower_again(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str, audio: PlaceAudio
) -> None:
    """Lower the music a question was said over at Announce Volume, for the reply to be heard."""
    if (volumes := _volumes(entry, place_id)) is None:
        return
    async with audio.lock:
        for speaker, held in list(audio.speakers.items()):
            state, level = hass.states.get(speaker), _level(hass, speaker)
            lowered = round(held.before * (1 - volumes.duck / 100), 2)
            if (
                state is not None
                and state.state == STATE_PLAYING
                and level is not None
                # One somebody changed meanwhile is theirs.
                and abs(level - held.now) <= _NEAR
                and held.now > lowered
            ):
                await _async_set(hass, entry, audio, speaker, lowered)


# --- Volumes somebody asks for (DL-301) ---------------------------------------------------


async def async_start_at_resume(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str, *, leave: str | None = None
) -> None:
    """Set a Place's speakers to its Resume Volume, before music starts there.

    In a Merged Place each speaker is at its own Room's, moved by as much as the Place's own
    Resume Volume differs from their average. Those one Room uses together have their own.
    Unknown leaves a speaker as it is; so is ``leave``.
    """
    speakers = place_speakers(hass, entry, place_id)
    try:
        wanted = room_volumes(entry, place_id).resume
        rooms = {s: resume_of(hass, entry, owner, s) for s, owner in speakers.items()}
        owners = {owner: room_volumes(entry, owner).resume for owner in speakers.values()}
    except ValueError:
        return
    if wanted is None:
        return
    known = [level for level in owners.values() if level is not None]
    shift = wanted - sum(known) / len(known) if known and place_id not in owners else 0
    runtime: RuntimeVolumes = entry.runtime_data.volumes
    audio = _audio(entry, place_id)
    async with audio.lock:
        for speaker, level in rooms.items():
            if speaker == leave:
                continue
            new = min(1.0, max(0.0, round(wanted if level is None else level + shift) / 100))
            if (held := audio.speakers.get(speaker)) is not None:
                held.before = held.now = new
            runtime.hold(speaker)
            await _async_volume(hass, speaker, new)
            async_call_later(hass, SETTLE, _release(runtime, speaker))


async def async_change_volume(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    place_id: str,
    change: Callable[[int], int],
    user: str | None,
) -> int | None:
    """Change how loud a Place is; its new level, None when no speaker there has one.

    While it is lowered for the request itself, the new level is what it goes back to. It is
    learned like one somebody sets by hand.
    """
    audio = _audio(entry, place_id)
    result: int | None = None
    async with audio.lock:
        for speaker in speakers_now(hass, entry, place_id):
            held = audio.speakers.get(speaker)
            level = held.before if held is not None else _level(hass, speaker)
            if level is None:
                continue
            new = min(100, max(0, change(round(level * 100))))
            if held is not None:
                held.before = new / 100
            else:
                await _async_volume(hass, speaker, new / 100)
            if (state := hass.states.get(speaker)) is not None and state.state == STATE_PLAYING:
                async_learn_later(hass, entry, speaker, new, user)
            result = new if result is None else result
    return result
