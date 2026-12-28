"""Function-first role permissions and the function catalog (Core Settings; DL-235; #225).

Core Settings presents each household **function** and the household roles permitted to
use it: one function, many roles; a role may appear under many functions (DL-235). The
permissions are access-granting records, so they live in ``htbw.trust`` (DEC-08, DL-193),
never in a new Store or a second policy engine.

.. code-block:: text

    {"function_permissions": {"<function>": {
        "view": ["<role id>", ...], "control": ["<role id>", ...],
        "changed": {"at", "actor"},
        "history": [{"at", "actor", "view", "control"}, ...]}}}

**Functions are Home Assistant's own.** A function is a Home Assistant entity domain
(``Platform``) that a household operates, named as Home Assistant names it, never a
vocabulary of BehavesWell's own or one per integration (DL-175). The catalog holds the
functions the household's Home Assistant has now: a domain in ``FUNCTION_DOMAINS`` with at
least one enabled entity in the entity registry. It is rebuilt when the entity registry
changes (a Home Assistant lifecycle event), never discovered again for each request.
BehavesWell's own capabilities join the catalog only through their own approved contracts
when they are built (``BEHAVESWELL_FUNCTIONS``): **Room Posture** (DL-236) is the first, and
it is available while at least one Place uses Room Postures (``role_settings``).

**Operations are never collapsed** (DL-36). Each function has two permissions, matching
Operational Trust's Operation Types: **View** (Read: see its state) and **Control** (Write:
operate it). Permission to view never gives control, and neither gives any consequential
action Operational Trust protects further: the Required Identity Band and confirmation of
the action's Risk Class (DL-76) still apply after a role permits a function.

Rules this module enforces:

- **Default deny.** A function nobody has configured permits no role, so a newly
  available function is never usable until the household chooses its roles, and the
  Guest role never gains a function by itself.
- **Unavailable keeps its configuration.** A function that is no longer in the catalog
  keeps its stored roles, is shown as unavailable and permits nothing until Home
  Assistant has it again.
- **Only live, active roles.** A role that is retired or not in the registry permits
  nothing, wherever it is still stored; a write keeps only active roles.
- **The effective role** (DL-93, DL-228, DL-235): a resolved Person is evaluated under
  their own role only, and one without a role is permitted nothing; the Guest role is
  used only when Identity has not resolved a Person, and it never overrides a resolved
  Person's denial. A Guest evaluation names no Person.
- **Fail closed.** An unreadable ``htbw.trust`` or ``htbw.household`` permits nothing.
"""

from __future__ import annotations

import copy
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from homeassistant.const import Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .household_roles import GUEST_ROLE, role_registry
from .room_postures import FUNCTION_ROOM_POSTURE

SECTION_FUNCTION_PERMISSIONS = "function_permissions"
OPERATION_VIEW = "view"
OPERATION_CONTROL = "control"
OPERATIONS = (OPERATION_VIEW, OPERATION_CONTROL)

# Home Assistant entity platforms a household operates. Home Assistant's own domains,
# never a BehavesWell vocabulary (DL-175, DL-235).
FUNCTION_DOMAINS: tuple[str, ...] = tuple(
    sorted(
        p.value
        for p in (
            Platform.ALARM_CONTROL_PANEL,
            Platform.CAMERA,
            Platform.CLIMATE,
            Platform.COVER,
            Platform.FAN,
            Platform.HUMIDIFIER,
            Platform.LAWN_MOWER,
            Platform.LIGHT,
            Platform.LOCK,
            Platform.MEDIA_PLAYER,
            Platform.REMOTE,
            Platform.SIREN,
            Platform.SWITCH,
            Platform.VACUUM,
            Platform.VALVE,
            Platform.WATER_HEATER,
        )
    )
)

# BehavesWell's own functions, each built under its own approved contract (DL-235 clause 7).
BEHAVESWELL_FUNCTIONS: tuple[str, ...] = (FUNCTION_ROOM_POSTURE,)
# Every function a permission may name: Home Assistant's domains, then BehavesWell's own.
FUNCTIONS: tuple[str, ...] = FUNCTION_DOMAINS + BEHAVESWELL_FUNCTIONS

