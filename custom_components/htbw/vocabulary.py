"""Household vocabulary commissioning (Issue #226, Slice 2; DL-163).

The household defines what it calls things; Home Assistant establishes which
capabilities and resources exist. A vocabulary group is a household name, one
recognized capability, and at least one explicitly assigned native entity. Room
Configuration persists the mapping (contextual-vocabulary.md, *Ownership*): the group
list lives in the Room (or Merged Place) subentry's data under ``vocabulary``, beside
the Room's assignments, and nowhere else.

Capability eligibility comes only from Home Assistant: an entity's domain and, where a
capability needs one, its device class. A friendly name is never consulted, and the
vocabulary word never implies a capability. Each capability below maps one of the
Room capabilities DL-161 enumerates, or a DL-60 Environmental Purpose, onto the native
domain/device class that already expresses it. A capability with no native eligibility
rule (news sources, General Reasoning providers) is deliberately absent.

Room Interaction functions keep their governed classification (DL-88); a household
name for one (``function_names``) is a label beside it, never a replacement.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.const import ATTR_DEVICE_CLASS, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, valid_entity_id
from homeassistant.helpers import entity_registry as er

from .const import CONF_FUNCTION_NAMES, CONF_VOCABULARY, InteractionFunction

NAME_MAX_LENGTH = 100


@dataclass(frozen=True, slots=True)
class CapabilityRule:
    """Native eligibility for one capability: an entity domain, and a device class."""

    domain: str
    device_class: str | None = None


# Ordered as the panel lists them.
CAPABILITIES: dict[str, CapabilityRule] = {
    "lighting": CapabilityRule("light"),
    "covers": CapabilityRule("cover"),
    "climate": CapabilityRule("climate"),
    "media": CapabilityRule("media_player"),
    "temperature": CapabilityRule("sensor", "temperature"),
    "humidity": CapabilityRule("sensor", "humidity"),
    "weather": CapabilityRule("weather"),
    "calendar": CapabilityRule("calendar"),
}


class VocabularyError(ValueError):
    """A vocabulary write the household must correct; ``code`` names the problem."""

    def __init__(self, code: str, detail: str = "") -> None:
        """Keep the problem code; the detail is for logs only, never shown."""
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code


@dataclass(frozen=True, slots=True)
class VocabularyGroup:
    """One saved group: household name, capability, explicit native entities."""

    name: str
    capability: str
    entity_ids: tuple[str, ...]

    @property
    def key(self) -> tuple[str, str]:
        """Identity within one Place: the household name (case-insensitive) and capability."""
        return (self.name.casefold(), self.capability)

    def to_dict(self) -> dict[str, Any]:
        """The stored shape."""
        return {
            "name": self.name,
            "capability": self.capability,
            "entity_ids": list(self.entity_ids),
        }

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> VocabularyGroup:
        """Parse a stored group; raises ``KeyError``, ``TypeError`` or ``ValueError``."""
        name, capability, entity_ids = raw["name"], raw["capability"], raw["entity_ids"]
        if not isinstance(name, str) or not isinstance(capability, str):
            raise TypeError("Vocabulary group name and capability must be text")
        if not isinstance(entity_ids, list) or not all(isinstance(e, str) for e in entity_ids):
            raise TypeError("Vocabulary group entity_ids must be a list of text")
        return cls(name=name, capability=capability, entity_ids=tuple(entity_ids))


def load_groups(data: Mapping[str, Any]) -> list[VocabularyGroup]:
    """The saved groups in stored order; raises on malformed data."""
    raw = data.get(CONF_VOCABULARY, [])
    if not isinstance(raw, list):
        raise TypeError("Vocabulary must be a list")
    return [VocabularyGroup.from_dict(item) for item in raw]


def load_function_names(data: Mapping[str, Any]) -> dict[str, str]:
    """Household names for Room Interaction functions; raises on malformed data."""
    raw = data.get(CONF_FUNCTION_NAMES, {})
    if not isinstance(raw, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in raw.items()
    ):
        raise TypeError("Function names must map text to text")
    return dict(raw)


def normalize_name(value: Any) -> str:
    """A household name with surrounding and repeated whitespace removed."""
    return " ".join(value.split()) if isinstance(value, str) else ""


def entity_device_class(hass: HomeAssistant, entity_id: str) -> str | None:
    """The entity's device class: the registry's (user, then integration), else its state's."""
    entry = er.async_get(hass).async_get(entity_id)
    if entry is not None and (entry.device_class or entry.original_device_class):
        return entry.device_class or entry.original_device_class
    state = hass.states.get(entity_id)
    value = state.attributes.get(ATTR_DEVICE_CLASS) if state is not None else None
    return value if isinstance(value, str) else None


