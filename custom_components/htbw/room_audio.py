"""Music lowered while somebody speaks to the home, and answers on the Room's speaker (DL-300).

When a voice assistant starts listening in a Place whose chosen speaker is playing, the music
drops by the Duck volume. The answer is played on that speaker at the Announce Volume, and the
voice assistant is given an empty answer, so that it stays quiet. Then the music goes back to
the volume it had. None of it is ever learned (``room_volumes``).

**When the speaker can't be used** (none is chosen, it is off or unavailable, or it can't play
over what is playing), the voice assistant answers itself. So it does with a question it must
hear the reply to, because it listens as soon as its own voice stops.

**Nothing stays low.** Listening lowers the music for 12 seconds at most, working out an
answer for 45, and an answer for about as long as it takes to say. A volume somebody changes
meanwhile is left as they set it.

An empty answer is Home Assistant's own behavior, not a documented promise (DL-300 clause 6):
``test_room_audio`` watches it. Everything else here is a documented action.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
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
from .room_volumes import (
    RuntimeVolumes,
    Volumes,
    active_place,
    place_speaker,
    room_volumes,
    volume_room,
)

_LOGGER = logging.getLogger(__name__)

SATELLITE_DOMAIN = "assist_satellite"
_LISTENING, _PROCESSING, _RESPONDING = "listening", "processing", "responding"
LISTEN_LIMIT = 12
PROCESS_LIMIT = 45
RESPOND_LIMIT = 120
PLAY_LIMIT = 15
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


def _together(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str, speaker: str) -> set[str]:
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


def _area(hass: HomeAssistant, entity_id: str) -> str | None:
    found = er.async_get(hass).async_get(entity_id)
    if found is None or found.area_id or found.device_id is None:
        return found.area_id if found is not None else None
    device = dr.async_get(hass).async_get(found.device_id)
    return device.area_id if device is not None else None


def _volumes(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str, speaker: str
) -> Volumes | None:
    area_id = volume_room(hass, entry, place_id, speaker)
    try:
        return room_volumes(entry, area_id) if area_id is not None else None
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
        await _async_restore(hass, entry, place_id)

    audio.cancel = async_call_later(hass, seconds, _end)


async def _async_lower(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> None:
    """Lower what is playing in a Place by its Duck volume."""
    speaker = place_speaker(hass, entry, place_id)
    if speaker is None or (volumes := _volumes(hass, entry, place_id, speaker)) is None:
        return
    audio = _audio(entry, place_id)
    async with audio.lock:
        for player in sorted(_together(hass, entry, place_id, speaker)):
            state, level = hass.states.get(player), _level(hass, player)
            if state is None or state.state != STATE_PLAYING or level is None:
                continue
            # Already lowered, by an earlier question: never lowered twice.
            if player not in audio.speakers and volumes.duck:
                await _async_set(
                    hass, entry, audio, player, round(level * (1 - volumes.duck / 100), 2)
                )


async def _async_restore(hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str) -> None:
    """Put back every volume changed for a moment, unless somebody has changed it since."""
    audio = _audio(entry, place_id)
    async with audio.lock:
        audio.stop_waiting()
        audio.answering = False
        speakers, audio.speakers = audio.speakers, {}
        volumes: RuntimeVolumes = entry.runtime_data.volumes
        for speaker, changed in speakers.items():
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
            entry.async_create_task(hass, _async_restore(hass, entry, place_id), "htbw restore")

    @callback
    def _unload() -> None:
        for place_id, audio in entry.runtime_data.audio.items():
            audio.stop_waiting()
            if audio.speakers:
                hass.async_create_task(_async_restore(hass, entry, place_id), "htbw restore")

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
    if area_id is None or satellite_id is None or not text.strip():
        return False
    place_id = active_place(entry, area_id)
    speaker = place_speaker(hass, entry, place_id)
    state = hass.states.get(speaker) if speaker is not None else None
    if speaker is None or state is None or state.state in _SILENT:
        return False
    features = MediaPlayerEntityFeature(state.attributes.get(ATTR_SUPPORTED_FEATURES, 0))
    volumes = _volumes(hass, entry, place_id, speaker)
    assistant = _assistant(hass, entry, satellite_id)
    if (
        MediaPlayerEntityFeature.MEDIA_ANNOUNCE not in features
        or volumes is None
        or assistant is None
        or assistant.tts_engine is None
    ):
        return False
    found = er.async_get(hass).async_get(speaker)
    # Where an announcement has a volume of its own, the music keeps its lowered one.
    extra: dict[str, Any] | None = {
        "sonos": {"volume": volumes.announce},
        "music_assistant": {"announce_volume": volumes.announce, "use_pre_announce": False},
    }.get(found.platform if found is not None else "")
    audio = _audio(entry, place_id)
    audio.answering = True
    _end_after(hass, entry, place_id, audio, PLAY_LIMIT + _seconds(text))
    try:
        media = _speech(hass, assistant, text)
        if extra is None:
            async with audio.lock:
                await _async_set(hass, entry, audio, speaker, volumes.announce / 100)
        async with asyncio.timeout(PLAY_LIMIT):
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
        audio.answering = False
        # The voice assistant says it now, and its own states end this.
        _end_after(hass, entry, place_id, audio, PROCESS_LIMIT)
        return False
    _end_after(hass, entry, place_id, audio, _seconds(text))
    return True
