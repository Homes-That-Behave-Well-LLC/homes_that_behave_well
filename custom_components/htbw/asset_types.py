"""The household's asset types: what an Asset can be (DL-329; WP-50).

Entire Home > Setup keeps the list. It starts with the types below; the household renames them,
removes those it doesn't use and adds its own.

.. code-block:: text

    htbw.household: {"asset_types": {
        "<type id>": {"name": "<name>" | null, "removed": true | false}}}

- Only what differs from the start is stored. A starting type with no name shows its own name.
- An Asset names its type by identifier, so a rename is seen on every Asset of that type.
- A type that an Asset uses is not removed: nobody's choice is replaced silently. Somebody gives
  those Assets another type first.
- "Something else" always stays, because a new Asset starts with it.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

SECTION_ASSET_TYPES = "asset_types"
OTHER = "other"
START_NAMES = {
    "artwork": "Artwork",
    "rare_book": "Rare book",
    "collectable": "Collectable",
    "instrument": "Musical instrument",
    "furniture": "Furniture",
    "electronics": "Electronics",
    "appliance": "Appliance",
    "home_system": "Home system",
    "infrastructure": "Part of the house",
    "vehicle": "Vehicle",
    OTHER: "Something else",
}
TYPE_ID_PREFIX = "type~"
NAME_MAX = 64

ERR_INVALID = "invalid_asset_types"
ERR_NAME_TAKEN = "asset_type_name_taken"
ERR_IN_USE = "asset_type_in_use"
ERR_REQUIRED = "asset_type_required"
ERR_NO_TYPE = "no_such_asset_type"


class AssetTypeError(Exception):
    """A change of the types that is not allowed; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class AssetType:
    """One asset type."""

    type_id: str
    name: str | None
    removed: bool = False

    @property
    def shown_name(self) -> str:
        """The household's name, else the one it started with."""
        return self.name or START_NAMES[self.type_id]

    @property
    def label(self) -> str:
        """The household's name, else the identifier, which each page shows in its own words."""
        return self.name or self.type_id


def _valid_name(name: Any) -> bool:
    return isinstance(name, str) and 0 < len(name.strip()) <= NAME_MAX


def asset_types(content: Mapping[str, Any]) -> dict[str, AssetType]:
    """Every type, also removed ones; raises ``ValueError`` if malformed."""
    stored = content.get(SECTION_ASSET_TYPES, {})
    if not isinstance(stored, dict):
        raise ValueError("Malformed asset types")
    types = {t: AssetType(t, None) for t in START_NAMES}
    for type_id, raw in stored.items():
        if (
            not isinstance(type_id, str)
            or not (type_id in START_NAMES or type_id.startswith(TYPE_ID_PREFIX))
            or not isinstance(raw, dict)
            or set(raw) != {"name", "removed"}
            or not isinstance(raw["removed"], bool)
            or not (_valid_name(raw["name"]) or (raw["name"] is None and type_id in START_NAMES))
        ):
            raise ValueError("Malformed asset type")
        types[type_id] = AssetType(type_id, raw["name"], raw["removed"])
    return types


def active_types(content: Mapping[str, Any]) -> list[AssetType]:
    """Those an Asset can be given, by name, with "Something else" last."""
    return sorted(
        (t for t in asset_types(content).values() if not t.removed),
        key=lambda t: (t.type_id == OTHER, t.shown_name.casefold(), t.type_id),
    )


def types_view(content: Mapping[str, Any]) -> list[dict[str, Any]]:
    """What a page offers; a type without a name of the household's has none here."""
    return [{"type": t.type_id, "name": t.name} for t in active_types(content)]


def apply_asset_types(
    content: dict[str, Any],
    *,
    adds: Iterable[str],
    renames: Mapping[str, str],
    removes: Iterable[str],
    in_use: Iterable[str],
) -> None:
    """Add, rename and remove types in one change.

    ``in_use`` are the types of the household's Assets. Raises ``AssetTypeError`` before anything
    is changed.
    """
    types = asset_types(content)
    removing = set(removes)
    for type_id in removing | set(renames):
        if type_id not in types or types[type_id].removed or type_id in removing & set(renames):
            raise AssetTypeError(ERR_NO_TYPE)
    if OTHER in removing:
        raise AssetTypeError(ERR_REQUIRED)
    if removing & set(in_use):
        raise AssetTypeError(ERR_IN_USE)
    added = list(adds)
    if not all(_valid_name(name) for name in (*added, *renames.values())):
        raise AssetTypeError(ERR_INVALID)
    for type_id, name in renames.items():
        types[type_id] = AssetType(type_id, name.strip())
    for type_id in removing:
        types[type_id] = AssetType(type_id, types[type_id].name, removed=True)
    for name in added:
        type_id = f"{TYPE_ID_PREFIX}{uuid.uuid4().hex}"
        types[type_id] = AssetType(type_id, name.strip())
    names = [t.shown_name.casefold() for t in types.values() if not t.removed]
    if len(names) != len(set(names)):
        raise AssetTypeError(ERR_NAME_TAKEN)
    content[SECTION_ASSET_TYPES] = {
        t.type_id: {"name": t.name, "removed": t.removed}
        for t in types.values()
        if t.name is not None or t.removed
    }
