"""Records what is read to a household voice assistant (WP-22, #163; DL-267, DL-270).

The assistant speaks a prompt and listens, with Home Assistant's own
``assist_satellite.ask_question`` action, called as the signed-in user. Home Assistant ends
that after speech-to-text, so a phrase is never handled as a command. The text it answers
with is ignored.

**Owner-approved Native-First deviation (DL-175, DL-267, DL-270).** The action gives text, no sound,
and Home Assistant offers the sound only through ``assist_pipeline/device/capture``, an
administrators' command its developer documentation doesn't describe. This module does what
that command does: it places a listener for one device in ``assist_pipeline``'s
``device_audio_queues`` while the phrase is read. That is all it uses of the internals, and
only here. Without it, no assistant is offered and the browser's microphone still works.
It records only for ``voice_enrollment`` and, since DL-270, the accuracy test in
``voice_accuracy``. They decide who may; nothing here is stored or logged.
"""

from __future__ import annotations

import asyncio
from array import array
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from homeassistant.auth.models import User
from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.const import ATTR_SUPPORTED_FEATURES, STATE_UNAVAILABLE
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceNotFound, Unauthorized
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later
from homeassistant.util import ulid as ulid_util

# Home Assistant's own values, written here because importing either integration would load it.
# test_voice_assistant_capture.py compares them with the installed Home Assistant.
SATELLITE_DOMAIN = "assist_satellite"
PIPELINE_DOMAIN = "assist_pipeline"
SERVICE_ASK_QUESTION = "ask_question"
FEATURE_START_CONVERSATION = 2
STATE_IDLE = "idle"
EVENT_RECORDING = "assist_pipeline_recording"
SAMPLE_RATE = 16000
SAMPLE_BYTES = 2

ERR_ASSISTANT_UNAVAILABLE = "assistant_unavailable"
ERR_ASSISTANT_BUSY = "assistant_busy"
ERR_ASSISTANT_NOT_HEARD = "assistant_not_heard"
ERR_ASSISTANT_CUT_SHORT = "assistant_cut_short"
ERR_ASSISTANT_INTERRUPTED = "assistant_interrupted"

# The prompt, the phrase and its transcription together.
TIMEOUT_SECONDS = 60
MAX_SECONDS = 20
# An assistant stops listening at a pause. Even read quickly, none of the ten phrases is this
# short, so less than this is the start of one, not a whole one.
MIN_SECONDS = 3
# Below this peak there is no speech at all; it says nothing about recognition (DL-36).
_SILENCE_PEAK = 164
# Recorded phrases wait in memory for Next, and no longer than this after the last one.
HOLD_SECONDS = 15 * 60

_ORDINALS = (
    "first",
    "second",
    "third",
    "fourth",
    "fifth",
    "sixth",
    "seventh",
    "eighth",
    "ninth",
    "tenth",
)


class CaptureError(Exception):
    """The phrase wasn't recorded; ``code`` says why."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class Assistant:
    """A voice assistant that can record a phrase."""

    entity_id: str
    device_id: str
    name: str
    area_id: str | None
    area: str | None


@dataclass(frozen=True, slots=True)
class HeldPhrase:
    """A recorded phrase waiting for Next, and what recorded it."""

    token: str
    recording: bytes = field(repr=False)
    assistant: Assistant


class _Listener:
    """Receives one device's audio, in place of Home Assistant's ``DeviceAudioQueue``.

    Home Assistant puts each chunk, then None when a pipeline ends. Sound after a None is a
    new pipeline's, so what a pipeline already running left behind is never kept.
    """

    def __init__(self) -> None:
        self.id = ulid_util.ulid_now()
        self.overflow = False
        self.audio = bytearray()
        self._ended = False

    @property
    def queue(self) -> _Listener:
        return self

    @callback
    def put_nowait(self, chunk: bytes | None) -> None:
        if chunk is None:
            self._ended = True
            return
        if self._ended:
            self._ended = False
            self.audio.clear()
        room = MAX_SECONDS * SAMPLE_RATE * SAMPLE_BYTES - len(self.audio)
        self.audio += chunk[:room]


def _listeners(hass: HomeAssistant) -> dict[str, Any] | None:
    """Home Assistant's listeners by device; None when this version has none we know."""
    found = getattr(hass.data.get(PIPELINE_DOMAIN), "device_audio_queues", None)
    return found if isinstance(found, dict) else None


def assistants(hass: HomeAssistant, user: User) -> list[Assistant]:
    """The voice assistants this user may control that can prompt and record, by name."""
    if _listeners(hass) is None or not hass.services.has_service(
        SATELLITE_DOMAIN, SERVICE_ASK_QUESTION
    ):
        return []
    devices, areas = dr.async_get(hass), ar.async_get(hass)
    found = []
    for entity in er.async_get(hass).entities.values():
        state = hass.states.get(entity.entity_id)
        if (
            entity.domain != SATELLITE_DOMAIN
            or entity.device_id is None
            or state is None
            or state.state == STATE_UNAVAILABLE
            or not state.attributes.get(ATTR_SUPPORTED_FEATURES, 0) & FEATURE_START_CONVERSATION
            or not user.permissions.check_entity(entity.entity_id, POLICY_CONTROL)
        ):
            continue
        device = devices.async_get(entity.device_id)
        area_id = entity.area_id or (device.area_id if device is not None else None)
        area = areas.async_get_area(area_id) if area_id else None
        found.append(
            Assistant(
                entity.entity_id,
                entity.device_id,
                state.name,
                area.id if area is not None else None,
                area.name if area is not None else None,
            )
        )
    return sorted(found, key=lambda a: (a.name.casefold(), a.entity_id))


