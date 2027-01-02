"""Entire Home > Setup: household roles, function-first permissions and the Guest role (DL-235).

The household defines its roles in Entire Home > Setup (seeded with the governed Household and
Guest roles), assigns one to each Person in Person Setup, and chooses, function by
function, which roles may view and control it. Functions are the capabilities
of the one capability catalog (DL-237), recorded by an administrator's Refresh
Capabilities. Permissions live in ``htbw.trust`` and roles in ``htbw.household``; nothing
is inherited, a function starts with the Household role only (DL-251), and a Person with no
role holds the Guest role while staying that Person (DL-237). Verifies BW-REQ-2115 and the
DL-235 and DL-237 obligations listed in the test-requirement map. Synthetic data only.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import CLIENT_ID, MockConfigEntry, MockUser
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.function_permissions import (
    FUNCTIONS,
    FunctionOutcome,
    FunctionPermissionError,
    apply_function_permissions,
    evaluate_function,
    function_permissions,
)
from custom_components.htbw.household_roles import (
    RoleError,
    active_roles,
    apply_role_changes,
    role_registry,
)
from custom_components.htbw.person_setup import PersonSetupError, apply_setup, validate_content
from custom_components.htbw.websocket import (
    COMMAND_PEOPLE_GET,
    COMMAND_SETTINGS_CAPABILITIES_REFRESH,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
    COMMAND_SETUP_UPDATE,
)

from .test_contract_d import DELETE_URL, FakeApp
from .test_person_setup import OTHER, SELF, _household, _ws
from .test_voice_identity import URL, _branch

AT = "2026-01-01T00:00:00+00:00"
ACTOR = "synthetic-admin"
RESIDENT = "role~synthetic_resident"
BOTH = frozenset({"view", "control"})
CATALOG = {"lighting": BOTH, "lock": BOTH}


# The records themselves (pure) ------------------------------------------------------------
def _roles(content: dict[str, Any], **changes: Any) -> None:
    apply_role_changes(
        content,
        adds=changes.get("adds", {}),
        renames=changes.get("renames", {}),
        retires=changes.get("retires", []),
        assigned=changes.get("assigned", set()),
        actor=ACTOR,
        at=AT,
    )


def _permit(trust: dict[str, Any], roles: set[str], **functions: dict[str, list[str]]) -> None:
    apply_function_permissions(trust, changes=functions, roles=roles, actor=ACTOR, at=AT)


def _decide(
    household: dict[str, Any] | None,
    trust: dict[str, Any] | None,
    person: str | None,
    function: str = "lighting",
    operation: str = "control",
    catalog: dict[str, frozenset[str]] | None = None,
) -> Any:
    return evaluate_function(
        household,
        trust,
        CATALOG if catalog is None else catalog,
        resolved_person_id=person,
        function=function,
        operation=operation,
    )


def test_the_registry_is_seeded_with_the_governed_roles_only() -> None:
    """Household (DL-231) and Guest (DL-228, DL-235); nothing invented, nothing stored yet."""
    roles = active_roles({})
    assert [(r.role_id, r.name, r.seeded) for r in roles] == [
        ("household", None, True),
        ("guest", None, True),
    ]


def test_roles_are_added_renamed_and_retired_by_stable_identifier() -> None:
    """A, B, C: identifiers never change; names are unique; retirement is governed."""
    content: dict[str, Any] = {}
    _roles(content, adds={RESIDENT: "  Resident  "})
    registry = role_registry(content)
    assert registry[RESIDENT].name == "Resident" and registry[RESIDENT].active
    assert content["roles"][RESIDENT]["created"] == {"at": AT, "actor": ACTOR}
    # A Person holds it by identifier; renaming it keeps the assignment.
    apply_setup(content, person_id=SELF, changes={"household_role": RESIDENT}, actor=ACTOR, at=AT)
    _roles(content, renames={RESIDENT: "Family", "household": "Home"})
    registry = role_registry(content)
    assert (registry[RESIDENT].name, registry["household"].name) == ("Family", "Home")
    assert content["people"][SELF]["household_role"] == RESIDENT
    # Names stay unique, ignoring case; a seeded role's default name counts too.
    for adds in ({"role~x": "family"}, {"role~x": "GUEST"}, {"role~x": " "}):
        with pytest.raises(RoleError):
            _roles(content, adds=adds)
    # A role a Person holds is not retired; the seeded roles never are.
    with pytest.raises(RoleError, match="role_in_use"):
        _roles(content, retires=[RESIDENT], assigned={RESIDENT})
    for seeded in ("household", "guest"):
        with pytest.raises(RoleError, match="role_required"):
            _roles(content, retires=[seeded])
    # Once nobody holds it, it is retired with its evidence kept, and never assigned again.
    apply_setup(
        content, person_id=SELF, changes={"household_role": "household"}, actor=ACTOR, at=AT
    )
    _roles(content, retires=[RESIDENT])
    retired = role_registry(content)[RESIDENT]
    assert not retired.active
    assert content["roles"][RESIDENT]["retired"] == {"at": AT, "actor": ACTOR}
    assert RESIDENT not in [r.role_id for r in active_roles(content)]
    with pytest.raises(PersonSetupError, match="invalid_setup"):
        apply_setup(
            content, person_id=OTHER, changes={"household_role": RESIDENT}, actor=ACTOR, at=AT
        )
    # A retired role's name can be used again.
    _roles(content, adds={"role~y": "Family"})


def test_the_registry_is_read_whole_or_not_at_all() -> None:
    for broken in (
        {"roles": {"owner": {}}},
        {"roles": {"role~x": {"name": None, "status": "active"}}},
        {
            "roles": {
                "guest": {
                    "name": None,
                    "status": "retired",
                    "created": None,
                    "changed": None,
                    "retired": {"at": AT, "actor": ACTOR},
                }
            }
        },
        {"people": {SELF: {"household_role": "role~unknown"}}},
    ):
        with pytest.raises(ValueError):
            validate_content(broken)


def test_each_function_names_many_roles_and_operations_are_never_collapsed() -> None:
    """D, E: one function, many roles; View and Control are separate (DL-36)."""
    household: dict[str, Any] = {}
    _roles(household, adds={RESIDENT: "Resident"})
    apply_setup(
        household, person_id=SELF, changes={"household_role": "household"}, actor=ACTOR, at=AT
    )
    apply_setup(
        household, person_id=OTHER, changes={"household_role": RESIDENT}, actor=ACTOR, at=AT
    )
    trust: dict[str, Any] = {}
    roles = {"household", "guest", RESIDENT}
    _permit(trust, roles, lighting={"view": ["household", RESIDENT], "control": ["household"]})
    stored = function_permissions(trust)["lighting"]
    assert (stored.view, stored.control) == (("household", RESIDENT), ("household",))
    assert _decide(household, trust, SELF).outcome is FunctionOutcome.ROLE_PERMITS
    assert _decide(household, trust, OTHER, operation="view").outcome is (
        FunctionOutcome.ROLE_PERMITS
    )
    assert _decide(household, trust, OTHER).outcome is FunctionOutcome.NOT_PERMITTED
    # Each change keeps who made it, and the history.
    _permit(trust, roles, lighting={"control": ["household", RESIDENT]})
    assert [h["control"] for h in trust["function_permissions"]["lighting"]["history"]] == [
        ["household"],
        ["household", RESIDENT],
    ]
    # An unknown function, operation or role is refused.
    for changes in (
        {"Toaster Oven": {"view": ["household"]}},  # not a capability identifier (DL-242)
        {"lighting": {"delete": ["household"]}},
        {"lighting": {"view": ["role~unknown"]}},
    ):
        with pytest.raises(FunctionPermissionError):
            apply_function_permissions(trust, changes=changes, roles=roles, actor=ACTOR, at=AT)
    # The functions are the catalog's capabilities, by the identifiers Room Vocabulary uses;
    # one with nothing to view or operate (Interface) is not a function.
    assert {"lighting", "camera", "temperature", "room_posture"} <= set(FUNCTIONS)
    assert "light" not in FUNCTIONS and "interface" not in FUNCTIONS


def test_new_and_unavailable_functions_permit_nobody() -> None:
    """F, G: default deny; an unavailable function keeps its roles and permits nothing."""
    household: dict[str, Any] = {}
    apply_setup(
        household, person_id=SELF, changes={"household_role": "household"}, actor=ACTOR, at=AT
    )
    trust: dict[str, Any] = {}
    # A function nobody configured: nobody, the Guest role included.
    assert _decide(household, trust, SELF, "lock").outcome is FunctionOutcome.NOT_PERMITTED
    assert _decide(household, trust, None, "lock").outcome is FunctionOutcome.NOT_PERMITTED
    _permit(trust, {"household", "guest"}, lock={"control": ["household"]})
    assert _decide(household, trust, SELF, "lock").outcome is FunctionOutcome.ROLE_PERMITS
    # Home Assistant no longer has a lock: kept, shown unavailable, permits nothing.
    gone = _decide(household, trust, SELF, "lock", catalog={"lighting": BOTH})
    assert gone.outcome is FunctionOutcome.FUNCTION_UNAVAILABLE
    assert function_permissions(trust)["lock"].control == ("household",)
    # It is back: the stored choice applies again, checked again.
    assert _decide(household, trust, SELF, "lock").outcome is FunctionOutcome.ROLE_PERMITS


def test_a_role_change_and_a_retired_role_take_effect_at_once() -> None:
    """H: evaluation reads the role now; nothing is kept from the role before."""
    household: dict[str, Any] = {}
    _roles(household, adds={RESIDENT: "Resident"})
    apply_setup(household, person_id=SELF, changes={"household_role": RESIDENT}, actor=ACTOR, at=AT)
    trust: dict[str, Any] = {}
    _permit(trust, {"household", "guest", RESIDENT}, lighting={"control": [RESIDENT]})
    assert _decide(household, trust, SELF).outcome is FunctionOutcome.ROLE_PERMITS
    apply_setup(
        household, person_id=SELF, changes={"household_role": "household"}, actor=ACTOR, at=AT
    )
    assert _decide(household, trust, SELF).outcome is FunctionOutcome.NOT_PERMITTED
    # A Person without a role holds the Guest role (DL-237), and is still that Person.
    apply_setup(household, person_id=SELF, changes={"household_role": None}, actor=ACTOR, at=AT)
    assert _decide(household, trust, SELF).outcome is FunctionOutcome.NOT_PERMITTED
    _permit(trust, {"household", "guest", RESIDENT}, lighting={"control": ["guest"]})
    decision = _decide(household, trust, SELF)
    assert decision.outcome is FunctionOutcome.ROLE_PERMITS
    assert (decision.profile, decision.person_id, decision.role_id) == ("person", SELF, "guest")
    # A retired role permits nothing wherever it is still stored; a write drops it.
    _roles(household, retires=[RESIDENT])
    _permit(trust, {"household", "guest"}, lock={"view": ["household"]})
    assert function_permissions(trust)["lighting"].control == ("guest",)


def test_the_guest_role_is_used_only_without_a_resolved_person() -> None:
    """I, J: Guest is a profile, never a Person; it never overrides a Person's denial."""
    household: dict[str, Any] = {}
    apply_setup(
        household, person_id=SELF, changes={"household_role": "household"}, actor=ACTOR, at=AT
    )
    trust: dict[str, Any] = {}
    _permit(trust, {"household", "guest"}, lighting={"control": ["guest"]})
    guest = _decide(household, trust, None)
    assert guest.outcome is FunctionOutcome.ROLE_PERMITS
    assert (guest.profile, guest.person_id, guest.role_id) == ("guest", None, "guest")
    # A resolved Person whose role is not permitted is denied, though Guest would be.
    resolved = _decide(household, trust, SELF)
    assert resolved.outcome is FunctionOutcome.NOT_PERMITTED and resolved.person_id == SELF
    # Guest gains nothing from Household: no inheritance.
    _permit(trust, {"household", "guest"}, lock={"control": ["household"]})
    assert _decide(household, trust, None, "lock").outcome is FunctionOutcome.NOT_PERMITTED
    # Unreadable configuration permits nothing (fail closed).
    assert _decide(None, trust, None).outcome is FunctionOutcome.CONFIGURATION_UNAVAILABLE
    assert _decide(household, None, None).outcome is FunctionOutcome.CONFIGURATION_UNAVAILABLE
    assert _decide(household, {"function_permissions": {"lighting": {}}}, None).outcome is (
        FunctionOutcome.CONFIGURATION_UNAVAILABLE
    )


