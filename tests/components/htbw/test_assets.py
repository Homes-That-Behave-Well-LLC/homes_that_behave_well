"""The household's Assets: who sees and changes them, and their own device (DL-322; WP-50).

Verifies BW-REQ-1335, BW-REQ-2685 to BW-REQ-2689 and BW-REQ-2691: BW-REQ-2686, BW-REQ-2687,
BW-REQ-2688. Synthetic data only.
"""

from __future__ import annotations

import copy
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.asset_records import (
    async_seed_asset_label,
    async_sync_asset_devices,
)
from custom_components.htbw.assets import (
    DESCRIPTION_MAX,
    DETAIL_MAX,
    NAME_MAX,
    AssetError,
    apply_asset,
    apply_removal,
    asset_caretakers,
    assets,
)
from custom_components.htbw.change_history import compare
from custom_components.htbw.const import DOMAIN
from custom_components.htbw.person_setup import PersonSetupError, household_content, relationships
from custom_components.htbw.websocket import (
    COMMAND_ASSETS_GET,
    COMMAND_ASSETS_LIST,
    COMMAND_ASSETS_REMOVE,
    COMMAND_ASSETS_SAVE,
    COMMAND_OVERVIEW_GET,
    COMMAND_PLACES_GET,
    COMMAND_ROOMS_CREATE,
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
)

from .access_review import confirming
from .test_home_resources import _call
from .test_overview import _client
from .test_person_connections import (  # noqa: F401
    ALEX,
    SAM,
    Home,
    _ok,
    home,
)
from .test_security_levels import _confirm

AT = "2027-01-01T00:00:00+00:00"
LATER = "2027-01-02T00:00:00+00:00"
NAME = "Synthetic Grand Piano"


def _apply(content: dict[str, Any], asset_id: str | None, at: str = AT, **changes: Any) -> str:
    return apply_asset(
        content,
        asset_id=asset_id,
        changes=changes,
        areas={"den", "hall"},
        devices={"player"},
        people={"person.a", "person.b"},
        actor="synthetic-user",
        at=at,
    )


def test_an_asset_keeps_its_identifier_and_what_was_not_changed() -> None:
    content: dict[str, Any] = {}
    asset_id = _apply(
        content,
        None,
        name="  Grand   Piano ",
        type="instrument",
        area_id="den",
        icon="mdi:piano",
        matters={"level": "critical", "reason": "household"},
        details={"maker": " A Maker ", "year": "1918", "installer": ""},
        descriptions={"guest": "A piano.", "owner": "A gift.", "insurance": "Synthetic."},
        device_id="player",
        caretakers=["person.a"],
    )
    assert asset_id.startswith("asset~") and "piano" not in asset_id
    _apply(content, asset_id, LATER, name="Old Piano", details={"year": None})
    held = assets(content)[asset_id]
    assert (held.name, held.type, held.area_id, held.icon) == (
        "Old Piano",
        "instrument",
        "den",
        "mdi:piano",
    )
    assert held.details == {"maker": "A Maker"} and held.device_id == "player"
    assert held.matters == {"level": "critical", "reason": "household"}
    assert content["assets"][asset_id]["created"]["at"] == AT
    assert content["assets"][asset_id]["changed"]["at"] == LATER
    assert held.description_for(owner=True) == "A gift."
    assert held.description_for(owner=False) == "A piano."
    _apply(content, asset_id, descriptions={"owner": ""})
    assert assets(content)[asset_id].description_for(owner=True) == "A piano."


def test_the_description_kept_for_the_household_role_is_the_owners() -> None:
    """DL-323: what Core 0.59.0 saved for a role is read as one of the three, and stays so."""
    content: dict[str, Any] = {}
    asset_id = _apply(content, None, name=NAME)
    stored = content["assets"][asset_id]
    stored["descriptions"] = {"guest": "A piano.", "household": "A gift.", "role~1": "Sitter."}
    assert assets(content)[asset_id].descriptions == {"guest": "A piano.", "owner": "A gift."}
    _apply(content, asset_id, descriptions={"insurance": "Synthetic."})
    assert content["assets"][asset_id]["descriptions"] == {
        "guest": "A piano.",
        "owner": "A gift.",
        "insurance": "Synthetic.",
    }


