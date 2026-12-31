"""One conversation agent per permitted Person and one for Guest (WP-83; DL-243).

The Native-First deviation the Owner approved for this use case only
(docs/blueprint/authorization-conversation-agent-provisioning.md): after an administrator's
save, BehavesWell starts and completes the AI provider's own *conversation agent* flow in
code, so a household never sets one up by hand.

- **The provider's flow, never its records.** Agents are created and changed only through
  ``hass.config_entries.subentries``. A form BehavesWell does not recognize stops the change
  and is reported (``provider_unsupported``); nothing is guessed.
- **BehavesWell's tools only** (DL-287). They work only while BehavesWell handles a request,
  as the person asking. Home Assistant's own control access is never given: what the provider
  stored is read back after every write, and an agent found with any other access is removed.
- **Only BehavesWell's own agents.** Each is recorded by its stable identifier; no other
  agent is read, changed or removed.
- **The household's changes in Home Assistant stand.** An agent edited or removed there is
  shown as such and left alone until the household chooses to apply its settings again.
- **Role first.** An agent exists only while the role may use AI Conversation. When it no
  longer may, the agent is removed and the Persona is kept.

Voice does not use these agents yet (MS-4). A failure here never undoes the household's own
save: what was chosen is kept, the reason is shown, and the next save or *Apply again* retries.
"""

from __future__ import annotations

import logging
from collections.abc import Collection, Mapping
from typing import Any

import probatio
from homeassistant.auth.models import User
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    SOURCE_USER,
    ConfigEntry,
    ConfigEntryState,
    ConfigSubentry,
)
from homeassistant.const import CONF_LLM_HASS_API, CONF_NAME, CONF_PROMPT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, UnknownFlow
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .assist_api import API_ID, HOME_INSTRUCTIONS, registered
from .change_history import SavedBy
from .concierge_profiles import (
    DEFAULT_MINOR_INSTRUCTIONS,
    ERR_VOICE,
    KEY_GUEST,
    NO_PROFILE,
    AgentRecord,
    ConciergeError,
    agents,
    apply_agent,
    apply_profile,
    default_persona,
    digest,
    instructions,
    person_key,
    person_of,
    profiles,
)
from .function_permissions import (
    OPERATION_CONTROL,
    OPERATIONS,
    FunctionOutcome,
    evaluate_function,
)
from .home_resources import SUBENTRY_CONVERSATION, home_resources, web_search_on
from .models import HTBWConfigEntry
from .people import person_names
from .person_lifecycle import async_commit_household, person_exists, trust_content
from .person_setup import NO_SETUP, PersonSetupError, household_content, people_setup
from .preferred_voice import offered_voices, voice_id

_LOGGER = logging.getLogger(__name__)

FUNCTION_AI_CONVERSATION = "ai_conversation"
CONF_RECOMMENDED = "recommended"
CONF_WEB_SEARCH = "web_search"

# What an agent is told about the web (DL-291). It also tells an agent with it from one without.
_WEB = (
    "You may search the web for general and current questions, and to say more about a news "
    "headline. If the story's own page can't be read, search for what other sites say about the "
    "same story before you say there is no more. Say that it came from the web and name the site. "
    "Never put anything about this home or the people in it in a search."
)
_NO_WEB = (
    "You can't search the web. About a news story, say only what its headline and summary say, "
    "and that you have no more than that."
)

ERR_NOT_ADMIN = "not_authorized"
ERR_NO_PERSON = "no_such_person"
ERR_NOT_SAVED = "concierge_not_saved"

# Why an agent could not be created or changed; shown beside the Persona.
PROBLEM_UNAVAILABLE = "provider_unavailable"
PROBLEM_UNSUPPORTED = "provider_unsupported"
PROBLEM_FAILED = "provider_failed"
PROBLEM_CONTROL = "control_access_refused"
PROBLEM_NOT_RECORDED = "agent_not_recorded"
PROBLEM_WEB_SEARCH = "web_search_refused"

