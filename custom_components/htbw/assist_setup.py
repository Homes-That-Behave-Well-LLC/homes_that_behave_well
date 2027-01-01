"""BehavesWell in Home Assistant's own list of assistants (WP-60; DL-286, DL-287).

- **The fallback.** The assistant that gets what BehavesWell doesn't recognize, chosen by the
  household; none until it chooses. A request is passed on only for somebody who may use
  everything that assistant can reach, because Home Assistant's own rules, not BehavesWell's,
  decide what happens there. A refusal is never passed on.
- **Whether it is in place.** Read from Home Assistant each time, never remembered.
- **Speech to text.** BehavesWell stands in for the service the household chose, so that it can
  have voices compared (``stt``, DL-293). It is in place when its assistant listens through it.
- **Adding it.** One assistant, made with Home Assistant's own functions, speaking and
  listening as the preferred one does. Making it the preferred one stays the household's click.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .assist_requests import Asker, allowed, capability_label
from .const import DOMAIN
from .function_permissions import OPERATION_CONTROL, OPERATION_VIEW
from .home_resources import home_resources
from .models import HTBWConfigEntry
from .person_access import is_administrator
from .person_connections import connections
from .person_lifecycle import trust_content
from .person_setup import household_content
from .posture_control import household_catalog
from .security_levels import OWNER_PLACE
from .vocabulary import CATALOG, derived_capability, entity_capable

ASSISTANT_NAME = "BehavesWell Core"
HOME_ASSISTANT_AGENT = "conversation.home_assistant"
_ASSISTANT = "conversation"
_AI = "ai_conversation"
# Assist device settings: which assistant each voice device uses.
_DEVICE_SELECTS = ("-pipeline", "-pipeline_2")
_DEVICE_PREFERRED = "preferred"

ERR_NOT_ADMIN = "not_authorized"
ERR_ALREADY = "assist_already_added"
ERR_BY_HAND = "assist_add_by_hand"
ERR_UNAVAILABLE = "assist_unavailable"


class AssistSetupError(Exception):
    """BehavesWell could not be added to Assist; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


def own_agent(hass: HomeAssistant, entry: HTBWConfigEntry) -> str | None:
    """BehavesWell's own conversation entity."""
    return er.async_get(hass).async_get_entity_id(
        "conversation", DOMAIN, f"{entry.entry_id}-assist"
    )


def assistants(hass: HomeAssistant) -> list[Any]:
    """Home Assistant's assistants, in its own order."""
    if "assist_pipeline" not in hass.config.components:
        return []
    from homeassistant.components import assist_pipeline  # noqa: PLC0415

    return list(assist_pipeline.async_get_pipelines(hass))


def preferred_assistant(hass: HomeAssistant) -> Any | None:
    """The assistant Home Assistant uses where none is chosen."""
    if not assistants(hass):
        return None
    from homeassistant.components import assist_pipeline  # noqa: PLC0415

    return assist_pipeline.async_get_pipeline(hass)


def fallback_choices(hass: HomeAssistant, entry: HTBWConfigEntry) -> dict[str, str]:
    """Every assistant a request could be passed to, by identifier: never BehavesWell itself."""
    mine = own_agent(hass, entry)
    return {p.id: p.name for p in assistants(hass) if p.conversation_engine != mine}


def fallback_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, content: Mapping[str, Any]
) -> dict[str, Any]:
    """The choices for Entire Home > Setup; one Home Assistant no longer has stays listed."""
    chosen = next(iter(home_resources(content).assist_fallback), None)
    names: dict[str, str | None] = dict(fallback_choices(hass, entry))
    preferred = preferred_assistant(hass)
    choices = [
        {
            "id": key,
            "name": name,
            "available": True,
            "suggested": preferred is not None and preferred.id == key,
        }
        for key, name in names.items()
    ]
    if chosen is not None and chosen not in names:
        choices.append({"id": chosen, "name": None, "available": False, "suggested": False})
    return {"chosen": chosen, "choices": choices}


def own_speech(hass: HomeAssistant, entry: HTBWConfigEntry) -> str | None:
    """BehavesWell's own speech-to-text entity."""
    return er.async_get(hass).async_get_entity_id("stt", DOMAIN, f"{entry.entry_id}-stt")


