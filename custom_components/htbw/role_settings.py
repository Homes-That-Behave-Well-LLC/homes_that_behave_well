"""Entire Home > Setup: roles, function permissions and Room Postures (DL-235 to DL-237).

Entire Home > Setup owns the household's role definitions, their lifecycle, the function
catalog's presentation, the function-to-role permissions and the Guest profile's role
(DL-235 clause 17). Person Setup assigns a Person's role; Room Setup keeps Room
vocabulary; Integration Settings keeps provisioning. Entire Home > Setup also holds the Home's
own resources (``home_resources.py``, DL-243). Entire Home > Setup also owns the
household's Room Posture vocabulary (DL-236 clause 3). Only a native Home Assistant
administrator changes these settings (DL-227: native administration boundaries).

**Each card saves on its own** (DL-236 clause 15): the Roles card's save changes roles only
(and, for a role it retires, takes that role out of every function permission); the
Function Permissions card's save changes permissions only; the Room Postures card's save
changes the posture vocabulary only. Nothing one card holds is saved by another.

**One capability catalog** (DL-237). The functions are the capabilities of the catalog
Room Vocabulary uses (``vocabulary.CATALOG``), shown with what each supports: an operation
a capability cannot perform is Not Applicable, never a checkbox. **Refresh Capabilities**
is the administrator's intentional reconciliation with Home Assistant
(``capability_catalog.apply_refresh``); it records what changed, and a capability with no saved
permission starts with the Household role (DL-251). It changes no saved permission.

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
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant

from .asset_care import care_view
from .asset_types import OTHER, AssetTypeError, active_types, apply_asset_types
from .assets import assets
from .assist_setup import fallback_view, speech_view
from .capability_catalog import (
    CatalogEntry,
    RefreshResult,
    apply_refresh,
    async_capability_names,
    async_provider_names,
    build_live,
    capability_scopes,
    differences,
    is_behaveswell,
    is_capability,
    stored_catalog,
)
from .capability_moves import (
    find_moves,
    place_changes,
    place_resources,
    remove_from_home,
    remove_from_trust,
)
from .change_history import SavedBy
from .commissioning import CommissioningError
from .const import STORE_TRUST
from .conversation_agents import async_sync_agents
from .function_permissions import (
    OPERATIONS,
    FunctionPermission,
    FunctionPermissionError,
    apply_function_permissions,
    function_permissions,
    starting_permissions,
)
from .home_resources import (
    NamedResources,
    ai_source_view,
    asset_labels_view,
    home_resources,
    owner_offers,
)
from .household import async_commit
from .household_energy import energy_view
from .household_roles import (
    GUEST_ROLE,
    RoleError,
    active_roles,
    apply_role_changes,
    new_role_id,
    role_registry,
)
from .learned_behavior import Learning, apply_learning, learned_behavior
from .models import HTBWConfigEntry
from .people import person_names
from .permission_impact import async_require_confirmation
from .person_connections import ENDED_CAPABILITY_MOVED, connected_resources, connections
from .person_lifecycle import async_commit_household, trust_content
from .person_setup import NO_SETUP, PersonSetupError, household_content, people_setup
from .placement import PLACE_NEW, apply_placements, mark_new, placements
from .posture_control import (
    household_catalog,
    live_capabilities,
    participating_places,
    place_names,
    postures_in_use,
    truth_readable,
)
from .restore_state import under_review
from .room_postures import (
    PostureError,
    active_postures,
    apply_posture_changes,
    new_posture_id,
)
from .security_levels import (
    SecurityLevelError,
    apply_confirms,
    confirm_view,
    security_levels,
    voice_available,
)
from .subjects import owner_setup, places_holding
from .vocabulary import CATALOG, SCOPE_PERSON, capability_definition

ERR_NOT_ADMIN = "not_authorized"
ERR_INVALID = "invalid_settings"
ERR_UNAVAILABLE = "settings_unavailable"
ERR_PERMISSIONS_NOT_SAVED = "permissions_not_saved"
ERR_ROLES_NOT_SAVED = "roles_not_saved"
ERR_PLACEMENTS_NOT_SAVED = "placements_not_saved"
ERR_LEARNING_NOT_SAVED = "learning_not_saved"
# Moved, but not everything it was set up as elsewhere could be removed (DL-276).
ERR_MOVE_INCOMPLETE = "move_incomplete"
ERR_POSTURES_NOT_SAVED = "postures_not_saved"
ERR_ASSET_TYPES_NOT_SAVED = "asset_types_not_saved"
ERR_CATALOG_NOT_SAVED = "catalog_not_saved"
# Refreshed, but the starting permissions were not saved: no role gained anything (DL-251).
ERR_START_NOT_SAVED = "start_not_saved"
# A role or posture being added in this save is named by the panel with a key of its own.
NEW_ROLE_KEY_PREFIX = "new:"
NEW_POSTURE_KEY_PREFIX = "new:"


class SettingsError(Exception):
    """A Entire Home > Setup change that is not allowed or not saved; ``code`` says why."""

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


async def async_settings_view(hass: HomeAssistant, entry: HTBWConfigEntry) -> dict[str, Any]:
    """``settings_view`` with Home Assistant's own name for each derived capability (DL-242)."""
    view = settings_view(hass, entry)
    functions = view.get("functions", [])
    home = view.get("home", {})
    held = [group["capability"] for group in home.get("vocabulary", [])]
    names = await async_capability_names(
        hass, [*(f["function"] for f in functions), *home.get("capability_ids", []), *held]
    )
    if home:
        home["capability_names"] = names
    providers = await async_provider_names(hass, {f["function"]: f["sources"] for f in functions})
    for function in functions:
        if function["function"] in names:
            function["name"] = names[function["function"]]
        function["providers"] = providers[function["function"]]
    if home:
        home["capability_providers"] = providers
    return view


