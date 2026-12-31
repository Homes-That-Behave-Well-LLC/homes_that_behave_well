"""BehavesWell Core as a speech-to-text choice (WP-23, WP-91, #165; DL-293).

Home Assistant hands the sound of a spoken request only to the speech-to-text service of its
assistant. So BehavesWell stands there: it passes the sound on unchanged to the service the
household chose, and has a copy compared with the enrolled voiceprints meanwhile.

- **It never decides what was said**, and never holds it up: the comparison starts when the
  sound ends and runs beside the service. Without one, the request goes on as before.
- **The copy is kept in memory** only until it was compared. It goes to the Voice Evidence App,
  on the household's own system, and nowhere else.
- **The words lead to the result.** Home Assistant gives neither step an identifier of the request,
  but BehavesWell's assistant receives exactly the words this entity returned. ``claim_voice``
  finds the voice by them, once and within seconds. The same words heard twice are nobody's.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, AsyncIterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, override

from homeassistant.components import stt
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .assist_setup import ASSISTANT_NAME, speech_service
from .models import HTBWConfigEntry
from .voice_comparison import VoiceComparison, async_compare_voice

PARALLEL_UPDATES = 0

# Raw 16 kHz 16-bit mono: 30 seconds of it, more than any request.
_LONGEST = 30 * 32_000
_RIFF = b"RIFF"
# The longest an answer waits for the comparison, and how soon the words must reach the assistant.
_WAIT_SECONDS = 3
_CURRENT = timedelta(seconds=10)


@dataclass(frozen=True, slots=True)
class HeardVoice:
    """The comparison of one spoken request, known by its words."""

    words: str
    at: datetime
    comparison: asyncio.Task[VoiceComparison]


async def async_setup_entry(
    hass: HomeAssistant, entry: HTBWConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the speech-to-text choice."""
    async_add_entities([BehavesWellSpeechToText(entry)])


@callback
def claim_voice(entry: HTBWConfigEntry, words: str) -> HeardVoice | None:
    """The voice that just said exactly this; it is forgotten here, whoever is asking.

    Two that said the same at once can't be told apart, so neither counts.
    """
    since = dt_util.utcnow() - _CURRENT
    current = [heard for heard in entry.runtime_data.heard_voices if heard.at >= since]
    entry.runtime_data.heard_voices = [heard for heard in current if heard.words != words]
    said = [heard for heard in current if heard.words == words]
    return said[0] if len(said) == 1 else None


async def async_heard_voice(heard: HeardVoice | None) -> VoiceComparison | None:
    """What that voice showed; None when nothing did in time."""
    if heard is None:
        return None
    try:
        async with asyncio.timeout(_WAIT_SECONDS):
            return await asyncio.shield(heard.comparison)
    except TimeoutError:
        return None


class BehavesWellSpeechToText(stt.SpeechToTextEntity):
    """Passes speech on, and has the voice compared."""

    _attr_name = ASSISTANT_NAME

    def __init__(self, entry: HTBWConfigEntry) -> None:
        """One for the household."""
        self.entry = entry
        self._attr_unique_id = f"{entry.entry_id}-stt"

    def _service(self) -> Any | None:
        return speech_service(self.hass, self.entry)

    def _supported(self, what: str) -> list[Any]:
        return list(getattr(self._service(), f"supported_{what}", None) or ())

    @property
    @override
    def supported_languages(self) -> list[str]:
        """The chosen service's, as everything below."""
        return self._supported("languages")

    @property
    @override
    def supported_formats(self) -> list[stt.AudioFormats]:
        """The chosen service's."""
        return self._supported("formats")

    @property
    @override
    def supported_codecs(self) -> list[stt.AudioCodecs]:
        """The chosen service's."""
        return self._supported("codecs")

    @property
    @override
    def supported_bit_rates(self) -> list[stt.AudioBitRates]:
        """The chosen service's."""
        return self._supported("bit_rates")

    @property
    @override
    def supported_sample_rates(self) -> list[stt.AudioSampleRates]:
        """The chosen service's."""
        return self._supported("sample_rates")

    @property
    @override
    def supported_channels(self) -> list[stt.AudioChannels]:
        """The chosen service's."""
        return self._supported("channels")

    @callback
    @override
    def async_get_audio_processing(self, metadata: stt.SpeechMetadata) -> stt.SpeechAudioProcessing:
        """What the chosen service asks for."""
        service = self._service()
        if service is None:
            return super().async_get_audio_processing(metadata)
        processing: stt.SpeechAudioProcessing = service.async_get_audio_processing(metadata)
        return processing

    @override
    async def async_process_audio_stream(
        self, metadata: stt.SpeechMetadata, stream: AsyncIterable[bytes]
    ) -> stt.SpeechResult:
        """The chosen service's own result."""
        service = self._service()
        if service is None:
            return stt.SpeechResult(None, stt.SpeechResultState.ERROR)
        comparable = (
            metadata.codec is stt.AudioCodecs.PCM
            and metadata.bit_rate == stt.AudioBitRates.BITRATE_16
            and metadata.sample_rate == stt.AudioSampleRates.SAMPLERATE_16000
            and metadata.channel == stt.AudioChannels.CHANNEL_MONO
        )
        observed_at = dt_util.utcnow()
        kept = bytearray()
        started: asyncio.Task[VoiceComparison] | None = None

        def _compare() -> None:
            nonlocal started
            evidence = self.entry.runtime_data.voice_evidence
            if (
                started is None
                and kept
                and not kept.startswith(_RIFF)
                # Somebody is enrolling or training with this very sound.
                and evidence is not None
                and not evidence.enrollment_lock.locked()
            ):
                started = self.entry.async_create_task(
                    self.hass,
                    async_compare_voice(self.entry, bytes(kept), observed_at),
                    "htbw voice comparison",
                )
            kept.clear()

        async def _pass_on() -> AsyncGenerator[bytes]:
            async for chunk in stream:
                if comparable and len(kept) < _LONGEST:
                    kept.extend(chunk)
                yield chunk
            _compare()

        if isinstance(service, stt.SpeechToTextEntity):
            result = await service.internal_async_process_audio_stream(metadata, _pass_on())
        else:
            result = await service.async_process_audio_stream(metadata, _pass_on())
        # A service that heard the end by itself stops reading before the sound ends.
        _compare()
        if started is not None and result.text:
            now = dt_util.utcnow()
            data = self.entry.runtime_data
            data.heard_voices = [
                *(heard for heard in data.heard_voices if heard.at >= now - _CURRENT),
                HeardVoice(result.text, now, started),
            ]
        return result