def speech_choices(hass: HomeAssistant, entry: HTBWConfigEntry) -> dict[str, str]:
    """Every speech-to-text service speech could be passed to: never BehavesWell itself."""
    if "stt" not in hass.config.components:
        return {}
    from homeassistant.components.stt.const import (  # noqa: PLC0415
        DATA_COMPONENT,
        DATA_PROVIDERS,
    )

    mine = own_speech(hass, entry)
    found = {
        entity_id: state.name if (state := hass.states.get(entity_id)) is not None else entity_id
        for entity_id in sorted(e.entity_id for e in hass.data[DATA_COMPONENT].entities)
        if entity_id != mine
    }
    return found | {
        name: str(provider.name)
        for name, provider in sorted(hass.data[DATA_PROVIDERS].items())
        if name not in found
    }


def speech_service(hass: HomeAssistant, entry: HTBWConfigEntry) -> Any | None:
    """The chosen speech-to-text service, while Home Assistant has it and it isn't BehavesWell."""
    try:
        chosen = next(iter(home_resources(household_content(entry) or {}).speech_to_text), None)
    except ValueError:
        return None
    if chosen is None or chosen not in speech_choices(hass, entry):
        return None
    from homeassistant.components import stt  # noqa: PLC0415

    return stt.async_get_speech_to_text_engine(hass, chosen)


def speech_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, content: Mapping[str, Any]
) -> dict[str, Any] | None:
    """The choices for Entire Home > Setup; one Home Assistant no longer has stays listed.

    None without the Voice Evidence App: there is nothing to compare a voice with.
    """
    chosen = next(iter(home_resources(content).speech_to_text), None)
    if entry.runtime_data.voice_evidence is None or not entry.runtime_data.speech:
        return None
    names = speech_choices(hass, entry)
    passed_to = fallback(hass, entry)
    # What the household's assistants use today, so that nothing changes but the comparison.
    today = next(
        (
            p.stt_engine
            for p in (preferred_assistant(hass), passed_to)
            if p is not None and p.stt_engine in names
        ),
        None,
    )
    choices: list[dict[str, Any]] = [
        {"id": key, "name": name, "available": True, "suggested": key == today}
        for key, name in names.items()
    ]
    if chosen is not None and chosen not in names:
        choices.append({"id": chosen, "name": None, "available": False, "suggested": False})
    return {"chosen": chosen, "choices": choices}


def fallback(hass: HomeAssistant, entry: HTBWConfigEntry) -> Any | None:
    """The chosen assistant, while Home Assistant has it and it isn't BehavesWell."""
    try:
        chosen = next(iter(home_resources(household_content(entry) or {}).assist_fallback), None)
    except ValueError:
        return None
    if chosen not in fallback_choices(hass, entry):
        return None
    return next(p for p in assistants(hass) if p.id == chosen)


def _exposed(hass: HomeAssistant) -> list[str] | None:
    """Every entity Home Assistant's assistants can reach; None when that can't be read."""
    from homeassistant.components.homeassistant import exposed_entities  # noqa: PLC0415

    try:
        return [
            s.entity_id
            for s in hass.states.async_all()
            if exposed_entities.async_should_expose(hass, _ASSISTANT, s.entity_id)
        ]
    except KeyError:
        return None


def not_permitted(
    hass: HomeAssistant, entry: HTBWConfigEntry, asker: Asker, assistant: Any
) -> set[str] | None:
    """What that assistant can reach and this asker may not use; None if it can't be told.

    Something BehavesWell has no permission for, such as a script, counts as not permitted.
    """
    exposed = _exposed(hass)
    trust = trust_content(entry.runtime_data.stores)
    if exposed is None or trust is None:
        return None
    try:
        whose = {c.resource: c.person_id for c in connections(trust) if c.active}
    except ValueError:
        return None
    catalog = household_catalog(entry)
    registry = er.async_get(hass)
    decided: dict[tuple[str, str], bool] = {}

    def _may(capability: str, resource: str) -> bool:
        for operation in catalog[capability] & {OPERATION_VIEW, OPERATION_CONTROL}:
            key = (capability, operation)
            if key not in decided or asker.person_id is None:
                decided[key] = allowed(
                    hass,
                    entry,
                    asker,
                    owner=OWNER_PLACE,
                    capability=capability,
                    resource=resource,
                    operation=operation,
                )
            if not decided[key]:
                return False
        return True

    blocked: set[str] = set()
    if assistant.conversation_engine != HOME_ASSISTANT_AGENT and not (
        _AI in catalog and _may(_AI, _AI)
    ):
        blocked.add(capability_label(_AI))
    for entity_id in exposed:
        found = registry.async_get(entity_id)
        domain = entity_id.partition(".")[0]
        capabilities = [
            c
            for c, definition in CATALOG.items()
            if any(rule.domain == domain for rule in definition.rules)
            and entity_capable(hass, entity_id, c)
        ]
        if found is not None and (derived := derived_capability(hass, found)) is not None:
            capabilities.append(derived)
        resource = found.id if found is not None else entity_id
        usable = [c for c in capabilities if c in catalog]
        if (
            not usable
            or not all(_may(c, resource) for c in usable)
            or whose.get(resource, asker.person_id) != asker.person_id
        ):
            blocked.add(capability_label(capabilities[0] if capabilities else domain))
    return blocked


