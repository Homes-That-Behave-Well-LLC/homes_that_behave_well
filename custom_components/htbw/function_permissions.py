"""Function-first role permissions and the function catalog (Entire Home > Setup; DL-235; #225).

Entire Home > Setup presents each household **function** and the household roles permitted to
use it: one function, many roles; a role may appear under many functions (DL-235). The
permissions are access-granting records, so they live in ``htbw.trust`` (DEC-08, DL-193),
never in a new Store or a second policy engine.

.. code-block:: text

    {"function_permissions": {"<function>": {
        "view": ["<role id>", ...], "control": ["<role id>", ...],
        "changed": {"at", "actor"},
        "history": [{"at", "actor", "view", "control"}, ...]}}}

**Functions are the catalog's capabilities** (DL-237). A function is a capability of the
one capability catalog (``vocabulary.CATALOG``) that can be viewed or operated, by the same
stable identifier Room Vocabulary uses: ``lighting``, ``covers``, ``lock``, ``room_posture``
and so on. Which of them the household has, and which operations each supports, is the
administrator's last Refresh Capabilities, checked against the live entity registry
(``capability_catalog.py``); nothing is discovered while a decision is made. Permissions
saved before DL-237 under a Home Assistant domain name are read under the catalog's
identifier for that domain (``LEGACY_FUNCTIONS``) and written back under it on the next
change, history included.

**Operations are never collapsed** (DL-36). Each function has two permissions, matching
Operational Trust's Operation Types: **View** (Read: see its state) and **Control** (Write:
operate it). Permission to view never gives control. **Whoever may control may view**
(DL-276): a role is never left changing what it cannot see, so control brings view with it,
taking view away takes control too, and anything stored otherwise is read that way. Neither
gives any consequential action Operational Trust protects further: the Required Identity Band
and confirmation of the action's Risk Class (DL-76) still apply after a role permits a
function.

Rules this module enforces:

- **Default deny.** A function with no saved permission permits no role.
- **Where a function starts** (DL-251). An administrator's Refresh saves a permission for
  each function that has none yet: the Household role may view and control it, except that
  locks, alarm control panels and door access start with view only. It is an ordinary
  saved choice, with its evidence, that the household changes like any other. No other
  role, Guest included, gains a function by itself, and a saved choice, an empty
  one too, is never replaced.
- **Unavailable keeps its configuration.** A function that is no longer available keeps
  its stored roles, is shown as unavailable and permits nothing until a Refresh finds it
  again.
- **Ignored permits nothing** (DL-247). A capability the household chose to ignore keeps its
  stored roles, which count again once it is no longer ignored.
- **Only applicable operations.** An operation the capability does not support (control
  of a sensor) is never permitted, whatever is stored.
- **Only live, active roles.** A role that is retired or not in the registry permits
  nothing, wherever it is still stored; a write keeps only active roles.
- **The effective role** (DL-93, DL-228, DL-235, DL-237): a resolved Person is evaluated
  under their own role; a Person with no role saved has the Guest role, and is still that
  known Person. When Identity has not resolved a Person, the Guest profile is used with
  the Guest role and names no Person. The Guest profile never overrides a resolved
  Person's denial.
- **Fail closed.** An unreadable ``htbw.trust`` or ``htbw.household`` permits nothing.
"""

from __future__ import annotations

import copy
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from .capability_catalog import PERMISSION_CAPABILITIES, is_capability
from .household_roles import GUEST_ROLE, HOUSEHOLD_ROLE, role_registry
from .placement import PLACE_IGNORE, PLACE_NEW, placements
from .restore_state import FUNCTION_RECORD_PREFIX, paused

SECTION_FUNCTION_PERMISSIONS = "function_permissions"
OPERATION_VIEW = "view"
OPERATION_CONTROL = "control"
OPERATIONS = (OPERATION_VIEW, OPERATION_CONTROL)

# The functions ``CATALOG`` describes that can be viewed or operated (DL-237). A permission
# may also name a derived capability (DL-242): ``capability_catalog.is_capability``.
FUNCTIONS: tuple[str, ...] = PERMISSION_CAPABILITIES
# Home Assistant domain names permissions were saved under before DL-237, and the catalog
# identifier each is read as. A domain the catalog names alike (climate, lock, ...) needs none.
LEGACY_FUNCTIONS: dict[str, str] = {"light": "lighting", "cover": "covers", "media_player": "media"}

# Control of these is the household's deliberate choice: they start with view only (DL-251, DL-256).
CONTROL_STARTS_OFF = frozenset({"alarm_control_panel", "door_access", "lock"})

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


def _with_control(view: Iterable[str], control: Iterable[str]) -> tuple[str, ...]:
    """Who may view, with everybody who may control (DL-276)."""
    return tuple(dict.fromkeys([*view, *control]))


def function_permissions(content: Mapping[str, Any]) -> dict[str, FunctionPermission]:
    """Every stored function permission in ``htbw.trust`` content; ``ValueError`` if malformed."""
    stored = content.get(SECTION_FUNCTION_PERMISSIONS, {})
    if not isinstance(stored, dict):
        raise ValueError(f"{SECTION_FUNCTION_PERMISSIONS} must be a mapping")
    result: dict[str, FunctionPermission] = {}
    for key, raw in stored.items():
        function = LEGACY_FUNCTIONS.get(key, key)
        if not isinstance(function, str) or not is_capability(function) or function in result:
            raise ValueError("Unknown or repeated function")
        if not isinstance(raw, dict) or set(raw) != _FIELDS or not _evidence(raw["changed"]):
            raise ValueError("Malformed function permission")
        history = raw["history"]
        if not isinstance(history, list) or not all(
            isinstance(h, dict) and set(h) == _HISTORY_FIELDS for h in history
        ):
            raise ValueError("Malformed function permission history")
        control = _role_list(raw[OPERATION_CONTROL])
        result[function] = FunctionPermission(
            function, _with_control(_role_list(raw[OPERATION_VIEW]), control), control
        )
    return result


