"""Configured-integration capability inventory (#226; DL-170 A).

Home Assistant knows what exists; this module reports it. For every configured
integration entry it lists the resources the entry exposes through Home Assistant's own
registries, its registered actions, and each resource's state:

- ``commissionable``: classified to one or more Devices & Capabilities capabilities by the
  same rule discovery and saving use (``vocabulary.target_capable``);
- ``requires_governance``: a resource kind with an architectural owner, such as a
  conversation agent (General Reasoning, DL-93, OD-100) or a speech provider, which is
  discovered but never commissioned here;
- ``not_household``: Home Assistant machinery, such as an automation or an update;
- ``excluded_category``: a configuration or diagnostic entity (DL-165);
- ``unclassified``: exposed, but no governed capability matches (reported, not hidden);
- ``disabled`` or ``hidden``: turned off or hidden in Home Assistant.

``available`` is separate: a resource may be commissionable and currently unavailable.
Nothing is inferred from an integration's presence or a friendly name, no integration's
internal storage is read, and nothing is written. This is a read model over the one
capability registry (``vocabulary.CAPABILITIES``), never a second one.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .vocabulary import (
    CAPABILITIES,
    device_capable,
    entity_available,
    entity_capable,
    entity_device_class,
)

# Entity domains with an architectural owner elsewhere: discovered, never commissioned
# here until that owner governs it.
REQUIRES_GOVERNANCE: dict[str, str] = {
    "conversation": "general_reasoning",
    "ai_task": "general_reasoning",
    "stt": "speech_provider",
    "tts": "speech_provider",
    "wake_word": "speech_provider",
    "notify": "announcement",
    "scene": "scene",
}

# Home Assistant machinery rather than a household capability.
NOT_HOUSEHOLD = frozenset({"automation", "script", "person", "zone", "update", "device_tracker"})


def entity_status(
    hass: HomeAssistant, entry: er.RegistryEntry
) -> tuple[str, list[str], str | None]:
    """A registry entity's inventory state, its capabilities, and the reason, if any."""
    domain = entry.entity_id.split(".", 1)[0]
    if entry.disabled_by is not None:
        return "disabled", [], None
    if entry.hidden_by is not None:
        return "hidden", [], None
    if entry.entity_category is not None:
        return "excluded_category", [], entry.entity_category.value
    capabilities = [c for c in CAPABILITIES if entity_capable(hass, entry.entity_id, c)]
    if capabilities:
        return "commissionable", capabilities, None
    if domain in REQUIRES_GOVERNANCE:
        return "requires_governance", [], REQUIRES_GOVERNANCE[domain]
    if domain in NOT_HOUSEHOLD:
        return "not_household", [], None
    return "unclassified", [], None


def build_inventory(hass: HomeAssistant) -> dict[str, Any]:
    """Every configured integration entry, its exposed resources, and their states."""
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    integrations = []
    totals: dict[str, int] = {}
    for config_entry in hass.config_entries.async_entries():
        resources: list[dict[str, Any]] = []
        for entry in er.async_entries_for_config_entry(entities, config_entry.entry_id):
            status, capabilities, reason = entity_status(hass, entry)
            device = devices.async_get(entry.device_id) if entry.device_id else None
            resources.append(
                {
                    "id": entry.entity_id,
                    "kind": "entity",
                    "domain": entry.entity_id.split(".", 1)[0],
                    "device_class": entity_device_class(hass, entry.entity_id),
                    "translation_key": entry.translation_key,
                    "device_id": entry.device_id,
                    "area_id": entry.area_id or (device.area_id if device else None),
                    "available": entity_available(hass, entry.entity_id),
                    "status": status,
                    "capabilities": capabilities,
                    "reason": reason,
                }
            )
        for device in dr.async_entries_for_config_entry(devices, config_entry.entry_id):
            families = [
                c
                for c, d in CAPABILITIES.items()
                if d.is_device_family and device_capable(hass, device.id, c)
            ]
            if families:
                resources.append(
                    {
                        "id": device.id,
                        "kind": "device",
                        "domain": None,
                        "device_class": None,
                        "translation_key": None,
                        "device_id": device.id,
                        "area_id": device.area_id,
                        "available": True,
                        "status": "commissionable",
                        "capabilities": families,
                        "reason": None,
                    }
                )
        statuses: dict[str, int] = {}
        for resource in resources:
            statuses[resource["status"]] = statuses.get(resource["status"], 0) + 1
            totals[resource["status"]] = totals.get(resource["status"], 0) + 1
        integrations.append(
            {
                "entry_id": config_entry.entry_id,
                "domain": config_entry.domain,
                "title": config_entry.title,
                "state": config_entry.state.value,
                "disabled": config_entry.disabled_by is not None,
                "actions": sorted(hass.services.async_services_for_domain(config_entry.domain)),
                "capabilities": sorted({c for r in resources for c in r["capabilities"]}),
                "statuses": statuses,
                "resources": resources,
            }
        )
    integrations.sort(key=lambda i: (i["domain"], str(i["title"]).casefold()))
    return {"integrations": integrations, "totals": totals}