# --- Whether it is in place -----------------------------------------------------------------


def _other_devices(hass: HomeAssistant, mine: set[str], preferred_is_mine: bool) -> list[str]:
    """Voice devices that would use another assistant."""
    registry = er.async_get(hass)
    result = []
    for found in registry.entities.values():
        if (
            found.domain != "select"
            or found.disabled_by is not None
            or not str(found.unique_id).endswith(_DEVICE_SELECTS)
            or (state := hass.states.get(found.entity_id)) is None
        ):
            continue
        ours = preferred_is_mine if state.state == _DEVICE_PREFERRED else state.state in mine
        if not ours and state.state not in ("unavailable", "unknown"):
            result.append(state.name)
    return sorted(result)


def assist_view(hass: HomeAssistant, entry: HTBWConfigEntry, user: User) -> dict[str, Any]:
    """Whether BehavesWell answers in Assist, for Entire Home > Overview.

    Everybody sees whether it does. What is left to do is an administrator's.
    """
    agent = own_agent(hass, entry)
    every = assistants(hass)
    mine = [p for p in every if agent is not None and p.conversation_engine == agent]
    preferred = preferred_assistant(hass)
    chosen = fallback(hass, entry)
    is_preferred = preferred is not None and preferred in mine
    view: dict[str, Any] = {
        "available": agent is not None and "assist_pipeline" in hass.config.components,
        "added": bool(mine),
        "preferred": is_preferred,
        "fallback": chosen.name if chosen is not None else None,
        "can_add": False,
        "local_first": False,
        "other_devices": [],
        # Whether voices can be compared: only with the App; "chosen", then "connected".
        "voice": _voice_stands(hass, entry, mine),
    }
    if is_administrator(user):
        view |= {
            "can_add": view["available"] and not mine,
            # Home Assistant would answer first, before BehavesWell's permissions.
            "local_first": any(p.prefer_local_intents for p in mine),
            "other_devices": _other_devices(hass, {p.name for p in mine}, is_preferred),
        }
    return view


def voices_compared(hass: HomeAssistant, entry: HTBWConfigEntry) -> bool:
    """Whether BehavesWell's assistant listens through its own speech-to-text, so voices count."""
    agent = own_agent(hass, entry)
    mine = [p for p in assistants(hass) if agent is not None and p.conversation_engine == agent]
    return _voice_stands(hass, entry, mine) == "connected"


def _voice_stands(hass: HomeAssistant, entry: HTBWConfigEntry, mine: list[Any]) -> str | None:
    if entry.runtime_data.voice_evidence is None or not entry.runtime_data.speech:
        return None
    if speech_service(hass, entry) is None:
        return "not_chosen"
    speech = own_speech(hass, entry)
    return "connected" if any(p.stt_engine == speech for p in mine) else "chosen"


async def async_add_to_assist(hass: HomeAssistant, entry: HTBWConfigEntry, user: User) -> None:
    """Add BehavesWell to Home Assistant's assistants; changes no other one."""
    if not is_administrator(user):
        raise AssistSetupError(ERR_NOT_ADMIN)
    agent = own_agent(hass, entry)
    preferred = preferred_assistant(hass)
    if agent is None or preferred is None:
        raise AssistSetupError(ERR_UNAVAILABLE)
    if any(p.conversation_engine == agent for p in assistants(hass)):
        raise AssistSetupError(ERR_ALREADY)
    if not preferred.stt_engine or not preferred.tts_engine:
        raise AssistSetupError(ERR_BY_HAND)
    from homeassistant.components import assist_pipeline  # noqa: PLC0415

    speech = own_speech(hass, entry) if speech_service(hass, entry) is not None else None
    made = await assist_pipeline.async_create_default_pipeline(
        hass, speech or preferred.stt_engine, preferred.tts_engine, ASSISTANT_NAME
    )
    if made is None:
        raise AssistSetupError(ERR_BY_HAND)
    await assist_pipeline.async_update_pipeline(
        hass,
        made,
        conversation_engine=agent,
        conversation_language=preferred.conversation_language,
        language=preferred.language,
        stt_language=preferred.stt_language,
        tts_language=preferred.tts_language,
        tts_voice=preferred.tts_voice,
        wake_word_entity=preferred.wake_word_entity,
        wake_word_id=preferred.wake_word_id,
        prefer_local_intents=False,
    )
