"""The Home's own resources, chosen in Core Settings (WP-26, CAP-012; DL-242, DL-243).

The Home's weather, outdoor conditions, calendars, lists, mailbox and AI source belong to
the household as a whole: to no Room and to no Person. They are household configuration in
``htbw.household``:

.. code-block:: text

    {"home_resources": {"weather": ["<registry id>"], "outdoor": [...], "calendars": [...],
     "lists": [...], "mailbox": [...], "ai_source": ["<config entry id>"],
     "changed": {"at", "actor"}}}

- Each binding is Home Assistant's own stable identifier: an entity's registry id, which a
  rename never changes, or a provider's config entry id. Names are always read live.
- Only what Home Assistant has is offered. An outdoor condition is a reading from an internet
  service (a device Home Assistant marks as a service) or from the Sun integration; a sensor
  on a physical device stays a device of its Place.
- A resource that is missing is kept and shown unavailable, never replaced (DL-240).
- A Person's own calendar, list or mailbox is never offered here (BW-REQ-2392), and nothing
  says whose it is.
- Choosing one grants nothing. Capability permissions decide who may view or act on it.
- The home's location, time zone, units and presence stay Home Assistant's own.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Set
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from homeassistant.auth.models import User
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .models import HTBWConfigEntry
from .person_setup import PersonSetupError, household_content
from .vocabulary import EXCLUDED_PLATFORMS, entity_capable, service_device

SECTION_HOME_RESOURCES = "home_resources"
KIND_AI_SOURCE = "ai_source"
SUBENTRY_CONVERSATION = "conversation"

ERR_NOT_ADMIN = "not_authorized"
ERR_INVALID = "invalid_settings"
ERR_UNAVAILABLE = "settings_unavailable"
ERR_NOT_OFFERED = "home_resource_not_offered"
ERR_NOT_SAVED = "home_not_saved"
# The Home's AI source changes while agents exist on it: the household confirms the move first.
ERR_AGENTS_MOVE = "agents_move_unconfirmed"

# Outdoor readings Home Assistant classifies. Pollen has no device class, so a measurement
# from a service with no device class is offered too, and the household chooses.
_OUTDOOR_CLASSES = frozenset(
    {
        "aqi",
        "carbon_monoxide",
        "nitrogen_dioxide",
        "nitrogen_monoxide",
        "ozone",
        "pm1",
        "pm10",
        "pm25",
        "sulphur_dioxide",
        "irradiance",
    }
)
_PLATFORM_SUN = "sun"


class HomeResourceError(Exception):
    """A Home resource change that is not allowed or not saved; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


def _outdoor(hass: HomeAssistant, entry: er.RegistryEntry) -> bool:
    if entry.domain != "sensor":
        return False
    if entry.platform == _PLATFORM_SUN:
        return True
    if not service_device(hass, entry) or entity_capable(hass, entry.entity_id, "mail"):
        return False
    device_class = entry.device_class or entry.original_device_class
    if device_class is None:
        return bool((entry.capabilities or {}).get("state_class"))
    return device_class in _OUTDOOR_CLASSES


@dataclass(frozen=True, slots=True)
class ResourceKind:
    """One kind of Home resource: what may be chosen, and whether more than one may be."""

    offers: Callable[[HomeAssistant, er.RegistryEntry], bool] | None
    multiple: bool = False


# In the order Core Settings shows them.
KINDS: dict[str, ResourceKind] = {
    "weather": ResourceKind(lambda hass, e: entity_capable(hass, e.entity_id, "weather")),
    "outdoor": ResourceKind(_outdoor, multiple=True),
    "calendars": ResourceKind(
        lambda hass, e: entity_capable(hass, e.entity_id, "calendar"), multiple=True
    ),
    "lists": ResourceKind(lambda hass, e: entity_capable(hass, e.entity_id, "todo"), multiple=True),
    "mailbox": ResourceKind(lambda hass, e: entity_capable(hass, e.entity_id, "mail")),
    # A provider's config entry, not an entity.
    KIND_AI_SOURCE: ResourceKind(None),
}


def home_resources(content: Mapping[str, Any]) -> dict[str, tuple[str, ...]]:
    """The Home's bindings by kind; raises ``ValueError`` if malformed (fail closed)."""
    raw = content.get(SECTION_HOME_RESOURCES)
    if raw is None:
        return {kind: () for kind in KINDS}
    if not isinstance(raw, dict) or not set(raw) <= {*KINDS, "changed"}:
        raise ValueError("Malformed Home resources")
    changed = raw.get("changed")
    if (
        not isinstance(changed, dict)
        or set(changed) != {"at", "actor"}
        or not all(isinstance(v, str) and v for v in changed.values())
    ):
        raise ValueError("Malformed Home resources evidence")
    result: dict[str, tuple[str, ...]] = {}
    for kind, definition in KINDS.items():
        held = raw.get(kind, [])
        if (
            not isinstance(held, list)
            or not all(isinstance(i, str) and i for i in held)
            or len(set(held)) != len(held)
            or (len(held) > 1 and not definition.multiple)
        ):
            raise ValueError("Malformed Home resource")
        result[kind] = tuple(held)
    return result


def ai_providers(hass: HomeAssistant) -> list[ConfigEntry[Any]]:
    """Configured integrations that can add a conversation agent (DL-243 clause 4)."""
    return [
        entry
        for entry in hass.config_entries.async_entries(include_ignore=False, include_disabled=False)
        if SUBENTRY_CONVERSATION in entry.supported_subentry_types
    ]


