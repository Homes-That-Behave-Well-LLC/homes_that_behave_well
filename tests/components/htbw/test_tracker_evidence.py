"""A Person's trackers as evidence of who they are (WP-21, WP-23; DL-56, DL-271).

Verifies BW-REQ-2493 (off until its Person or caretaker turns it on), BW-REQ-2494 (ends when
Home Assistant takes it off the Person), BW-REQ-2495 (the device's own Room), BW-REQ-0819
(reliability is the Person's own for each source), BW-REQ-0826 (Home Assistant holds which
trackers they have), BW-REQ-1213 (consent to associate a device) and BW-REQ-2012 (a restore
never brings a withdrawn permission back). Synthetic data only.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry, MockUser
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw import tracker_save
from custom_components.htbw.const import STORE_TRUST
from custom_components.htbw.restore_check import ISSUE_CHANGES, ISSUE_CONSENT, ISSUE_PAUSED
from custom_components.htbw.restore_state import paused
from custom_components.htbw.tracker_evidence import async_reconcile_trackers
from custom_components.htbw.tracker_records import (
    SECTION_TRACKERS,
    allow,
    held_by,
    tracker_permissions,
    withdraw,
)
from custom_components.htbw.websocket import COMMAND_SETUP_RESET, COMMAND_TRACKERS_SAVE

from .test_caretaker_grants import ALEX, CHILD, _assign, _fail_trust_writes, _family
from .test_person_setup import OTHER, SELF, _household, _ws
from .test_restore_check import Home, app, home  # noqa: F401
from .test_stores import _restart

AT = "2026-01-01T00:00:00+00:00"
WATCH = "device_tracker.synthetic_watch"
PHONE = "device_tracker.synthetic_phone"
AREA_SENSOR = "sensor.synthetic_watch_area"


def _allow(content: dict[str, Any], tracker: str = "t1", band: str = "high") -> str:
    return allow(content, person_id=SELF, tracker=tracker, reliability=band, actor="user", at=AT)


# The record (pure) --------------------------------------------------------------------------


def test_one_record_for_each_person_and_tracker_keeps_every_change() -> None:
    """BW-REQ-0819, BW-REQ-1213: changed, ended and given again in one record's history."""
    content: dict[str, Any] = {}
    key = _allow(content)
    assert _allow(content, band="low") == key
    withdraw(content, {key}, actor="user", at=AT, basis="self")
    assert not held_by(content, SELF)
    before = copy.deepcopy(content)
    withdraw(content, {key}, actor="user", at=AT, basis="self")
    assert content == before, "nothing in force, nothing to end"
    assert _allow(content) == key
    history = content[SECTION_TRACKERS][key]["history"]
    assert [(e["event"], e["reliability"]) for e in history] == [
        ("allowed", "high"),
        ("allowed", "low"),
        ("withdrawn", None),
        ("allowed", "high"),
    ]
    with pytest.raises(ValueError, match="reliability"):
        _allow(content, band="certain")


def test_malformed_records_are_never_read_in_part() -> None:
    """Fail closed: nothing about a record that isn't understood is guessed."""
    content: dict[str, Any] = {}
    key = _allow(content)
    raw = content[SECTION_TRACKERS][key]
    event = raw["history"][0]
    for broken in (
        [],
        {"other": raw},
        {key: {**raw, "extra": 1}},
        {key: {**raw, "person": ""}},
        {key: {**raw, "history": []}},
        {key: {**raw, "history": ["allowed"]}},
        {key: {**raw, "history": [{**event, "basis": "administrator"}]}},
        {key: {**raw, "history": [{**event, "event": "paused"}]}},
        {key: {**raw, "history": [{**event, "reliability": None}]}},
        {key: {**raw, "history": [{**event, "caretaker": ""}]}},
        {key: raw, "tracker~other": raw},
    ):
        with pytest.raises(ValueError, match="racker|identity_evidence"):
            tracker_permissions({SECTION_TRACKERS: broken})


# With Home Assistant ------------------------------------------------------------------------


def _on_person(hass: HomeAssistant, person_id: str, *trackers: str) -> None:
    state = hass.states.get(f"person.{person_id}")
    assert state is not None
    attributes = {**state.attributes, "device_trackers": list(trackers)}
    hass.states.async_set(state.entity_id, state.state, attributes)


def _device(hass: HomeAssistant, domain: str, **known_by: Any) -> str:
    """A device of an integration of its own."""
    config = MockConfigEntry(domain=domain)
    config.add_to_hass(hass)
    return dr.async_get(hass).async_get_or_create(config_entry_id=config.entry_id, **known_by).id