# Through the panel ------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def app(aioclient_mock: AiohttpClientMocker, tmp_path: Path) -> FakeApp:
    """The Voice Evidence App, answered locally (no network)."""
    fake = FakeApp(people=[], branch=_branch(tmp_path))
    aioclient_mock.get(URL, side_effect=fake.status)
    aioclient_mock.post(DELETE_URL, side_effect=fake.delete)
    return fake


async def _member(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> Any:
    """A non-administrator household user."""
    user = MockUser(name="member").add_to_hass(hass)
    refresh = await hass.auth.async_create_refresh_token(user, CLIENT_ID)
    return await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))


def _contents(entry: MockConfigEntry) -> tuple[dict[str, Any], dict[str, Any]]:
    stores = entry.runtime_data.stores.stores
    return (
        stores[STORE_HOUSEHOLD].document["content"],
        stores[STORE_TRUST].document["content"],
    )


def _fail_writes(entry: MockConfigEntry, key: str, monkeypatch: pytest.MonkeyPatch) -> None:
    store = entry.runtime_data.stores.stores[key]

    async def _unverified(document: Any) -> bool:
        return False

    monkeypatch.setattr(store, "_async_write_verified", _unverified)


async def _save(client: Any, **payload: Any) -> dict[str, Any]:
    return await _ws(client, {"type": COMMAND_SETTINGS_ROLES_SAVE, **payload})


