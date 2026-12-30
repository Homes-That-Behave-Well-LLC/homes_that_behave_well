"""The voices Home Assistant can speak with, for a Person's preferred voice (WP-83; DL-240).

Only the voices of the Home's AI source, as chosen in Entire Home > Setup (DL-272), read live from
Home Assistant's own text-to-speech entities, in the Home's language; nothing is copied. A voice is
stored by its engine's stable registry identifier, its language and
the engine's own voice identifier. One that is no longer offered is kept and shown as such,
and no other voice is put in its place. No voice is used until MS-4.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import language as language_util

TTS_DOMAIN = "tts"
FIELDS = ("engine", "language", "voice")


def voice_id(voice: Mapping[str, str]) -> str:
    """One text for a voice, for the page's list."""
    return "|".join(voice[field] for field in FIELDS)


def well_formed(raw: Any) -> bool:
    """Whether a stored voice has its three texts (an engine's only voice has no identifier)."""
    return (
        isinstance(raw, dict)
        and set(raw) == set(FIELDS)
        and all(isinstance(raw[field], str) for field in FIELDS)
        and bool(raw["engine"] and raw["language"])
    )


def offered_voices(hass: HomeAssistant, source: str | None) -> dict[str, dict[str, Any]]:
    """The source's voices in the Home's language, by id: the stored form and both names.

    ``source`` is the AI source's config entry; without one, no voice is offered.
    """
    if source is None or TTS_DOMAIN not in hass.config.components:
        return {}
    # Imported only once text-to-speech is running: it needs packages Home Assistant installs
    # with it, and BehavesWell must start in a home that has none.
    from homeassistant.components.tts import get_engine_instance  # noqa: PLC0415

    registry = er.async_get(hass)
    result: dict[str, dict[str, Any]] = {}
    for state in sorted(hass.states.async_all(TTS_DOMAIN), key=lambda s: s.name.casefold()):
        entry = registry.async_get(state.entity_id)
        if entry is None or entry.config_entry_id != source:
            continue
        engine = get_engine_instance(hass, state.entity_id)
        languages = (
            language_util.matches(
                hass.config.language, engine.supported_languages, hass.config.country
            )
            if engine is not None
            else []
        )
        if engine is None or not languages:
            continue
        voices = engine.async_get_supported_voices(languages[0])
        # An engine that lists no voices has one, its own.
        named: list[tuple[str, str | None]] = (
            [(v.voice_id, v.name) for v in voices] if voices else [("", None)]
        )
        for identifier, name in named:
            stored = {"engine": entry.id, "language": languages[0], "voice": identifier}
            result[voice_id(stored)] = {"stored": stored, "engine": state.name, "name": name}
    return result
