"""Where an Asset stands, and where its tracker says it is now (DL-327; WP-50).

Verifies BW-REQ-1335 for the Attached Tracker and an Asset's placement. Synthetic data only.
"""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er

from custom_components.htbw.asset_trackers import asset_tracker, unattached_trackers
from custom_components.htbw.assets import AssetError, apply_asset, assets
from custom_components.htbw.change_history import compare
from custom_components.htbw.person_setup import household_content
from custom_components.htbw.websocket import COMMAND_ASSETS_GET, COMMAND_ASSETS_SAVE

from .test_assist import ALEX, House, _call, _ok, _permit, house  # noqa: F401
from .test_tracker_evidence import AREA_SENSOR, WATCH, _on_person, _tracked

WHO = {"actor": "synthetic-user", "at": "2027-01-01T12:00:00+00:00"}
NONE: dict[str, Any] = {"areas": (), "devices": (), "people": ()}


async def _save(house: House, asset_id: str | None, **changes: Any) -> dict[str, Any]:  # noqa: F811
    message = {"type": COMMAND_ASSETS_SAVE, "asset_id": asset_id, "changes": changes}
    response: dict[str, Any] = await _call(house.sam, message)
    return response


async def _view(house: House, asset_id: str) -> dict[str, Any]:  # noqa: F811
    view: dict[str, Any] = await _ok(house.sam, {"type": COMMAND_ASSETS_GET, "asset_id": asset_id})
    return view


async def _tag(house: House) -> str:  # noqa: F811
    """A tag in the Office, on no Person."""
    _tracked(house.hass, ALEX)
    _on_person(house.hass, ALEX)
    house.hass.states.async_set(WATCH, "home", {"friendly_name": "Piano tag"})
    await house.hass.async_block_till_done()
    tracker = er.async_get(house.hass).async_get(WATCH)
    assert tracker is not None
    return tracker.id


def test_its_placement_is_kept_and_only_known_answers_are() -> None:
    before: dict[str, Any] = {}
    asset_id = apply_asset(before, asset_id=None, changes={"name": "Vase"}, **WHO, **NONE)
    del before["assets"][asset_id]["placement"], before["assets"][asset_id]["tracker_id"]
    earlier = assets(before)[asset_id]
    assert (earlier.placement, earlier.tracker_id) == ({}, None), "one saved before still loads"
    after = {**before}
    placed = {"faces": "south", "sealed": "yes", "enclosure": " Glass case ", "light": ""}
    apply_asset(after, asset_id=asset_id, changes={"placement": placed}, **WHO, **NONE)
    kept = {"faces": "south", "sealed": "yes", "enclosure": "Glass case"}
    assert assets(after)[asset_id].placement == kept
    changes = compare(before, after, str)[f"asset:{asset_id}"]
    assert {(c["field"], c["item"], c["after"]) for c in changes} == {
        ("asset_placement", key, value) for key, value in kept.items()
    }
    for wrong in ({"faces": "up"}, {"sealed": "maybe"}, {"shelf": "2"}, {"location": "x" * 201}):
        with pytest.raises(AssetError):
            apply_asset(after, asset_id=asset_id, changes={"placement": wrong}, **WHO, **NONE)
    assert assets(after)[asset_id].placement == kept


async def test_a_tracker_is_on_one_asset_and_never_on_a_person(house: House) -> None:  # noqa: F811
    """Offered while it is on no Person and no other Asset; a later Person's says nothing here."""
    tag = await _tag(house)
    piano = (await _save(house, None, name="Piano"))["result"]["asset_id"]
    vase = (await _save(house, None, name="Vase"))["result"]["asset_id"]
    offered = (await _view(house, piano))["edit"]["trackers"]
    assert offered == [{"tracker_id": tag, "name": "Piano tag", "area": "Office"}]
    assert (await _save(house, piano, tracker_id=tag))["success"]

    view = await _view(house, piano)
    office = ar.async_get(house.hass).async_get_area_by_name("Office")
    assert office is not None
    assert view["tracker"] == {
        "tracker_id": tag,
        "name": "Piano tag",
        "missing": False,
        "where": "room",
        "area_id": office.id,
        "area": "Office",
    }
    said = [c for item in view["activity"]["items"] for c in item["changes"]]
    assert {"asset_tracker"} <= {c["field"] for c in said}
    assert [t["tracker_id"] for t in view["edit"]["trackers"]] == [tag], "its own stays offered"
    assert (await _view(house, vase))["edit"]["trackers"] == []
    assert not (await _save(house, vase, tracker_id=tag))["success"]
    content = household_content(house.entry)
    assert content is not None
    assert unattached_trackers(house.hass, content) == []

    house.hass.states.async_set(AREA_SENSOR, "unknown", {"area_id": None})
    assert (await _view(house, piano))["tracker"]["where"] == "home"
    house.hass.states.async_set(WATCH, "not_home", {"friendly_name": "Piano tag"})
    assert (await _view(house, piano))["tracker"]["where"] == "unknown"

    _on_person(house.hass, ALEX, WATCH)
    theirs = (await _view(house, piano))["tracker"]
    assert (theirs["name"], theirs["missing"], theirs["where"]) == (None, False, "unknown")
    _on_person(house.hass, ALEX)
    asset = assets(content)[piano]
    assert asset_tracker(house.hass, asset) is not None
    registry = er.async_get(house.hass)
    registry.async_update_entity(WATCH, disabled_by=er.RegistryEntryDisabler.USER)
    assert asset_tracker(house.hass, asset) is None
    registry.async_remove(WATCH)
    assert (await _view(house, piano))["tracker"]["missing"] is True
    assert (await _save(house, piano, name="Grand"))["success"], "one that is gone may stay"
    assert (await _save(house, piano, tracker_id=None))["success"]
    assert (await _view(house, piano))["tracker"] is None


async def test_where_is_it_says_where_its_tracker_is(house: House) -> None:  # noqa: F811
    """The room now, and where it belongs when that is another; for who may ask about Assets."""
    tag = await _tag(house)
    await _permit(house.sam, "assets", ["household"], [])
    saved = await _save(house, None, name="Synthetic piano", area_id=house.den)
    piano = saved["result"]["asset_id"]
    ask = "Where is the synthetic piano?"
    assert (await house.say(ask)).text == "Synthetic piano belongs in the Den."
    assert (await _save(house, piano, tracker_id=tag))["success"]
    assert (await house.say(ask)).text == (
        "The Synthetic piano is in the Office. It belongs in the Den."
    )
    # What its tracker is called finds it too.
    assert (await house.say("Where is the piano tag?")).text.startswith("The Synthetic piano is in")
    office = ar.async_get(house.hass).async_get_area_by_name("Office")
    assert office is not None
    assert (await _save(house, piano, area_id=office.id))["success"]
    assert (await house.say(ask)).text == "The Synthetic piano is in the Office."
    assert "Office" not in (await house.say(ask, "tablet")).text
    # Its tracker follows the permissions of Assets, not those of other things with a tracker.
    await _permit(house.sam, "assets", [], [])
    await _permit(house.sam, "shared_trackers", ["household"], [])
    for asked in (ask, "Where is the piano tag?"):
        assert "Office" not in (await house.say(asked)).text
