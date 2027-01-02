"""What belongs to the whole Home, set up in Entire Home > Setup (WP-26, CAP-012; DL-243, DL-247).

The Home's vocabulary is set up as a Room's is: the category, what the household calls it,
then the devices or services that belong. Beside it is the Home's AI source, one provider.
Both are household configuration in ``htbw.household``:

.. code-block:: text

    {"home_resources": {
        "vocabulary": [{"name": "...", "capability": "<capability id>",
                        "resources": ["<registry id>"],
                        "also_called": ["..."]}],   (left out when there are none)
        "ai_source": ["<config entry id>"],
        "web_search": true | false,             (left out until chosen: off)
        "asset_labels": ["<label id>"],         (left out until chosen: none)
        "asset_care": {...},                    (left out until chosen: ``asset_care.py``)
        "changed": {"at", "actor"}}}

- Each resource is Home Assistant's own stable identifier: an entity's registry id, which a
  rename never changes, a device id, or a provider's config entry id. What other Framework
  sections say about a resource refers to that identifier (DL-248). Names are read live.
- Only what belongs to the Home is offered (``owner_offers``): a capability the household gave
  to the Home; weather, calendars, lists and mail; and what is in no Area and is either
  suggested for the Home by Home Assistant's category or a reading from an internet service.
- A resource that is missing is kept and shown unavailable, never replaced (DL-240).
- A Person's own resource is never offered here (BW-REQ-2392), and nothing says whose it is.
- Choosing one grants nothing. Capability permissions decide who may view or act on it.
- AI is not vocabulary: it answers through the AI source (DL-247 clause 4 (c)).
- The home's location, time zone, units and presence stay Home Assistant's own.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Set
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from homeassistant.auth.models import User
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr

from .asset_care import care_valid
from .assets import CAPABILITY_ASSETS
from .models import HTBWConfigEntry
from .person_setup import PersonSetupError, household_content
from .placement import entity_place, in_area, placements
from .vocabulary import (
    CATALOG,
    CONF_ALSO_CALLED,
    EXCLUDED_PLATFORMS,
    NAME_MAX_LENGTH,
    SCOPE_HOME,
    SCOPE_PLACE,
    VocabularyError,
    also_called_field,
    checked_also_called,
    derived_capability,
    device_capable,
    entity_capable,
    normalize_name,
    service_device,
    stored_also_called,
)

SECTION_HOME_RESOURCES = "home_resources"
KEY_VOCABULARY = "vocabulary"
KIND_AI_SOURCE = "ai_source"
KEY_FALLBACK = "assist_fallback"
KEY_WEB_SEARCH = "web_search"
KEY_SPEECH = "speech_to_text"
KEY_ASSET_LABELS = "asset_labels"
KEY_ASSET_CARE = "asset_care"
# The AI services whose own web search BehavesWell can turn on for a conversation agent, together
# with its tools (DL-291). Google's can't be used with any tools.
WEB_SEARCH_PROVIDERS = frozenset({"anthropic", "openai_conversation"})
SUBENTRY_CONVERSATION = "conversation"
_CATEGORY_AI = "ai"

ERR_NOT_ADMIN = "not_authorized"
ERR_INVALID = "invalid_settings"
ERR_UNAVAILABLE = "settings_unavailable"
ERR_NOT_OFFERED = "home_resource_not_offered"
ERR_NOT_SAVED = "home_not_saved"
# The same codes a Room's vocabulary reports.
ERR_NAME = "vocabulary_name"
ERR_NAME_LONG = "name_too_long"
ERR_DUPLICATE = "vocabulary_duplicate"
ERR_EMPTY = "vocabulary_empty_group"
ERR_NAMES_MANY = "vocabulary_too_many_names"
_ALSO_CALLED_ERRORS = {
    "name_too_long": ERR_NAME_LONG,
    "duplicate_name": ERR_DUPLICATE,
    "too_many_names": ERR_NAMES_MANY,
}
# The Home's AI source changes while agents exist on it: the household confirms the move first.
ERR_AGENTS_MOVE = "agents_move_unconfirmed"


class HomeResourceError(Exception):
    """A Home resource change that is not allowed or not saved; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class NamedResources:
    """What something of the Home, or of one Person, is called and the resources it names."""

    name: str
    capability: str
    resources: tuple[str, ...]
    also_called: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class HomeResources:
    """What is stored for the Home."""

    vocabulary: tuple[NamedResources, ...] = ()
    ai_source: tuple[str, ...] = ()
    # The assistant that gets what BehavesWell doesn't recognize (DL-286); none until chosen.
    assist_fallback: tuple[str, ...] = ()
    # Whether the AI source may look things up on the web (DL-291); off until chosen.
    web_search: bool = False
    # The service that turns speech into text for BehavesWell (DL-293); none until chosen.
    speech_to_text: tuple[str, ...] = ()
    # Home Assistant's labels that each new Asset's device starts with (DL-322).
    asset_labels: tuple[str, ...] = ()
    # How quickly each reading harms an Asset, where it doesn't follow the start (DL-331).
    asset_care: Mapping[str, Any] = field(default_factory=dict)

    @property
    def resources(self) -> frozenset[str]:
        """Every device or service that is the Home's."""
        return frozenset(r for group in self.vocabulary for r in group.resources)