def phrase_prompt(index: int) -> str:
    """What the assistant says before enrollment phrase ``index``."""
    return f"Speak the {_ORDINALS[index]} phrase now."


def _usable(audio: bytes, min_seconds: float) -> bytes:
    audio = audio[: len(audio) - len(audio) % SAMPLE_BYTES]
    if not audio or max(map(abs, array("h", audio))) < _SILENCE_PEAK:
        raise CaptureError(ERR_ASSISTANT_NOT_HEARD)
    if len(audio) < min_seconds * SAMPLE_RATE * SAMPLE_BYTES:
        raise CaptureError(ERR_ASSISTANT_CUT_SHORT)
    return audio


async def async_record(
    hass: HomeAssistant, user: User, assistant: Assistant, prompt: str, min_seconds: float
) -> bytes:
    """Have the assistant say ``prompt`` and record what it hears.

    16 kHz, 16-bit, mono, as the App expects. Raises ``CaptureError``.
    """
    listeners = _listeners(hass)
    state = hass.states.get(assistant.entity_id)
    if listeners is None or state is None or state.state == STATE_UNAVAILABLE:
        raise CaptureError(ERR_ASSISTANT_UNAVAILABLE)
    device_id = assistant.device_id
    # Never taken from another recording under way on the same device.
    if state.state != STATE_IDLE or device_id in listeners:
        raise CaptureError(ERR_ASSISTANT_BUSY)
    listener = _Listener()
    listeners[device_id] = listener
    try:
        # As Home Assistant's own command does, so the logbook shows that sound was recorded.
        hass.bus.async_fire(EVENT_RECORDING, {"device_id": device_id, "seconds": TIMEOUT_SECONDS})
        async with asyncio.timeout(TIMEOUT_SECONDS):
            await hass.services.async_call(
                SATELLITE_DOMAIN,
                SERVICE_ASK_QUESTION,
                {
                    "entity_id": assistant.entity_id,
                    "question": prompt,
                    "preannounce": False,
                },
                blocking=True,
                return_response=True,
                context=Context(user_id=user.id),
            )
        if listeners.get(device_id) is not listener:
            raise CaptureError(ERR_ASSISTANT_INTERRUPTED)
    except (ServiceNotFound, Unauthorized) as err:
        raise CaptureError(ERR_ASSISTANT_UNAVAILABLE) from err
    except (HomeAssistantError, TimeoutError) as err:
        raise CaptureError(ERR_ASSISTANT_NOT_HEARD) from err
    finally:
        if listeners.get(device_id) is listener:
            del listeners[device_id]
    return _usable(bytes(listener.audio), min_seconds)


class HeldPhrases:
    """Phrases an assistant recorded, in memory only, until Next hands them to the App.

    The page gets a token, never the sound, and only the signed-in user who recorded a phrase
    can use it. All of an enrollment's phrases go ``HOLD_SECONDS`` after the last use.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._held: dict[tuple[str, str], dict[int, HeldPhrase]] = {}
        self._timers: dict[tuple[str, str], Callable[[], None]] = {}

    @callback
    def hold(
        self, user_id: str, person_id: str, index: int, recording: bytes, assistant: Assistant
    ) -> str:
        """Keep a phrase, in place of one recorded for the same card before."""
        key = (user_id, person_id)
        phrase = HeldPhrase(ulid_util.ulid_now(), recording, assistant)
        self._held.setdefault(key, {})[index] = phrase
        self._restart(key)
        return phrase.token

    @callback
    def get(self, user_id: str, person_id: str, index: int, token: str) -> HeldPhrase | None:
        key = (user_id, person_id)
        phrase = self._held.get(key, {}).get(index)
        if phrase is None or phrase.token != token:
            return None
        self._restart(key)
        return phrase

    @callback
    def forget(self, person_id: str) -> None:
        """Forget every phrase held for the Person, whoever recorded it."""
        for key in [k for k in self._held if k[1] == person_id]:
            self._drop(key)

    @callback
    def clear(self) -> None:
        for key in list(self._held):
            self._drop(key)

    @callback
    def _drop(self, key: tuple[str, str]) -> None:
        self._held.pop(key, None)
        if (cancel := self._timers.pop(key, None)) is not None:
            cancel()

    @callback
    def _restart(self, key: tuple[str, str]) -> None:
        if (cancel := self._timers.pop(key, None)) is not None:
            cancel()

        @callback
        def _expired(_now: datetime) -> None:
            self._timers.pop(key, None)
            self._held.pop(key, None)

        self._timers[key] = async_call_later(self._hass, HOLD_SECONDS, _expired)