STATUS_READY = "ready"
STATUS_NOT_PERMITTED = "not_permitted"
STATUS_NO_SOURCE = "no_source"
STATUS_SOURCE_UNAVAILABLE = "source_unavailable"
STATUS_NOT_CREATED = "not_created"
STATUS_OUT_OF_DATE = "out_of_date"
STATUS_CHANGED = "changed_in_home_assistant"
STATUS_REMOVED = "removed_in_home_assistant"
STATUS_UNKNOWN = "unknown"


class AgentError(Exception):
    """An agent could not be created or changed; ``code`` is one of the problems above."""

    def __init__(self, code: str) -> None:
        """Keep the problem code."""
        super().__init__(code)
        self.code = code


# --- What should be ------------------------------------------------------------------------


def permitted(entry: HTBWConfigEntry, person_id: str | None) -> bool | None:
    """Whether the Person's role (Guest's for None) may use AI Conversation.

    None when the configuration cannot be read: then nothing is created or removed. Whether
    Home Assistant offers the capability right now does not matter here: an unavailable
    provider never costs a household its agents (DL-240 clause 2).
    """
    decision = evaluate_function(
        household_content(entry),
        trust_content(entry.runtime_data.stores),
        {FUNCTION_AI_CONVERSATION: OPERATIONS},
        resolved_person_id=person_id,
        function=FUNCTION_AI_CONVERSATION,
        operation=OPERATION_CONTROL,
    )
    if decision.outcome is FunctionOutcome.CONFIGURATION_UNAVAILABLE:
        return None
    return decision.outcome is FunctionOutcome.ROLE_PERMITS


def _source(content: Mapping[str, Any]) -> str | None:
    return next(iter(home_resources(content).ai_source), None)


def _is_minor(content: Mapping[str, Any], key: str) -> bool:
    person_id = person_of(key)
    return person_id is not None and people_setup(content).get(person_id, NO_SETUP).minor


def _searches(hass: HomeAssistant, content: Mapping[str, Any], key: str) -> bool:
    """Whether this agent may search the web: the Home first, then its own profile."""
    return web_search_on(hass, content) and profiles(content).get(key, NO_PROFILE).may_search(
        key, minor=_is_minor(content, key)
    )


def _instructions(hass: HomeAssistant, content: Mapping[str, Any], key: str) -> str:
    profile = profiles(content).get(key, NO_PROFILE)
    parts = [instructions(key, profile, minor=_is_minor(content, key))]
    if registered(hass):
        parts.append(HOME_INSTRUCTIONS)
    if _searches(hass, content, key):
        parts.append(_WEB)
    elif registered(hass):
        parts.append(_NO_WEB)
    return "\n\n".join(parts)


def called(hass: HomeAssistant, entry: HTBWConfigEntry, person_id: str) -> str | None:
    """What the Person asked to be called; None unless they did (DL-291)."""
    try:
        profile = profiles(household_content(entry) or {}).get(person_key(person_id), NO_PROFILE)
    except ValueError:
        return None
    if not profile.by_name:
        return None
    return profile.preferred_name or first_name(person_names(hass).get(person_id))


def first_name(name: str | None) -> str | None:
    """The first word of a Person's name, which Home Assistant keeps as one."""
    return next(iter((name or "").split()), None)


def _fingerprint(subentry: ConfigSubentry) -> str:
    return digest({"title": subentry.title, "data": dict(subentry.data)})


# --- The provider's own flow ---------------------------------------------------------------


async def _async_loaded(provider: ConfigEntry[Any]) -> None:
    """Wait for a reload the last change started; raise if the provider is not loaded."""
    async with provider.setup_lock:
        pass
    if provider.state is not ConfigEntryState.LOADED:
        raise AgentError(PROBLEM_UNAVAILABLE)


def _complete(fields: Mapping[str, Any], answers: Mapping[str, Any]) -> None:
    """Every other required field must carry the provider's default."""
    for field, marker in fields.items():
        if (
            field not in answers
            and isinstance(marker, probatio.Required)
            and isinstance(marker.default, probatio.Undefined)
        ):
            raise AgentError(PROBLEM_UNSUPPORTED)