def _identifiers(raw: Any) -> bool:
    return (
        isinstance(raw, list)
        and all(isinstance(i, str) and i for i in raw)
        and len(set(raw)) == len(raw)
    )


def home_resources(content: Mapping[str, Any]) -> HomeResources:
    """The Home's vocabulary and AI source; ``ValueError`` if malformed (fail closed)."""
    raw = content.get(SECTION_HOME_RESOURCES)
    if raw is None:
        return HomeResources()
    if not isinstance(raw, dict) or not set(raw) <= {
        KEY_VOCABULARY,
        KIND_AI_SOURCE,
        KEY_FALLBACK,
        KEY_WEB_SEARCH,
        KEY_SPEECH,
        KEY_ASSET_LABELS,
        KEY_ASSET_CARE,
        "changed",
    }:
        raise ValueError("Malformed Home resources")
    changed = raw.get("changed")
    if (
        not isinstance(changed, dict)
        or set(changed) != {"at", "actor"}
        or not all(isinstance(v, str) and v for v in changed.values())
    ):
        raise ValueError("Malformed Home resources evidence")
    source = raw.get(KIND_AI_SOURCE, [])
    groups = raw.get(KEY_VOCABULARY, [])
    fallback = raw.get(KEY_FALLBACK, [])
    speech = raw.get(KEY_SPEECH, [])
    if not all(
        _identifiers(one) and len(one) <= 1 for one in (source, fallback, speech)
    ) or not isinstance(groups, list):
        raise ValueError("Malformed Home resource")
    labels = raw.get(KEY_ASSET_LABELS, [])
    if not _identifiers(labels):
        raise ValueError("Malformed Asset labels")
    care = raw.get(KEY_ASSET_CARE, {})
    if not care_valid(care):
        raise ValueError("Malformed Asset care")
    web = raw.get(KEY_WEB_SEARCH, False)
    if not isinstance(web, bool):
        raise ValueError("Malformed Home web search")
    held: list[NamedResources] = []
    names: set[str] = set()
    for group in groups:
        if (
            not isinstance(group, dict)
            or set(group) - {CONF_ALSO_CALLED} != {"name", "capability", "resources"}
            or not all(isinstance(group[k], str) and group[k] for k in ("name", "capability"))
            or not _identifiers(group["resources"])
            or not group["resources"]
            or group["name"].casefold() in names
        ):
            raise ValueError("Malformed Home vocabulary")
        names.add(group["name"].casefold())
        try:
            others = stored_also_called(group)
        except TypeError as err:
            raise ValueError("Malformed Home vocabulary") from err
        held.append(
            NamedResources(group["name"], group["capability"], tuple(group["resources"]), others)
        )
    return HomeResources(
        tuple(held), tuple(source), tuple(fallback), web, tuple(speech), tuple(labels), care
    )


def ai_providers(hass: HomeAssistant) -> list[ConfigEntry[Any]]:
    """Configured integrations that can add a conversation agent (DL-243 clause 4)."""
    return [
        entry
        for entry in hass.config_entries.async_entries(include_ignore=False, include_disabled=False)
        if SUBENTRY_CONVERSATION in entry.supported_subentry_types
    ]


