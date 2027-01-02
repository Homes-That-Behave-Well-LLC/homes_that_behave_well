"""The household's asset types: what an Asset can be (DL-329; WP-50).

Verifies BW-REQ-1335. Synthetic data only.
"""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.core import HomeAssistant

from custom_components.htbw.asset_types import (
    AssetTypeError,
    active_types,
    apply_asset_types,
    asset_types,
    types_view,
)
from custom_components.htbw.change_history import compare
from custom_components.htbw.person_setup import household_content
from custom_components.htbw.websocket import (
    COMMAND_ASSETS_GET,
    COMMAND_ASSETS_LIST,
    COMMAND_ASSETS_SAVE,
    COMMAND_SETTINGS_ASSET_TYPES_SAVE,
    COMMAND_SETTINGS_ROLES_GET,
)

from .test_assets import _add, _entry
from .test_home_resources import _call
from .test_person_connections import Home, _ok, home  # noqa: F401


def _change(content: dict[str, Any], **changes: Any) -> None:
    apply_asset_types(
        content, **{"adds": [], "renames": {}, "removes": [], "in_use": [], **changes}
    )


def _id_of(content: dict[str, Any], name: str) -> str:
    return next(t.type_id for t in active_types(content) if t.shown_name == name)


def test_the_list_starts_filled_and_keeps_only_what_differs() -> None:
    content: dict[str, Any] = {}
    start = types_view(content)
    assert len(start) == 11 and start[-1] == {"type": "other", "name": None}
    _change(content, adds=[" Rug "], renames={"artwork": "Art"}, removes=["vehicle"])
    rug = _id_of(content, "Rug")
    assert content["asset_types"] == {
        "artwork": {"name": "Art", "removed": False},
        "vehicle": {"name": None, "removed": True},
        rug: {"name": "Rug", "removed": False},
    }
    shown = {one["type"]: one["name"] for one in types_view(content)}
    assert shown["artwork"] == "Art" and shown[rug] == "Rug" and "vehicle" not in shown
    assert types_view(content)[-1]["type"] == "other"
    # A removed type is still known, so an earlier change can be read.
    assert asset_types(content)["vehicle"].removed


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"adds": [" "]}, "invalid_asset_types"),
        ({"renames": {"artwork": "x" * 65}}, "invalid_asset_types"),
        ({"adds": ["ARTWORK"]}, "asset_type_name_taken"),
        ({"adds": ["Rug", "rug"]}, "asset_type_name_taken"),
        ({"removes": ["artwork"], "in_use": ["artwork"]}, "asset_type_in_use"),
        ({"removes": ["other"]}, "asset_type_required"),
        ({"removes": ["type~gone"]}, "no_such_asset_type"),
        ({"renames": {"artwork": "Art"}, "removes": ["artwork"]}, "no_such_asset_type"),
    ],
)
def test_a_change_that_is_not_allowed_changes_nothing(changes: dict[str, Any], code: str) -> None:
    content: dict[str, Any] = {}
    with pytest.raises(AssetTypeError) as refused:
        _change(content, **changes)
    assert refused.value.code == code and content == {}


@pytest.mark.parametrize(
    "stored",
    [
        [],
        {"unknown": {"name": "A", "removed": False}},
        {"type~1": {"name": None, "removed": False}},
        {"artwork": {"name": "", "removed": False}},
        {"artwork": {"name": "A", "removed": "no"}},
        {"artwork": {"name": "A"}},
        {"artwork": "A"},
    ],
)
def test_malformed_types_are_refused_whole(stored: Any) -> None:
    with pytest.raises(ValueError, match="Malformed"):
        asset_types({"asset_types": stored})


def test_the_history_names_each_change() -> None:
    before: dict[str, Any] = {}
    after: dict[str, Any] = {}
    _change(after, adds=["Rug"], renames={"artwork": "Art"}, removes=["vehicle"])
    found = [c for c in compare(before, after, str)["home"] if c["field"] == "asset_type_name"]
    assert sorted((c["before"], c["after"]) for c in found if c["before"] and c["after"]) == [
        ("Artwork", "Art")
    ]
    assert [c["after"] for c in found if c["before"] is None] == ["Rug"]
    assert [c["before"] for c in found if c["after"] is None] == ["Vehicle"]


async def test_an_administrator_keeps_the_list_and_a_rename_reaches_every_asset(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    asset_id = (await _add(home.admin, type="instrument"))["asset_id"]

    def save(**changes: Any) -> dict[str, Any]:
        return {"type": COMMAND_SETTINGS_ASSET_TYPES_SAVE, **changes}

    refused = await _call(home.alex, save(adds={"new:1": "Rug"}))
    assert not refused["success"]
    used = await _call(home.admin, save(retires=["instrument"]))
    assert used["error"]["code"] == "asset_type_in_use"

    saved = await _ok(
        home.admin,
        save(adds={"new:1": "Rug"}, renames={"instrument": "Music"}, retires=["vehicle"]),
    )
    rows = {row["type"]: row for row in saved["asset_types"]}
    assert rows["instrument"] == {
        "type": "instrument",
        "name": "Music",
        "required": False,
        "assets": 1,
    }
    assert rows["other"]["required"] and "vehicle" not in rows
    assert (await _ok(home.admin, {"type": COMMAND_SETTINGS_ROLES_GET}))["asset_types"] == saved[
        "asset_types"
    ]

    listed = await _ok(home.admin, {"type": COMMAND_ASSETS_LIST})
    assert listed["assets"][0]["type_name"] == "Music"
    content = household_content(_entry(hass))
    assert content is not None
    rug = _id_of(content, "Rug")
    assert {"type": rug, "name": "Rug"} in listed["types"]
    edit = {"type": COMMAND_ASSETS_SAVE, "asset_id": asset_id}
    removed = await _call(home.admin, {**edit, "changes": {"type": "vehicle"}})
    assert not removed["success"]
    await _ok(home.admin, {**edit, "changes": {"type": rug}})
    shown = await _ok(home.admin, {"type": COMMAND_ASSETS_GET, "asset_id": asset_id})
    assert (shown["type"], shown["type_name"]) == (rug, "Rug")
    # No Asset has it any more, so it can go.
    await _ok(home.admin, save(retires=["instrument"]))
