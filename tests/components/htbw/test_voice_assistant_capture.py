"""WP-22 (#163, DL-267): recording an enrollment phrase through a household voice assistant.

The assistant is synthetic: it stands for ``assist_satellite.ask_question`` and puts generated
sound, never anyone's voice, where Home Assistant's pipeline would.
"""

from __future__ import annotations

import asyncio
import base64
from collections.abc import Callable
from datetime import timedelta
from http import HTTPStatus
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import homeassistant.components
import pytest
from homeassistant.core import Event, HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry, MockUser, async_fire_time_changed
from pytest_homeassistant.typing import ClientSessionGenerator, WebSocketGenerator

from custom_components.htbw import person_lifecycle
from custom_components.htbw import voice_assistant_capture as vac
from custom_components.htbw.consent import captured as consent_captured
from custom_components.htbw.const import DOMAIN
from custom_components.htbw.websocket import COMMAND_VOICE_CAPTURE

from .test_enrollment import TEN, EnrollingApp, _phrase, _post
from .test_enrollment import keeping as keeping  # noqa: PLC0414
from .test_enrollment import voice_app as voice_app  # noqa: PLC0414
from .test_person_setup import OTHER, SELF, _consent, _household, _voice, _ws

SATELLITE = "assist_satellite.synthetic_kitchen"
SECOND = vac.SAMPLE_RATE * vac.SAMPLE_BYTES


def _sound(seconds: float, level: int = 2000) -> bytes:
    return level.to_bytes(2, "little", signed=True) * int(seconds * vac.SAMPLE_RATE)