def _fields(schema: Any) -> dict[str, Any]:
    return {str(marker): marker for marker in getattr(schema, "schema", {})}


def _answers(
    schema: Any, *, prompt: str, name: str | None, tools: bool, web: bool
) -> dict[str, Any]:
    """The form's answers, or refuse a form BehavesWell does not recognize.

    Only the name, the instructions, BehavesWell's own tools and the provider's recommended
    settings are answered. Web search isn't among the recommended settings, so with it the
    provider's own defaults are used one by one instead.
    """
    fields = _fields(schema)
    answers: dict[str, Any] = {CONF_PROMPT: prompt}
    if name is not None:
        answers[CONF_NAME] = name
    if not set(answers) <= set(fields):
        raise AgentError(PROBLEM_UNSUPPORTED)
    if tools and CONF_LLM_HASS_API in fields:
        answers[CONF_LLM_HASS_API] = [API_ID]
    if CONF_RECOMMENDED in fields:
        answers[CONF_RECOMMENDED] = not web
    if web and CONF_WEB_SEARCH in fields:
        answers[CONF_WEB_SEARCH] = True
    _complete(fields, answers)
    return answers


async def _async_complete_flow(
    hass: HomeAssistant,
    provider: ConfigEntry[Any],
    *,
    prompt: str,
    web: bool,
    name: str | None = None,
    subentry_id: str | None = None,
) -> None:
    """Run the provider's add flow, or its reconfigure flow, from start to finish."""
    await _async_loaded(provider)
    manager = hass.config_entries.subentries
    context: Any = (
        {"source": SOURCE_USER}
        if subentry_id is None
        else {"source": SOURCE_RECONFIGURE, "subentry_id": subentry_id}
    )
    flow_id: str | None = None
    done = False
    try:
        result = await manager.async_init(
            (provider.entry_id, SUBENTRY_CONVERSATION), context=context
        )
        flow_id = result.get("flow_id")
        if result["type"] is FlowResultType.ABORT:
            done = True
            raise AgentError(PROBLEM_UNAVAILABLE)
        if result["type"] is not FlowResultType.FORM or flow_id is None:
            raise AgentError(PROBLEM_UNSUPPORTED)
        answers = _answers(
            result["data_schema"], prompt=prompt, name=name, tools=registered(hass), web=web
        )
        result = await manager.async_configure(flow_id, answers)
        if web and CONF_WEB_SEARCH not in answers and result["type"] is FlowResultType.FORM:
            # The model's own settings follow, web search among them where the model has it.
            fields = _fields(result["data_schema"])
            if result.get("errors") or CONF_WEB_SEARCH not in fields:
                raise AgentError(PROBLEM_WEB_SEARCH)
            answers = {CONF_WEB_SEARCH: True}
            _complete(fields, answers)
            result = await manager.async_configure(flow_id, answers)
        done = result["type"] in (FlowResultType.CREATE_ENTRY, FlowResultType.ABORT)
        if not done:
            # Another step, or the provider refused an answer: not a form we can complete.
            raise AgentError(PROBLEM_UNSUPPORTED)
        if result["type"] is FlowResultType.ABORT and (
            subentry_id is None or result.get("reason") != "reconfigure_successful"
        ):
            raise AgentError(PROBLEM_FAILED)
    except (HomeAssistantError, probatio.Invalid, KeyError, TypeError, ValueError) as err:
        _LOGGER.warning("The AI provider's conversation agent flow failed: %s", type(err).__name__)
        raise AgentError(PROBLEM_FAILED) from err
    finally:
        if not done and flow_id is not None:
            try:
                manager.async_abort(flow_id)
            except UnknownFlow:
                pass


def _remove(hass: HomeAssistant, provider: ConfigEntry[Any] | None, subentry_id: str) -> None:
    if provider is not None and subentry_id in provider.subentries:
        hass.config_entries.async_remove_subentry(provider, subentry_id)


