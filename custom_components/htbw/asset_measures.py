"""What the places of the home measure, and what its Assets would gain from more (DL-342; WP-50).

What a place measures is what its Room Environment has commissioned (``environment.py``). Nothing
is discovered here, and nothing is recorded: the list is made from the advice on each Asset
(``asset_advice.py``).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar

from .asset_advice import has
from .assets import Asset
from .models import HTBWConfigEntry
from .subjects import get_place


def measured(hass: HomeAssistant, entry: HTBWConfigEntry, area_id: str | None) -> set[str]:
    """What the place has a commissioned source for, whether or not it says something now."""
    place = get_place(hass, entry, area_id, is_admin=False) if area_id is not None else None
    found = (place or {}).get("environment") or {"purposes": {}, "others": {}}
    return {
        purpose
        for purpose, detail in {**found["purposes"], **found["others"]}.items()
        if detail["count"] or detail["selected"]
    }


def home_advice(
    hass: HomeAssistant, entry: HTBWConfigEntry, held: Mapping[str, Asset]
) -> list[dict[str, Any]]:
    """Each measure recommended where nothing measures it, the one that helps most first.

    ``held`` are the Assets. ``elsewhere`` says that another place of the home has a source.
    ``declined`` is one the household doesn't want for any of them.
    """
    if not any(asset.advice for asset in held.values()):
        return []
    areas = {area.id: area.name for area in ar.async_get(hass).async_list_areas()}
    here = {area_id: measured(hass, entry, area_id) for area_id in areas}
    found: dict[str, list[tuple[Asset, Mapping[str, Any]]]] = {}
    for asset in held.values():
        for key, one in asset.advice.items():
            if not has(here.get(asset.area_id or "", ()), key):
                found.setdefault(key, []).append((asset, one))
    rows = []
    for key, all_of in found.items():
        wanted = [pair for pair in all_of if not pair[1]["declined"]]
        shown = sorted(
            wanted or all_of, key=lambda pair: (pair[0].name.casefold(), pair[0].asset_id)
        )
        rows.append(
            {
                "key": key,
                "name": shown[0][1]["name"],
                "declined": not wanted,
                "elsewhere": any(has(purposes, key) for purposes in here.values()),
                "assets": [
                    {
                        "asset_id": asset.asset_id,
                        "name": asset.name,
                        "area": areas.get(asset.area_id or ""),
                        "text": one["text"],
                    }
                    for asset, one in shown
                ],
            }
        )
    return sorted(rows, key=lambda row: (row["declined"], -len(row["assets"]), row["key"]))