def test_caretakers_end_with_the_asset_and_stay_on_record() -> None:
    content: dict[str, Any] = {}
    asset_id = _apply(content, None, name=NAME, caretakers=["person.a", "person.b"])
    _apply(content, asset_id, caretakers=["person.b"])
    assert asset_caretakers(content, asset_id) == ["person.b"]
    # Somebody no longer in Home Assistant may stay, but not be added.
    with pytest.raises(AssetError, match="invalid_asset"):
        _apply(content, asset_id, caretakers=["person.b", "person.gone"])
    apply_removal(content, asset_id=asset_id, actor="synthetic-user", at=LATER)
    assert assets(content) == {} and asset_caretakers(content, asset_id) == []
    assert [r.active for r in relationships(content)] == [False, False]
    with pytest.raises(AssetError, match="no_such_asset"):
        apply_removal(content, asset_id=asset_id, actor="synthetic-user", at=LATER)


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({}, "invalid_asset"),
        ({"price": "1"}, "invalid_asset"),
        ({"name": "  "}, "asset_name_required"),
        ({"name": "x" * (NAME_MAX + 1)}, "asset_name_too_long"),
        ({"name": "taken"}, "asset_name_taken"),
        ({"type": "dog"}, "invalid_asset"),
        ({"icon": "piano"}, "invalid_asset"),
        ({"matters": {"level": "critical"}}, "invalid_asset"),
        ({"matters": {"level": "high", "reason": "value"}}, "invalid_asset"),
        ({"area_id": "nowhere"}, "invalid_asset"),
        ({"device_id": "nothing"}, "invalid_asset"),
        ({"details": {"price": "1"}}, "invalid_asset"),
        ({"details": {"maker": 1}}, "invalid_asset"),
        ({"details": {"maker": "x" * (DETAIL_MAX + 1)}}, "asset_text_too_long"),
        ({"descriptions": {"household": "x"}}, "invalid_asset"),
        ({"descriptions": {"guest": "x" * (DESCRIPTION_MAX + 1)}}, "asset_text_too_long"),
        ({"caretakers": ["person.a", "person.a"]}, "invalid_asset"),
    ],
)
def test_what_an_asset_cannot_be(changes: dict[str, Any], code: str) -> None:
    content: dict[str, Any] = {}
    _apply(content, None, name="Taken")
    asset_id = _apply(content, None, name=NAME)
    with pytest.raises(AssetError) as err:
        _apply(content, asset_id, **changes)
    assert err.value.code == code
    with pytest.raises(AssetError, match="no_such_asset"):
        _apply(content, "asset~none", name="Other")


def test_an_asset_that_cannot_be_read_is_never_guessed() -> None:
    content: dict[str, Any] = {}
    asset_id = _apply(content, None, name=NAME)
    # One adopted from Asset Intelligence keeps the identifier it had.
    adopted = {"assets": {"asset~grand_piano": content["assets"][asset_id]}}
    assert list(assets(adopted)) == ["asset~grand_piano"]
    for key, broken in (
        ("type", "dog"),
        ("icon", "piano"),
        ("matters", {}),
        ("details", {"price": "1"}),
        ("created", None),
    ):
        bad = copy.deepcopy(content)
        bad["assets"][asset_id][key] = broken
        with pytest.raises(ValueError, match="Malformed"):
            assets(bad)
    for stored in ([], {"asset~": content["assets"][asset_id]}, {"piano": {}}):
        with pytest.raises(ValueError, match="Malformed"):
            assets({"assets": stored})