def _verified(
    hass: HomeAssistant, provider: ConfigEntry[Any], subentry_id: str, text: str, *, web: bool
) -> str:
    """The stored agent's fingerprint; an agent with other access, web or text is removed."""
    subentry = provider.subentries[subentry_id]
    if subentry.data.get(CONF_LLM_HASS_API) not in (None, [], [API_ID]):
        _remove(hass, provider, subentry_id)
        raise AgentError(PROBLEM_CONTROL)
    if bool(subentry.data.get(CONF_WEB_SEARCH, False)) is not web:
        _remove(hass, provider, subentry_id)
        raise AgentError(PROBLEM_WEB_SEARCH)
    if subentry.data.get(CONF_PROMPT) != text:
        _remove(hass, provider, subentry_id)
        raise AgentError(PROBLEM_FAILED)
    return _fingerprint(subentry)


async def _async_create(
    hass: HomeAssistant, provider: ConfigEntry[Any], name: str, text: str, *, web: bool
) -> AgentRecord:
    before = set(provider.subentries)
    await _async_complete_flow(hass, provider, prompt=text, web=web, name=name)
    created = [
        s
        for s in provider.subentries.values()
        if s.subentry_id not in before
        and s.subentry_type == SUBENTRY_CONVERSATION
        and s.title == name
    ]
    if len(created) != 1:
        raise AgentError(PROBLEM_FAILED)
    agent = created[0].subentry_id
    return AgentRecord(
        provider.entry_id, agent, _verified(hass, provider, agent, text, web=web), digest(text)
    )


async def _async_change(
    hass: HomeAssistant, provider: ConfigEntry[Any], agent: str, text: str, *, web: bool
) -> AgentRecord:
    await _async_complete_flow(hass, provider, prompt=text, web=web, subentry_id=agent)
    return AgentRecord(
        provider.entry_id, agent, _verified(hass, provider, agent, text, web=web), digest(text)
    )


# --- Keeping them in step ------------------------------------------------------------------


async def _async_record(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    key: str,
    record: AgentRecord | None,
    actor: str,
) -> None:
    at = dt_util.utcnow().isoformat()
    await async_commit_household(
        hass,
        entry,
        lambda content: apply_agent(content, key=key, record=record, actor=actor, at=at),
    )


async def _async_sync_one(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    key: str,
    *,
    name: str,
    allowed: bool,
    apply: bool,
    actor: str,
) -> None:
    """Bring one agent in step with the household's settings; raises ``AgentError``."""
    content = household_content(entry) or {}
    held = agents(content).get(key)
    source = _source(content)
    holder = hass.config_entries.async_get_entry(held.provider) if held else None
    if not allowed or source is None:
        if held is not None:
            _remove(hass, holder, held.agent)
            await _async_record(hass, entry, key, None, actor)
        return
    provider = hass.config_entries.async_get_entry(source)
    if provider is None:
        raise AgentError(PROBLEM_UNAVAILABLE)
    text, web = _instructions(hass, content, key), _searches(hass, content, key)
    existing = holder.subentries.get(held.agent) if held and holder else None
    if held is not None and held.provider == source:
        if existing is None and not apply:
            return  # Removed in Home Assistant: the household decides.
        if existing is not None:
            edited = _fingerprint(existing) != held.digest
            if (edited and not apply) or (not edited and held.instructions == digest(text)):
                return
            try:
                record = await _async_change(hass, provider, held.agent, text, web=web)
            except AgentError:
                if held.agent not in provider.subentries:
                    await _async_record(hass, entry, key, None, actor)
                raise
            await _async_record(hass, entry, key, record, actor)
            return
    # None yet, removed and asked for again, or the Home's AI source changed. The new agent
    # is created and recorded before the old one goes.
    record = await _async_create(hass, provider, name, text, web=web)
    try:
        await _async_record(hass, entry, key, record, actor)
    except PersonSetupError:
        # Nothing BehavesWell can't name later is left behind.
        _remove(hass, provider, record.agent)
        raise
    if held is not None:
        _remove(hass, holder, held.agent)