def entity_exists(hass: HomeAssistant, entity_id: str) -> bool:
    """True when Home Assistant knows the entity (registry or state machine)."""
    return er.async_get(hass).async_get(entity_id) is not None or (
        hass.states.get(entity_id) is not None
    )


def entity_available(hass: HomeAssistant, entity_id: str) -> bool:
    """True when the entity has a current state other than unavailable."""
    state = hass.states.get(entity_id)
    return state is not None and state.state != STATE_UNAVAILABLE


def entity_capable(hass: HomeAssistant, entity_id: str, capability: str) -> bool:
    """True when Home Assistant reports the entity has the capability."""
    rule = CAPABILITIES.get(capability)
    if rule is None or entity_id.split(".", 1)[0] != rule.domain:
        return False
    if not entity_exists(hass, entity_id):
        return False
    return rule.device_class is None or entity_device_class(hass, entity_id) == rule.device_class


def validate_groups(
    hass: HomeAssistant, raw_groups: Any, previous: Iterable[VocabularyGroup]
) -> list[VocabularyGroup]:
    """Validate a complete submitted group list; raises ``VocabularyError``.

    Every group needs a household name, a recognized capability, and at least one
    entity. A newly added entity must have the capability now. An entity the group
    already held with the same capability is kept even when it is missing or
    unavailable, so a saved assignment is never silently removed.
    """
    if not isinstance(raw_groups, list):
        raise VocabularyError("invalid")
    kept: set[tuple[str, str]] = {
        (group.capability, entity_id) for group in previous for entity_id in group.entity_ids
    }
    groups: list[VocabularyGroup] = []
    names: set[str] = set()
    for raw in raw_groups:
        if not isinstance(raw, dict):
            raise VocabularyError("invalid")
        name = normalize_name(raw.get("name"))
        capability = raw.get("capability")
        entity_ids = raw.get("entity_ids")
        if not name:
            raise VocabularyError("empty_name")
        if len(name) > NAME_MAX_LENGTH:
            raise VocabularyError("name_too_long", name[:20])
        if not isinstance(capability, str) or capability not in CAPABILITIES:
            raise VocabularyError("unknown_capability", str(capability))
        if not isinstance(entity_ids, list) or not all(isinstance(e, str) for e in entity_ids):
            raise VocabularyError("invalid")
        unique = list(dict.fromkeys(entity_ids))
        if not unique:
            raise VocabularyError("empty_group", name)
        for entity_id in unique:
            if not valid_entity_id(entity_id):
                raise VocabularyError("invalid", entity_id)
            if (capability, entity_id) not in kept and not entity_capable(
                hass, entity_id, capability
            ):
                raise VocabularyError("ineligible", entity_id)
        if name.casefold() in names:
            raise VocabularyError("duplicate_name", name)
        names.add(name.casefold())
        groups.append(VocabularyGroup(name=name, capability=capability, entity_ids=tuple(unique)))
    return groups


def validate_function_names(raw: Any) -> dict[str, str]:
    """Household names for the governed functions; an empty name removes it."""
    if not isinstance(raw, dict):
        raise VocabularyError("invalid")
    known = {function.value for function in InteractionFunction}
    names: dict[str, str] = {}
    for function, value in raw.items():
        if function not in known:
            raise VocabularyError("invalid", str(function))
        name = normalize_name(value)
        if len(name) > NAME_MAX_LENGTH:
            raise VocabularyError("name_too_long", name[:20])
        if name:
            names[function] = name
    return names
