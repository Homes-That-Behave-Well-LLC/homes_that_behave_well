"""Core Settings: roles, function permissions and Room Postures, read and saved (DL-235, DL-236).

Core Settings owns the household's role definitions, their lifecycle, the function
catalog's presentation, the function-to-role permissions and the Guest profile's role
(DL-235 clause 17). Person Setup assigns a Person's role; Room Setup keeps Room
vocabulary; Integration Settings keeps provisioning. Core Settings also owns the
household's Room Posture vocabulary (DL-236 clause 3). Only a native Home Assistant
administrator changes these settings (DL-227: native administration boundaries).

**Each card saves on its own** (DL-236 clause 15): the Roles card's save changes roles only
(and, for a role it retires, takes that role out of every function permission); the
Function Permissions card's save changes permissions only; the Room Postures card's save
changes the posture vocabulary only. Nothing one card holds is saved by another.

**One save, both Stores, fail closed** (CR-2 for each Store; no second transaction
mechanism). A save is checked in full first. Then the permissions are written to
``htbw.trust``, then the roles to ``htbw.household``:

- If the permissions cannot be saved, nothing changed.
- If the roles then cannot be saved, the permissions are saved but a role being added has
  none in effect, because a permission names a role that does not exist yet and so
  permits nothing; a role being retired keeps its name and loses its permissions. Either
  way no unintended permission is in effect, and ``roles_not_saved`` says the save is
  incomplete. Saving again completes it.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant

from .const import STORE_TRUST
from .function_permissions import (
    FUNCTIONS,
    OPERATIONS,
    FunctionPermission,
    FunctionPermissionError,
    apply_function_permissions,
    function_permissions,
)
from .household_roles import (
    GUEST_ROLE,
    HOUSEHOLD_ROLE,
    RoleError,
    active_roles,
    apply_role_changes,
    new_role_id,
    role_registry,
)
from .models import HTBWConfigEntry
from .people import person_names
from .person_lifecycle import async_commit_household, trust_content
from .person_setup import PersonSetupError, household_content, people_setup
from .posture_control import (
    household_catalog,
    participating_places,
    place_names,
    postures_in_use,
)
from .room_postures import (
    PostureError,
    active_postures,
    apply_posture_changes,
    new_posture_id,
)

ERR_NOT_ADMIN = "not_authorized"
ERR_INVALID = "invalid_settings"
ERR_UNAVAILABLE = "settings_unavailable"
ERR_PERMISSIONS_NOT_SAVED = "permissions_not_saved"
ERR_ROLES_NOT_SAVED = "roles_not_saved"
ERR_POSTURES_NOT_SAVED = "postures_not_saved"
# A role or posture being added in this save is named by the panel with a key of its own.
NEW_ROLE_KEY_PREFIX = "new:"
NEW_POSTURE_KEY_PREFIX = "new:"


class SettingsError(Exception):
    """A Core Settings change that is not allowed or not saved; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


def _require_admin(user: User) -> None:
    if not (user.is_active and not user.system_generated and user.is_admin):
        raise SettingsError(ERR_NOT_ADMIN)


def _trust(entry: HTBWConfigEntry) -> Mapping[str, Any] | None:
    """The last verified ``htbw.trust`` content; None whenever it cannot be read (C3)."""
    stores = entry.runtime_data.stores
    return trust_content(stores) if stores is not None else None


def settings_view(hass: HomeAssistant, entry: HTBWConfigEntry) -> dict[str, Any]:
    """Roles, where each is assigned, every function with its permitted roles, and postures.

    Functions: every one available now (Home Assistant's, and Room Posture while a Place
    uses it), then any no longer available that still has stored roles (shown as
    unavailable, permitting nothing). Names are read live.
    """
    household = household_content(entry) or {}
    try:
        registry = role_registry(household)
        roles = active_roles(household)
        setups = people_setup(household)
        postures = active_postures(household)
    except ValueError:
        return {"available": False}
    trust = _trust(entry)
    try:
        stored = function_permissions(trust) if trust is not None else {}
    except ValueError:
        trust = None
        stored = {}
    names = person_names(hass)
    catalog = household_catalog(entry)
    functions = sorted(catalog | {f for f, p in stored.items() if p.view or p.control})
    in_use = postures_in_use(entry)
    active = {r.role_id for r in roles}

    def _people(role_id: str) -> list[dict[str, Any]]:
        return sorted(
            (
                {"person_id": pid, "name": names.get(pid)}
                for pid, setup in setups.items()
                if setup.household_role == role_id and pid in names
            ),
            key=lambda p: (str(p["name"]).casefold(), p["person_id"]),
        )

    return {
        "available": True,
        "permissions_available": trust is not None,
        "guest_role": GUEST_ROLE,
        "caretaker_role": HOUSEHOLD_ROLE,
        "roles": [
            {
                "role_id": role.role_id,
                "name": role.name,
                "seeded": role.seeded,
                "people": _people(role.role_id),
            }
            for role in roles
        ],
        "functions": [
            {
                "function": function,
                "available": function in catalog,
                **{
                    op: [
                        r
                        for r in stored.get(function, FunctionPermission(function)).roles(op)
                        if r in active
                    ]
                    for op in OPERATIONS
                },
            }
            for function in functions
        ],
        "retired": sorted(r.role_id for r in registry.values() if not r.active),
        "postures": [
            {
                "posture_id": posture.posture_id,
                "name": posture.name,
                "default_name": posture.shown_name if posture.name is None else None,
                "seeded": posture.seeded,
                "current_in": place_names(hass, in_use.get(posture.posture_id, [])),
            }
            for posture in postures
        ],
        "posture_places": place_names(hass, list(participating_places(entry))),
    }


