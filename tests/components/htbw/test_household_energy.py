"""The household's energy, water and gas meters (WP-26, CAP-012; DL-252).

Read, and only read, from the choices made for Home Assistant's Energy dashboard: a
capability of the Home that can be viewed and never operated. Verifies BW-REQ-2431.
Synthetic data only.
"""

from __future__ import annotations

import copy
from typing import Any, get_args, get_type_hints
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.components.energy import data as energy_data
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant.common import MockConfigEntry

from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.function_permissions import FunctionOutcome, evaluate_function
from custom_components.htbw.household_energy import (
    _KINDS,
    FUNCTION_HOUSEHOLD_ENERGY,
    async_energy_manager,
    energy_configured,
    energy_view,
    household_meters,
)
from custom_components.htbw.posture_control import household_catalog
from custom_components.htbw.websocket import (
    COMMAND_SETTINGS_CAPABILITIES_REFRESH,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
)

from .test_conversation_agents import _ok, ai  # noqa: F401
from .test_person_reset import ALEX, _content, client  # noqa: F401

SOURCES: list[dict[str, Any]] = [
    {"type": "grid", "stat_energy_from": "sensor.grid_in", "stat_energy_to": "sensor.grid_out"},
    {"type": "grid", "stat_energy_from": None, "stat_energy_to": None, "stat_cost": "sensor.cost"},
    {"type": "solar", "stat_energy_from": "sensor.roof", "name": "Roof"},
    {"type": "home", "stat_energy_to": "sensor.panel"},
    {"type": "battery", "stat_energy_from": "sensor.out", "stat_energy_to": "sensor.in"},
    {"type": "gas", "stat_energy_from": "synthetic:gas"},
    {"type": "water", "stat_energy_from": "sensor.water"},
    {"type": "wind", "stat_energy_from": "sensor.turbine", "name": "Turbine"},
]


class _Manager:
    """Only what BehavesWell reads: anything else it touched would fail."""

    __slots__ = ("data",)

    def __init__(self, data: Any) -> None:
        self.data = data


def _preferences(*sources: dict[str, Any]) -> dict[str, Any]:
    return {
        "energy_sources": list(sources),
        "device_consumption": [{"stat_consumption": "sensor.kettle"}],
    }


def test_every_kind_of_meter_is_read_and_nothing_else() -> None:
    """Costs and single devices are not household meters; a new kind is still shown."""
    data = _preferences(*SOURCES)
    before = copy.deepcopy(data)
    meters = household_meters(_Manager(data))
    assert meters is not None
    assert [(m.kind, m.statistic, m.name) for m in meters] == [
        ("grid", "sensor.grid_in", None),
        ("returned", "sensor.grid_out", None),
        ("solar", "sensor.roof", "Roof"),
        ("home", "sensor.panel", None),
        ("battery", "sensor.out", None),
        ("battery", "sensor.in", None),
        ("gas", "synthetic:gas", None),
        ("water", "sensor.water", None),
        ("other", "sensor.turbine", "Turbine"),
    ]
    assert data == before


@pytest.mark.parametrize(
    ("manager", "status"),
    [
        (_Manager(None), "not_set_up"),
        (_Manager(_preferences()), "not_set_up"),
        (None, "unavailable"),
        (object(), "unavailable"),
        (_Manager({}), "unavailable"),
        (_Manager({"energy_sources": None}), "unavailable"),
        (_Manager(_preferences({"stat_energy_from": "sensor.x"})), "unavailable"),
        (_Manager(_preferences({"type": "gas", "stat_energy_from": 4})), "unavailable"),
    ],
)
async def test_no_meter_and_unreadable_are_told_apart(
    hass: HomeAssistant, manager: Any, status: str
) -> None:
    """Neither offers the capability, and neither is an error for anything else."""
    # Energy that isn't turned on in Home Assistant is said so, never as a failure (DL-277).
    assert energy_view(hass, manager) == {"status": "not_enabled", "meters": []}
    hass.config.components.add("energy")
    assert energy_view(hass, manager) == {"status": status, "meters": []}
    assert not energy_configured(manager)


