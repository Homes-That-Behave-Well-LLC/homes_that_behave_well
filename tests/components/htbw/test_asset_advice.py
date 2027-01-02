"""What an Asset should be measured for where nothing measures it (DL-342; WP-50).

Verifies BW-REQ-2740, BW-REQ-2741 and BW-REQ-2742. Synthetic data only.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar

from custom_components.htbw.asset_advice import advice_valid
from custom_components.htbw.assets import ERR_INVALID
from custom_components.htbw.websocket import (
    COMMAND_ASSETS_ADVICE,
    COMMAND_ASSETS_GET,
    COMMAND_ASSETS_LIST,
    COMMAND_ASSETS_PROFILE,
    COMMAND_ASSETS_SAVE,
    COMMAND_ROOMS_CREATE,
)

from .test_asset_research import _piano, asked  # noqa: F401
from .test_assets import _add, _allow
from .test_environment_authority import LUX_A, den  # noqa: F401
from .test_home_resources import _call
from .test_person_connections import Home, _ok, home  # noqa: F401

PAGE = "https://synthetic.example/soil"
DUST = {
    "purpose": "pm25",
    "limit": {"low": None, "high": 12, "unit": "µg/m³"},
    "text": "Dust settles in the action.",
    "source": PAGE,
}
SOIL = {"name": "Soil moisture", "range": "20 to 40 %", "text": "Roots rot in wet soil."}
LIST = {"type": COMMAND_ASSETS_LIST}


async def _save(client: Any, asset_id: str, **changes: Any) -> Any:
    return await _call(
        client, {"type": COMMAND_ASSETS_SAVE, "asset_id": asset_id, "changes": changes}
    )


def test_only_well_formed_advice_is_kept() -> None:
    one = {
        "name": None,
        "limit": DUST["limit"],
        "range": None,
        "text": "Why.",
        "source": None,
        "at": "2027-01-02T00:00:00+00:00",
        "declined": False,
    }
    soil = {**one, "name": "Soil moisture", "limit": None, "range": "20 %"}
    assert advice_valid({"pm25": one, "leak": {**one, "limit": None}, "other:soil moisture": soil})
    for key, wrong in (
        ("pm25", {**one, "limit": None}),
        ("pm25", {**one, "limit": {"applies": False}}),
        ("pm25", {**one, "limit": {"low": 9, "high": 1, "unit": "%"}}),
        ("pm25", {**one, "name": "Dust"}),
        ("pm25", {**one, "range": "some"}),
        ("pm25", {**one, "source": "javascript:alert(1)"}),
        ("pm25", {**one, "text": ""}),
        ("pm25", {**one, "more": 1}),
        ("pm25", "words"),
        ("gravity", one),
        ("other:clay", soil),
        ("other:soil moisture", {**soil, "limit": DUST["limit"]}),
    ):
        assert not advice_valid({key: wrong}), (key, wrong)
    assert not advice_valid([])


async def test_advice_is_kept_by_a_person_and_changes_no_status(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """BW-REQ-2740: kept with its source and reason, and never a limit that nothing measures."""
    asset_id = await _piano(home.admin)
    saved = (await _save(home.admin, asset_id, advice=DUST))["result"]
    assert saved["limits"] == [] and saved["status"]["reasons"] == []
    (kept,) = saved["advice"]
    assert kept["key"] == "pm25" and kept["source"] == PAGE and not kept["here"]
    both = (await _save(home.admin, asset_id, advice=SOIL))["result"]["advice"]
    assert [(one["key"], one["range"]) for one in both] == [
        ("other:soil moisture", "20 to 40 %"),
        ("pm25", None),
    ]
    for bad in (
        "words",
        {},
        {**DUST, "purpose": 1},
        {**DUST, "more": 1},
        {**SOIL, "name": " "},
        {**DUST, "limit": {"low": 9, "high": 1, "unit": "%"}},
    ):
        assert (await _save(home.admin, asset_id, advice=bad))["error"]["code"] == ERR_INVALID
    assert (await _save(home.admin, asset_id, drop_advice="ozone"))["error"]["code"] == ERR_INVALID
    gone = (await _save(home.admin, asset_id, drop_advice="other:soil moisture"))["result"]
    assert [one["key"] for one in gone["advice"]] == ["pm25"]
    fields = [c["field"] for a in gone["activity"]["items"] for c in a.get("changes", [])]
    assert fields.count("asset_advice") == 3
    # Once it is a limit it is watched, and no longer only advice.
    watched = (await _save(home.admin, asset_id, limits={"pm25": DUST["limit"]}))["result"]
    assert watched["advice"] == [] and [one["purpose"] for one in watched["limits"]] == ["pm25"]


async def test_the_home_sees_what_would_help_most(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    den: ar.AreaEntry,  # noqa: F811
) -> None:
    """BW-REQ-2741 and BW-REQ-2742: one list for the home, and what a place measures isn't in it."""
    light = {
        "purpose": "illuminance",
        "limit": {"low": None, "high": 50, "unit": "lx"},
        "text": "Colors fade.",
    }
    first = await _add(home.admin, name="Synthetic Print", area_id=den.id, advice=light)
    second = await _add(home.admin, name="Synthetic Vase", advice=light)
    await _save(home.admin, second["asset_id"], advice=DUST)
    rows = (await _ok(home.admin, LIST))["advice"]
    assert [(r["key"], len(r["assets"]), r["elsewhere"]) for r in rows] == [
        ("illuminance", 2, False),
        ("pm25", 1, False),
    ]
    assert rows[0]["assets"][0] == {
        "asset_id": first["asset_id"],
        "name": "Synthetic Print",
        "area": "Den",
        "text": "Colors fade.",
    }

    # The Den gets a source: its Asset can have the limit now, the other still can't.
    vocabulary = [{"name": "Light", "capability": "illuminance", "entity_ids": [LUX_A]}]
    create = {"type": COMMAND_ROOMS_CREATE, "area_id": den.id, "vocabulary": vocabulary}
    await _ok(home.admin, {**create, "selections": {}})
    rows = (await _ok(home.admin, LIST))["advice"]
    (row,) = (r for r in rows if r["key"] == "illuminance")
    assert row["elsewhere"] and [a["name"] for a in row["assets"]] == ["Synthetic Vase"]
    shown = await _ok(home.admin, {"type": COMMAND_ASSETS_GET, "asset_id": first["asset_id"]})
    assert shown["advice"][0]["here"] and "illuminance" in shown["edit"]["here"]

    # Not for this household: last in the list, and still on the Asset.
    decline = {"type": COMMAND_ASSETS_ADVICE, "key": "illuminance", "declined": True}
    rows = (await _ok(home.admin, decline))["advice"]
    assert [(r["key"], r["declined"]) for r in rows] == [("pm25", False), ("illuminance", True)]
    shown = await _ok(home.admin, {"type": COMMAND_ASSETS_GET, "asset_id": second["asset_id"]})
    assert [one["declined"] for one in shown["advice"]] == [True, False]
    rows = (await _ok(home.admin, {**decline, "declined": False}))["advice"]
    assert not any(r["declined"] for r in rows)
    wrong = await _call(home.admin, {**decline, "key": "noise"})
    assert wrong["error"]["code"] == ERR_INVALID

    await _allow(home.admin, ["household"], [])
    assert (await _ok(home.alex, LIST))["advice"] == []
    assert (await _call(home.alex, decline))["error"]["code"] == "asset_not_allowed"


@pytest.mark.parametrize("why", ["Roots rot in wet soil.", ""])
async def test_research_may_name_something_that_was_not_asked_about(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    asked: SimpleNamespace,  # noqa: F811
    why: str,
) -> None:
    """BW-REQ-2740: another measure is only named, and only with a reason."""
    asset_id = await _piano(home.admin, materials="Spruce")
    asked.answer = {
        "other_1_name": " Soil  moisture ",
        "other_1_range": "20 to 40 %",
        "other_1_why": why,
        "other_1_source": "javascript:alert(1)",
        "other_2_name": "Humidity",
        "other_2_why": "It was asked about.",
        "other_3_name": "soil moisture",
        "other_3_why": "Twice." if why else "",
    }
    ask = {"type": COMMAND_ASSETS_PROFILE, "asset_id": asset_id}
    others = (await _ok(home.admin, ask))["others"]
    assert others == (
        [{"name": "Soil moisture", "range": "20 to 40 %", "why": why, "source": None}]
        if why
        else []
    )