def test_a_save_says_what_was_different() -> None:
    """DL-279: only the difference, and the home's history keeps that one was added or removed."""
    empty: dict[str, Any] = {}
    added: dict[str, Any] = {}
    asset_id = _apply(added, None, name=NAME, area_id="den", caretakers=["person.a"])
    first = compare(empty, added, lambda r: f"the {r}")
    assert [(c["field"], c["name"], c["after"]) for c in first["home"]] == [
        ("asset_kept", NAME, True)
    ]
    assert {c["field"] for c in first[f"asset:{asset_id}"]} == {
        "asset_name",
        "asset_type",
        "asset_area",
        "asset_caretakers",
    }
    after = copy.deepcopy(added)
    _apply(
        after,
        asset_id,
        area_id=None,
        icon="mdi:piano",
        device_id="player",
        matters={"level": "important", "reason": "value"},
        details={"maker": "A Maker"},
        descriptions={"guest": "A piano."},
    )
    changed = compare(added, after, lambda r: f"the {r}")
    assert list(changed) == [f"asset:{asset_id}"]
    assert {
        (c["field"], c["item"], c["before"], c["after"]) for c in changed[f"asset:{asset_id}"]
    } == {
        ("asset_icon", None, None, "mdi:piano"),
        ("asset_area", None, "the den", None),
        ("asset_matters", "level", None, "important"),
        ("asset_matters", "reason", None, "value"),
        ("asset_detail", "maker", None, "A Maker"),
        ("asset_description", "guest", None, "A piano."),
        ("asset_device", None, None, "the player"),
    }
    apply_removal(after, asset_id=asset_id, actor="synthetic-user", at=LATER)
    assert list(compare(added, after, str)) == ["home"]


async def _add(client: Any, **changes: Any) -> dict[str, Any]:
    result: dict[str, Any] = await _ok(
        client,
        {"type": COMMAND_ASSETS_SAVE, "asset_id": None, "changes": {"name": NAME, **changes}},
    )
    return result


async def _allow(client: Any, view: list[str], control: list[str]) -> None:
    response = await confirming(
        _call,
        client,
        {
            "type": COMMAND_SETTINGS_ROLES_SAVE,
            "permissions": {"assets": {"view": view, "control": control}},
        },
    )
    assert response["success"], response


def _entry(hass: HomeAssistant) -> Any:
    return hass.config_entries.async_entries(DOMAIN)[0]


