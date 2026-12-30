"""Room Postures: the household's vocabulary, Place participation and current posture (DL-236).

Three responsibilities, three owners (DL-236 clause 3):

- **Entire Home > Setup** keeps the household-wide Room Posture vocabulary, in ``htbw.household``
  beside the Role registry (configuration the household commissions; no new Store).
- **Place Setup** decides whether a Place uses Room Postures: one flag in the Place's own
  record (``room_postures``), written only by an administrator.
- **Place Overview** shows the current posture and lets a Person whose role is permitted
  the **Room Posture** function change it (function-first permissions, DL-235).

.. code-block:: text

    htbw.household: {"postures": {"<posture id>": {
        "name": "<household name>" | null, "status": "active" | "retired",
        "created": null | {"at", "actor"}, "changed": null | {"at", "actor"},
        "retired": null | {"at", "actor"}}}}
    Place record data: {"room_postures": true | false, ...}

Rules this module enforces (pure, except the in-memory current posture):

- **Seeded from the vocabulary in operation only.** The vocabulary starts with the three
  postures the Reference Home operates today: **Awake**, **Night** and **Disrupted** (the
  Concierge helper inventory, row 7). The model's and contracts' other examples (day,
  sleep, away, nap) are examples, not approved values, and are not seeded; the household
  adds its own. A seeded posture stored with no ``name`` shows its default name.
- **Stable identifiers.** A posture is referenced by its identifier, never its name, so a
  rename keeps every Place, current posture and record that names it.
- **Governed retirement.** A posture is retired, never deleted, so its evidence stays. A
  posture that is the current posture of any Place is not retired: the Place's posture is
  never silently replaced; someone permitted changes it first.
- **No default posture.** No approved contract defines one, so a participating Place's
  current posture is *not established* until a permitted Person chooses one.
- **Current posture is operational state, not configuration.** It is held in memory for
  the running Core and never written to ``htbw.household``. No approved contract defines
  its persistence or what happens at restart (``htbw.truth``, FR-05, is not built), so after
  a restart every Place's posture is again not established. Adding or renaming a posture
  creates no behaviour; Concierge owns posture-dependent behaviour (WP-60).
"""

from __future__ import annotations

import copy
import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

SECTION_POSTURES = "postures"
CONF_ROOM_POSTURES = "room_postures"
FUNCTION_ROOM_POSTURE = "room_posture"
AWAKE = "awake"
NIGHT = "night"
DISRUPTED = "disrupted"
SEEDED_POSTURES = (AWAKE, NIGHT, DISRUPTED)
SEED_NAMES = {AWAKE: "Awake", NIGHT: "Night", DISRUPTED: "Disrupted"}
POSTURE_ID_PREFIX = "posture~"
NAME_MAX_LENGTH = 64

_FIELDS = {"name", "status", "created", "changed", "retired"}

ERR_INVALID = "invalid_settings"
ERR_NAME_TAKEN = "posture_name_taken"
ERR_POSTURE_IN_USE = "posture_in_use"
ERR_NO_POSTURE = "no_such_posture"


class PostureStatus(StrEnum):
    """Whether a posture may be chosen, or was retired."""

    ACTIVE = "active"
    RETIRED = "retired"


class PostureError(Exception):
    """A Room Posture change that is not allowed; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class Posture:
    """One household Room Posture."""

    posture_id: str
    name: str | None
    status: PostureStatus

    @property
    def active(self) -> bool:
        """Whether the posture may be chosen."""
        return self.status is PostureStatus.ACTIVE

    @property
    def seeded(self) -> bool:
        """Whether this is one of the seeded postures."""
        return self.posture_id in SEEDED_POSTURES

    @property
    def shown_name(self) -> str:
        """The household's name, else the seeded posture's default name."""
        return self.name or SEED_NAMES.get(self.posture_id, self.posture_id)

    @property
    def compare_name(self) -> str:
        """The name used to keep names unique (case and surrounding space ignored)."""
        return self.shown_name.strip().casefold()


@dataclass(frozen=True, slots=True)
class CurrentPosture:
    """A Place's current posture: who set it and when (operational state, in memory)."""

    posture_id: str
    at: str
    actor_person_id: str


def _evidence(raw: Any) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == {"at", "actor"}
        and all(isinstance(raw[f], str) and raw[f] for f in ("at", "actor"))
    )


def _valid_name(name: Any) -> bool:
    return isinstance(name, str) and bool(name.strip()) and len(name.strip()) <= NAME_MAX_LENGTH


def _posture(posture_id: Any, raw: Any) -> Posture:
    if not isinstance(posture_id, str) or not (
        posture_id in SEEDED_POSTURES or posture_id.startswith(POSTURE_ID_PREFIX)
    ):
        raise ValueError("Malformed posture identifier")
    if not isinstance(raw, dict) or set(raw) != _FIELDS:
        raise ValueError("Malformed posture")
    name = raw["name"]
    if name is None:
        if posture_id not in SEEDED_POSTURES:
            raise ValueError("A household posture needs a name")
    elif not _valid_name(name):
        raise ValueError("Malformed posture name")
    try:
        status = PostureStatus(raw["status"])
    except (ValueError, TypeError) as err:
        raise ValueError("Malformed posture status") from err
    if (status is PostureStatus.RETIRED) != (raw["retired"] is not None):
        raise ValueError("Malformed posture retirement")
    for field in ("created", "changed", "retired"):
        if raw[field] is not None and not _evidence(raw[field]):
            raise ValueError("Malformed posture evidence")
    return Posture(posture_id, name.strip() if isinstance(name, str) else None, status)