async def async_save_settings(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    *,
    adds: Mapping[str, str],
    renames: Mapping[str, str],
    retires: list[str],
    permissions: Mapping[str, Mapping[str, list[str]]],
) -> None:
    """Save role and function permission changes together (administrators only).

    ``adds`` maps the panel's key for each new role (``new:<n>``) to its name, and
    ``permissions`` may name those keys. Raises ``SettingsError``.
    """
    _require_admin(user)
    if not all(key.startswith(NEW_ROLE_KEY_PREFIX) for key in adds) or not set(permissions) <= set(
        FUNCTIONS
    ):
        raise SettingsError(ERR_INVALID)
    stores = entry.runtime_data.stores
    household = household_content(entry)
    if stores is None or household is None:
        raise SettingsError(ERR_UNAVAILABLE)
    try:
        registry = role_registry(household)
        assigned = _assigned(household)
    except ValueError as err:
        raise SettingsError(ERR_UNAVAILABLE) from err
    ids = {key: new_role_id() for key in adds}
    new_roles = {ids[key]: name for key, name in adds.items()}

    def _role_id(ref: str) -> str:
        if ref in ids:
            return ids[ref]
        if ref not in registry:
            raise SettingsError(ERR_INVALID)
        return ref

    changes = {
        function: {op: [_role_id(r) for r in chosen] for op, chosen in operations.items()}
        for function, operations in permissions.items()
    }
    retiring = list(dict.fromkeys(retires))
    allowed = {r.role_id for r in registry.values() if r.active and r.role_id not in retiring}
    allowed |= set(new_roles)
    at = datetime.now(UTC).isoformat()
    # Checked in full before anything is written: both changes on copies of the content.
    try:
        apply_role_changes(
            _copy(household),
            adds=new_roles,
            renames=renames,
            retires=retiring,
            assigned=assigned,
            actor=user.id,
            at=at,
        )
    except RoleError as err:
        raise SettingsError(err.code) from err
    role_change = bool(new_roles or renames or retiring)
    if changes or retiring:
        trust = _trust(entry)
        if trust is None:
            raise SettingsError(ERR_PERMISSIONS_NOT_SAVED)
        try:
            apply_function_permissions(
                _copy(trust), changes=changes, roles=allowed, actor=user.id, at=at
            )
        except (FunctionPermissionError, ValueError) as err:
            raise SettingsError(ERR_INVALID) from err

        def _permissions(content: dict[str, Any]) -> None:
            apply_function_permissions(
                content, changes=changes, roles=allowed, actor=user.id, at=at
            )

        try:
            result = await stores.async_commit(STORE_TRUST, _permissions)
        except (FunctionPermissionError, ValueError) as err:
            raise SettingsError(ERR_PERMISSIONS_NOT_SAVED) from err
        if not result.verified:
            raise SettingsError(ERR_PERMISSIONS_NOT_SAVED)
    if role_change:
        try:
            await async_commit_household(
                hass,
                entry,
                # Assignments are read again inside the write: a role assigned since the
                # check above is still never retired.
                lambda content: apply_role_changes(
                    content,
                    adds=new_roles,
                    renames=renames,
                    retires=retiring,
                    assigned=_assigned(content),
                    actor=user.id,
                    at=at,
                ),
            )
        except (PersonSetupError, RoleError) as err:
            raise SettingsError(ERR_ROLES_NOT_SAVED) from err


async def async_save_postures(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    *,
    adds: Mapping[str, str],
    renames: Mapping[str, str],
    retires: list[str],
) -> None:
    """Save the Room Posture vocabulary's changes (administrators only; DL-236).

    Checked in full first, then one verified write to ``htbw.household``. A posture that
    is some Place's current posture is never retired: that Place's posture is changed
    first by someone permitted. Raises ``SettingsError``.
    """
    _require_admin(user)
    if not all(key.startswith(NEW_POSTURE_KEY_PREFIX) for key in adds):
        raise SettingsError(ERR_INVALID)
    household = household_content(entry)
    if entry.runtime_data.stores is None or household is None:
        raise SettingsError(ERR_UNAVAILABLE)
    new_postures = {new_posture_id(): name for name in adds.values()}
    retiring = list(dict.fromkeys(retires))
    at = datetime.now(UTC).isoformat()

    def _apply(content: dict[str, Any]) -> None:
        # Read inside the write: a posture chosen since the check is still never retired.
        apply_posture_changes(
            content,
            adds=new_postures,
            renames=renames,
            retires=retiring,
            in_use=postures_in_use(entry),
            actor=user.id,
            at=at,
        )

    try:
        _apply(_copy(household))
    except PostureError as err:
        raise SettingsError(err.code) from err
    except ValueError as err:
        raise SettingsError(ERR_UNAVAILABLE) from err
    try:
        await async_commit_household(hass, entry, _apply)
    except PostureError as err:
        raise SettingsError(err.code) from err
    except (PersonSetupError, ValueError) as err:
        raise SettingsError(ERR_POSTURES_NOT_SAVED) from err


def _copy(content: Mapping[str, Any]) -> dict[str, Any]:
    return copy.deepcopy(dict(content))


def _assigned(content: Mapping[str, Any]) -> set[str]:
    """Every role a Person holds now."""
    return {s.household_role for s in people_setup(content).values() if s.household_role}
