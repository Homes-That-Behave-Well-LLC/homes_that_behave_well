"""New capabilities, their review, and where their permissions start (DL-251, DL-272).

What Home Assistant gains is recorded by itself and marked new: offered nowhere, permitting
nothing. An administrator chooses where it belongs or accepts what is suggested, and only then
does it start: the Household role may view and control it, except that locks, alarm control
panels and door access start with view only (DL-256). No other role gains anything, and a
saved choice is never replaced. Synthetic data only.
"""

from __future__ import annotations

import copy
from datetime import timedelta
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.htbw import role_settings
from custom_components.htbw.capability_review import SETTLE_SECONDS
from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.function_permissions import (
    FunctionOutcome,
    apply_function_permissions,
    evaluate_function,
    function_permissions,
    starting_permissions,
)
from custom_components.htbw.subjects import household_placements, room_capabilities
from custom_components.htbw.websocket import (
    COMMAND_APP_INFO,
    COMMAND_SETTINGS_CAPABILITIES_REFRESH,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
)

from .access_review import confirming
from .conftest import den as den_record
from .test_conversation_agents import _call, _ok, ai  # noqa: F401
from .test_household_roles import _fail_writes
from .test_person_reset import _content, client  # noqa: F401

AT = "2026-01-01T00:00:00+00:00"
BOTH = ("view", "control")


def _add(hass: HomeAssistant, *domains: str) -> None:
    for domain in domains:
        er.async_get(hass).async_get_or_create(domain, "synthetic", f"{domain}-1")


def _saved(entry: MockConfigEntry) -> dict[str, tuple[tuple[str, ...], tuple[str, ...]]]:
    held = function_permissions(_content(entry, STORE_TRUST))
    # The client fixture's own AI permission is not what these tests are about.
    return {f: (p.view, p.control) for f, p in held.items() if f != "ai_conversation"}


def test_household_starts_with_everything_but_control_of_locks_and_alarms() -> None:
    """Only what a capability supports is given, and only to the Household role."""
    available = {
        "lighting": BOTH,
        "temperature": ("view",),
        "lock": BOTH,
        "alarm_control_panel": BOTH,
        "door_access": BOTH,
        "covers": BOTH,
        "nothing": (),
    }
    assert starting_permissions({}, available) == {
        "alarm_control_panel": {"view": ["household"], "control": []},
        "covers": {"view": ["household"], "control": ["household"]},
        "door_access": {"view": ["household"], "control": []},
        "lighting": {"view": ["household"], "control": ["household"]},
        "lock": {"view": ["household"], "control": []},
        "temperature": {"view": ["household"], "control": []},
    }


def test_a_saved_choice_is_never_replaced_an_empty_one_included() -> None:
    """Turned off by the household stays off, whatever is refreshed later."""
    trust: dict[str, Any] = {}
    for chosen in (["household"], []):
        apply_function_permissions(
            trust,
            changes={"lighting": {"view": chosen, "control": []}},
            roles={"household"},
            actor="synthetic-admin",
            at=AT,
        )
    assert function_permissions(trust)["lighting"].view == ()
    assert starting_permissions(trust, {"lighting": BOTH}) == {}


def _view_of(view: dict[str, Any], function: str) -> dict[str, Any]:
    found: dict[str, Any] = next(f for f in view["functions"] if f["function"] == function)
    return found


def _outcome(entry: MockConfigEntry, function: str, operation: str) -> FunctionOutcome:
    """What the Household role, held by nobody else here, may do."""
    household = copy.deepcopy(_content(entry, STORE_HOUSEHOLD))
    household.setdefault("people", {})
    trust = _content(entry, STORE_TRUST)
    return evaluate_function(
        household,
        trust,
        {function: BOTH},
        resolved_person_id=None,
        function=function,
        operation=operation,
    ).outcome