async def test_each_role_sees_and_changes_what_it_may(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Without the right there is no option, and a refusal never says whether there is one."""
    added = await _add(
        home.admin,
        details={"maker": "A Maker", "serial_number": "SYNTHETIC-1"},
        matters={"level": "critical", "reason": "value"},
        descriptions={"guest": "A piano.", "owner": "A gift.", "insurance": "Synthetic cover."},
    )
    asset_id = added["asset_id"]
    get = {"type": COMMAND_ASSETS_GET, "asset_id": asset_id}
    save = {"type": COMMAND_ASSETS_SAVE, "asset_id": asset_id, "changes": {"name": "Other"}}
    assert added["edit"]["descriptions"]["insurance"] == "Synthetic cover."
    assert added["activity"]["items"], "adding it is in its activity"
    tablet = await _client(hass, hass_ws_client, None)

    await _allow(home.admin, [], [])
    assert (await _ok(home.alex, {"type": COMMAND_ASSETS_LIST}))["assets"] == []
    assert (await _call(home.alex, get))["error"]["code"] == "no_such_asset"

    await _allow(home.admin, ["household", "guest"], [])
    seen = await _ok(home.alex, get)
    assert seen["description"] == "A gift." and seen["matters"]["level"] == "critical"
    assert seen["details"] == {"maker": "A Maker"}, "no serial number"
    assert "Synthetic cover." not in str(seen)
    assert not seen["can_change"] and not {"edit", "activity"} & set(seen)
    assert (await _call(home.alex, save))["error"]["code"] == "asset_not_allowed"
    remove = {"type": COMMAND_ASSETS_REMOVE, "asset_id": asset_id}
    assert (await _call(home.alex, remove))["error"]["code"] == "asset_not_allowed"

    # A shared tablet: nothing while viewing confirms who asks, then only what Guest may see.
    assert (await _ok(tablet, {"type": COMMAND_ASSETS_LIST}))["assets"] == []
    assert (await _confirm(home.admin, "assets", view=False))["success"]
    guest = await _ok(tablet, get)
    assert guest["description"] == "A piano." and guest["matters"] is None

    await _allow(home.admin, ["household", "guest"], ["household"])
    changed = await _ok(home.alex, save)
    assert changed["name"] == "Other" and changed["details"]["serial_number"] == "SYNTHETIC-1"


async def test_the_list_names_the_rooms_and_floors_it_is_shown_by(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    floor = fr.async_get(hass).async_create("Synthetic Upper")
    den = ar.async_get(hass).async_create("Synthetic Den", floor_id=floor.floor_id).id
    await _add(home.admin, area_id=den)
    listed = await _ok(home.admin, {"type": COMMAND_ASSETS_LIST})
    assert listed["floors"] == [{"floor_id": floor.floor_id, "name": "Synthetic Upper"}]
    assert {"area_id": den, "name": "Synthetic Den", "floor_id": floor.floor_id} in listed["areas"]
    assert [(a["area_id"], a["area"]) for a in listed["assets"]] == [(den, "Synthetic Den")]


async def test_an_assets_history_is_only_on_its_own_page(
    home: Home,  # noqa: F811
) -> None:
    """The Overview command never answers for an Asset, administrators included."""
    asset_id = (await _add(home.admin))["asset_id"]
    for client in (home.admin, home.alex):
        answer = await _call(client, {"type": COMMAND_OVERVIEW_GET, "subject": f"asset:{asset_id}"})
        assert not answer["success"] or answer["result"]["activity"] is None


async def test_its_own_device_follows_the_record(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """DL-158: one device from its identifier; the attached device is only referred to."""
    den = ar.async_get(hass).async_create("Synthetic Den").id
    registry = dr.async_get(hass)
    other = MockConfigEntry(domain="synthetic")
    other.add_to_hass(hass)
    player = registry.async_get_or_create(
        config_entry_id=other.entry_id,
        identifiers={("synthetic", "player")},
        name="Player",
        serial_number="SYNTHETIC-2",
    )
    added = await _add(
        home.admin,
        area_id=den,
        device_id=player.id,
        details={"maker": "A Maker", "serial_number": "SYNTHETIC-1"},
    )
    asset_id = added["asset_id"]
    offered = {d["device_id"]: d["serial_number"] for d in added["edit"]["devices"]}
    assert offered[player.id] == "SYNTHETIC-2"
    assert added["details"]["serial_number"] == "SYNTHETIC-1", "offered, never filled in"

    def _own() -> Any:
        return registry.async_get_device_by_identifier((DOMAIN, asset_id), _entry(hass).entry_id)

    assert (_own().name, _own().area_id, _own().manufacturer) == (NAME, den, "A Maker")
    assert _own().serial_number is None, "anybody may read a device"
    assert _own().id not in offered
    changes = {"name": "Other", "area_id": None, "details": {"maker": None}}
    await _ok(home.admin, {"type": COMMAND_ASSETS_SAVE, "asset_id": asset_id, "changes": changes})
    assert (_own().name, _own().area_id, _own().manufacturer) == ("Other", None, None)

    registry.async_remove_device(player.id)
    seen = await _ok(home.admin, {"type": COMMAND_ASSETS_GET, "asset_id": asset_id})
    assert seen["device"] == {"device_id": player.id, "name": None, "missing": True}
    left = await _ok(home.admin, {"type": COMMAND_ASSETS_REMOVE, "asset_id": asset_id})
    assert left["assets"] == [] and _own() is None


async def test_a_room_is_offered_the_assets_it_has(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """An Asset is chosen in Vocabulary as any device is, and its page says what it is called."""
    areas = ar.async_get(hass)
    den, hall = (areas.async_create(f"Synthetic {n}").id for n in ("Den", "Hall"))
    piano = (await _add(home.admin, area_id=den))["asset_id"]
    await _add(home.admin, name="Furnace")
    registry, entry_id = dr.async_get(hass), _entry(hass).entry_id
    device = registry.async_get_device_by_identifier((DOMAIN, piano), entry_id)
    assert device is not None
    for area_id, offered in ((den, True), (hall, False)):
        place = await _ok(home.admin, {"type": COMMAND_PLACES_GET, "area_id": area_id})
        scope = {o["id"]: o["in_scope"] for o in place["capabilities"].get("assets", [])}
        assert scope.get(device.id, False) is offered
        assert sum(scope.values()) == int(offered), "the home's own is never a Room's"
    words = [{"name": "Piano", "capability": "assets", "device_ids": [device.id]}]
    await _ok(
        home.admin,
        {
            "type": COMMAND_ROOMS_CREATE,
            "area_id": den,
            "selections": {},
            "vocabulary": words,
        },
    )
    seen = await _ok(home.admin, {"type": COMMAND_ASSETS_GET, "asset_id": piano})
    assert seen["called"] == [{"place": "Synthetic Den", "name": "Piano"}]


async def test_assets_that_cannot_be_read_change_no_device(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    asset_id = (await _add(home.admin))["asset_id"]
    entry = _entry(hass)
    unreadable = {"assets": {asset_id: {}}}
    with patch("custom_components.htbw.asset_records.household_content", return_value=unreadable):
        async_sync_asset_devices(hass, entry)
        listed = await _ok(home.admin, {"type": COMMAND_ASSETS_LIST})
        answer = await _call(home.admin, {"type": COMMAND_ASSETS_GET, "asset_id": asset_id})
    assert not listed["available"] and listed["assets"] == []
    assert answer["error"]["code"] == "no_such_asset"
    registry = dr.async_get(hass)
    assert registry.async_get_device_by_identifier((DOMAIN, asset_id), entry.entry_id) is not None


async def test_a_new_asset_starts_with_the_labels_the_household_chose(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """Put on once: what somebody changes afterwards, in Home Assistant, stays as they left it.

    Until the household chooses, it is one called Asset, made with the installation.
    """
    known, registry, entry_id = lr.async_get(hass), dr.async_get(hass), _entry(hass).entry_id
    tag, gone = known.async_create("Synthetic Asset").label_id, known.async_create("Gone").label_id

    def _labels(asset_id: str) -> set[str]:
        device = registry.async_get_device_by_identifier((DOMAIN, asset_id), entry_id)
        assert device is not None
        return device.labels

    seeded = known.async_get_label_by_name("Asset")
    assert seeded is not None
    before = (await _add(home.admin))["asset_id"]
    assert _labels(before) == {seeded.label_id}
    save = {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"asset_labels": [tag, gone]}}
    chosen = (await _ok(home.admin, save))["asset_labels"]["chosen"]
    assert chosen == [tag, gone]
    for wrong in (["nothing"], [tag, tag]):
        answer = await _call(home.admin, {**save, "changes": {"asset_labels": wrong}})
        assert not answer["success"]
    known.async_delete(gone)
    view = await _ok(home.admin, {"type": COMMAND_SETTINGS_ROLES_GET})
    missing = [c["id"] for c in view["asset_labels"]["choices"] if not c["available"]]
    assert missing == [gone]

    after = (await _add(home.admin, name="Furnace"))["asset_id"]
    assert _labels(after) == {tag} and _labels(before) == {seeded.label_id}, "only new ones"
    device = registry.async_get_device_by_identifier((DOMAIN, after), entry_id)
    assert device is not None
    registry.async_update_device(device.id, labels=set())
    change = {"type": COMMAND_ASSETS_SAVE, "asset_id": after, "changes": {"name": "Boiler"}}
    await _ok(home.admin, change)
    assert _labels(after) == set()


async def test_the_seeded_label_is_the_homes_own_and_is_never_made_again(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """One the home has by that name is used; choosing none, or deleting it, is respected."""
    known, entry = lr.async_get(hass), _entry(hass)
    seeded = known.async_get_label_by_name("Asset")
    assert seeded is not None
    await async_seed_asset_label(hass, entry)
    assert [one.name for one in known.async_list_labels()] == ["Asset"]

    none = {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"asset_labels": []}}
    await _ok(home.admin, none)
    known.async_delete(seeded.label_id)
    await async_seed_asset_label(hass, entry)
    assert not list(known.async_list_labels())

    # A home that never had the choice, with a label of its own by that name.
    own = known.async_create("Asset", color="red").label_id
    content = household_content(entry)
    assert content is not None
    del content["home_resources"]["asset_labels"]
    written: list[dict[str, Any]] = []

    async def _commit(_hass: Any, _entry: Any, change: Any) -> None:
        change(content)
        written.append(content["home_resources"])

    with (
        patch("custom_components.htbw.asset_records.household_content", return_value=content),
        patch("custom_components.htbw.asset_records.async_commit_household", _commit),
    ):
        await async_seed_asset_label(hass, entry)
    assert written[0]["asset_labels"] == [own]
    label = known.async_get_label(own)
    assert label is not None and label.color == "red"


async def test_a_seed_that_cannot_be_saved_is_tried_again_and_stops_nothing(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """Assets work without it; nothing is recorded until the write is confirmed."""
    entry = _entry(hass)
    content = household_content(entry)
    assert content is not None
    del content["home_resources"]
    with (
        patch("custom_components.htbw.asset_records.household_content", return_value=content),
        patch(
            "custom_components.htbw.asset_records.async_commit_household",
            side_effect=PersonSetupError("not_saved"),
        ) as commit,
    ):
        await async_seed_asset_label(hass, entry)
        await async_seed_asset_label(hass, entry)
    assert commit.call_count == 2 and "home_resources" not in content
    with patch("custom_components.htbw.asset_records.household_content", return_value=None):
        await async_seed_asset_label(hass, entry)
        async_sync_asset_devices(hass, entry)
        save = {"type": COMMAND_ASSETS_SAVE, "asset_id": "asset~x", "changes": {"labels": []}}
        assert (await _call(home.admin, save))["error"]["code"] == "not_saved"


async def test_labels_are_changed_on_the_page_and_filter_the_vocabulary(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """They are Home Assistant's, on the device; the record never holds them."""
    known = lr.async_get(hass)
    art = known.async_create("Art").label_id
    den = ar.async_get(hass).async_create("Synthetic Den").id
    added = await _add(home.admin, area_id=den, labels=[art])
    asset_id = added["asset_id"]
    assert [one["name"] for one in added["labels"]] == ["Art"]
    assert {one["name"] for one in added["edit"]["labels"]} == {"Art", "Asset"}
    content = household_content(_entry(hass))
    assert content is not None and "labels" not in content["assets"][asset_id]

    place = await _ok(home.admin, {"type": COMMAND_PLACES_GET, "area_id": den})
    assert [o["labels"] for o in place["capabilities"]["assets"]] == [[art]]
    assert art in {one["label_id"] for one in place["labels"]}
    await _add(home.admin, name="Furnace", labels=[art])
    view = await _ok(home.admin, {"type": COMMAND_SETTINGS_ROLES_GET})
    assert [o["labels"] for o in view["home"]["capabilities"]["assets"]] == [[art]]

    save = {"type": COMMAND_ASSETS_SAVE, "asset_id": asset_id}
    bare = await _ok(home.admin, {**save, "changes": {"labels": []}})
    assert bare["labels"] == []
    both = await _ok(home.admin, {**save, "changes": {"labels": [art], "name": "Painting"}})
    assert (both["name"], both["labels"][0]["label_id"]) == ("Painting", art)
    for wrong in (["nothing"], "art"):
        answer = await _call(home.admin, {**save, "changes": {"labels": wrong}})
        assert answer["error"]["code"] == "invalid_asset"
    answer = await _call(home.admin, {**save, "asset_id": "asset~no", "changes": {"labels": []}})
    assert answer["error"]["code"] == "no_such_asset"
    await _allow(home.admin, ["household"], [])
    answer = await _call(home.alex, {**save, "changes": {"labels": []}})
    assert answer["error"]["code"] == "asset_not_allowed"


async def test_a_removed_person_ends_and_others_stay_caretakers(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """An Asset isn't a Person: removing somebody never ends who else looks after it."""
    added = await _add(home.admin, caretakers=[ALEX, SAM])
    assert {c["person_id"] for c in added["caretakers"]} == {ALEX, SAM}
    assert await hass.config_entries.async_reload(_entry(hass).entry_id)
    await hass.async_block_till_done()
    again = await _ok(home.admin, {"type": COMMAND_ASSETS_GET, "asset_id": added["asset_id"]})
    assert {c["person_id"] for c in again["caretakers"]} == {ALEX, SAM}