def starting_permissions(
    content: Mapping[str, Any], available: Mapping[str, Iterable[str]]
) -> dict[str, dict[str, list[str]]]:
    """What each available function with no saved permission starts with (DL-251).

    ``available`` maps each function to the operations it supports now; an operation it does
    not support is given to nobody. Raises ``ValueError`` for malformed content.
    """
    saved = function_permissions(content)
    return {
        function: {
            operation: [HOUSEHOLD_ROLE]
            if operation in supported
            and not (operation == OPERATION_CONTROL and function in CONTROL_STARTS_OFF)
            else []
            for operation in OPERATIONS
        }
        for function, supported in ((f, set(ops)) for f, ops in sorted(available.items()))
        if supported and function not in saved
    }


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
        if not is_capability(function) or not set(operations) <= set(OPERATIONS):
            raise FunctionPermissionError(ERR_INVALID)
        for chosen in operations.values():
            if not set(chosen) <= allowed:
                raise FunctionPermissionError(ERR_INVALID)
    section = content.setdefault(SECTION_FUNCTION_PERMISSIONS, {})
    # A permission saved under a Home Assistant domain name moves to the catalog identifier,
    # with its history, so nothing is lost and nothing is stored twice (DL-237).
    for legacy, function in LEGACY_FUNCTIONS.items():
        if legacy in section:
            section[function] = section.pop(legacy)
    evidence = {"at": at, "actor": actor}
    for function in sorted(set(current) | set(changes)):
        held = current.get(function, FunctionPermission(function))
        requested = changes.get(function, {})
        view = [r for r in dict.fromkeys(requested.get(OPERATION_VIEW, held.view)) if r in allowed]
        control = [
            r for r in dict.fromkeys(requested.get(OPERATION_CONTROL, held.control)) if r in allowed
        ]
        if set(requested) == {OPERATION_VIEW}:
            control = [r for r in control if r in view]
        view = list(_with_control(view, control))
        if function in current and (tuple(view), tuple(control)) == (held.view, held.control):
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


class FunctionOutcome(StrEnum):
    """What the household's role configuration says about one function operation.

    ``ROLE_PERMITS`` is not permission to act on its own: Operational Trust's Required
    Identity Band and confirmation for the action still apply (DL-76).
    """

    ROLE_PERMITS = "role_permits"
    NOT_PERMITTED = "not_permitted"
    NO_ROLE = "no_role"
    FUNCTION_UNAVAILABLE = "function_unavailable"
    FUNCTION_IGNORED = "function_ignored"
    # Added by BehavesWell and not reviewed by an administrator yet (DL-272).
    FUNCTION_NEW = "function_new"
    NOT_APPLICABLE = "not_applicable"
    CONFIGURATION_UNAVAILABLE = "configuration_unavailable"
    # Paused after a restored backup, until an administrator decides (DL-190).
    RESTORE_REVIEW = "restore_review"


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
    catalog: Mapping[str, Iterable[str]] | None,
    *,
    resolved_person_id: str | None,
    function: str,
    operation: str,
) -> FunctionDecision:
    """Whether the effective role permits one operation of one function (DL-235, DL-237).

    ``catalog`` maps each function available now to the operations it supports
    (``capability_catalog.effective_operations``). ``resolved_person_id`` is the Person
    Identity resolved for this interaction, or None when Identity has not established one:
    only then is the Guest profile used (DL-93, DL-228). A resolved Person with no role
    saved has the Guest role and is still that Person. Raises ``ValueError`` for an unknown
    function or operation.
    """
    if not is_capability(function) or operation not in OPERATIONS:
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
        place = placements(household).get(function)
        role_id = GUEST_ROLE
        if resolved_person_id is not None:
            setup = people_setup(household).get(resolved_person_id)
            if setup is not None and setup.household_role is not None:
                role_id = setup.household_role
    except ValueError:
        return _decide(FunctionOutcome.CONFIGURATION_UNAVAILABLE, None)
    if place == PLACE_IGNORE:
        return _decide(FunctionOutcome.FUNCTION_IGNORED, role_id)
    if place == PLACE_NEW:
        return _decide(FunctionOutcome.FUNCTION_NEW, role_id)
    if catalog is None or function not in catalog:
        return _decide(FunctionOutcome.FUNCTION_UNAVAILABLE, role_id)
    if operation not in set(catalog[function]):
        return _decide(FunctionOutcome.NOT_APPLICABLE, role_id)
    role = registry.get(role_id)
    held = permissions.get(function, FunctionPermission(function))
    if role is None or not role.active or role_id not in held.roles(operation):
        return _decide(FunctionOutcome.NOT_PERMITTED, role_id)
    if (f"{FUNCTION_RECORD_PREFIX}{function}", operation, role_id) in paused(trust):
        return _decide(FunctionOutcome.RESTORE_REVIEW, role_id)
    return _decide(FunctionOutcome.ROLE_PERMITS, role_id)