async def test_what_is_new_waits_for_a_review_and_is_used_nowhere(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """Verifies BW-REQ-2497, BW-REQ-2501: shown with its start, permitting nothing, until chosen."""
    _add(hass, "light", "lock", "fan")
    first = await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    assert first["refresh"]["new"] == ["fan", "lighting", "lock"]
    assert first["refresh"]["started"] == [] and _saved(setup_integration) == {}
    assert first["catalog"]["refresh_suggested"] is False
    lock = _view_of(first, "lock")
    assert lock["new"] is True and lock["place"] is None
    assert (lock["view"], lock["control"]) == (["household"], [])
    assert _outcome(setup_integration, "lock", "view") is FunctionOutcome.FUNCTION_NEW
    assert "fan" not in room_capabilities(hass, household_placements(setup_integration))[0]
    assert (await _ok(client, {"type": COMMAND_APP_INFO}))["new_capabilities"] == 4, "and Assets"

    # Nobody chooses "new"; choosing who may use it alone leaves it new.
    wrong = {"type": COMMAND_SETTINGS_ROLES_SAVE, "placements": {"lock": "new"}}
    assert not (await _call(client, wrong))["success"]
    only = {"lighting": {"view": ["guest"], "control": ["household"]}}
    view = await _ok(client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": only})
    assert _view_of(view, "lighting")["new"] is True
    assert _outcome(setup_integration, "lighting", "view") is FunctionOutcome.FUNCTION_NEW

    # A place chosen: it starts, with the choices the administrator made.
    chosen = {
        "type": COMMAND_SETTINGS_ROLES_SAVE,
        "placements": {"lighting": None, "lock": "home", "fan": "ignore"},
        # BehavesWell's own belongs where it is; it starts when it is accepted.
        "accept": ["assets"],
        "permissions": {"lock": {"view": ["household", "guest"]}},
    }
    view = await _ok(client, chosen)
    assert not any(f["new"] for f in view["functions"])
    assert _view_of(view, "lock")["place"] == "home"
    assert _saved(setup_integration) == {
        "assets": (("household",), ("household",)),
        "fan": (("household",), ("household",)),
        "lighting": (("guest", "household"), ("household",)),
        "lock": (("household", "guest"), ()),
    }
    assert _outcome(setup_integration, "lighting", "view") is FunctionOutcome.ROLE_PERMITS
    assert _outcome(setup_integration, "fan", "view") is FunctionOutcome.FUNCTION_IGNORED
    record = _content(setup_integration, STORE_TRUST)["function_permissions"]["fan"]
    assert record["changed"]["actor"] and len(record["history"]) == 1
    assert (await _ok(client, {"type": COMMAND_APP_INFO}))["new_capabilities"] == 0


async def test_accepting_takes_exactly_what_was_seen_as_suggested(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """Verifies BW-REQ-2498: what appeared since stays new; what was chosen stays as it is."""
    _add(hass, "light", "lock", "fan")
    await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    ignore = {"type": COMMAND_SETTINGS_ROLES_SAVE, "placements": {"fan": "ignore"}}
    await _ok(client, ignore)
    accept = {"type": COMMAND_SETTINGS_ROLES_SAVE, "accept": ["lighting", "fan"]}
    view = await _ok(client, accept)
    assert _view_of(view, "lighting")["new"] is False
    assert _view_of(view, "lighting")["place"] is None, "as suggested"
    assert _view_of(view, "lock")["new"] is True
    assert _view_of(view, "fan")["place"] == "ignore"
    assert _saved(setup_integration)["lighting"] == (("household",), ("household",))
    assert "lock" not in _saved(setup_integration)

    # A later Refresh changes no choice.
    await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    again = await _ok(client, {"type": COMMAND_SETTINGS_ROLES_GET})
    assert [f["function"] for f in again["functions"] if f["new"]] == ["assets", "lock"]


async def test_home_assistants_changes_are_recorded_without_anyone_asking(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verifies BW-REQ-2496: found after it settles, marked new, and granted to nobody."""

    async def _settle() -> None:
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=SETTLE_SECONDS + 1))
        await hass.async_block_till_done()

    async def _names() -> dict[str, bool]:
        view = await _ok(client, {"type": COMMAND_SETTINGS_ROLES_GET})
        return {f["function"]: f["new"] for f in view["functions"]}

    await _settle()
    _add(hass, "light")
    await hass.async_block_till_done()
    assert "lighting" not in await _names(), "not before it settles"
    with monkeypatch.context() as patch:
        _fail_writes(setup_integration, STORE_HOUSEHOLD, patch)
        await _settle()
        assert "lighting" not in await _names()
    _add(hass, "fan")
    await hass.async_block_till_done()
    await _settle()
    own = {"ai_conversation", "assets"}
    assert {f: n for f, n in (await _names()).items() if f not in own} == {
        "fan": True,
        "lighting": True,
    }
    assert _saved(setup_integration) == {}
    chosen = _content(setup_integration, STORE_HOUSEHOLD)["capability_placement"]
    assert chosen["fan"]["changed"]["actor"] == "behaveswell"

    # Nothing differs: nothing is written.
    before = copy.deepcopy(_content(setup_integration, STORE_HOUSEHOLD)["capability_catalog"])
    hass.bus.async_fire("component_loaded", {"component": "synthetic"})
    await hass.async_block_till_done()
    await _settle()
    assert _content(setup_integration, STORE_HOUSEHOLD)["capability_catalog"] == before


async def test_nobody_gains_anything_when_the_start_cannot_be_saved(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The failure is reported, it stays new, and accepting again finishes it."""
    _add(hass, "light")
    await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    accept = {"type": COMMAND_SETTINGS_ROLES_SAVE, "accept": ["lighting"]}
    with monkeypatch.context() as patch:
        _fail_writes(setup_integration, STORE_TRUST, patch)
        assert (await _call(client, accept))["error"]["code"] == "permissions_not_saved"
    assert _saved(setup_integration) == {}
    with monkeypatch.context() as patch:
        _fail_writes(setup_integration, STORE_HOUSEHOLD, patch)
        assert (await _call(client, accept))["error"]["code"] == "placements_not_saved"
    assert _outcome(setup_integration, "lighting", "view") is FunctionOutcome.FUNCTION_NEW
    assert _view_of(await _ok(client, accept), "lighting")["new"] is False


async def test_nothing_starts_while_a_restore_is_being_reviewed(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verifies BW-REQ-2499: a review during a restore gives no access; a Refresh later does."""
    _add(hass, "light")
    await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    with monkeypatch.context() as patch:
        patch.setattr(role_settings, "under_review", lambda trust: True)
        view = await _ok(client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "accept": ["lighting"]})
        assert _view_of(view, "lighting")["view"] == []
        held = await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    assert held["refresh"]["started"] == [] and _saved(setup_integration) == {}
    after = await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    assert after["refresh"]["started"] == ["lighting"]


async def test_a_capability_moved_away_says_where_it_is_still_set_up(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """Verifies BW-REQ-2500: the setup is kept and named on the card, and only while unused.

    Ignore keeps every setup; giving it to another part of the home asks first (DL-276).
    """
    lamp = er.async_get(hass).async_get_or_create("light", "synthetic", "light-1")
    await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    await _ok(client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "accept": ["lighting"]})
    den = den_record(setup_integration).key
    group = {"name": "Lamps", "capability": "lighting", "entity_ids": [lamp.entity_id]}
    room = {"type": "htbw/rooms/update", "area_id": den, "selections": {}, "vocabulary": [group]}
    await _ok(client, room)
    move = {"type": COMMAND_SETTINGS_ROLES_SAVE, "placements": {"lighting": "ignore"}}
    view = (await confirming(_call, client, move))["result"]
    area = ar.async_get(hass).async_get_area(den)
    name = area.name if area else den_record(setup_integration).title
    assert _view_of(view, "lighting")["still_set_up_in"] == [{"kind": "place", "name": name}]
    back = {"type": COMMAND_SETTINGS_ROLES_SAVE, "placements": {"lighting": "place"}}
    assert _view_of(await _ok(client, back), "lighting")["still_set_up_in"] == []