def _belongs(
    hass: HomeAssistant,
    entry: er.RegistryEntry,
    capability: str,
    placed: Mapping[str, str],
    scope: str,
) -> bool:
    """Whether the entity, for this capability, belongs to the Home or People (DL-246, DL-247)."""
    if capability in placed:
        return placed[capability] == scope
    if capability not in CATALOG:
        return entity_place(hass, entry) == scope
    definition = CATALOG[capability]
    if scope != SCOPE_HOME:
        return definition.scope == scope
    if definition.scope == SCOPE_HOME or definition.home_too:
        return True
    # A reading from an internet service, such as outdoor air quality, is in no Room.
    return (
        definition.scope == SCOPE_PLACE and not in_area(hass, entry) and service_device(hass, entry)
    )


def owner_offers(
    hass: HomeAssistant, placed: Mapping[str, str], scope: str = SCOPE_HOME
) -> dict[str, set[str]]:
    """What Home Assistant has that belongs to the Home, or to People, by capability."""
    result: dict[str, set[str]] = {}
    for entry in er.async_get(hass).entities.values():
        if (
            entry.disabled_by is not None
            or entry.hidden_by is not None
            or entry.platform in EXCLUDED_PLATFORMS
        ):
            continue
        capabilities = [
            capability
            for capability, definition in CATALOG.items()
            if definition.category != _CATEGORY_AI
            and any(rule.domain == entry.domain for rule in definition.rules)
            and entity_capable(hass, entry.entity_id, capability)
        ]
        if (derived := derived_capability(hass, entry)) is not None:
            capabilities.append(derived)
        for capability in capabilities:
            if _belongs(hass, entry, capability, placed, scope):
                result.setdefault(capability, set()).add(entry.id)
    # A family of devices has no suggestion of its own: only the household's choice.
    for capability, definition in CATALOG.items():
        if definition.is_device_family and placed.get(capability) == scope:
            result[capability] = {
                device.id
                for device in dr.async_get(hass).devices
                if device_capable(hass, device.id, capability)
            }
    # An Asset in no Area is the home's (DL-322), unless the household ignores them all.
    if scope == SCOPE_HOME and CAPABILITY_ASSETS not in placed:
        homes = {
            device.id
            for device in dr.async_get(hass).devices
            if device.area_id is None and device_capable(hass, device.id, CAPABILITY_ASSETS)
        }
        if homes:
            result[CAPABILITY_ASSETS] = homes
    return result


def web_search_on(hass: HomeAssistant, content: Mapping[str, Any]) -> bool:
    """Whether the Home allows web search and its AI source offers it (DL-291)."""
    held = home_resources(content)
    source = hass.config_entries.async_get_entry(held.ai_source[0]) if held.ai_source else None
    return held.web_search and source is not None and source.domain in WEB_SEARCH_PROVIDERS


def ai_source_view(hass: HomeAssistant, content: Mapping[str, Any]) -> dict[str, Any]:
    """The Home's AI source for Entire Home > Setup: the providers and the one chosen.

    A chosen provider Home Assistant no longer has stays listed, unavailable.
    """
    resources = home_resources(content)
    held = resources.ai_source
    choices: dict[str, dict[str, Any]] = {
        provider.entry_id: {
            "name": provider.title,
            "source": provider.domain,
            "available": provider.state is ConfigEntryState.LOADED,
            "web_search": provider.domain in WEB_SEARCH_PROVIDERS,
        }
        for provider in ai_providers(hass)
    }
    for identifier in held:
        choices.setdefault(
            identifier, {"name": None, "source": None, "available": False, "web_search": False}
        )
    return {
        "web_search": resources.web_search,
        "chosen": list(held),
        "choices": sorted(
            ({"id": identifier, **choice} for identifier, choice in choices.items()),
            key=lambda c: (str(c["name"] or "").casefold(), str(c["id"])),
        ),
    }


