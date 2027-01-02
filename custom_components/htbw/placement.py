"""Where a derived capability belongs: a Room, a Person or the Home (DL-246).

Decided for each entity, in this order:

1. **Its Area.** An entity the household put in a Home Assistant Area, itself or through its
   device, belongs to that Room, whatever its integration's category.
2. **Home Assistant's integration category**, the primary one (``CATEGORY_PLACES``). A
   service with no location in a category that suggests a Room starts under the Home.
3. **No category, or one that says nothing about a place** (hubs, DIY, helpers): a device
   belongs to a Room and a service to the Home. The device decides here, not the
   integration: Home Assistant calls MQTT itself a service, and its devices are not.

A capability belongs wherever at least one of its entities does, so one capability can be
both a Room's and the Home's. Capabilities ``vocabulary.CATALOG`` describes keep the scope
their own decisions gave them. Placement grants nothing: Capability permissions decide who
may view or control. No integration is named here.

**The household's choice** (DL-247). For any capability an administrator may choose Home,
Person, Room or Ignore instead, in Capability settings and permissions. The choice is for the
capability as a whole, Areas included; with none made, the rules above apply. It is household
configuration in ``htbw.household``:

.. code-block:: text

    {"capability_placement": {"<capability id>": {
        "place": "home" | "person" | "place" | "ignore" | "new", "changed": {"at", "actor"}}}}

``new`` is BehavesWell's own mark on a capability it added to the catalog and nobody has
reviewed (DL-272): used nowhere, permitting nothing, until an administrator chooses where it
belongs. Nobody can choose ``new``.

An ignored capability is offered nowhere and permits nothing; its permissions are kept and
count again once it is no longer ignored (``function_permissions.evaluate_function``).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import (
    Integration,
    IntegrationNotLoaded,
    async_get_integrations,
    async_get_loaded_integration,
)

from .vocabulary import SCOPE_HOME, SCOPE_PERSON, SCOPE_PLACE, service_device

_TYPE_SERVICE = "service"

SECTION_PLACEMENT = "capability_placement"
PLACE_IGNORE = "ignore"
PLACE_CHOICES = (SCOPE_HOME, SCOPE_PERSON, SCOPE_PLACE, PLACE_IGNORE)
PLACE_NEW = "new"
_PLACED_ITSELF = "assets"
# Neither is offered anywhere or permits anything.
PLACES_UNUSED = frozenset({PLACE_IGNORE, PLACE_NEW})

# Home Assistant's top-level integration categories (DL-246 clause 1). ``None``: what the
# integration provides decides. A subcategory is listed only where it differs from its parent.
CATEGORY_PLACES: dict[str, str | None] = {
    "appliances_cleaning": SCOPE_PLACE,
    "blinds_curtains": SCOPE_PLACE,
    "buttons_remotes": SCOPE_PLACE,
    "climate": SCOPE_PLACE,
    "computers_network": SCOPE_PLACE,
    "garden_plants": SCOPE_PLACE,
    "lighting": SCOPE_PLACE,
    "media_entertainment": SCOPE_PLACE,
    "plugs_switches": SCOPE_PLACE,
    "security_safety": SCOPE_PLACE,
    "sensors": SCOPE_PLACE,
    "water.pools_spas": SCOPE_PLACE,
    "energy": SCOPE_HOME,
    "finance": SCOPE_HOME,
    "local_services": SCOPE_HOME,
    "pets": SCOPE_HOME,
    "vehicles_transport": SCOPE_HOME,
    "water": SCOPE_HOME,
    "weather_alerts": SCOPE_HOME,
    "ai_voice": SCOPE_PERSON,
    "health_wellbeing": SCOPE_PERSON,
    "messaging_notifications": SCOPE_PERSON,
    "news_social_media": SCOPE_PERSON,
    "productivity_information": SCOPE_PERSON,
    "diy_makers": None,
    "helpers": None,
    "hubs_protocols": None,
    "other_ecosystems": None,
    # Home Assistant's own; its trackers are never capabilities (``vocabulary.NOT_HOUSEHOLD``).
    "presence_location": None,
}


def suggested_place(
    categories: Sequence[str], integration_type: str | None, *, device: bool, marked: bool
) -> str:
    """The place Home Assistant's classification suggests for something in no Area.

    ``device``: it belongs to a native device; ``marked``: one Home Assistant marks as a
    service.
    """
    primary = categories[0] if categories else ""
    parent = primary.partition(".")[0]
    place = CATEGORY_PLACES.get(primary, CATEGORY_PLACES.get(parent))
    service = marked or (integration_type == _TYPE_SERVICE and (place is not None or not device))
    if place is None or (place == SCOPE_PLACE and service):
        return SCOPE_HOME if service else SCOPE_PLACE
    return place


def _integration(hass: HomeAssistant, domain: str) -> Integration | None:
    try:
        return async_get_loaded_integration(hass, domain)
    except IntegrationNotLoaded:
        return None


def integration_name(hass: HomeAssistant, domain: str) -> str:
    """What an integration is called, or its domain while it isn't loaded."""
    found = _integration(hass, domain)
    return found.name if found is not None else domain