class Assistant:
    """A satellite that hears ``heard`` when asked; ``during`` runs while it listens."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.queues: dict[str, Any] = {}
        hass.data[vac.PIPELINE_DOMAIN] = SimpleNamespace(device_audio_queues=self.queues)
        owner = MockConfigEntry(domain="test")
        owner.add_to_hass(hass)
        area = ar.async_get(hass).async_create("Synthetic Kitchen")
        device = dr.async_get(hass).async_get_or_create(
            config_entry_id=owner.entry_id, identifiers={("test", "satellite")}
        )
        dr.async_get(hass).async_update_device(device.id, area_id=area.id)
        er.async_get(hass).async_get_or_create(
            "assist_satellite",
            "test",
            "satellite",
            suggested_object_id="synthetic_kitchen",
            device_id=device.id,
        )
        self.hass, self.device_id, self.area_id = hass, device.id, area.id
        self.heard: list[bytes | None] = [_sound(5), None]
        self.error: Exception | None = None
        self.during: Callable[[], Any] | None = None
        self.calls: list[ServiceCall] = []
        self.state()
        hass.services.async_register(
            "assist_satellite", "ask_question", self._ask, supports_response=SupportsResponse.ONLY
        )

    def state(self, state: str = "idle", features: int = 3) -> None:
        self.hass.states.async_set(
            SATELLITE,
            state,
            {"friendly_name": "Kitchen assistant", "supported_features": features},
        )

    async def _ask(self, call: ServiceCall) -> dict[str, Any]:
        self.calls.append(call)
        listener = self.queues[self.device_id]
        for chunk in self.heard:
            listener.queue.put_nowait(chunk)
        if self.during is not None:
            await self.during()
        if self.error is not None:
            raise self.error
        return {"id": None, "sentence": "synthetic words"}


@pytest.fixture
def assistant(hass: HomeAssistant) -> Assistant:
    return Assistant(hass)


async def _capture(client: Any, index: int = 0, entity: str = SATELLITE, who: str = SELF) -> Any:
    return await _ws(
        client,
        {"type": COMMAND_VOICE_CAPTURE, "person_id": who, "index": index, "assistant": entity},
    )


def _code(answer: Any) -> str:
    assert answer["success"] is False, answer
    return str(answer["error"]["code"])


async def test_a_phrase_recorded_by_a_voice_assistant_is_saved_like_any_other(
    hass: HomeAssistant,
    keeping: EnrollingApp,
    assistant: Assistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    await _household(hass, tmp_path, hass_admin_user, retain="retain")
    ws, http = await hass_ws_client(hass), await hass_client()
    recorded: list[Event] = []
    hass.bus.async_listen(vac.EVENT_RECORDING, recorded.append)
    assert (await _voice(ws))["assistants"] == [
        {"entity_id": SATELLITE, "name": "Kitchen assistant", "area": "Synthetic Kitchen"}
    ]
    # I3: nothing listens before consent stands.
    assert _code(await _capture(ws)) == "consent_not_granted"
    assert assistant.calls == []

    await _consent(ws, "grant")
    answer = await _capture(ws)
    # The page gets a token, and nothing of the sound or the words.
    assert set(answer["result"]) == {"captured"}
    (call,) = assistant.calls
    assert call.data == {
        "entity_id": SATELLITE,
        "question": "Speak the first phrase now.",
        "preannounce": False,
    }
    assert call.context.user_id == hass_admin_user.id
    assert assistant.queues == {}
    await hass.async_block_till_done()
    assert [e.data["device_id"] for e in recorded] == [assistant.device_id]

    status, body = await _phrase(http, 0, answer["result"])
    assert status == HTTPStatus.OK, body

    assert base64.b64decode(keeping.received[0]["recording"]) == _sound(5)
    assert set(keeping.received[0]) == {"person_id", "index", "recording"}
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    (phrase,) = consent_captured(person_lifecycle.read_consent(entry, SELF)[1])
    assert (phrase["channel"], phrase["microphone"]) == ("voice_assistant", "Kitchen assistant")
    assert (phrase["device_id"], phrase["area_id"]) == (assistant.device_id, assistant.area_id)


async def test_ten_in_one_sitting_may_mix_the_browser_and_an_assistant(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    assistant: Assistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    await _household(hass, tmp_path, hass_admin_user)
    ws, http = await hass_ws_client(hass), await hass_client()
    await _consent(ws, "grant")
    held = [(await _capture(ws, i))["result"] for i in range(5)]
    assert assistant.calls[4].data["question"] == "Speak the fifth phrase now."
    # A token stands only for its own phrase, and only as it was given.
    for wrong in ([held[1], held[0], *TEN[:8]], [{"captured": "made up"}, *TEN[:9]]):
        assert await _post(http, recordings=wrong) == (
            HTTPStatus.CONFLICT,
            {"code": "invalid_recordings"},
        )
    assert (await _post(http, recordings=[{"captured": 7}, *TEN[:9]]))[0] == HTTPStatus.BAD_REQUEST
    assert voice_app.received == []

    # A failure keeps them, so Try again works; success forgets them.
    voice_app.answer = 500
    assert (await _post(http, recordings=[*held, *TEN[:5]]))[0] == HTTPStatus.CONFLICT
    voice_app.answer = "created"
    status, body = await _post(http, recordings=[*held, *TEN[:5]])
    assert status == HTTPStatus.OK, body
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    channels = [
        p["channel"] for p in consent_captured(person_lifecycle.read_consent(entry, SELF)[1])
    ]
    assert channels == ["voice_assistant"] * 5 + ["browser"] * 5
    assert (
        entry.runtime_data.held_phrases.get(hass_admin_user.id, SELF, 0, held[0]["captured"])
        is None
    )


async def test_only_whoever_may_enroll_the_person_can_have_an_assistant_listen(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    assistant: Assistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    await _household(hass, tmp_path, hass_admin_user)
    ws = await hass_ws_client(hass)
    await _consent(ws, "grant")
    # An administrator, but neither this Person nor their caretaker.
    assert (await _capture(ws, who=OTHER))["success"] is False
    assert _code(await _capture(ws, index=10)) == "invalid_recordings"
    assert _code(await _capture(ws, entity="light.synthetic")) == "assistant_unavailable"
    assert assistant.calls == []


@pytest.mark.parametrize(
    ("heard", "error", "code"),
    [
        ([None], None, "assistant_not_heard"),
        ([bytes(5 * SECOND), None], None, "assistant_not_heard"),
        ([_sound(1.5), None], None, "assistant_cut_short"),
        ([_sound(5), None], HomeAssistantError("no answer"), "assistant_not_heard"),
        ([_sound(5), None], TimeoutError(), "assistant_not_heard"),
        ([_sound(5), None], Unauthorized(), "assistant_unavailable"),
    ],
)
async def test_what_was_not_heard_properly_is_never_kept(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    assistant: Assistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
    heard: list[bytes | None],
    error: Exception | None,
    code: str,
) -> None:
    await _household(hass, tmp_path, hass_admin_user)
    ws = await hass_ws_client(hass)
    await _consent(ws, "grant")
    assistant.heard, assistant.error = heard, error
    assert _code(await _capture(ws)) == code
    assert assistant.queues == {}, "Home Assistant is left as it was"


async def test_a_busy_or_interrupted_assistant(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    assistant: Assistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    await _household(hass, tmp_path, hass_admin_user)
    ws = await hass_ws_client(hass)
    await _consent(ws, "grant")
    assistant.state("listening")
    assert _code(await _capture(ws)) == "assistant_busy"
    assistant.state()
    other = object()
    assistant.queues[assistant.device_id] = other
    assert _code(await _capture(ws)) == "assistant_busy"
    assert assistant.queues == {assistant.device_id: other}, "another recording is left alone"
    assistant.queues.clear()
    assert assistant.calls == []

    async def _taken_over() -> None:
        assistant.queues[assistant.device_id] = other

    assistant.during = _taken_over
    assert _code(await _capture(ws)) == "assistant_interrupted"
    assert assistant.queues == {assistant.device_id: other}


async def test_consent_withdrawn_while_it_listens_drops_the_phrase(
    hass: HomeAssistant,
    voice_app: EnrollingApp,
    assistant: Assistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """BW-REQ-0530: nothing recorded under a consent outlives it."""
    await _household(hass, tmp_path, hass_admin_user)
    ws, second = await hass_ws_client(hass), await hass_ws_client(hass)
    await _consent(ws, "grant")
    token = (await _capture(ws))["result"]["captured"]

    async def _withdraw() -> None:
        assert (await _consent(second, "withdraw"))["success"]

    assistant.during = _withdraw
    assert _code(await _capture(ws, 1)) == "consent_not_granted"
    held = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.held_phrases
    assert held.get(hass_admin_user.id, SELF, 0, token) is None


async def test_which_assistants_are_offered(
    hass: HomeAssistant, assistant: Assistant, hass_admin_user: MockUser
) -> None:
    names = lambda: [a.entity_id for a in vac.assistants(hass, hass_admin_user)]  # noqa: E731
    assert names() == [SATELLITE]
    assistant.state(features=1)
    assert names() == [], "it can't be asked to listen"
    assistant.state("unavailable")
    assert names() == []
    assistant.state()
    restricted = MockUser().add_to_hass(hass)
    restricted.mock_policy({})
    assert vac.assistants(hass, restricted) == [], "this user may not control it"
    found = vac.assistants(hass, hass_admin_user)[0]
    # A Home Assistant that no longer has what the approved deviation uses: not offered.
    hass.data[vac.PIPELINE_DOMAIN] = SimpleNamespace()
    assert names() == []
    with pytest.raises(vac.CaptureError, match="assistant_unavailable"):
        await vac.async_record(hass, hass_admin_user, found, "Speak now.", 1)


def test_only_the_last_pipelines_sound_is_kept_and_never_too_much() -> None:
    listener = vac._Listener()
    for chunk in (b"\1\1", None, None, b"\2\2", b"\3\3", None):
        listener.queue.put_nowait(chunk)
    assert listener.audio == b"\2\2\3\3"
    listener.queue.put_nowait(bytes(30 * SECOND))
    listener.queue.put_nowait(b"\1\1")
    assert len(listener.audio) == vac.MAX_SECONDS * SECOND


async def test_held_phrases_are_forgotten_in_time(hass: HomeAssistant) -> None:
    held = vac.HeldPhrases(hass)
    source = vac.Assistant(SATELLITE, "device", "Kitchen", None, None)
    first = held.hold("me", SELF, 0, b"one", source)
    assert held.get("me", SELF, 0, first).recording == b"one"  # type: ignore[union-attr]
    assert held.get("someone else", SELF, 0, first) is None
    again = held.hold("me", SELF, 0, b"two", source)
    assert held.get("me", SELF, 0, first) is None, "recorded again: the earlier one is gone"
    assert "two" not in repr(held.get("me", SELF, 0, again))
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=vac.HOLD_SECONDS + 1))
    await asyncio.sleep(0)
    assert held.get("me", SELF, 0, again) is None
    kept = held.hold("me", SELF, 0, b"three", source)
    held.clear()
    assert held.get("me", SELF, 0, kept) is None


def test_home_assistant_still_has_what_the_deviation_uses() -> None:
    """DL-175, DL-267: a Home Assistant that changes this fails here, not in a household."""
    root = Path(homeassistant.components.__path__[0])
    read = lambda name: (root / name).read_text(encoding="utf-8")  # noqa: E731
    run, runtime = read("assist_pipeline/run.py"), read("assist_pipeline/runtime.py")
    assert "device_audio_queues.get(\n            self._device_id" in run
    assert "audio_queue.queue.put_nowait(audio_bytes)" in run
    assert "self.capture_audio(None)" in run
    assert "self.device_audio_queues: dict[str, DeviceAudioQueue] = {}" in runtime
    assert "KEY_ASSIST_PIPELINE: HassKey[PipelineData] = HassKey(DOMAIN)" in runtime
    assert 'EVENT_RECORDING = f"{DOMAIN}_recording"' in read("assist_pipeline/const.py")
    command = read("assist_pipeline/websocket_api.py")
    assert "CAPTURE_RATE: Final = 16000" in command
    assert "CAPTURE_WIDTH: Final = 2" in command
    assert "CAPTURE_CHANNELS: Final = 1" in command
    assert "START_CONVERSATION = 2" in read("assist_satellite/const.py")
    assert 'ASK_QUESTION = "ask_question"' in read("assist_satellite/const.py")
    satellite = read("assist_satellite/entity.py")
    assert 'IDLE = "idle"' in satellite
    # Why a phrase is never a command: the question ends the pipeline after speech-to-text.
    assert "end_stage = PipelineStage.STT" in satellite