def asset_labels_view(hass: HomeAssistant, content: Mapping[str, Any]) -> dict[str, Any]:
    """The labels for new Assets: Home Assistant's own, and the chosen ones it no longer has."""
    held = home_resources(content).asset_labels
    found = {label.label_id: label for label in lr.async_get(hass).async_list_labels()}
    return {
        "chosen": list(held),
        "choices": [
            *(
                {"id": label.label_id, "name": label.name, "icon": label.icon, "available": True}
                for label in sorted(found.values(), key=lambda label: label.name.casefold())
            ),
            *(
                {"id": one, "name": None, "icon": None, "available": False}
                for one in held
                if one not in found
            ),
        ],
    }


def checked_vocabulary(
    raw: Any, held: Iterable[NamedResources], allowed: Mapping[str, Set[str]]
) -> list[dict[str, Any]]:
    """The whole submitted vocabulary, checked.

    A resource is one offered now for its capability, or one already held for it (kept while
    it is unavailable, or while the capability belongs elsewhere).
    """
    if not isinstance(raw, list):
        raise HomeResourceError(ERR_INVALID)
    kept = {(group.capability, r) for group in held for r in group.resources}
    names: set[str] = set()
    result: list[dict[str, Any]] = []
    for group in raw:
        if not isinstance(group, dict) or not isinstance(group.get("capability"), str):
            raise HomeResourceError(ERR_INVALID)
        name = normalize_name(group.get("name"))
        if not name:
            raise HomeResourceError(ERR_NAME)
        if len(name) > NAME_MAX_LENGTH:
            raise HomeResourceError(ERR_NAME_LONG)
        if name.casefold() in names:
            raise HomeResourceError(ERR_DUPLICATE)
        names.add(name.casefold())
        resources = group.get("resources")
        if not _identifiers(resources):
            raise HomeResourceError(ERR_INVALID)
        if not resources:
            raise HomeResourceError(ERR_EMPTY)
        capability = group["capability"]
        if any(
            (capability, r) not in kept and r not in allowed.get(capability, set())
            for r in resources
        ):
            raise HomeResourceError(ERR_NOT_OFFERED)
        try:
            others = checked_also_called(group.get(CONF_ALSO_CALLED), name, names)
        except VocabularyError as err:
            raise HomeResourceError(_ALSO_CALLED_ERRORS.get(err.code, ERR_INVALID)) from err
        result.append(
            {"name": name, "capability": capability, "resources": list(resources)}
            | also_called_field(others)
        )
    return result


def apply_home_resources(
    content: dict[str, Any],
    *,
    changes: Mapping[str, Any],
    allowed: Mapping[str, Set[str]],
    providers: Set[str],
    assistants: Set[str] = frozenset(),
    speech: Set[str] = frozenset(),
    labels: Set[str] = frozenset(),
    actor: str,
    at: str,
) -> None:
    """Replace the vocabulary, AI source, fallback assistant or speech service, each only if named.

    Raises ``HomeResourceError``, having changed nothing; ``ValueError`` if what is stored is
    malformed.
    """
    held = home_resources(content)
    if not changes or not set(changes) <= {
        KEY_VOCABULARY,
        KIND_AI_SOURCE,
        KEY_FALLBACK,
        KEY_WEB_SEARCH,
        KEY_SPEECH,
        KEY_ASSET_LABELS,
        KEY_ASSET_CARE,
    }:
        raise HomeResourceError(ERR_INVALID)
    section = dict(content.get(SECTION_HOME_RESOURCES) or {})
    if KEY_VOCABULARY in changes:
        section[KEY_VOCABULARY] = checked_vocabulary(
            changes[KEY_VOCABULARY], held.vocabulary, allowed
        )
    if KIND_AI_SOURCE in changes:
        source = changes[KIND_AI_SOURCE]
        if not _identifiers(source) or len(source) > 1:
            raise HomeResourceError(ERR_INVALID)
        if not set(source) <= providers | set(held.ai_source):
            raise HomeResourceError(ERR_NOT_OFFERED)
        section[KIND_AI_SOURCE] = list(source)
    for key, offered in (
        (KEY_FALLBACK, assistants | set(held.assist_fallback)),
        (KEY_SPEECH, speech | set(held.speech_to_text)),
    ):
        if key not in changes:
            continue
        chosen = changes[key]
        if not _identifiers(chosen) or len(chosen) > 1:
            raise HomeResourceError(ERR_INVALID)
        if not set(chosen) <= offered:
            raise HomeResourceError(ERR_NOT_OFFERED)
        section[key] = list(chosen)
    if KEY_WEB_SEARCH in changes:
        if not isinstance(changes[KEY_WEB_SEARCH], bool):
            raise HomeResourceError(ERR_INVALID)
        section[KEY_WEB_SEARCH] = changes[KEY_WEB_SEARCH]
    if KEY_ASSET_LABELS in changes:
        chosen = changes[KEY_ASSET_LABELS]
        if not _identifiers(chosen):
            raise HomeResourceError(ERR_INVALID)
        if not set(chosen) <= labels | set(held.asset_labels):
            raise HomeResourceError(ERR_NOT_OFFERED)
        section[KEY_ASSET_LABELS] = list(chosen)
    if KEY_ASSET_CARE in changes:
        # Each choice named replaces that one; the others stay.
        care = changes[KEY_ASSET_CARE]
        if not care_valid(care):
            raise HomeResourceError(ERR_INVALID)
        readings = {**held.asset_care.get("readings", {}), **care.get("readings", {})}
        section[KEY_ASSET_CARE] = {**held.asset_care, **care, "readings": readings}
    content[SECTION_HOME_RESOURCES] = {**section, "changed": {"at": at, "actor": actor}}