async def async_sync_agents(
    hass: HomeAssistant, entry: HTBWConfigEntry, *, actor: str, apply: Collection[str] = ()
) -> None:
    """Create, change and remove BehavesWell's agents to match the household's settings.

    ``apply`` names the agents whose BehavesWell settings are to be applied again even
    though they were changed or removed in Home Assistant. Never raises for a provider: each
    problem is kept for the view, and the household's own save stands.
    """
    data = entry.runtime_data
    async with data.agents_lock:
        content = household_content(entry)
        if content is None:
            return
        try:
            held = agents(content)
        except ValueError:
            return
        names = person_names(hass)
        wanted = {KEY_GUEST: "Guest", **{person_key(pid): n for pid, n in names.items()}}
        for key in [*wanted, *(k for k in held if k not in wanted)]:
            person_id = person_of(key)
            allowed = permitted(entry, person_id)
            if person_id is not None and key not in wanted:
                if person_exists(hass, person_id):
                    continue  # Not loaded yet: never treated as deleted.
                allowed = False
            if allowed is None:
                continue
            data.agent_problems.pop(key, None)
            try:
                await _async_sync_one(
                    hass,
                    entry,
                    key,
                    name=f"BehavesWell Concierge: {wanted.get(key, '')}",
                    allowed=allowed,
                    apply=key in apply,
                    actor=actor,
                )
            except AgentError as err:
                data.agent_problems[key] = err.code
            except PersonSetupError, ValueError:
                data.agent_problems[key] = PROBLEM_NOT_RECORDED


async def async_remove_agent(
    hass: HomeAssistant, entry: HTBWConfigEntry, person_id: str, *, actor: str
) -> None:
    """Remove the agent BehavesWell created for one Person, if any (BW-REQ-2404)."""
    key = person_key(person_id)
    async with entry.runtime_data.agents_lock:
        held = agents(household_content(entry) or {}).get(key)
        entry.runtime_data.agent_problems.pop(key, None)
        if held is None:
            return
        _remove(hass, hass.config_entries.async_get_entry(held.provider), held.agent)
        await _async_record(hass, entry, key, None, actor)


# --- Core's view and save ------------------------------------------------------------------


def _status(hass: HomeAssistant, entry: HTBWConfigEntry, key: str) -> str:
    content = household_content(entry) or {}
    allowed = permitted(entry, person_of(key))
    if allowed is None:
        return STATUS_UNKNOWN
    if not allowed:
        return STATUS_NOT_PERMITTED
    source = _source(content)
    if source is None:
        return STATUS_NO_SOURCE
    provider = hass.config_entries.async_get_entry(source)
    if provider is None or provider.state is not ConfigEntryState.LOADED:
        return STATUS_SOURCE_UNAVAILABLE
    held = agents(content).get(key)
    if held is None:
        return STATUS_NOT_CREATED
    if held.provider != source:
        return STATUS_OUT_OF_DATE
    existing = provider.subentries.get(held.agent)
    if existing is None:
        return STATUS_REMOVED
    if _fingerprint(existing) != held.digest:
        return STATUS_CHANGED
    if held.instructions != digest(_instructions(hass, content, key)):
        return STATUS_OUT_OF_DATE
    return STATUS_READY


def _voice_view(
    hass: HomeAssistant, held: Mapping[str, str] | None, source: str | None
) -> dict[str, Any]:
    """The preferred voice and what the AI source offers; a missing one stays, unavailable."""
    offered = offered_voices(hass, source)
    choices = [
        {"id": key, "engine": v["engine"], "name": v["name"], "available": True}
        for key, v in offered.items()
    ]
    chosen = voice_id(held) if held else None
    if held and chosen not in offered:
        choices.append(
            {"id": chosen, "engine": None, "name": held["voice"] or None, "available": False}
        )
    return {"chosen": chosen, "choices": choices}