def settings_view(hass: HomeAssistant, entry: HTBWConfigEntry) -> dict[str, Any]:
    """Roles, where each is assigned, every function with its permitted roles, and postures.

    Functions, in the catalog's order: every capability the last Refresh recorded (an
    unavailable one is shown unavailable and permits nothing), Room Posture while a Place
    uses it, and any other capability that still has stored roles. Each says which
    operations apply. Names are read live; a Person with no role is listed under Guest.
    """
    household = household_content(entry) or {}
    try:
        registry = role_registry(household)
        roles = active_roles(household)
        setups = people_setup(household)
        postures = active_postures(household)
        refreshed, recorded = stored_catalog(household)
        placed = placements(household)
        learning = learned_behavior(household)
        trust = _trust(entry)
        private = connected_resources(trust) if trust is not None else None
        vocabulary = home_resources(household).vocabulary
        home = owner_setup(hass, vocabulary, placed, private)
        home["only_elsewhere"] = _only_elsewhere(hass, entry, home, placed, trust)
        ai_source = ai_source_view(hass, household)
        asset_labels = asset_labels_view(hass, household)
        care = care_view(home_resources(household).asset_care)
        held_types = Counter(asset.type for asset in assets(household).values())
        fallback = fallback_view(hass, entry, household)
        speech = speech_view(hass, entry, household)
    except ValueError:
        return {"available": False}
    live = live_capabilities(entry)
    voice = voice_available(live)
    try:
        stored = function_permissions(trust) if trust is not None else {}
        security_levels(trust or {})  # Malformed choices are never read in part.
    except ValueError:
        trust = None
        stored = {}
    names = person_names(hass)
    catalog = household_catalog(entry)
    shown = (
        set(recorded)
        | {c for c in live if is_behaveswell(c)}
        | {f for f, p in stored.items() if p.view or p.control}
    )
    # Described capabilities in the catalog's order, then derived ones (DL-242); the panel
    # lists them by name.
    functions = [
        *(c for c in CATALOG if c in shown),
        *sorted(c for c in shown if c not in CATALOG),
    ]
    in_use = postures_in_use(entry)
    active = {r.role_id for r in roles}
    new = _new_capabilities(placed, stored, live)
    # What each new capability starts with: shown now, in effect once it is chosen (DL-272).
    starts = _starts(trust, live, new) if trust is not None else {}
    leftovers = _leftovers(hass, entry, placed, home, vocabulary, trust, names)
    pending = differences(
        {c: s for c, s in recorded.items() if not is_behaveswell(c)},
        {c: e for c, e in live.items() if not is_behaveswell(c)},
    )

    def _applies(function: str) -> dict[str, bool]:
        # What the capability supports: as Home Assistant reported it at the last Refresh
        # (or now, for a BehavesWell capability), else the catalog's own definition.
        held = live[function] if is_behaveswell(function) and function in live else None
        if held is None and function in recorded:
            held = recorded[function].entry
        if held is not None:
            return {"view": held.view, "control": held.control}
        definition = capability_definition(function)
        if definition is None:
            return {"view": False, "control": False}
        return {"view": definition.view, "control": definition.control}

    def _scopes(function: str) -> tuple[str, ...]:
        # Room, Person or Home (DL-242, DL-246): as described, else as Home Assistant has it now,
        # else as the last Refresh recorded it.
        if function in CATALOG or function in live:
            return capability_scopes(function, live)
        if function in recorded:
            return recorded[function].entry.scopes
        return capability_scopes(function)

    def _confirm(function: str) -> dict[str, dict[str, bool]]:
        # Whether who asks is confirmed (DL-259); without a voice assistant nobody asks by voice.
        return confirm_view(trust, function) if voice and trust is not None else {}

    def _meta(function: str) -> dict[str, Any]:
        definition = capability_definition(function)
        return {
            "category": definition.category if definition else "devices",
            "room_vocabulary": bool(definition and definition.room_vocabulary),
            "behaveswell": bool(definition and definition.behaveswell),
            "derived": function not in CATALOG,
        }

    def _sources(function: str) -> list[str]:
        # The integrations providing it: live now, else as the last Refresh recorded them.
        if function in live:
            return list(live[function].sources)
        if function in recorded:
            return list(recorded[function].entry.sources)
        return []

    def _people(role_id: str) -> list[dict[str, Any]]:
        # Everyone in Home Assistant, by the role they hold: none saved is Guest (DL-237).
        return sorted(
            (
                {"person_id": pid, "name": name}
                for pid, name in names.items()
                if setups.get(pid, NO_SETUP).effective_role == role_id
            ),
            key=lambda p: (str(p["name"]).casefold(), p["person_id"]),
        )

    return {
        "available": True,
        "permissions_available": trust is not None,
        "guest_role": GUEST_ROLE,
        "roles": [
            {
                "role_id": role.role_id,
                "name": role.name,
                "seeded": role.seeded,
                "caretaker_eligible": role.caretaker_eligible,
                "people": _people(role.role_id),
            }
            for role in roles
        ],
        "catalog": {
            "refreshed_at": refreshed["at"] if refreshed is not None else None,
            # What a Refresh would change now (nothing is changed until one is chosen).
            "refresh_suggested": refreshed is None
            or bool(pending.new or pending.returned or pending.unavailable or pending.changed)
            # A capability here has no permission yet: a Refresh gives it its start (DL-251).
            or (trust is not None and bool(_starts(trust, live, set(live) - new))),
        },
        "functions": [
            {
                "function": function,
                **_meta(function),
                # What BehavesWell suggests, and the household's own choice if any (DL-247).
                "scopes": list(_scopes(function)),
                "place": placed.get(function) if function not in new else None,
                "new": function in new,
                # Set up while it belonged there, and kept: not used now (DL-272).
                "still_set_up_in": leftovers.get(function, []),
                "applies": _applies(function),
                "available": function in catalog,
                "confirm": _confirm(function),
                # On or off, and for how long; None for what has no level to learn (DL-300).
                "learning": _learning(learning.get(function)),
                # For its information popover (DL-240): what provides it now, and where the
                # household sets it up. Read from what Home Assistant reported, never assumed.
                "sources": _sources(function),
                **{
                    op: [
                        r
                        for r in (
                            starts[function][op]
                            if function in starts
                            else stored.get(function, FunctionPermission(function)).roles(op)
                        )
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
        # What belongs to the Home (DL-247), and its AI source (DL-243).
        "home": home,
        # The household's meters, chosen in Home Assistant and only read here (DL-252).
        "energy": energy_view(hass, entry.runtime_data.energy),
        "ai_source": ai_source,
        "asset_labels": asset_labels,
        # How quickly each reading harms an Asset (DL-331).
        "asset_care": care,
        # What an Asset can be (DL-329), and how many of each there are.
        "asset_types": [
            {
                "type": kind.type_id,
                "name": kind.name,
                "required": kind.type_id == OTHER,
                "assets": held_types[kind.type_id],
            }
            for kind in active_types(household)
        ],
        # Who gets what BehavesWell doesn't recognize (DL-286).
        "assist_fallback": fallback,
        # Who turns speech into text while BehavesWell compares the voice (DL-293).
        "speech_to_text": speech,
    }


def _learning(held: Learning | None) -> dict[str, Any] | None:
    return None if held is None else {"on": held.on, "minutes": held.minutes}


async def async_save_settings(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    *,
    adds: Mapping[str, str],
    renames: Mapping[str, str],
    retires: list[str],
    permissions: Mapping[str, Mapping[str, list[str]]],
    eligibility: Mapping[str, bool] | None = None,
    placed: Mapping[str, str | None] | None = None,
    confirms: Mapping[str, Mapping[str, bool | None]] | None = None,
    accept: list[str] | None = None,
    learning: Mapping[str, Mapping[str, Any]] | None = None,
    confirmed: str | None = None,
) -> None:
    """Save role and function permission changes (administrators only).

    ``adds`` maps the panel's key for each new role (``new:<n>``) to its name;
    ``permissions`` and ``eligibility`` (caretaker eligibility, DL-237) may name those
    keys. ``placed`` is where capabilities belong, None going back to what is suggested
    (DL-247), and ``confirms`` whether who asks is confirmed, likewise (DL-259).
    ``learning`` is learned behavior, by capability (DL-248).
    ``accept`` names new capabilities to take as suggested; one that is no longer new is left
    alone. Whatever new capability the save names also gets its starting permissions, except
    where the save chooses others (DL-272).
    Raises ``SettingsError``, or ``AccessReviewRequired`` when the save removes access
    somebody has now and ``confirmed`` does not name that review.
    """
    _require_admin(user)
    eligibility = dict(eligibility or {})
    placed = dict(placed or {})
    confirms = dict(confirms or {})
    if (
        not all(key.startswith(NEW_ROLE_KEY_PREFIX) for key in adds)
        or not all(is_capability(function) for function in {*permissions, *placed, *confirms})
        or any(is_behaveswell(function) for function in placed)
    ):
        raise SettingsError(ERR_INVALID)
    stores = entry.runtime_data.stores
    household = household_content(entry)
    if stores is None or household is None:
        raise SettingsError(ERR_UNAVAILABLE)
    trust = _trust(entry)
    live = live_capabilities(entry)
    try:
        registry = role_registry(household)
        assigned = _assigned(household)
        new = _new_capabilities(
            placements(household), function_permissions(trust) if trust is not None else {}, live
        )
    except ValueError as err:
        raise SettingsError(ERR_UNAVAILABLE) from err
    accepted = new & set(accept or ())
    placed |= {f: None for f in accepted if not is_behaveswell(f) and f not in placed}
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
    if trust is not None:
        for function, start in _starts(
            trust, live, new & {*placed, *permissions, *accepted}
        ).items():
            changes[function] = {**start, **changes.get(function, {})}
    eligible = {_role_id(ref): value for ref, value in eligibility.items()}
    retiring = list(dict.fromkeys(retires))
    allowed = {r.role_id for r in registry.values() if r.active and r.role_id not in retiring}
    allowed |= set(new_roles)
    at = datetime.now(UTC).isoformat()
    # Checked in full before anything is written: both changes on copies of the content.
    changed_household = _copy(household)
    try:
        apply_role_changes(
            changed_household,
            adds=new_roles,
            renames=renames,
            retires=retiring,
            assigned=assigned,
            actor=user.id,
            at=at,
            eligibility=eligible,
        )
    except RoleError as err:
        raise SettingsError(err.code) from err
    try:
        apply_learning(changed_household, changes=learning or {}, actor=user.id, at=at)
        apply_placements(changed_household, changes=placed, actor=user.id, at=at)
    except ValueError as err:
        raise SettingsError(ERR_INVALID) from err
    role_change = bool(new_roles or renames or retiring or eligible)
    if (changes or retiring or confirms) and trust is None:
        raise SettingsError(ERR_PERMISSIONS_NOT_SAVED)
    changed_trust = _copy(trust or {})

    def _permissions(content: dict[str, Any]) -> None:
        if changes or retiring:
            apply_function_permissions(
                content, changes=changes, roles=allowed, actor=user.id, at=at
            )
        if confirms:
            apply_confirms(content, changes=confirms, actor=user.id, at=at)

    if changes or retiring or confirms:
        try:
            _permissions(changed_trust)
        except (FunctionPermissionError, SecurityLevelError, ValueError) as err:
            raise SettingsError(ERR_INVALID) from err
    try:
        moves = find_moves(hass, entry, household, trust or {}, live, placed, person_names(hass))
        await async_require_confirmation(
            hass,
            entry,
            (household, trust or {}),
            (changed_household, changed_trust),
            confirmed,
            moves.review,
        )
    except ValueError as err:
        raise SettingsError(ERR_UNAVAILABLE) from err
    if changes or retiring or confirms:
        try:
            result = await stores.async_commit(STORE_TRUST, _permissions)
        except (FunctionPermissionError, SecurityLevelError, ValueError) as err:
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
                    eligibility=eligible,
                ),
                by=SavedBy(user.id, at),
            )
        except (PersonSetupError, RoleError) as err:
            raise SettingsError(ERR_ROLES_NOT_SAVED) from err
    if learning:
        try:
            await async_commit_household(
                hass,
                entry,
                lambda content: apply_learning(content, changes=learning, actor=user.id, at=at),
                by=SavedBy(user.id, at),
            )
        except (PersonSetupError, ValueError) as err:
            raise SettingsError(ERR_LEARNING_NOT_SAVED) from err
    if placed:

        def _place(content: dict[str, Any]) -> None:
            apply_placements(content, changes=placed, actor=user.id, at=at)
            remove_from_home(content, moves.home, actor=user.id, at=at)

        # What it was set up as elsewhere goes only once its new place is saved (DL-276): what
        # can't be removed then is unused, and its page offers Delete.
        home_gone = {
            r
            for group in home_resources(household).vocabulary
            if group.capability in moves.home
            for r in group.resources
        }
        places_gone = place_resources(hass, entry, moves.places)
        try:
            await async_commit_household(hass, entry, _place, by=SavedBy(user.id, at))
        except (PersonSetupError, ValueError) as err:
            raise SettingsError(ERR_PLACEMENTS_NOT_SAVED) from err
        try:
            if moves.places:
                await async_commit(
                    hass,
                    entry,
                    place_changes(hass, entry, moves.places),
                    by=SavedBy(user.id, at, ENDED_CAPABILITY_MOVED),
                )
            if moves.people or home_gone or places_gone:
                ended = await stores.async_commit(
                    STORE_TRUST,
                    lambda content: remove_from_trust(
                        content, moves, home=home_gone, places=places_gone, actor=user.id, at=at
                    ),
                )
                if not ended.verified:
                    raise SettingsError(ERR_MOVE_INCOMPLETE)
        except (CommissioningError, ValueError) as err:
            raise SettingsError(ERR_MOVE_INCOMPLETE) from err
    # A role that gains or loses AI Conversation gains or loses its agents (DL-243).
    await async_sync_agents(hass, entry, actor=user.id)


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
    if retiring and not truth_readable(entry):
        # Which Places use a posture cannot be read: nothing is retired (fail closed).
        raise SettingsError(ERR_UNAVAILABLE)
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
        await async_commit_household(hass, entry, _apply, by=SavedBy(user.id, at))
    except PostureError as err:
        raise SettingsError(err.code) from err
    except (PersonSetupError, ValueError) as err:
        raise SettingsError(ERR_POSTURES_NOT_SAVED) from err


async def async_save_asset_types(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    *,
    adds: Mapping[str, str],
    renames: Mapping[str, str],
    retires: list[str],
) -> None:
    """Save the changes of the home's asset types (administrators only; DL-329).

    A type that an Asset has is never removed. Raises ``SettingsError``.
    """
    _require_admin(user)
    if entry.runtime_data.stores is None or household_content(entry) is None:
        raise SettingsError(ERR_UNAVAILABLE)
    at = datetime.now(UTC).isoformat()

    def _apply(content: dict[str, Any]) -> None:
        apply_asset_types(
            content,
            adds=adds.values(),
            renames=renames,
            removes=retires,
            in_use={asset.type for asset in assets(content).values()},
        )

    try:
        await async_commit_household(hass, entry, _apply, by=SavedBy(user.id, at))
    except AssetTypeError as err:
        raise SettingsError(err.code) from err
    except (PersonSetupError, ValueError) as err:
        raise SettingsError(ERR_ASSET_TYPES_NOT_SAVED) from err


async def async_refresh_capabilities(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User
) -> dict[str, list[str]]:
    """Refresh Capabilities (administrators only; DL-237): reconcile the catalog's record.

    Reads Home Assistant's entity registry now, records what is new, returned, no longer
    available or changed, and returns those lists. What is new waits for an administrator to
    choose where it belongs (DL-272). A capability recorded before that with no saved permission
    is given its start, the Household role (DL-251), and those are returned as ``started``; a
    saved permission is never touched. The record is written first, so if the permissions cannot
    be saved nobody gains anything and refreshing again completes it. Raises ``SettingsError``.
    """
    _require_admin(user)
    result = await async_reconcile_catalog(hass, entry, actor=user.id)
    started = await _start_permissions(hass, entry, user, datetime.now(UTC).isoformat())
    return {
        "new": list(result.new),
        "returned": list(result.returned),
        "unavailable": list(result.unavailable),
        "changed": list(result.changed),
        "started": started,
    }


async def async_reconcile_catalog(
    hass: HomeAssistant, entry: HTBWConfigEntry, *, actor: str, only_changes: bool = False
) -> RefreshResult:
    """Bring the catalog's record up to date with Home Assistant (DL-237, DL-272).

    What is new is marked for review, unless the household already chose a place or a
    permission for it. ``only_changes`` writes nothing when nothing differs. Permits nobody
    anything. Raises ``SettingsError``.
    """
    household = household_content(entry)
    if entry.runtime_data.stores is None or household is None:
        raise SettingsError(ERR_UNAVAILABLE)
    entry.runtime_data.capabilities = build_live(hass)
    live = {c: e for c, e in live_capabilities(entry).items() if not is_behaveswell(c)}
    at = datetime.now(UTC).isoformat()

    def _reconcile(content: dict[str, Any], decided: set[str]) -> RefreshResult:
        result = apply_refresh(content, live=live, actor=actor, at=at)
        mark_new(content, set(result.new) - decided, actor=actor, at=at)
        return result

    try:
        trust = _trust(entry)
        decided = set(function_permissions(trust)) if trust is not None else set()
        found = _reconcile(_copy(household), decided)
    except ValueError as err:
        raise SettingsError(ERR_UNAVAILABLE) from err
    if only_changes and not (found.new or found.returned or found.unavailable or found.changed):
        return found
    try:
        result: RefreshResult = await async_commit_household(
            hass, entry, lambda content: _reconcile(content, decided)
        )
    except (PersonSetupError, ValueError) as err:
        raise SettingsError(ERR_CATALOG_NOT_SAVED) from err
    return result


def new_capability_count(entry: HTBWConfigEntry) -> int:
    """How many capabilities wait for an administrator's review; 0 when it can't be read."""
    household, trust = household_content(entry), _trust(entry)
    if household is None or trust is None:
        return 0
    try:
        return len(
            _new_capabilities(
                placements(household), function_permissions(trust), live_capabilities(entry)
            )
        )
    except ValueError:
        return 0


def _new_capabilities(
    placed: Mapping[str, str],
    stored: Mapping[str, FunctionPermission],
    live: Mapping[str, CatalogEntry],
) -> set[str]:
    """What nobody has reviewed yet (DL-272).

    BehavesWell's own capabilities have no place to choose, so one is new until a permission
    is saved for it.
    """
    return {c for c, place in placed.items() if place == PLACE_NEW} | {
        c for c in live if is_behaveswell(c) and c not in stored
    }


def _starts(
    trust: Mapping[str, Any], live: Mapping[str, CatalogEntry], functions: set[str]
) -> dict[str, dict[str, list[str]]]:
    """The starting permissions of these capabilities; none while a restore is reviewed."""
    if under_review(trust):
        return {}
    return starting_permissions(
        trust, {c: ops for c, ops in _operations(live).items() if c in functions}
    )


def _only_elsewhere(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    home: Mapping[str, Any],
    placed: Mapping[str, str],
    trust: Mapping[str, Any] | None,
) -> dict[str, list[str]]:
    """What the Home can't be offered because every source is some Person's own (DL-276).

    By capability, whose; for the administrator's own page, which may see every Person's.
    """
    if trust is None:
        return {}
    names = person_names(hass)
    owners = {c.resource: names.get(c.person_id, "") for c in connections(trust) if c.active}
    return {
        capability: sorted({owners[r] for r in ids} - {""}, key=str.casefold)
        for capability, ids in owner_offers(hass, placed).items()
        if ids and capability not in home["capability_ids"] and set(ids) <= set(owners)
    }


def _leftovers(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    placed: Mapping[str, str],
    home: Mapping[str, Any],
    vocabulary: Sequence[NamedResources],
    trust: Mapping[str, Any] | None,
    names: Mapping[str, str],
) -> dict[str, list[dict[str, str]]]:
    """Where a capability is still set up although it no longer belongs there (DL-272).

    Kept, never used and shown on none of those pages, so its card says where it is.
    """
    found: dict[str, list[dict[str, str]]] = {
        capability: [{"kind": "place", "name": name} for name in places]
        for capability, places in places_holding(hass, entry, placed).items()
    }
    belongs = set(home.get("capability_ids", []))
    for capability in dict.fromkeys(g.capability for g in vocabulary):
        if capability not in belongs:
            found.setdefault(capability, []).append({"kind": "home", "name": ""})
    people: dict[str, set[str]] = {}
    for connection in connections(trust) if trust is not None else ():
        if connection.active and placed.get(connection.capability, SCOPE_PERSON) != SCOPE_PERSON:
            people.setdefault(connection.capability, set()).add(connection.person_id)
    for capability, held in people.items():
        found.setdefault(capability, []).extend(
            {"kind": "person", "name": name}
            for name in sorted((names[p] for p in held if p in names), key=str.casefold)
        )
    return found


def _operations(live: Mapping[str, CatalogEntry]) -> dict[str, frozenset[str]]:
    return {capability: entry.operations() for capability, entry in live.items()}


async def _start_permissions(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, at: str
) -> list[str]:
    """Save where each capability with no saved permission starts (DL-251); returns them."""
    stores = entry.runtime_data.stores
    trust = _trust(entry)
    # While a restore is being reviewed, nothing starts with a permission (DL-251).
    if stores is None or trust is None or under_review(trust):
        return []
    live = live_capabilities(entry)
    try:
        new = _new_capabilities(
            placements(household_content(entry) or {}), function_permissions(trust), live
        )
    except ValueError as err:
        raise SettingsError(ERR_START_NOT_SAVED) from err
    available = {c: ops for c, ops in _operations(live).items() if c not in new}
    roles = [r.role_id for r in active_roles(household_content(entry) or {})]
    started: list[str] = []

    def _start(content: dict[str, Any]) -> None:
        # Read again inside the write: a choice saved since is never replaced.
        changes = starting_permissions(content, available)
        started[:] = list(changes)
        apply_function_permissions(content, changes=changes, roles=roles, actor=user.id, at=at)

    try:
        if not starting_permissions(trust, available):
            return []
        result = await stores.async_commit(STORE_TRUST, _start)
    except (FunctionPermissionError, ValueError) as err:
        raise SettingsError(ERR_START_NOT_SAVED) from err
    if not result.verified:
        raise SettingsError(ERR_START_NOT_SAVED)
    # The Household role may now use AI Conversation, so its People gain agents (DL-243).
    await async_sync_agents(hass, entry, actor=user.id)
    return started


def _copy(content: Mapping[str, Any]) -> dict[str, Any]:
    return copy.deepcopy(dict(content))


def _assigned(content: Mapping[str, Any]) -> set[str]:
    """Every role a Person holds now."""
    return {s.household_role for s in people_setup(content).values() if s.household_role}
