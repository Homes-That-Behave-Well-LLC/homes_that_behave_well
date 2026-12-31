"""BehavesWell Core as a speech-to-text choice (WP-23, WP-91, #165; DL-293).

The sound goes on unchanged to the service the household chose; a copy is compared by the App.
The App and the service are synthetic and the sound is generated, never anyone's voice.
"""

# ruff: noqa: F811

from __future__ import annotations

import asyncio
import base64
from collections.abc import AsyncGenerator
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from homeassistant.components import stt
from homeassistant.components.stt.const import DATA_COMPONENT, DATA_PROVIDERS
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockUser
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw import stt as speech
from custom_components.htbw.assist_setup import (
    assist_view,
    async_add_to_assist,
    own_speech,
    speech_service,
)
from custom_components.htbw.stt import async_heard_voice, claim_voice
from custom_components.htbw.websocket import (
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_ROLES_GET,
)

from .test_assist import Pipeline, assistants
from .test_enrollment import voice_app as voice_app  # noqa: PLC0414
from .test_person_setup import SELF, _consent, _household
from .test_voice_comparison import (
    SOUND,
    Comparing,
    _entry,
    _evidence,
    comparing,  # noqa: F401
)

SERVICE = "stt.synthetic"
METADATA = stt.SpeechMetadata(
    language="en",
    format=stt.AudioFormats.WAV,
    codec=stt.AudioCodecs.PCM,
    bit_rate=stt.AudioBitRates.BITRATE_16,
    sample_rate=stt.AudioSampleRates.SAMPLERATE_16000,
    channel=stt.AudioChannels.CHANNEL_MONO,
)


class Service(stt.SpeechToTextEntity):
    """Writes down what it was given. ``reads`` stops it early, as one that hears the end does."""

    _attr_name = "Synthetic"
    entity_id = SERVICE
    supported_languages = ["en"]
    supported_formats = [stt.AudioFormats.WAV]
    supported_codecs = [stt.AudioCodecs.PCM]
    supported_bit_rates = [stt.AudioBitRates.BITRATE_16]
    supported_sample_rates = [stt.AudioSampleRates.SAMPLERATE_16000]
    supported_channels = [stt.AudioChannels.CHANNEL_MONO]

    def __init__(self) -> None:
        self.given = b""
        self.reads: int | None = None

    async def async_process_audio_stream(self, metadata: Any, stream: Any) -> stt.SpeechResult:
        self.given = b""
        read = 0
        async for chunk in stream:
            self.given += chunk
            read += 1
            if read == self.reads:
                break
        return stt.SpeechResult("synthetic words", stt.SpeechResultState.SUCCESS)


@pytest.fixture
async def service(hass: HomeAssistant) -> Service:
    for component in ("homeassistant", "conversation", "stt"):
        assert await async_setup_component(hass, component, {})
    made = Service()
    await hass.data[DATA_COMPONENT].async_add_entities([made])
    return made


@pytest.fixture
async def ws(
    hass: HomeAssistant,
    service: Service,
    comparing: Comparing,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> Any:
    await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    assert (await _consent(client, "grant"))["success"]
    comparing.compatibility_id = _evidence(hass).status.compatibility_id
    return client


async def _choose(ws: Any, *chosen: str) -> dict[str, Any]:
    await ws.send_json_auto_id(
        {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"speech_to_text": list(chosen)}}
    )
    answer: dict[str, Any] = await ws.receive_json()
    return answer


async def _view(ws: Any) -> Any:
    await ws.send_json_auto_id({"type": COMMAND_SETTINGS_ROLES_GET})
    return (await ws.receive_json())["result"]["speech_to_text"]


def _own(hass: HomeAssistant) -> stt.SpeechToTextEntity:
    entity_id = own_speech(hass, _entry(hass))
    assert entity_id is not None
    found = stt.async_get_speech_to_text_entity(hass, entity_id)
    assert found is not None
    return found


async def _speak(
    hass: HomeAssistant, metadata: stt.SpeechMetadata = METADATA, sound: bytes = SOUND
) -> stt.SpeechResult:
    async def _stream() -> AsyncGenerator[bytes]:
        for start in range(0, len(sound), 640):
            yield sound[start : start + 640]

    return await _own(hass).internal_async_process_audio_stream(metadata, _stream())


async def _heard(hass: HomeAssistant, words: str = "synthetic words") -> Any:
    return await async_heard_voice(claim_voice(_entry(hass), words))


async def test_only_the_same_words_lead_to_the_voice(
    hass: HomeAssistant, ws: Any, service: Service
) -> None:
    """BW-REQ-2600: other words find nothing; the same words from two at once are nobody's."""
    assert (await _choose(ws, SERVICE))["success"]
    await _speak(hass)
    assert await _heard(hass, "other words") is None
    assert await _heard(hass) is not None
    await _speak(hass)
    await _speak(hass)
    assert await _heard(hass) is None
    assert await _heard(hass) is None, "both are forgotten"


async def test_the_sound_goes_on_unchanged_and_is_compared(
    hass: HomeAssistant, ws: Any, service: Service, comparing: Comparing
) -> None:
    """The service's own words come back; the comparison travels with the request, once."""
    assert (await _choose(ws, SERVICE))["success"]
    said = await _speak(hass)
    assert (said.text, said.result) == ("synthetic words", stt.SpeechResultState.SUCCESS)
    assert service.given == SOUND
    heard = await _heard(hass)
    assert heard is not None
    assert heard.reason is None
    assert {seen.person_id: seen.match for seen in heard.speech[0]}[SELF] == "high"
    (asked,) = comparing.asked
    assert base64.b64decode(asked["voice_sample"]) == SOUND
    assert await _heard(hass) is None, "never for another request"