_FIELDS = {OPERATION_VIEW, OPERATION_CONTROL, "changed", "history"}
_HISTORY_FIELDS = {"at", "actor", OPERATION_VIEW, OPERATION_CONTROL}


class FunctionPermissionError(Exception):
    """A function permission change that is not allowed; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


ERR_INVALID = "invalid_settings"


@dataclass(frozen=True, slots=True)
class FunctionPermission:
    """The roles permitted each operation of one function."""

    function: str
    view: tuple[str, ...] = ()
    control: tuple[str, ...] = ()

    def roles(self, operation: str) -> tuple[str, ...]:
        """The roles stored for one operation."""
        return self.view if operation == OPERATION_VIEW else self.control


def _role_list(raw: Any) -> tuple[str, ...]:
    if not isinstance(raw, list) or not all(isinstance(r, str) and r for r in raw):
        raise ValueError("Malformed role list")
    if len(raw) != len(set(raw)):
        raise ValueError("Repeated role")
    return tuple(raw)


def _evidence(raw: Any) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == {"at", "actor"}
        and all(isinstance(raw[f], str) and raw[f] for f in ("at", "actor"))
    )


def function_permissions(content: Mapping[str, Any]) -> dict[str, FunctionPermission]:
    """Every stored function permission in ``htbw.trust`` content; ``ValueError`` if malformed."""
    stored = content.get(SECTION_FUNCTION_PERMISSIONS, {})
    if not isinstance(stored, dict):
        raise ValueError(f"{SECTION_FUNCTION_PERMISSIONS} must be a mapping")
    result: dict[str, FunctionPermission] = {}
    for function, raw in stored.items():
        if function not in FUNCTIONS:
            raise ValueError("Unknown function")
        if not isinstance(raw, dict) or set(raw) != _FIELDS or not _evidence(raw["changed"]):
            raise ValueError("Malformed function permission")
        history = raw["history"]
        if not isinstance(history, list) or not all(
            isinstance(h, dict) and set(h) == _HISTORY_FIELDS for h in history
        ):
            raise ValueError("Malformed function permission history")
        result[function] = FunctionPermission(
            function, _role_list(raw[OPERATION_VIEW]), _role_list(raw[OPERATION_CONTROL])
        )
    return result


def apply_function_permissions(
    content: dict[str, Any],
    *,
    changes: Mapping[str, Mapping[str, Iterable[str]]],
    roles: Iterable[str],
    actor: str,
    at: str,
) -> None:
    """Set the roles permitted for each changed function and operation; keep the history.

    ``roles`` is every role identifier that may be permitted (the active roles, with any
    role being added in the same save). A stored role outside it, retired or unknown, is
    dropped from every function this change writes, and from every other function too,
    so nothing lingers. Raises ``FunctionPermissionError`` for an unknown function,
    operation or role.
    """
    allowed = set(roles)
    current = function_permissions(content)
    for function, operations in changes.items():
        if function not in FUNCTIONS or not set(operations) <= set(OPERATIONS):
            raise FunctionPermissionError(ERR_INVALID)
        for chosen in operations.values():
            if not set(chosen) <= allowed:
                raise FunctionPermissionError(ERR_INVALID)
    section = content.setdefault(SECTION_FUNCTION_PERMISSIONS, {})
    evidence = {"at": at, "actor": actor}
    for function in sorted(set(current) | set(changes)):
        held = current.get(function, FunctionPermission(function))
        requested = changes.get(function, {})
        view = [r for r in dict.fromkeys(requested.get(OPERATION_VIEW, held.view)) if r in allowed]
        control = [
            r for r in dict.fromkeys(requested.get(OPERATION_CONTROL, held.control)) if r in allowed
        ]
        if function in current and (tuple(view), tuple(control)) == (held.view, held.control):
            continue
        if function not in current and not view and not control:
            continue
        stored = copy.deepcopy(section.get(function, {"history": []}))
        stored[OPERATION_VIEW] = view
        stored[OPERATION_CONTROL] = control
        stored["changed"] = dict(evidence)
        stored["history"] = [
            *stored.get("history", []),
            {**evidence, OPERATION_VIEW: list(view), OPERATION_CONTROL: list(control)},
        ]
        section[function] = stored
    function_permissions(content)


def build_catalog(hass: HomeAssistant) -> frozenset[str]:
    """The functions Home Assistant has now: a domain with an enabled registered entity."""
    registry = er.async_get(hass)
    return frozenset(
        entry.domain
        for entry in registry.entities.values()
        if entry.domain in FUNCTION_DOMAINS and entry.disabled_by is None
    )


@callback
def async_track_function_catalog(hass: HomeAssistant, entry: Any) -> None:
    """Keep the entry's function catalog current with the entity registry (lifecycle)."""
    runtime = entry.runtime_data
    runtime.functions = build_catalog(hass)

    @callback
    def _changed(_event: Event[er.EventEntityRegistryUpdatedData]) -> None:
        runtime.functions = build_catalog(hass)

    entry.async_on_unload(hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, _changed))