def in_area(hass: HomeAssistant, entry: er.RegistryEntry) -> bool:
    """True when the entity, or its device, is in an Area (Home Assistant's own rule)."""
    if entry.area_id is not None:
        return True
    device = dr.async_get(hass).async_get(entry.device_id) if entry.device_id else None
    return device is not None and device.area_id is not None


def entity_place(hass: HomeAssistant, entry: er.RegistryEntry) -> str:
    """Where an entity belongs: its Area's Room, else what its integration suggests."""
    if in_area(hass, entry):
        return SCOPE_PLACE
    integration = _integration(hass, entry.platform)
    return suggested_place(
        integration.categories if integration else (),
        integration.integration_type if integration else None,
        device=entry.device_id is not None,
        marked=service_device(hass, entry),
    )


def placements(content: Mapping[str, Any]) -> dict[str, str]:
    """The household's choices by capability; ``ValueError`` if malformed (fail closed)."""
    raw = content.get(SECTION_PLACEMENT, {})
    if not isinstance(raw, dict):
        raise ValueError("Malformed capability placement")
    result: dict[str, str] = {}
    for capability, held in raw.items():
        if (
            not isinstance(capability, str)
            or not capability
            or not isinstance(held, dict)
            or set(held) != {"place", "changed"}
            or held["place"] not in (*PLACE_CHOICES, PLACE_NEW)
            or not isinstance(held["changed"], dict)
            or set(held["changed"]) != {"at", "actor"}
            or not all(isinstance(v, str) and v for v in held["changed"].values())
        ):
            raise ValueError("Malformed capability placement")
        # Each Asset says where it belongs, so an earlier choice for all of them has ended.
        if capability != _PLACED_ITSELF or held["place"] in PLACES_UNUSED:
            result[capability] = held["place"]
    return result


def apply_placements(
    content: dict[str, Any], *, changes: Mapping[str, str | None], actor: str, at: str
) -> None:
    """Record each choice; None goes back to what BehavesWell suggests."""
    current = placements(content)
    if not all(place is None or place in PLACE_CHOICES for place in changes.values()):
        raise ValueError("Unknown place")
    section: dict[str, Any] = dict(content.get(SECTION_PLACEMENT, {}))
    for capability, place in changes.items():
        if place is None:
            section.pop(capability, None)
        elif current.get(capability) != place:
            section[capability] = {"place": place, "changed": {"at": at, "actor": actor}}
    content[SECTION_PLACEMENT] = section


def mark_new(content: dict[str, Any], capabilities: Iterable[str], *, actor: str, at: str) -> None:
    """Mark capabilities nobody has reviewed; one with a choice already keeps it (DL-272)."""
    current = placements(content)
    section: dict[str, Any] = dict(content.get(SECTION_PLACEMENT, {}))
    for capability in capabilities:
        if capability not in current:
            section[capability] = {"place": PLACE_NEW, "changed": {"at": at, "actor": actor}}
    content[SECTION_PLACEMENT] = section


async def async_load_categories(hass: HomeAssistant) -> None:
    """Have Home Assistant read the manifest of every integration that provides an entity.

    An integration set up after this is read by Home Assistant itself.
    """
    await async_get_integrations(hass, {e.platform for e in er.async_get(hass).entities.values()})