def _register(hass: HomeAssistant, entity_id: str, device_id: str | None, unique: str = "") -> str:
    domain, name = entity_id.split(".")
    entry = er.async_get(hass).async_get_or_create(
        domain,
        "synthetic",
        unique or name,
        suggested_object_id=name,
        device_id=device_id,
    )
    hass.states.async_set(entity_id, "home", {"friendly_name": name})
    return entry.id


def _tracked(hass: HomeAssistant, person_id: str = SELF) -> str:
    """A watch whose own tracker and whose Area sensor are two integrations' devices."""
    office = ar.async_get(hass).async_get_or_create("Office")
    ar.async_get(hass).async_get_or_create("Kitchen")
    watch = _register(
        hass, WATCH, _device(hass, "synthetic_ble", identifiers={("synthetic_ble", "watch")})
    )
    finder = _device(hass, "synthetic_finder", identifiers={("synthetic_ble", "watch")})
    _register(hass, AREA_SENSOR, finder)
    hass.states.async_set(AREA_SENSOR, "Office", {"area_id": office.id})
    _register(hass, PHONE, _device(hass, "synthetic_phone", identifiers={("phone", "1")}))
    _on_person(hass, person_id, WATCH, PHONE)
    return watch


def _trust(entry: MockConfigEntry) -> dict[str, Any]:
    content: dict[str, Any] = entry.runtime_data.stores.stores[STORE_TRUST].document["content"]
    return content


async def _choose(
    client: Any, reliability: str | None, person_id: str = SELF, tracker: str = WATCH
) -> dict[str, Any]:
    return await _ws(
        client,
        {
            "type": COMMAND_TRACKERS_SAVE,
            "person_id": person_id,
            "changes": [{"entity_id": tracker, "reliability": reliability}],
        },
    )


async def _view(client: Any, person_id: str = SELF) -> dict[str, Any]:
    person = await _ws(client, {"type": "htbw/people/get", "person_id": person_id})
    view: dict[str, Any] = person["result"]["tracker_evidence"]
    return view


async def _watch(client: Any, person_id: str = SELF) -> dict[str, Any]:
    tracker: dict[str, Any] = (await _view(client, person_id))["trackers"][0]
    return tracker


async def _save(client: Any, *changes: dict[str, Any]) -> dict[str, Any]:
    return await _ws(
        client,
        {"type": COMMAND_TRACKERS_SAVE, "person_id": SELF, "changes": list(changes)},
    )


