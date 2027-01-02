"""Each Asset's status and whether it is at risk (DL-331, AC-04; WP-50, CAP-061).

Verifies BW-REQ-2222 and BW-REQ-2226: the readings of its own Room, its entities, water, the
home's defaults and what stays after a restart. Synthetic data only.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import async_fire_time_changed
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw import asset_status
from custom_components.htbw.asset_care import care_valid, care_view
from custom_components.htbw.asset_limits import danger_text, limits_valid
from custom_components.htbw.const import STORE_TRUTH
from custom_components.htbw.websocket import (
    COMMAND_ASSETS_CHECKED,
    COMMAND_ASSETS_GET,
    COMMAND_ASSETS_LIST,
    COMMAND_ASSETS_REMOVE,
    COMMAND_ASSETS_SAVE,
    COMMAND_ROOMS_CREATE,
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_ROLES_SAVE,
)

from .access_review import confirming
from .test_assets import _add, _allow, _entry
from .test_environment_authority import LUX_A, _sensor, den  # noqa: F401
from .test_home_resources import _call
from .test_person_connections import Home, _ok, home  # noqa: F401

HUMID = "sensor.den_humidity_synthetic"
WET = ("binary_sensor.den_leak_one", "binary_sensor.den_leak_two")
PLACED = {"humidity": "place", "leak": "place"}
LIMIT = {"low": 40, "high": 60, "unit": "%", "danger_high": 70, "weight": "high", "hours": 24}


@pytest.fixture(autouse=True)
def sensors(hass: HomeAssistant) -> None:
    """Humidity and two leak sensors, in Home Assistant before BehavesWell is set up."""
    _sensor(hass, HUMID, None, "humidity", "50", "%")  # type: ignore[arg-type]
    for entity_id in WET:
        er.async_get(hass).async_get_or_create(
            "binary_sensor",
            "synthetic",
            entity_id,
            suggested_object_id=entity_id.split(".")[1],
            original_device_class="moisture",
        )
        hass.states.async_set(entity_id, "off", {"device_class": "moisture"})


@pytest.fixture
async def room(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    den: ar.AreaEntry,  # noqa: F811
) -> str:
    """The Den, with one humidity sensor and two leak sensors."""
    for entity_id in (HUMID, *WET):
        er.async_get(hass).async_update_entity(entity_id, area_id=den.id)
    # The household reviewed what Home Assistant has: these belong in rooms (DL-272).
    placed = {"type": COMMAND_SETTINGS_ROLES_SAVE, "placements": PLACED}
    assert (await confirming(_call, home.admin, placed))["success"]
    await _ok(
        home.admin,
        {
            "type": COMMAND_ROOMS_CREATE,
            "area_id": den.id,
            "selections": {},
            "vocabulary": [
                {"name": "Damp", "capability": "humidity", "entity_ids": [HUMID]},
                {"name": "Water", "capability": "leak", "entity_ids": list(WET)},
            ],
        },
    )
    return den.id


class Clock:
    """Time that passes a minute at a time, as Home Assistant's own ticks do."""

    def __init__(self, hass: HomeAssistant, freezer: Any) -> None:
        self.hass, self.freezer = hass, freezer

    async def minutes(self, count: int) -> None:
        for _ in range(count):
            self.freezer.tick(60)
            async_fire_time_changed(self.hass)
            await self.hass.async_block_till_done()


type Connect = Callable[[], Awaitable[Any]]