def concierge_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str | None
) -> dict[str, Any]:
    """The Persona, a Minor's instructions and the agent's state, for one Person or Guest."""
    from .person_access import minor_acting_alone  # noqa: PLC0415

    key = KEY_GUEST if person_id is None else person_key(person_id)
    try:
        content = household_content(entry)
        if content is None:
            return {"available": False}
        profile = profiles(content).get(key, NO_PROFILE)
        minor = _is_minor(content, key)
        web = web_search_on(hass, content)
        source = _source(content)
        status = _status(hass, entry, key)
    except ValueError:
        return {"available": False}
    provider = hass.config_entries.async_get_entry(source) if source else None
    return {
        "available": True,
        "persona": profile.persona or default_persona(key),
        "default_persona": default_persona(key),
        "minor": minor,
        # A Minor sees what their Concierge is told about them, and never changes it (DL-264).
        "minor_locked": person_id is not None and minor_acting_alone(hass, entry, user, person_id),
        "minor_instructions": profile.minor_instructions or DEFAULT_MINOR_INSTRUCTIONS,
        "default_minor_instructions": DEFAULT_MINOR_INSTRUCTIONS,
        "voice": _voice_view(hass, profile.voice, source),
        # None while the Home doesn't allow it, or its AI source can't.
        "web_search": profile.may_search(key, minor=minor) if web else None,
        # None for Guest, who is nobody in particular.
        "by_name": profile.by_name if person_id is not None else None,
        "preferred_name": profile.preferred_name
        or first_name(person_names(hass).get(person_id or ""))
        or "",
        "agent": {
            "status": status,
            "source": provider.title if provider else None,
            "problem": entry.runtime_data.agent_problems.get(key),
        },
    }


def may_change_concierge(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str | None
) -> bool:
    """Guest's is an administrator's; a Person's is whoever's may change their page (DL-262)."""
    # Imported here: person_access imports modules that import this one.
    from .person_access import is_administrator, may_change  # noqa: PLC0415

    if person_id is None:
        return is_administrator(user)
    return may_change(hass, entry, user, person_id)


async def async_save_concierge(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str | None,
    *,
    changes: Mapping[str, str | bool | None],
    apply: bool = False,
) -> None:
    """Save one Persona, for whoever may change it, then bring its agent in step.

    ``apply`` puts BehavesWell's settings back on an agent changed or removed in Home
    Assistant; it may be asked for on its own. Raises ``ConciergeError``.
    """
    from .person_access import minor_acting_alone  # noqa: PLC0415

    def _require_allowed() -> None:
        if not may_change_concierge(hass, entry, user, person_id) or (
            not {"minor_instructions", "web_search"}.isdisjoint(changes)
            and person_id is not None
            and minor_acting_alone(hass, entry, user, person_id)
        ):
            raise ConciergeError(ERR_NOT_ADMIN)

    _require_allowed()
    if person_id is not None and not person_exists(hass, person_id):
        raise ConciergeError(ERR_NO_PERSON)
    key = KEY_GUEST if person_id is None else person_key(person_id)
    if changes or not apply:
        stored: dict[str, Any] = dict(changes)
        if "preferred_name" in stored and stored["preferred_name"] == first_name(
            person_names(hass).get(person_id or "")
        ):
            stored["preferred_name"] = None  # Follows the Person's name in Home Assistant.
        if isinstance(chosen := changes.get("voice"), str):
            try:
                source = _source(household_content(entry) or {})
            except ValueError as err:
                raise ConciergeError(ERR_NOT_SAVED) from err
            if (offer := offered_voices(hass, source).get(chosen)) is None:
                raise ConciergeError(ERR_VOICE)
            stored["voice"] = offer["stored"]
        at = dt_util.utcnow().isoformat()

        def _change(content: dict[str, Any]) -> None:
            _require_allowed()
            asked = dict(stored)
            # Left unchosen where it is what they'd have anyway, so becoming a Minor turns it off.
            if asked.get("web_search") is NO_PROFILE.may_search(key, minor=_is_minor(content, key)):
                asked["web_search"] = None
            apply_profile(content, key=key, changes=asked, actor=user.id, at=at)

        try:
            await async_commit_household(hass, entry, _change, by=SavedBy(user.id, at))
        except (PersonSetupError, ValueError) as err:
            raise ConciergeError(ERR_NOT_SAVED) from err
    await async_sync_agents(hass, entry, actor=user.id, apply=(key,) if apply else ())