async def test_the_card_is_saved_together_or_not_at_all(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """BW-REQ-2574: names and choices are one write; one refusal changes nothing."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    _tracked(hass)
    both = {"entity_id": WATCH, "name": "My Watch", "reliability": "high"}
    refused = await _save(client, both, {"entity_id": PHONE, "reliability": "low"})
    assert refused["error"]["code"] == "tracker_not_available"
    refused = await _save(client, both, {"entity_id": PHONE, "name": "my watch"})
    assert refused["error"]["code"] == "tracker_name_taken"
    watch, phone = (await _view(client))["trackers"]
    assert (watch["called"], watch["allowed"], phone["called"]) == (None, False, None)
    assert (await _save(client, both, {"entity_id": PHONE, "name": "My Phone"}))["success"]
    watch, phone = (await _view(client))["trackers"]
    assert (watch["called"], watch["reliability"], phone["called"]) == (
        "My Watch",
        "high",
        "My Phone",
    )
    # Two devices can exchange names in one save, and a name alone leaves the choice as it is.
    swapped = await _save(
        client, {"entity_id": WATCH, "name": "My Phone"}, {"entity_id": PHONE, "name": "My Watch"}
    )
    watch, phone = swapped["result"]["tracker_evidence"]["trackers"]
    assert (watch["called"], phone["called"], watch["allowed"]) == ("My Phone", "My Watch", True)
    assert len(held_by(_trust(entry), SELF)) == 1
    # What can't be read is never replaced.
    name = {"entity_id": WATCH, "name": "Watch"}
    entry.runtime_data.stores.stores[STORE_TRUST]._verified["content"]["assist"] = []
    assert (await _save(client, name))["error"]["code"] == "trust_unavailable"
    assert _trust(entry)["assist"] == []
    monkeypatch.setattr(tracker_save, "household_content", lambda _: None)
    assert (await _save(client, name))["error"]["code"] == "trust_unavailable"


async def test_a_tracker_starts_off_and_its_person_turns_it_on_and_off(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """BW-REQ-0826, BW-REQ-1213: Home Assistant's list, and the Person's choice for each."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    assert (await _view(client))["access"] == "unavailable", "Home Assistant lists none yet"
    _tracked(hass)
    view = await _view(client)
    assert view["access"] == "open" and view["blocker"] is None
    watch, phone = view["trackers"]
    assert (watch["allowed"], watch["reason"], watch["room"]) == (False, None, "Office")
    assert (phone["allowed"], phone["reason"], phone["room"]) == (False, "no_room", None)
    assert (await _choose(client, "high", tracker=PHONE))["error"]["code"] == (
        "tracker_not_available"
    )
    shown = await _choose(client, "high")
    assert shown["result"]["tracker_evidence"]["trackers"][0]["reliability"] == "high"
    assert [p.reliability for p in held_by(_trust(entry), SELF)] == ["high"]
    assert (await _choose(client, None))["success"]
    assert (await _choose(client, None))["success"], "off already"
    assert not held_by(_trust(entry), SELF)
    assert (await _choose(client, "low", tracker="device_tracker.elsewhere"))["error"]["code"] == (
        "tracker_not_on_person"
    )
    # Somebody else's are private, also from an administrator, who can't choose for them.
    _on_person(hass, OTHER, PHONE)
    assert await _view(client, OTHER) == {"access": "private"}
    for reliability in ("high", None):
        assert not (await _choose(client, reliability, OTHER, PHONE))["success"]


async def test_the_room_is_the_devices_own_never_a_proxys_or_a_remembered_one(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """A distance sensor names the proxy's Area; two rooms, or an old one, are no room."""
    await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    _tracked(hass)
    kitchen = ar.async_get(hass).async_get_area_by_name("Kitchen")
    assert kitchen is not None
    sensor = er.async_get(hass).async_get(AREA_SENSOR)
    assert sensor is not None
    _register(hass, "sensor.range", sensor.device_id)
    hass.states.async_set(
        "sensor.range", "2.1", {"area_id": kitchen.id, "unit_of_measurement": "m"}
    )
    _register(hass, "sensor.before", sensor.device_id, "watch_area_last_seen")
    hass.states.async_set("sensor.before", "Kitchen", {"area_id": kitchen.id})
    assert (await _watch(client))["room"] == "Office"
    # Away: still able to say, but saying nothing now.
    hass.states.async_set(AREA_SENSOR, "unknown", {"area_id": None})
    assert ((w := await _watch(client))["room"], w["reason"]) == (None, None)
    # A sensor that means another Area than its state reads as is not believed.
    hass.states.async_set(AREA_SENSOR, "Office", {"area_id": kitchen.id})
    assert (await _watch(client))["room"] is None
    # A sensor with no Area of its own, as from MQTT, is read by name.
    hass.states.async_set(AREA_SENSOR, "Office", {})
    assert (await _watch(client))["room"] == "Office"
    _register(hass, "sensor.second", sensor.device_id)
    hass.states.async_set("sensor.second", "Kitchen", {})
    assert (await _watch(client))["room"] is None


async def test_a_tracker_that_cannot_stand_for_one_person_is_not_available(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """On two People, or unknown to the registry, it is evidence of nobody."""
    await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    _tracked(hass)
    _on_person(hass, OTHER, WATCH)
    assert (await _watch(client))["reason"] == "shared"
    hass.states.async_set("device_tracker.legacy", "home")
    _register(hass, "device_tracker.alone", None)
    _on_person(hass, SELF, "device_tracker.legacy", "device_tracker.alone")
    legacy, alone = (await _view(client))["trackers"]
    assert (legacy["reason"], alone["reason"]) == ("not_registered", "no_room")


async def test_a_caretaker_chooses_and_the_person_may_still_stop_it(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-57, DL-262: by current delegated authority, recorded as the caretaker's own act."""
    entry, admin, members = await _family(hass, tmp_path, hass_ws_client, hass_admin_user)
    assert (await _assign(admin, ALEX))["success"]
    _tracked(hass, CHILD)
    caretaker = members[ALEX][1]
    assert (await _choose(caretaker, "moderate", CHILD))["success"]
    (held,) = held_by(_trust(entry), CHILD)
    event = _trust(entry)[SECTION_TRACKERS][held.key]["history"][-1]
    assert (event["basis"], event["caretaker"]) == ("caretaker", ALEX)
    assert (await _choose(caretaker, None, CHILD))["success"]
    assert (await _choose(caretaker, "moderate", CHILD))["success"]

    child = MockUser(name="synthetic child").add_to_hass(hass)
    state = hass.states.get(f"person.{CHILD}")
    assert state is not None
    hass.states.async_set(state.entity_id, "home", {**state.attributes, "user_id": child.id})
    token = await hass.auth.async_create_refresh_token(child, "https://example.com/app")
    own = await hass_ws_client(hass, hass.auth.async_create_access_token(token))
    assert (await _view(own, CHILD))["blocker"] == "caretaker_required"
    assert (await _choose(own, "high", CHILD))["error"]["code"] == "caretaker_required"
    assert (await _choose(own, None, CHILD))["success"]
    assert not held_by(_trust(entry), CHILD)


async def test_a_tracker_taken_off_the_person_loses_its_permission(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """BW-REQ-0826: Home Assistant decides which trackers they have, also while not running."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    _tracked(hass)
    assert (await _choose(client, "high"))["success"]
    # A Person who isn't loaded has not lost anything.
    state = hass.states.get(f"person.{SELF}")
    assert state is not None
    hass.states.async_set(state.entity_id, "unavailable", {"id": SELF})
    await hass.async_block_till_done()
    assert held_by(_trust(entry), SELF)
    hass.states.async_set(state.entity_id, "home", state.attributes)
    _on_person(hass, SELF, PHONE)
    await hass.async_block_till_done()
    (record,) = tracker_permissions(_trust(entry))
    assert (record.active, record.basis) == (False, "tracker_removed")
    # Put back, it needs a new choice.
    _on_person(hass, SELF, WATCH)
    await hass.async_block_till_done()
    assert not (await _watch(client))["allowed"]
    assert (await _choose(client, "high"))["success"]
    await hass.config_entries.async_unload(entry.entry_id)
    _on_person(hass, SELF, PHONE)
    await _restart(hass, entry)
    assert not held_by(_trust(entry), SELF)


async def test_a_deleted_persons_permission_ends(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-139: nothing of theirs stays in force without them."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    _tracked(hass)
    assert (await _choose(client, "high"))["success"]
    er.async_get(hass).async_remove(f"person.{SELF}")
    hass.states.async_remove(f"person.{SELF}")
    await hass.async_block_till_done()
    assert [p.basis for p in tracker_permissions(_trust(entry))] == ["person_removed"]


async def test_remove_behaveswell_setup_ends_it(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-228: a tracker alone is something to remove, and Home Assistant's list is untouched."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    _tracked(hass)
    assert (await _choose(client, "high"))["success"]
    response = await _ws(client, {"type": COMMAND_SETUP_RESET, "person_id": SELF})
    assert response["success"], response
    assert [p.basis for p in tracker_permissions(_trust(entry))] == ["setup_reset"]
    assert len((await _view(client))["trackers"]) == 2


async def test_nothing_is_said_or_changed_when_records_cannot_be_read_or_saved(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Fail closed: no choice is shown, taken or lost."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    _tracked(hass)
    content = entry.runtime_data.stores.stores[STORE_TRUST]._verified["content"]
    content[SECTION_TRACKERS] = []
    assert await _view(client) == {"access": "unavailable"}
    assert (await _choose(client, "high"))["error"]["code"] == "trust_unavailable"
    await async_reconcile_trackers(hass, entry)
    assert _trust(entry)[SECTION_TRACKERS] == []
    content[SECTION_TRACKERS] = {}
    assert (await _choose(client, "high"))["success"]
    _fail_trust_writes(entry, monkeypatch)
    assert (await _choose(client, None))["error"]["code"] == "not_saved"


# After a restore ----------------------------------------------------------------------------


async def test_a_restore_never_turns_a_tracker_on_again(home: Home) -> None:  # noqa: F811
    """BW-REQ-2012, DL-254: it stays off, its Person is told, and no administrator is."""
    _tracked(home.hass)
    assert (await _choose(home.admin, "high"))["success"]
    copied = await home.backup()
    assert (await _choose(home.admin, None))["success"]
    await home.hass.async_block_till_done()
    await home.restore(copied)
    assert not held_by(home.trust, SELF)
    assert (await _watch(home.admin))["restored_off"]
    assert ISSUE_CHANGES not in home.issues


async def test_one_given_again_waits_for_its_person(home: Home) -> None:  # noqa: F811
    """DL-254: paused, never for an administrator to decide, until its Person confirms it."""
    _tracked(home.hass)
    assert (await _choose(home.admin, "high"))["success"]
    copied = await home.backup()
    assert (await _choose(home.admin, None))["success"]
    assert (await _choose(home.admin, "high"))["success"]
    await home.hass.async_block_till_done()
    await home.restore(copied)
    assert (await _watch(home.admin))["paused"]
    assert ISSUE_CONSENT in home.issues and ISSUE_PAUSED not in home.issues
    assert (await _choose(home.admin, "high"))["success"]
    assert not (await _watch(home.admin))["paused"]
    assert not any(k[0].startswith("tracker~") for k in paused(home.trust))