def _entity_name(hass: HomeAssistant, entry: er.RegistryEntry) -> str:
    state = hass.states.get(entry.entity_id)
    return (state.name if state else None) or entry.name or entry.original_name or entry.entity_id


def offered(hass: HomeAssistant) -> dict[str, dict[str, dict[str, Any]]]:
    """What Home Assistant has now, by kind and identifier: name, source and availability."""
    result: dict[str, dict[str, dict[str, Any]]] = {kind: {} for kind in KINDS}
    for entry in er.async_get(hass).entities.values():
        if (
            entry.disabled_by is not None
            or entry.hidden_by is not None
            or entry.platform in EXCLUDED_PLATFORMS
        ):
            continue
        for kind, definition in KINDS.items():
            if definition.offers is not None and definition.offers(hass, entry):
                result[kind][entry.id] = {
                    "name": _entity_name(hass, entry),
                    "source": entry.platform,
                    "available": True,
                }
    for provider in ai_providers(hass):
        result[KIND_AI_SOURCE][provider.entry_id] = {
            "name": provider.title,
            "source": provider.domain,
            "available": provider.state is ConfigEntryState.LOADED,
        }
    return result


def home_view(
    hass: HomeAssistant, content: Mapping[str, Any], private: Set[str] = frozenset()
) -> list[dict[str, Any]]:
    """Each kind for Core Settings: what is offered and what is chosen, names read live.

    A chosen resource Home Assistant no longer offers stays listed, unavailable. ``private``
    is what People connected as their own: it is left out.
    """
    held = home_resources(content)
    available = offered(hass)
    registry = er.async_get(hass).entities
    view = []
    for kind, definition in KINDS.items():
        choices = {i: c for i, c in available[kind].items() if i not in private}
        for identifier in held[kind]:
            if identifier not in choices:
                entry = registry.get_entry(identifier)
                choices[identifier] = {
                    "name": _entity_name(hass, entry) if entry else None,
                    "source": entry.platform if entry else None,
                    "available": False,
                }
        view.append(
            {
                "kind": kind,
                "multiple": definition.multiple,
                "chosen": list(held[kind]),
                "choices": sorted(
                    ({"id": identifier, **choice} for identifier, choice in choices.items()),
                    key=lambda c: (str(c["name"] or "").casefold(), str(c["id"])),
                ),
            }
        )
    return view


def apply_home_resources(
    content: dict[str, Any],
    *,
    changes: Mapping[str, list[str]],
    allowed: Mapping[str, set[str]],
    actor: str,
    at: str,
) -> None:
    """Replace the named kinds' bindings; the others are left exactly as they were.

    A binding is one Home Assistant offers now, or one already held (kept while it is
    unavailable). Raises ``HomeResourceError``; ``ValueError`` if what is stored is malformed.
    """
    held = home_resources(content)
    if not changes or not set(changes) <= set(KINDS):
        raise HomeResourceError(ERR_INVALID)
    updated = {kind: list(ids) for kind, ids in held.items()}
    for kind, chosen in changes.items():
        if len(set(chosen)) != len(chosen) or (len(chosen) > 1 and not KINDS[kind].multiple):
            raise HomeResourceError(ERR_INVALID)
        if not set(chosen) <= allowed[kind] | set(held[kind]):
            raise HomeResourceError(ERR_NOT_OFFERED)
        updated[kind] = list(chosen)
    content[SECTION_HOME_RESOURCES] = {**updated, "changed": {"at": at, "actor": actor}}


async def async_save_home_resources(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    changes: Mapping[str, list[str]],
    *,
    move_agents: bool = False,
) -> None:
    """Save the Home's resources (administrators only): one verified write, granting nothing.

    A new AI source moves the conversation agents BehavesWell created, so it needs
    ``move_agents``, the household's confirmation (DL-243 clause 7).
    """
    # Imported here: storage validates this module's section, and the commit path loads it.
    from .concierge_profiles import agents  # noqa: PLC0415
    from .conversation_agents import async_sync_agents  # noqa: PLC0415
    from .person_connections import CONNECTION_KINDS, connected_resources  # noqa: PLC0415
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
    allowed = {kind: set(choices) for kind, choices in offered(hass).items()}
    at = datetime.now(UTC).isoformat()

    def _change(content: dict[str, Any]) -> None:
        # Read inside the write: connections are saved under the same lock, so a resource
        # never becomes the Home's and a Person's at once (BW-REQ-2392). While the trust
        # Store can't be read, nothing that might be a Person's own is added.
        trust = trust_content(entry.runtime_data.stores)
        private = connected_resources(trust) if trust is not None else None
        current = {
            kind: choices
            if kind not in CONNECTION_KINDS
            else (choices - private if private is not None else set())
            for kind, choices in allowed.items()
        }
        apply_home_resources(content, changes=changes, allowed=current, actor=user.id, at=at)

    try:
        await async_commit_household(hass, entry, _change)
    except (PersonSetupError, ValueError) as err:
        raise HomeResourceError(ERR_NOT_SAVED) from err
    if KIND_AI_SOURCE in changes:
        async_project_ai_source_issue(hass, entry, household_content(entry))
        await async_sync_agents(hass, entry, actor=user.id)
