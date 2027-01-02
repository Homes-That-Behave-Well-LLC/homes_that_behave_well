"""The conditions an Asset should be kept in (DL-326; WP-50).

Verifies BW-REQ-1335 for declared conditions: what is saved, its history, and the reading of the
Asset's own room beside it. Synthetic data only.
"""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

from custom_components.htbw.asset_limits import (
    compared,
    limit_text,
    limits_valid,
    number,
    standing,
)
from custom_components.htbw.assets import AssetError, apply_asset, assets
from custom_components.htbw.change_history import compare
from custom_components.htbw.websocket import (
    COMMAND_ASSETS_GET,
    COMMAND_ASSETS_LIST,
    COMMAND_ASSETS_SAVE,
    COMMAND_ROOMS_CREATE,
    COMMAND_SETTINGS_ROLES_SAVE,
)

from .access_review import confirming
from .test_assets import _add, _allow
from .test_environment_authority import DEN_T, LUX_A, den  # noqa: F401
from .test_home_resources import _call
from .test_person_connections import Home, _ok, home  # noqa: F401

AT = "2027-01-01T12:00:00+00:00"


def _limit(low: Any, high: Any, unit: str = "%") -> dict[str, Any]:
    return {"low": low, "high": high, "unit": unit}


def test_only_well_formed_limits_are_kept() -> None:
    assert limits_valid({"humidity": _limit(40, None), "ozone": {"applies": False}})
    for wrong in (
        {"leak": _limit(1, 2)},
        {"humidity": _limit(None, None)},
        {"humidity": _limit(True, None)},
        {"humidity": _limit(float("nan"), None)},
        {"humidity": _limit(1, 2, "")},
        {"humidity": {"applies": True}},
        {"humidity": {"applies": 0}},
        {"humidity": {"low": 1}},
        {"humidity": None},
        [],
    ):
        assert not limits_valid(wrong), wrong
    assert [number(raw) for raw in ("1.5", 2, True, "unknown", "inf", None)] == [
        1.5,
        2.0,
        None,
        None,
        None,
        None,
    ]


def test_a_reading_is_compared_in_the_unit_of_its_limit() -> None:
    humid = _limit(40, 55)
    values = (39.9, 40, 41.5, 42, 53, 53.5, 55, 55.1, None)
    assert [standing("humidity", humid, v, "%") for v in values] == [
        "below",
        "near_low",
        "near_low",
        "inside",
        "inside",
        "near_high",
        "near_high",
        "above",
        "unknown",
    ]
    warm = _limit(65, 75, "°F")
    assert standing("temperature", warm, 21, "°C") == "inside"
    # The page draws it in the limit's own unit, or not at all.
    assert compared("temperature", warm, 21, "°C") == pytest.approx(69.8)
    assert compared("temperature", warm, None, "°C") is None
    assert compared("voc", _limit(None, 300, "µg/m³"), 400, "ppb") is None
    assert standing("temperature", warm, 30, "°C") == "above"
    assert standing("temperature", warm, 30, "lx") == "other_unit"
    assert standing("voc", _limit(None, 300, "µg/m³"), 400, "ppb") == "other_unit"
    assert standing("voc", _limit(None, 300, "\u00b5g/m³"), 400, "\u03bcg/m³") == "above"


def test_the_record_keeps_them_and_the_history_says_what_changed() -> None:
    before: dict[str, Any] = {}
    who = {"actor": "synthetic-user", "at": AT, "areas": (), "devices": (), "people": ()}
    asset_id = apply_asset(before, asset_id=None, changes={"name": "Piano"}, **who)
    raw = before["assets"][asset_id]
    del raw["limits"]
    assert assets(before)[asset_id].limits == {}, "one saved before they existed still loads"
    limits = {"humidity": _limit(40, 55), "ozone": {"applies": False}, "voc": None}
    after = {**before}
    apply_asset(after, asset_id=asset_id, changes={"limits": limits}, **who)
    changes = compare(before, after, str)[f"asset:{asset_id}"]
    assert [(c["field"], c["item"], c["before"], c["after"]) for c in changes] == [
        ("asset_limit", "humidity", None, "40 – 55 %"),
        ("asset_limit", "ozone", None, "not_applicable"),
    ]
    assert limit_text(_limit(1.5, None)) == "≥ 1.5 %" and limit_text(_limit(None, 2)) == "≤ 2 %"
    assert limit_text(_limit(0, 2)) == "0 – 2 %"
    apply_asset(after, asset_id=asset_id, changes={"limits": {"ozone": None}}, **who)
    assert set(assets(after)[asset_id].limits) == {"humidity"}
    for wrong, code in (
        ({"humidity": _limit(60, 50)}, "asset_limit_order"),
        ({"leak": _limit(1, 2)}, "invalid_asset"),
        ("all", "invalid_asset"),
    ):
        with pytest.raises(AssetError) as refused:
            apply_asset(after, asset_id=asset_id, changes={"limits": wrong}, **who)
        assert refused.value.code == code