def posture_registry(content: Mapping[str, Any]) -> dict[str, Posture]:
    """Every household posture, seeded first; raises ``ValueError`` if malformed."""
    stored = content.get(SECTION_POSTURES, {})
    if not isinstance(stored, dict):
        raise ValueError(f"{SECTION_POSTURES} must be a mapping")
    registry = {p: Posture(p, None, PostureStatus.ACTIVE) for p in SEEDED_POSTURES}
    for posture_id, raw in stored.items():
        registry[posture_id] = _posture(posture_id, raw)
    active = [p.compare_name for p in registry.values() if p.active]
    if len(active) != len(set(active)):
        raise ValueError("Two active postures share a name")
    return registry


def active_postures(content: Mapping[str, Any]) -> list[Posture]:
    """The postures that may be chosen now: seeded first (in order), then by name."""
    registry = posture_registry(content)
    seeded = [registry[p] for p in SEEDED_POSTURES if registry[p].active]
    others = sorted(
        (p for p in registry.values() if p.active and not p.seeded),
        key=lambda p: (p.compare_name, p.posture_id),
    )
    return seeded + others


def new_posture_id() -> str:
    """A new stable posture identifier."""
    return f"{POSTURE_ID_PREFIX}{uuid.uuid4().hex}"


def _stored(section: dict[str, Any], posture: Posture) -> dict[str, Any]:
    raw = section.get(posture.posture_id) or {
        "name": posture.name,
        "status": posture.status.value,
        "created": None,
        "changed": None,
        "retired": None,
    }
    stored: dict[str, Any] = copy.deepcopy(raw)
    return stored


def apply_posture_changes(
    content: dict[str, Any],
    *,
    adds: Mapping[str, str],
    renames: Mapping[str, str],
    retires: Iterable[str],
    in_use: Iterable[str],
    actor: str,
    at: str,
) -> None:
    """Add, rename and retire postures in one change, checked in full before anything is kept.

    ``adds`` maps a new posture identifier (``new_posture_id``) to its name; ``in_use`` is
    every posture that is a Place's current posture now. Raises ``PostureError``; on error
    ``content`` may be partly changed, so callers apply this to a copy.
    """
    registry = posture_registry(content)
    retiring = list(dict.fromkeys(retires))
    current = set(in_use)
    for posture_id in retiring:
        posture = registry.get(posture_id)
        if posture is None or not posture.active:
            raise PostureError(ERR_NO_POSTURE)
        if posture_id in current:
            raise PostureError(ERR_POSTURE_IN_USE)
    for posture_id, name in renames.items():
        posture = registry.get(posture_id)
        if posture is None or not posture.active or posture_id in retiring:
            raise PostureError(ERR_NO_POSTURE)
        if not _valid_name(name):
            raise PostureError(ERR_INVALID)
    for posture_id, name in adds.items():
        if (
            posture_id in registry
            or not posture_id.startswith(POSTURE_ID_PREFIX)
            or not _valid_name(name)
        ):
            raise PostureError(ERR_INVALID)
    names: list[str] = []
    for posture in registry.values():
        if not posture.active or posture.posture_id in retiring:
            continue
        renamed = renames.get(posture.posture_id)
        names.append(renamed.strip().casefold() if renamed is not None else posture.compare_name)
    names.extend(name.strip().casefold() for name in adds.values())
    if len(names) != len(set(names)):
        raise PostureError(ERR_NAME_TAKEN)
    evidence = {"at": at, "actor": actor}
    section = content.setdefault(SECTION_POSTURES, {})
    for posture_id, name in renames.items():
        stored = _stored(section, registry[posture_id])
        stored["name"] = name.strip()
        stored["changed"] = dict(evidence)
        section[posture_id] = stored
    for posture_id in retiring:
        stored = _stored(section, registry[posture_id])
        stored["status"] = PostureStatus.RETIRED.value
        stored["retired"] = dict(evidence)
        section[posture_id] = stored
    for posture_id, name in adds.items():
        section[posture_id] = {
            "name": name.strip(),
            "status": PostureStatus.ACTIVE.value,
            "created": dict(evidence),
            "changed": None,
            "retired": None,
        }
    posture_registry(content)


def participates(data: Mapping[str, Any]) -> bool:
    """Whether a Place record's data says the Place uses Room Postures (default: no).

    Raises ``ValueError`` if the stored value is not a boolean.
    """
    value = data.get(CONF_ROOM_POSTURES, False)
    if not isinstance(value, bool):
        raise ValueError("room_postures must be true or false")
    return value