async def test_a_service_that_hears_the_end_itself(
    hass: HomeAssistant, ws: Any, service: Service, comparing: Comparing
) -> None:
    """What it read is what is compared."""
    assert (await _choose(ws, SERVICE))["success"]
    service.reads = 2
    await _speak(hass)
    assert await _heard(hass) is not None
    assert base64.b64decode(comparing.asked[0]["voice_sample"]) == SOUND[:1280]


async def test_what_is_never_compared(
    hass: HomeAssistant, ws: Any, service: Service, comparing: Comparing
) -> None:
    """Other sound, none, or while somebody is enrolling: the request goes on as before."""
    assert (await _choose(ws, SERVICE))["success"]
    other = replace(METADATA, sample_rate=stt.AudioSampleRates.SAMPLERATE_8000)
    for metadata, sound in ((other, SOUND), (METADATA, b""), (METADATA, b"RIFF" + SOUND)):
        assert (await _speak(hass, metadata, sound)).text == "synthetic words"
        assert await _heard(hass) is None
    async with _evidence(hass).enrollment_lock:
        assert (await _speak(hass)).text == "synthetic words"
    assert await _heard(hass) is None
    assert not comparing.asked


async def test_an_answer_never_waits_long_nor_uses_an_old_voice(
    hass: HomeAssistant, ws: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert (await _choose(ws, SERVICE))["success"]
    release = asyncio.Event()

    async def _slow(*_: Any) -> None:
        await release.wait()

    monkeypatch.setattr(speech, "async_compare_voice", _slow)
    monkeypatch.setattr(speech, "_WAIT_SECONDS", 0)
    await _speak(hass)
    assert await _heard(hass) is None
    release.set()
    monkeypatch.undo()
    await _speak(hass)
    now = dt_util.utcnow()
    monkeypatch.setattr(speech.dt_util, "utcnow", lambda: now + timedelta(minutes=2))
    assert await _heard(hass) is None
    await hass.async_block_till_done()


async def test_the_choice(hass: HomeAssistant, ws: Any, service: Service) -> None:
    """None until chosen; never BehavesWell itself; one that is gone stays listed."""
    mine = _own(hass)
    assert (await _view(ws)) == {
        "chosen": None,
        "choices": [{"id": SERVICE, "name": "Synthetic", "available": True, "suggested": False}],
    }
    assert mine.supported_languages == []
    assert mine.async_get_audio_processing(METADATA) is not None
    nothing = await mine.async_process_audio_stream(METADATA, None)  # type: ignore[arg-type]
    assert nothing.result is stt.SpeechResultState.ERROR
    for wrong in ([mine.entity_id], ["stt.unknown"], [SERVICE, SERVICE]):
        assert not (await _choose(ws, *wrong))["success"]
    assert (await _choose(ws, SERVICE))["success"]
    assert (
        mine.supported_languages,
        mine.supported_formats,
        mine.supported_codecs,
        mine.supported_bit_rates,
        mine.supported_sample_rates,
        mine.supported_channels,
    ) == (
        service.supported_languages,
        service.supported_formats,
        service.supported_codecs,
        service.supported_bit_rates,
        service.supported_sample_rates,
        service.supported_channels,
    )
    assert mine.async_get_audio_processing(METADATA) == service.async_get_audio_processing(METADATA)
    await service.async_remove()
    assert speech_service(hass, _entry(hass)) is None
    view = await _view(ws)
    assert view["choices"] == [
        {"id": SERVICE, "name": None, "available": False, "suggested": False}
    ]
    assert (await _choose(ws))["success"]


async def test_whether_voices_are_compared_is_shown(
    hass: HomeAssistant,
    ws: Any,
    service: Service,
    hass_admin_user: MockUser,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Off, chosen, then connected; an assistant added after the choice is connected at once."""
    every = [Pipeline("dev", "Dev Assistant", "conversation.synthetic_ai", stt_engine=SERVICE)]
    fake = assistants(hass, monkeypatch, every)
    entry = _entry(hass)

    def _stands() -> Any:
        return assist_view(hass, entry, hass_admin_user)["voice"]

    assert _stands() == "not_chosen"
    assert (await _view(ws))["choices"][0]["suggested"] is True
    assert (await _choose(ws, SERVICE))["success"]
    assert _stands() == "chosen"
    await async_add_to_assist(hass, entry, hass_admin_user)
    assert fake[-1].stt_engine == own_speech(hass, entry)
    assert _stands() == "connected"
    fake[-1].stt_engine = SERVICE
    assert _stands() == "chosen"


async def test_an_older_kind_of_service(hass: HomeAssistant, ws: Any, comparing: Comparing) -> None:
    """Home Assistant still has providers that are not entities."""

    class Older(stt.Provider):
        supported_languages = Service.supported_languages
        supported_formats = Service.supported_formats
        supported_codecs = Service.supported_codecs
        supported_bit_rates = Service.supported_bit_rates
        supported_sample_rates = Service.supported_sample_rates
        supported_channels = Service.supported_channels

        async def async_process_audio_stream(self, metadata: Any, stream: Any) -> stt.SpeechResult:
            async for _ in stream:
                pass
            return stt.SpeechResult("older words", stt.SpeechResultState.SUCCESS)

    older = Older()
    older.name = "Older"
    hass.data[DATA_PROVIDERS]["older"] = older
    assert (await _choose(ws, "older"))["success"]
    assert (await _speak(hass)).text == "older words"
    assert await _heard(hass, "older words") is not None


async def test_it_goes_with_the_entry(hass: HomeAssistant, ws: Any) -> None:
    entry = _entry(hass)
    entity_id = _own(hass).entity_id
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert stt.async_get_speech_to_text_entity(hass, entity_id) is None