def test_close_to_a_limit_is_said_only_where_it_means_something() -> None:
    """DL-330: a tenth of the range is close; of what harms, less is never close to harm."""
    dust = _limit(0, 12, "µg/m³")
    assert [standing("pm25", dust, v, "µg/m³") for v in (0.1, 11, 13)] == [
        "inside",
        "near_high",
        "above",
    ]
    assert standing("formaldehyde", _limit(0.1, 100, "µg/m³"), 2, "µg/m³") == "inside"
    assert standing("illuminance", _limit(0, 1000, "lx"), 0, "lx") == "inside"
    assert standing("temperature", _limit(0, 20, "°C"), 1, "°C") == "near_low"
    # One limit: a tenth of it.
    assert standing("ozone", _limit(None, 70, "µg/m³"), 64, "µg/m³") == "near_high"
    assert standing("humidity", _limit(40, None), 43, "%") == "near_low"
    assert standing("humidity", _limit(40, None), 45, "%") == "inside"
    assert standing("humidity", _limit(50, 50), 50, "%") == "inside"


async def test_each_is_shown_with_the_reading_of_the_assets_own_room(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    den: ar.AreaEntry,  # noqa: F811
) -> None:
    await _ok(
        home.admin,
        {
            "type": COMMAND_ROOMS_CREATE,
            "area_id": den.id,
            "selections": {},
            "vocabulary": [
                {"name": "Warmth", "capability": "temperature", "entity_ids": [DEN_T]},
                {"name": "Light", "capability": "illuminance", "entity_ids": [LUX_A]},
            ],
        },
    )
    limits = {
        "temperature": _limit(65, 70, "°F"),
        "illuminance": _limit(None, 150, "lx"),
        "humidity": _limit(40, 55),
        "ozone": {"applies": False},
    }
    asset = await _add(home.admin, area_id=den.id, limits=limits)
    get = {"type": COMMAND_ASSETS_GET, "asset_id": asset["asset_id"]}
    (row,) = (await _ok(home.admin, {"type": COMMAND_ASSETS_LIST}))["assets"]
    assert row["limits"] == 3, "one that doesn't apply is no limit"

    async def _shown(client: Any) -> dict[str, tuple[Any, Any]]:
        view = await _ok(client, get)
        return {one["purpose"]: (one.get("now"), one.get("standing")) for one in view["limits"]}

    assert await _shown(home.admin) == {
        "temperature": (21.5, "above"),
        "illuminance": (120.0, "inside"),
        "humidity": (None, "unknown"),
        "ozone": (None, None),
    }
    hass.states.async_set(DEN_T, "unavailable", hass.states.get(DEN_T).attributes)
    assert (await _shown(home.admin))["temperature"] == (None, "unknown"), "never taken as fine"

    await _allow(home.admin, ["household"], [])
    permissions = {"illuminance": {"view": [], "control": []}}
    change = {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": permissions}
    assert (await confirming(_call, home.admin, change))["success"]
    assert (await _shown(home.alex))["illuminance"] == (None, "unknown"), "theirs not to see"

    await _ok(home.admin, {**get, "type": COMMAND_ASSETS_SAVE, "changes": {"area_id": None}})
    assert (await _shown(home.admin))["illuminance"] == (None, "unknown"), "no room, no reading"


async def test_a_limit_is_written_in_its_own_unit_else_the_rooms_or_the_homes(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    hass.config.units = US_CUSTOMARY_SYSTEM
    asset = await _add(home.admin, limits={"dew_point": _limit(5, None, "°C")})
    units = {one["purpose"]: one["unit"] for one in asset["edit"]["readings"]}
    assert (
        units["temperature"] == "°F" and units["dew_point"] == "°C" and units["pressure"] == "psi"
    )
    wrong = {"limits": {"humidity": _limit(60, 50)}}
    save = {"type": COMMAND_ASSETS_SAVE, "asset_id": asset["asset_id"], "changes": wrong}
    assert (await _call(home.admin, save))["error"]["code"] == "asset_limit_order"