@pytest.fixture
def again(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> Connect:
    """A new connection for the administrator: one doesn't outlive simulated hours."""
    return lambda: hass_ws_client(hass)


@pytest.fixture
def clock(hass: HomeAssistant, freezer: Any) -> Clock:
    return Clock(hass, freezer)


def _ids(hass: HomeAssistant, asset_id: str) -> tuple[str, str]:
    registry = er.async_get(hass)
    found = (
        registry.async_get_entity_id("sensor", "htbw", f"{asset_id}_asset_status"),
        registry.async_get_entity_id("binary_sensor", "htbw", f"{asset_id}_asset_at_risk"),
    )
    assert found[0] and found[1]
    return found[0], found[1]


def _states(hass: HomeAssistant, asset_id: str) -> tuple[str, str]:
    one, two = (hass.states.get(e) for e in _ids(hass, asset_id))
    assert one and two
    return one.state, two.state


def _status(hass: HomeAssistant, asset_id: str) -> tuple[str, str, int]:
    """Its color, and why and how strained the worst reading is."""
    found = asset_status.status_view(_entry(hass), asset_id)
    assert found
    first = found["reasons"][0]
    return found["status"], first["why"], first["strain"]


def _damp(hass: HomeAssistant, value: str) -> None:
    hass.states.async_set(HUMID, value, {"unit_of_measurement": "%", "device_class": "humidity"})


async def _asset(client: Any, area_id: str | None, **limits: Any) -> str:
    asset_id: str = (await _add(client, area_id=area_id, limits=limits))["asset_id"]
    return asset_id


async def _view(client: Any, asset_id: str) -> dict[str, Any]:
    view: dict[str, Any] = await _ok(client, {"type": COMMAND_ASSETS_GET, "asset_id": asset_id})
    return view


async def test_it_goes_from_green_to_yellow_to_red_and_back(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    room: str,
    clock: Clock,
    again: Connect,
) -> None:
    asset_id = await _asset(home.admin, room, humidity=LIMIT)
    await hass.async_block_till_done()
    assert _states(hass, asset_id) == ("green", "off")
    _damp(hass, "65")
    await clock.minutes(4)
    assert _states(hass, asset_id) == ("green", "off"), "not for a moment outside"
    await clock.minutes(1)
    assert _states(hass, asset_id) == ("yellow", "off")
    assert _status(hass, asset_id) == ("yellow", "outside", 2)
    client = await again()
    (reason,) = (await _view(client, asset_id))["status"]["reasons"]
    assert reason["purpose"] == "humidity"
    (row,) = (await _ok(client, {"type": COMMAND_ASSETS_LIST}))["assets"]
    assert row["status"]["status"] == "yellow"

    _damp(hass, "71")
    await clock.minutes(5)
    assert _states(hass, asset_id) == ("red", "on")
    state = hass.states.get(_ids(hass, asset_id)[1])
    assert state and state.attributes["because"] == ["humidity"]
    assert "71" not in str(state.attributes), "a reading's value isn't published"
    assert _status(hass, asset_id)[1] == "danger"

    _damp(hass, "50")
    await clock.minutes(9)
    assert _states(hass, asset_id) == ("red", "on")
    await clock.minutes(1)
    assert _states(hass, asset_id) == ("yellow", "off")
    assert _status(hass, asset_id)[1] == "recovering"


async def test_without_what_it_takes_nothing_is_called_good(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    room: str,
    clock: Clock,
) -> None:
    asset_id = await _asset(home.admin, room, humidity=LIMIT, ozone={"applies": False})
    _damp(hass, "unavailable")
    await hass.async_block_till_done()
    assert _states(hass, asset_id) == ("unknown", "unknown")
    (reason,) = (await _view(home.admin, asset_id))["status"]["reasons"]
    assert reason["why"] == "missing"
    save = {"type": COMMAND_ASSETS_SAVE, "asset_id": asset_id}
    await _ok(home.admin, {**save, "changes": {"limits": {"humidity": None}}})
    await hass.async_block_till_done()
    assert _states(hass, asset_id) == ("unknown", "unknown"), "no limits"
    _damp(hass, "65")
    limits = {"humidity": LIMIT, "carbon_dioxide": {"low": None, "high": 900, "unit": "ppm"}}
    await _ok(home.admin, {**save, "changes": {"area_id": None, "limits": limits}})
    await clock.minutes(6)
    assert _states(hass, asset_id) == ("unknown", "unknown"), "no room, no reading"


async def test_water_is_red_at_once_until_somebody_checked(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    room: str,
    clock: Clock,
    again: Connect,
) -> None:
    asset_id = await _asset(home.admin, room)
    apart = (
        await _ok(
            home.admin,
            {
                "type": COMMAND_ASSETS_SAVE,
                "asset_id": None,
                "changes": {
                    "name": "Statue",
                    "area_id": room,
                    "limits": {"leak": {"applies": False}},
                },
            },
        )
    )["asset_id"]
    await hass.async_block_till_done()
    assert _states(hass, asset_id) == ("unknown", "unknown"), "dry, and no limits"
    check = {"type": COMMAND_ASSETS_CHECKED, "asset_id": asset_id}
    hass.states.async_set(WET[1], "on", {"device_class": "moisture"})
    await hass.async_block_till_done()
    assert _states(hass, asset_id) == ("red", "on"), "any of the room's sensors"
    assert _states(hass, apart) == ("unknown", "unknown"), "water was said not to matter for it"
    assert (await _call(home.admin, check))["error"]["code"] == "asset_still_wet"
    assert (await _call(home.alex, check))["error"]["code"] == "asset_not_allowed"
    missing = {**check, "asset_id": "asset~none"}
    assert (await _call(home.admin, missing))["error"]["code"] == "no_such_asset"

    hass.states.async_set(WET[1], "off", {"device_class": "moisture"})
    await clock.minutes(20)
    assert _states(hass, asset_id) == ("red", "on"), "dry again isn't the same as fine"
    client = await again()
    view = await _view(client, asset_id)
    assert view["status"]["reasons"][0]["why"] == "water"
    assert view["water"]["checked"] is None
    entry = _entry(hass)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _states(hass, asset_id) == ("red", "on"), "kept across a restart"

    view = await _ok(client, check)
    assert view["status"]["status"] == "unknown" and view["water"]["checked"]["at"]
    assert _states(hass, asset_id) == ("unknown", "unknown")
    twice = await _ok(client, check)
    assert twice["water"] == view["water"], "checked once is checked"


async def test_water_that_could_not_be_kept_stays_red_and_can_be_tried_again(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    room: str,
    clock: Clock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    asset_id = await _asset(home.admin, room)
    watch = _entry(hass).runtime_data.asset_watch
    write = watch._async_write

    async def _fails(*_args: Any) -> bool:
        return False

    monkeypatch.setattr(watch, "_async_write", _fails)
    hass.states.async_set(WET[0], "on", {"device_class": "moisture"})
    await hass.async_block_till_done()
    hass.states.async_set(WET[0], "off", {"device_class": "moisture"})
    await clock.minutes(1)
    assert _states(hass, asset_id) == ("red", "on")
    check = {"type": COMMAND_ASSETS_CHECKED, "asset_id": asset_id}
    assert (await _call(home.admin, check))["error"]["code"] == "not_saved"
    monkeypatch.setattr(watch, "_async_write", write)
    assert (await _ok(home.admin, check))["status"]["status"] == "unknown"

    stores = _entry(hass).runtime_data.stores
    for broken in ([], {asset_id: {"at": 1, "checked": None}}, {asset_id: {"at": "x"}}):
        await stores.async_commit(
            STORE_TRUTH, lambda c, b=broken: c.__setitem__(asset_status.SECTION_ASSET_WATER, b)
        )
        assert (await _view(home.admin, asset_id))["water"] is None


async def test_strain_stays_across_a_restart_and_time_off_is_not_counted(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    room: str,
    clock: Clock,
    freezer: Any,
) -> None:
    def _strain(asset_id: str) -> tuple[str, int]:
        found = asset_status.status_view(_entry(hass), asset_id)
        assert found
        return found["status"], found["reasons"][0]["strain"]

    asset_id = await _asset(home.admin, room, humidity=LIMIT)
    _damp(hass, "65")
    await clock.minutes(60)
    before = _strain(asset_id)[1]
    assert before == 21
    entry = _entry(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert hass.states.get(_ids(hass, asset_id)[0]).state == "unavailable"  # type: ignore[union-attr]
    freezer.tick(36_000)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert _strain(asset_id) == ("yellow", before)

    watch = entry.runtime_data.asset_watch
    watch.restore(asset_id, {"humidity": {"strain": 9}})
    watch.restore("asset~none", {})
    assert _strain(asset_id)[1] == before
    whole = {"strain": 0.5, "outside": 0, "danger": 0, "inside": 1, "red": False}
    assert set(asset_status._stored_wear({"humidity": whole, "leak": whole})) == {"humidity"}
    for wrong in (None, {"humidity": {**whole, "red": 1}}, {"humidity": {**whole, "strain": -1}}):
        assert asset_status._stored_wear(wrong) == {}


async def test_what_cannot_be_read_has_no_status(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    room: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    asset_id = await _asset(home.admin, room, humidity=LIMIT)
    await hass.async_block_till_done()
    watch = _entry(hass).runtime_data.asset_watch

    def _malformed(_content: Any) -> Any:
        raise ValueError

    with monkeypatch.context() as patched:
        patched.setattr(asset_status, "assets", _malformed)
        watch.async_look()
        watch.restore(asset_id, {})
        assert _states(hass, asset_id) == ("unavailable", "unavailable")
        assert asset_status.status_view(_entry(hass), asset_id) is None
    watch.async_look()
    await hass.async_block_till_done()
    assert _states(hass, asset_id) == ("green", "off")


async def test_an_assets_entities_come_and_go_with_it(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    room: str,
) -> None:
    asset_id = await _asset(home.admin, room)
    await hass.async_block_till_done()
    ids = _ids(hass, asset_id)
    device = er.async_get(hass).async_get(ids[0]).device_id  # type: ignore[union-attr]
    assert device and device == er.async_get(hass).async_get(ids[1]).device_id  # type: ignore[union-attr]
    await _ok(home.admin, {"type": COMMAND_ASSETS_REMOVE, "asset_id": asset_id})
    await hass.async_block_till_done()
    assert all(er.async_get(hass).async_get(one) is None for one in ids)
    watch = _entry(hass).runtime_data.asset_watch
    assert watch.kept(asset_id) == {}


async def test_an_asset_follows_the_homes_choices_until_it_has_its_own(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    room: str,
    clock: Clock,
) -> None:
    plain = {"low": 40, "high": 60, "unit": "%"}
    asset_id = await _asset(home.admin, room, humidity=plain)
    care = {"settle": 2, "readings": {"humidity": {"weight": "very_high", "hours": 0.5}}}
    save = {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"asset_care": care}}
    view = await _ok(home.admin, save)
    assert view["asset_care"]["settle"] == 2 and view["asset_care"]["clear"] == 10
    later = {"readings": {"ozone": {"weight": "low", "hours": 48}}}
    view = await _ok(home.admin, {**save, "changes": {"asset_care": later}})
    shown = {
        one["purpose"]: (one["weight"], one["hours"]) for one in view["asset_care"]["readings"]
    }
    assert shown["humidity"] == ("very_high", 0.5), "only what is named is replaced"
    assert shown["ozone"] == ("low", 48) and shown["illuminance"] == ("moderate", 8)
    assert "pressure" not in shown, "it never goes past yellow"
    for wrong in ({"settle": 0}, {"readings": {"pressure": {"weight": "low", "hours": 1}}}):
        refused = await _call(home.admin, {**save, "changes": {"asset_care": wrong}})
        assert refused["error"]["code"] == "invalid_settings", refused
    _damp(hass, "65")
    await clock.minutes(2)
    assert _states(hass, asset_id)[0] == "yellow"
    await clock.minutes(6)
    assert _states(hass, asset_id)[0] == "red", "half an hour, four times as fast"


def test_only_well_formed_choices_are_kept() -> None:
    assert care_valid({}) and care_view({})["settle"] == 5
    one = {"weight": "low", "hours": 1}
    assert care_valid({"clear": 30, "readings": {"humidity": one}})
    for wrong in (
        [],
        {"other": 1},
        {"settle": True},
        {"readings": []},
        {"readings": {"humidity": {**one, "hours": 0}}},
        {"readings": {"humidity": {**one, "weight": "extreme"}}},
        {"readings": {"humidity": {"hours": 1}}},
    ):
        assert not care_valid(wrong), wrong
    assert limits_valid({"humidity": LIMIT, "leak": {"applies": False}})
    for name, value in (
        ("danger_high", None),
        ("weight", "extreme"),
        ("hours", -1),
        ("hours", True),
    ):
        assert not limits_valid({"humidity": {**LIMIT, name: value}}), name
    assert danger_text(LIMIT) == "≤ 70 %" and danger_text(None) is None


async def test_a_danger_limit_lies_beyond_its_limit_and_changes_are_recorded(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    room: str,
) -> None:
    await _allow(home.admin, ["household"], [])
    asset_id = await _asset(home.admin, room, humidity=LIMIT)
    save = {"type": COMMAND_ASSETS_SAVE, "asset_id": asset_id}
    for wrong in ({"danger_high": 55}, {"danger_low": 45}, {"high": None}):
        changes = {"limits": {"humidity": {**LIMIT, **wrong}}}
        refused = await _call(home.admin, {**save, "changes": changes})
        assert refused["error"]["code"] == "asset_danger_order", wrong
    view = await _ok(
        home.admin, {**save, "changes": {"limits": {"humidity": {**LIMIT, "danger_low": 30}}}}
    )
    assert view["limits"][0]["danger_low"] == 30
    assert view["edit"]["care"]["clear"] == 10 and view["edit"]["water_applies"]
    assert LUX_A not in str(view["status"])