async def test_core_settings_manages_roles_and_function_permissions(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """A to E, K, L, T through the panel, with the catalog from Home Assistant."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    registry = er.async_get(hass)
    registry.async_get_or_create("light", "synthetic", "overhead")
    disabled = registry.async_get_or_create("lock", "synthetic", "front")
    registry.async_update_entity(disabled.entity_id, disabled_by=er.RegistryEntryDisabler.USER)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    household, _ = _contents(entry)
    places_before = {k: copy.deepcopy(v) for k, v in household.items() if k != "roles"}

    view = (await _ws(client, {"type": COMMAND_SETTINGS_ROLES_GET}))["result"]
    assert [r["role_id"] for r in view["roles"]] == ["household", "guest"]
    assert view["guest_role"] == "guest"
    # Nothing of Home Assistant's is recorded until an administrator refreshes, and a refresh is
    # suggested. Assets are BehavesWell's own and always there (DL-322).
    assert [f["function"] for f in view["functions"]] == ["assets"]
    assert view["catalog"] == {"refreshed_at": None, "refresh_suggested": True}
    refreshed = await _ws(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    assert refreshed["result"]["refresh"] == {
        "new": ["lighting"],
        "returned": [],
        "unavailable": [],
        "changed": [],
        "started": [],
    }
    view = refreshed["result"]
    # Only capabilities Home Assistant has, with an enabled entity. It is new: what it would
    # start with is shown, and nothing is in effect until it is reviewed (DL-272).
    assert [f for f in view["functions"] if f["function"] != "assets"] == [
        {
            "function": "lighting",
            "category": "devices",
            "applies": {"view": True, "control": True},
            "available": True,
            "sources": ["synthetic"],
            "confirm": {},
            "learning": {"on": True, "minutes": 2},
            "room_vocabulary": True,
            "behaveswell": False,
            "derived": False,
            "scopes": ["place"],
            "place": None,
            "new": True,
            "still_set_up_in": [],
            "providers": ["synthetic"],
            "view": ["household"],
            "control": ["household"],
        }
    ]
    assert view["catalog"]["refresh_suggested"] is False

    saved = await _save(
        client,
        placements={"lighting": None},
        adds={"new:1": "Resident"},
        renames={"household": "Family"},
        permissions={"lighting": {"view": ["household", "new:1", "guest"], "control": ["new:1"]}},
    )
    assert saved["success"], saved
    roles = {r["name"] or r["role_id"]: r for r in saved["result"]["roles"]}
    resident = roles["Resident"]["role_id"]
    assert resident.startswith("role~") and roles["Family"]["role_id"] == "household"
    (lighting,) = (f for f in saved["result"]["functions"] if f["function"] == "lighting")
    assert lighting["view"] == ["household", resident, "guest"] and lighting["control"] == [
        resident
    ]

    # Person Setup offers the household's roles; assigning one shows where it is used.
    person = (await _ws(client, {"type": COMMAND_PEOPLE_GET, "person_id": OTHER}))["result"]
    assert [r["role_id"] for r in person["care"]["roles"]] == ["household", "guest", resident]
    await _ws(
        client, {"type": COMMAND_SETUP_UPDATE, "person_id": OTHER, "household_role": resident}
    )
    view = (await _ws(client, {"type": COMMAND_SETTINGS_ROLES_GET}))["result"]
    assert [
        p["person_id"] for p in next(r for r in view["roles"] if r["role_id"] == resident)["people"]
    ] == [OTHER]
    refused = await _save(client, retires=[resident])
    assert refused["error"]["code"] == "role_in_use"
    assert (await _save(client, retires=["guest"]))["error"]["code"] == "role_required"
    assert (await _save(client, adds={"new:1": "family"}))["error"]["code"] == "role_name_taken"
    assert (await _save(client, permissions={"lighting": {"view": ["role~x"]}}))["error"][
        "code"
    ] == "invalid_settings"

    # Room configuration and vocabulary are never touched by Entire Home > Setup.
    household, _ = _contents(entry)
    assert {k: v for k, v in household.items() if k in places_before and k != "people"} == {
        k: v for k, v in places_before.items() if k != "people"
    }

    # A capability Home Assistant gains later is new once recorded, and shows the start it
    # would have: the Household role alone (DL-251, DL-272).
    registry.async_get_or_create("media_player", "synthetic", "music")
    await hass.async_block_till_done()
    view = (await _ws(client, {"type": COMMAND_SETTINGS_ROLES_GET}))["result"]
    assert "media" not in {f["function"] for f in view["functions"]}
    assert view["catalog"]["refresh_suggested"] is True
    view = (await _ws(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH}))["result"]
    assert view["refresh"]["new"] == ["media"]
    music = next(f for f in view["functions"] if f["function"] == "media")
    assert (music["available"], music["view"], music["control"]) == (
        True,
        ["household"],
        ["household"],
    )
    assert music["new"] is True and view["refresh"]["started"] == []
    # One Home Assistant no longer has keeps its roles and is unavailable at once, before
    # any Refresh; a Refresh records it as unavailable.
    registry.async_remove("light.synthetic_overhead")
    await hass.async_block_till_done()
    view = (await _ws(client, {"type": COMMAND_SETTINGS_ROLES_GET}))["result"]
    lighting = next(f for f in view["functions"] if f["function"] == "lighting")
    assert lighting["available"] is False and lighting["control"] == [resident]
    view = (await _ws(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH}))["result"]
    assert view["refresh"]["unavailable"] == ["lighting"]
    lighting = next(f for f in view["functions"] if f["function"] == "lighting")
    assert lighting["available"] is False and lighting["control"] == [resident]


async def test_only_an_administrator_reads_or_changes_core_settings(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """Q: Home Assistant's native administrator boundary, enforced by the server."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    member = await _member(hass, hass_ws_client)
    for message in (
        {"type": COMMAND_SETTINGS_ROLES_GET},
        {"type": COMMAND_SETTINGS_ROLES_SAVE, "adds": {"new:1": "Resident"}},
    ):
        response = await _ws(member, message)
        assert response["error"]["code"] == "unauthorized"
    household, trust = _contents(entry)
    assert "roles" not in household and "function_permissions" not in trust


async def test_a_save_that_stops_half_way_leaves_no_unintended_permission(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """S: permissions first, then roles; each failure is reported and fails closed."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    er.async_get(hass).async_get_or_create("light", "synthetic", "overhead")
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    payload = {"adds": {"new:1": "Resident"}, "permissions": {"lighting": {"control": ["new:1"]}}}

    # The permissions cannot be saved: nothing changes at all.
    _fail_writes(entry, STORE_TRUST, monkeypatch)
    response = await _save(client, **payload)
    assert response["error"]["code"] == "permissions_not_saved"
    household, trust = _contents(entry)
    assert "roles" not in household and "function_permissions" not in trust
    monkeypatch.undo()

    # The roles cannot be saved after the permissions were: reported as incomplete, and
    # the new role's permission names a role that does not exist, so it permits nothing.
    _fail_writes(entry, STORE_HOUSEHOLD, monkeypatch)
    response = await _save(client, **payload)
    assert response["error"]["code"] == "roles_not_saved"
    household, trust = _contents(entry)
    assert "roles" not in household
    (dangling,) = function_permissions(trust)["lighting"].control
    assert dangling.startswith("role~")
    decision = evaluate_function(
        household,
        trust,
        CATALOG,
        resolved_person_id=None,
        function="lighting",
        operation="control",
    )
    assert decision.outcome is FunctionOutcome.NOT_PERMITTED
    monkeypatch.undo()
    # Saving again completes it; the dangling identifier is dropped.
    response = await _save(client, **payload)
    assert response["success"], response
    (lighting,) = (f for f in response["result"]["functions"] if f["function"] == "lighting")
    _, trust = _contents(entry)
    assert function_permissions(trust)["lighting"].control == tuple(lighting["control"])
    assert dangling not in lighting["control"]