class FunctionOutcome(StrEnum):
    """What the household's role configuration says about one function operation.

    ``ROLE_PERMITS`` is not permission to act on its own: Operational Trust's Required
    Identity Band and confirmation for the action still apply (DL-76).
    """

    ROLE_PERMITS = "role_permits"
    NOT_PERMITTED = "not_permitted"
    NO_ROLE = "no_role"
    FUNCTION_UNAVAILABLE = "function_unavailable"
    CONFIGURATION_UNAVAILABLE = "configuration_unavailable"


PROFILE_PERSON = "person"
PROFILE_GUEST = "guest"


@dataclass(frozen=True, slots=True)
class FunctionDecision:
    """One evaluation: under which profile and role, and its outcome.

    A Guest evaluation has ``person_id`` None: it is never attributed to a Person.
    """

    outcome: FunctionOutcome
    profile: str
    person_id: str | None
    role_id: str | None
    function: str
    operation: str


def evaluate_function(
    household: Mapping[str, Any] | None,
    trust: Mapping[str, Any] | None,
    catalog: Iterable[str] | None,
    *,
    resolved_person_id: str | None,
    function: str,
    operation: str,
) -> FunctionDecision:
    """Whether the effective role permits one operation of one function (DL-235).

    ``resolved_person_id`` is the Person Identity resolved for this interaction, or None
    when Identity has not established one: only then is the Guest profile used (DL-93,
    DL-228). Raises ``ValueError`` for an unknown function or operation.
    """
    if function not in FUNCTIONS or operation not in OPERATIONS:
        raise ValueError("Unknown function or operation")
    profile = PROFILE_GUEST if resolved_person_id is None else PROFILE_PERSON

    def _decide(outcome: FunctionOutcome, role_id: str | None) -> FunctionDecision:
        return FunctionDecision(outcome, profile, resolved_person_id, role_id, function, operation)

    if household is None or trust is None:
        return _decide(FunctionOutcome.CONFIGURATION_UNAVAILABLE, None)
    # Imported here: person_setup imports household_roles, which this module also uses.
    from .person_setup import people_setup  # noqa: PLC0415

    try:
        registry = role_registry(household)
        permissions = function_permissions(trust)
        if resolved_person_id is None:
            role_id: str | None = GUEST_ROLE
        else:
            setup = people_setup(household).get(resolved_person_id)
            role_id = setup.household_role if setup is not None else None
    except ValueError:
        return _decide(FunctionOutcome.CONFIGURATION_UNAVAILABLE, None)
    if role_id is None:
        return _decide(FunctionOutcome.NO_ROLE, None)
    if catalog is None or function not in set(catalog):
        return _decide(FunctionOutcome.FUNCTION_UNAVAILABLE, role_id)
    role = registry.get(role_id)
    held = permissions.get(function, FunctionPermission(function))
    if role is None or not role.active or role_id not in held.roles(operation):
        return _decide(FunctionOutcome.NOT_PERMITTED, role_id)
    return _decide(FunctionOutcome.ROLE_PERMITS, role_id)