async def async_save_home_resources(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    changes: Mapping[str, Any],
    *,
    move_agents: bool = False,
) -> None:
    """Save the Home's resources (administrators only): one verified write, granting nothing.

    A new AI source moves the conversation agents BehavesWell created, so it needs
    ``move_agents``, the household's confirmation (DL-243 clause 7).
    """
    # Imported here: storage validates this module's section, and the commit path loads it.
    from .assist_setup import fallback_choices, speech_choices  # noqa: PLC0415
    from .change_history import SavedBy  # noqa: PLC0415
    from .concierge_profiles import agents  # noqa: PLC0415
    from .conversation_agents import async_sync_agents  # noqa: PLC0415
    from .person_connections import connected_resources  # noqa: PLC0415
    from .person_lifecycle import async_commit_household, trust_content  # noqa: PLC0415
    from .repairs_support import async_project_ai_source_issue  # noqa: PLC0415

    if not (user.is_active and not user.system_generated and user.is_admin):
        raise HomeResourceError(ERR_NOT_ADMIN)
    held = household_content(entry)
    if entry.runtime_data.stores is None or held is None:
        raise HomeResourceError(ERR_UNAVAILABLE)
    if KIND_AI_SOURCE in changes and not move_agents:
        try:
            moves = any(a.provider not in changes[KIND_AI_SOURCE] for a in agents(held).values())
        except ValueError as err:
            raise HomeResourceError(ERR_UNAVAILABLE) from err
        if moves:
            raise HomeResourceError(ERR_AGENTS_MOVE)
    providers = {provider.entry_id for provider in ai_providers(hass)}
    others = set(fallback_choices(hass, entry))
    speech = set(speech_choices(hass, entry))
    at = datetime.now(UTC).isoformat()

    def _change(content: dict[str, Any]) -> None:
        allowed: dict[str, set[str]] = {}
        if KEY_VOCABULARY in changes:
            # Read inside the write: connections are saved under the same lock, so a resource
            # never becomes the Home's and a Person's at once (BW-REQ-2392). While the trust
            # Store can't be read, nothing is added: it might be a Person's own.
            trust = trust_content(entry.runtime_data.stores)
            if trust is not None:
                private = connected_resources(trust)
                offers = owner_offers(hass, placements(content))
                allowed = {capability: ids - private for capability, ids in offers.items()}
        apply_home_resources(
            content,
            changes=changes,
            allowed=allowed,
            providers=providers,
            assistants=others,
            labels={label.label_id for label in lr.async_get(hass).async_list_labels()},
            speech=speech,
            actor=user.id,
            at=at,
        )

    try:
        await async_commit_household(hass, entry, _change, by=SavedBy(user.id, at))
    except (PersonSetupError, ValueError) as err:
        raise HomeResourceError(ERR_NOT_SAVED) from err
    if KIND_AI_SOURCE in changes or KEY_WEB_SEARCH in changes:
        async_project_ai_source_issue(hass, entry, household_content(entry))
        await async_sync_agents(hass, entry, actor=user.id)