async def test_the_pinned_home_assistant_still_has_what_is_read(hass: HomeAssistant) -> None:
    """The approved deviation (DL-252): this fails when Home Assistant changes it."""
    hass.config.components.add("energy")
    manager = await async_energy_manager(hass)
    assert isinstance(manager, energy_data.EnergyManager)
    assert household_meters(manager) == ()
    manager.data = manager.default_preferences()
    assert household_meters(manager) == ()
    kinds = set()
    for source in get_args(energy_data.SourceType.__value__):
        hints = get_type_hints(source)
        kinds.update(get_args(hints["type"]))
        assert any(key.startswith("stat_energy_") for key in hints)
    assert kinds == _KINDS
    assert "energy_sources" in get_type_hints(energy_data.EnergyPreferences)


async def test_energy_missing_or_failing_affects_nothing_else(hass: HomeAssistant) -> None:
    """Without the Energy integration, or when it fails, there is simply nothing to read."""
    assert await async_energy_manager(hass) is None
    hass.config.components.add("energy")
    with patch(
        "homeassistant.components.energy.async_get_manager",
        AsyncMock(side_effect=HomeAssistantError),
    ):
        assert await async_energy_manager(hass) is None


async def test_the_home_views_its_meters_and_nobody_operates_them(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """Live from Home Assistant, viewed by the roles the household permits, never controlled."""
    entry = setup_integration

    async def _view() -> tuple[dict[str, Any], dict[str, Any] | None]:
        view = await _ok(client, {"type": COMMAND_SETTINGS_ROLES_GET})
        found = [f for f in view["functions"] if f["function"] == FUNCTION_HOUSEHOLD_ENERGY]
        return view, found[0] if found else None

    def _decide(operation: str, person: str | None = ALEX) -> FunctionOutcome:
        return evaluate_function(
            _content(entry, STORE_HOUSEHOLD),
            _content(entry, STORE_TRUST),
            household_catalog(entry),
            resolved_person_id=person,
            function=FUNCTION_HOUSEHOLD_ENERGY,
            operation=operation,
        ).outcome

    view, function = await _view()
    assert (view["energy"]["status"], function) == ("not_enabled", None)

    hass.config.components.add("energy")
    manager = await async_energy_manager(hass)
    entry.runtime_data.energy = manager
    view, function = await _view()
    assert (view["energy"]["status"], function) == ("not_set_up", None)

    # The household chooses its meters in Home Assistant; BehavesWell needs no reload.
    manager.data = _preferences(*SOURCES)
    before = copy.deepcopy(manager.data)
    hass.states.async_set("sensor.grid_in", "12", {"friendly_name": "Main meter"})
    view, function = await _view()
    assert view["energy"]["status"] == "ready"
    assert view["energy"]["meters"][0] == {"kind": "grid", "name": "Main meter", "available": True}
    assert view["energy"]["meters"][1] == {"kind": "returned", "name": None, "available": False}
    assert {"kind": "gas", "name": None, "available": True} in view["energy"]["meters"]
    assert function is not None
    assert function["applies"] == {"view": True, "control": False}
    assert function["scopes"] == ["home"]
    # Household energy is never one of the devices chosen for the Home's vocabulary.
    assert FUNCTION_HOUSEHOLD_ENERGY not in view["home"]["capability_ids"]
    assert _decide("view") is FunctionOutcome.NOT_PERMITTED

    with patch.object(energy_data.EnergyManager, "async_update") as update:
        refreshed = await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
        assert FUNCTION_HOUSEHOLD_ENERGY not in refreshed["refresh"]["started"], "new (DL-272)"
        assert _decide("view") is FunctionOutcome.NOT_PERMITTED
        accept = {"type": COMMAND_SETTINGS_ROLES_SAVE, "accept": [FUNCTION_HOUSEHOLD_ENERGY]}
        refreshed = await _ok(client, accept)
    assert _decide("view") is FunctionOutcome.ROLE_PERMITS
    assert _decide("view", None) is FunctionOutcome.NOT_PERMITTED, "Guest starts with nothing"
    assert _decide("control") is FunctionOutcome.NOT_APPLICABLE
    assert manager.data == before
    update.assert_not_called()

    # The meters are removed in Home Assistant: the permission is kept and not in effect.
    manager.data = _preferences()
    _view_now, function = await _view()
    assert function is not None
    assert (function["available"], function["view"]) == (False, ["household"])
    assert _decide("view") is FunctionOutcome.FUNCTION_UNAVAILABLE
