"""Vocabulary, Room Interaction and Merged Place rules for unusual and malformed input.

What Home Assistant does not report is never claimed, and what the household must choose is
never guessed (DL-162, DL-164, DL-169, DL-171). Synthetic data only.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from pytest_homeassistant.common import MockConfigEntry

from custom_components.htbw import commissioning as places
from custom_components.htbw import interaction, inventory, vocabulary
from custom_components.htbw.commissioning import CommissioningError, Holder
from custom_components.htbw.const import (
    RECORD_MERGED,
    RECORD_PLACE,
    InteractionFunction,
    ParticipationState,
    ReferenceType,
)
from custom_components.htbw.interaction import InteractionError
from custom_components.htbw.models import RoomInteractionFunctionAssignment
from custom_components.htbw.storage import PlaceRecord
from custom_components.htbw.vocabulary import VocabularyError, VocabularyGroup

LIGHT = "light.synthetic"
VOICE = InteractionFunction.VOICE_INPUT
SPEAKER = InteractionFunction.SPOKEN_RESPONSE_OUTPUT


def _assigned(ref: str, *, default: bool = False, **extra: Any) -> Any:
    return RoomInteractionFunctionAssignment(
        "den", VOICE, ReferenceType.ENTITY_ID, ref, is_default=default, **extra
    )


# Vocabulary ---------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "group",
    [
        {"name": 1, "capability": "lighting", "entity_ids": []},
        {"name": "Lamp", "capability": "lighting", "entity_ids": "light.x"},
        {"name": "Lamp", "capability": "lighting", "device_ids": [1]},
    ],
)
def test_a_malformed_stored_group_is_never_read(group: dict[str, Any]) -> None:
    """A stored group is used exactly or not at all."""
    with pytest.raises(TypeError):
        VocabularyGroup.from_dict(group)


def test_malformed_stored_vocabulary_is_never_read_as_empty() -> None:
    """Unreadable is not "nothing named"."""
    with pytest.raises(TypeError):
        vocabulary.load_groups({"vocabulary": {}})
    for names in ([], {"voice_input": 1}):
        with pytest.raises(TypeError):
            vocabulary.load_function_names({"function_names": names})


@pytest.mark.parametrize(
    ("groups", "code"),
    [
        ("text", "invalid"),
        (["text"], "invalid"),
        ([{"name": "x" * 500, "capability": "lighting", "entity_ids": []}], "name_too_long"),
        ([{"name": "Lamp", "capability": "lighting"}], "invalid"),
        ([{"name": "Lamp", "capability": "lighting", "entity_ids": "light.x"}], "invalid"),
        ([{"name": "Lamp", "capability": "lighting", "entity_ids": None}], "empty_group"),
        ([{"name": "Lamp", "capability": "lighting", "entity_ids": ["not an id"]}], "invalid"),
        ([{"name": "Lamp", "capability": "lighting", "device_ids": ["d1"]}], "ineligible"),
        ([{"name": "Tablet", "capability": "interface", "device_ids": ["d1"]}], "ineligible"),
    ],
)
async def test_a_malformed_submitted_group_is_refused(
    hass: HomeAssistant, groups: Any, code: str
) -> None:
    """The whole list is refused; nothing is corrected silently."""
    with pytest.raises(VocabularyError) as err:
        vocabulary.validate_groups(hass, groups, [])
    assert err.value.code == code


def test_function_names_are_checked_whole() -> None:
    """Only the four governed functions are named."""
    for bad, code in (
        ("text", "invalid"),
        ({"other": "Name"}, "invalid"),
        ({VOICE.value: "x" * 500}, "name_too_long"),
    ):
        with pytest.raises(VocabularyError) as err:
            vocabulary.validate_function_names(bad)
        assert err.value.code == code
    assert vocabulary.validate_function_names({VOICE.value: " "}) == {}


def test_only_the_shape_of_a_household_capability_is_one() -> None:
    """DL-242: a described, internal or oddly shaped identifier is not a derived one."""
    for name in ("lighting", "Not a slug", "automation", "light.color", "sensor.A B"):
        assert not vocabulary.is_derived_id(name)
    assert vocabulary.capability_definition("Not a slug") is None


async def test_a_capability_needs_what_home_assistant_reports(hass: HomeAssistant) -> None:
    """DL-164, DL-169: an unknown entity or device, or a disabled one, has no capability."""
    entry = MockConfigEntry(domain="mobile_app")
    other = MockConfigEntry(domain="synthetic")
    entry.add_to_hass(hass)
    other.add_to_hass(hass)
    devices = dr.async_get(hass)
    phone = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("m", "1")})
    lamp = devices.async_get_or_create(config_entry_id=other.entry_id, identifiers={("s", "1")})
    assert vocabulary.device_capable(hass, phone.id, "interface")
    assert not vocabulary.device_capable(hass, lamp.id, "interface")
    assert not vocabulary.device_capable(hass, phone.id, "lighting")
    assert not vocabulary.device_capable(hass, "unknown", "interface")
    kept = [r for e in inventory.build_inventory(hass)["integrations"] for r in e["resources"]]
    assert [r["id"] for r in kept if r["kind"] == "device"] == [phone.id]
    devices.async_update_device(phone.id, disabled_by=dr.DeviceEntryDisabler.USER)
    assert not vocabulary.device_capable(hass, phone.id, "interface")
    assert not vocabulary.entity_capable(hass, LIGHT, "lighting")
    assert not vocabulary.entity_capable(hass, LIGHT, "Not a slug")
    assert vocabulary.entity_operations(hass, LIGHT, "lighting") == []
    registry = er.async_get(hass)
    hidden = registry.async_get_or_create(
        "light", "synthetic", "1", hidden_by=er.RegistryEntryHider.USER
    )
    internal = registry.async_get_or_create("automation", "synthetic", "2")
    assert inventory.entity_status(hass, hidden)[0] == "hidden"
    assert inventory.entity_status(hass, internal)[0] == "not_household"


# Room Interaction ---------------------------------------------------------------------------
def test_two_marked_defaults_are_no_default() -> None:
    """DL-169: the household chooses; nothing is picked for it."""
    both = [_assigned("assist_satellite.a", default=True), _assigned("assist_satellite.b")]
    assert interaction.resolve_default(both, VOICE) == (
        ReferenceType.ENTITY_ID,
        "assist_satellite.a",
    )
    both[1] = _assigned("assist_satellite.b", default=True)
    assert interaction.resolve_default(both, VOICE) is None


async def test_a_default_that_is_not_a_clear_choice_is_refused(hass: HomeAssistant) -> None:
    """DL-171: a default names one selected, commissioned reference of its own function."""
    ref = "assist_satellite.a"
    stored, chosen = [_assigned(ref)], {"voice_input": [ref]}
    field = next(
        f
        for f, pair in interaction.FIELD_REFERENCES.items()
        if pair == (VOICE, ReferenceType.ENTITY_ID)
    )
    chosen = {field: [ref]}

    def refused(raw: Any, code: str, selections: Any = chosen) -> None:
        with pytest.raises(InteractionError) as err:
            interaction.validate_interaction(hass, stored, selections, [], raw)
        assert err.value.code == code

    refused("text", "invalid")
    refused({"unknown": None}, "invalid")
    refused({SPEAKER.value: None}, "no_default")
    refused({VOICE.value: None}, "invalid", {field: []})
    refused({VOICE.value: "text"}, "invalid")
    refused({VOICE.value: {"field": "other", "id": ref}}, "invalid")
    refused({SPEAKER.value: {"field": field, "id": ref}}, "invalid")
    refused({VOICE.value: {"field": field, "id": ref}}, "not_commissioned")


def test_removing_a_default_keeps_its_record_and_clears_every_mark() -> None:
    """DL-169: the function then needs a replacement; no record disappears."""
    first, second = _assigned("a.1", default=True), _assigned("a.2")
    stray = _assigned("a.3", default=True)
    ((kept, other, cleared),) = interaction.apply_defaults(
        [[first, second, stray]], [first, second], {VOICE: None}
    )
    assert kept.participation_state is ParticipationState.NOT_SELECTED
    assert other == second
    assert cleared.participation_state is ParticipationState.PARTICIPATING
    assert not (kept.is_default or cleared.is_default)


async def test_a_device_serves_a_role_only_through_an_enabled_entity(hass: HomeAssistant) -> None:
    """DL-169: the role's own native rule."""
    entry = MockConfigEntry(domain="synthetic")
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("s", "1")}
    )
    field = next(
        f
        for f, pair in interaction.FIELD_REFERENCES.items()
        if pair == (VOICE, ReferenceType.DEVICE_ID)
    )
    assert not interaction.role_eligible(hass, VOICE, field, device.id)
    er.async_get(hass).async_get_or_create(
        "assist_satellite", "synthetic", "1", device_id=device.id
    )
    assert interaction.role_eligible(hass, VOICE, field, device.id)


# Places and Merged Places -------------------------------------------------------------------
def _record(kind: str, key: str, title: str, **data: Any) -> PlaceRecord:
    return PlaceRecord(kind, key, key, title, data)


def _entry(*records: PlaceRecord) -> Any:
    return SimpleNamespace(runtime_data=SimpleNamespace(records=list(records)))


def test_a_malformed_place_record_is_never_read_as_configured() -> None:
    """Unreadable stays unreadable, and is listed as such."""
    with pytest.raises(TypeError):
        places.load_holder("den", _record(RECORD_PLACE, "den", "Den", room_id=1))
    with pytest.raises(TypeError):
        places.parse_merged(_record(RECORD_PLACE, "den", "Den", room_id="den"))
    damaged = _record(RECORD_MERGED, "merged~x", "Great", area_ids="den")
    assert places.merged_places(_entry(damaged)) == [(damaged, None)]
    assert places.merged_by_area(_entry(damaged)) == {}


async def test_a_merge_the_rules_do_not_allow_is_refused(hass: HomeAssistant) -> None:
    """DL-162: two or more known Areas on one Floor, each in one Merged Place at most."""
    floors, areas = fr.async_get(hass), ar.async_get(hass)
    ground, upper = floors.async_create("Ground"), floors.async_create("Upper")
    den = areas.async_create("Den", floor_id=ground.floor_id).id
    study = areas.async_create("Study", floor_id=ground.floor_id).id
    loft = areas.async_create("Loft", floor_id=upper.floor_id).id
    shed = areas.async_create("Shed").id
    taken = _entry(_record(RECORD_MERGED, "merged~x", "Great", area_ids=[study]))
    for entry, members, code in (
        (_entry(), "text", "invalid"),
        (_entry(), [den, den], "too_few"),
        (_entry(), [den, "gone"], "unknown_area"),
        (taken, [den, study], "already_merged"),
        (_entry(), [den, shed], "no_floor"),
        (_entry(), [den, loft], "floor_mismatch"),
    ):
        with pytest.raises(CommissioningError) as err:
            places.validate_merge(hass, entry, members)
        assert err.value.code == code
    for name, code in ((" ", "name_required"), ("x" * 500, "name_too_long"), ("GREAT", "taken")):
        with pytest.raises(CommissioningError, match=code):
            places.validate_name(taken, name)
    assert places.merged_floor(hass, [den, loft]) == (None, ["floors_differ"])
    assert places.merged_floor(hass, [den, "gone"])[1] == ["member_missing", "too_few_members"]


async def test_one_name_for_two_things_in_a_room_is_refused(hass: HomeAssistant) -> None:
    """A name means one thing in one Room."""
    hass.states.async_set(LIGHT, "on")
    twice = [
        VocabularyGroup("Lamp", "lighting", (LIGHT,)),
        VocabularyGroup("lamp", "lighting", ("light.b",)),
    ]
    with pytest.raises(CommissioningError, match="vocabulary_conflict"):
        places.save_place(hass, [Holder("den", "den", None)], None, {}, twice, {})


def test_unmerging_places_everything_where_the_household_said() -> None:
    """DL-162: every item is placed, none is guessed, and no name is overwritten."""
    voice = "assist_satellite.a"
    groups = [
        VocabularyGroup("Lamp", "lighting", (LIGHT, "light.b")),
        VocabularyGroup("Tablet", "interface", (), ("d1", "d2")),
    ]
    overlay = Holder("merged~x", "merged~x", None, assignments=[_assigned(voice)], groups=groups)
    den = Holder("den", "den", None, assignments=[_assigned(voice)])
    study = Holder("study", "study", None)
    members = [den, study]
    everywhere = {item.key: places.DESTINATION_ALL for item in places.unmerge_items(overlay)}

    def plan(destinations: Any, holders: Any = members, exists: bool = True) -> Any:
        return places.plan_unmerge(holders, overlay, destinations, lambda _area: exists)

    for destinations, code in (
        ("text", "invalid"),
        ({}, "destination_required"),
        (dict.fromkeys(everywhere, "attic"), "invalid_destination"),
    ):
        with pytest.raises(CommissioningError) as err:
            plan(destinations)
        assert err.value.code == code
    with pytest.raises(CommissioningError, match="no_member"):
        plan(everywhere, exists=False)
    clash = Holder(
        "den", "den", None, groups=[VocabularyGroup("lamp", "media", ("media_player.x",))]
    )
    with pytest.raises(CommissioningError, match="vocabulary_conflict"):
        plan(everywhere, [clash])
    result = plan(everywhere)
    for holder in result:
        assert len(holder.assignments) == 1
        assert [g.targets for g in holder.groups] == [(LIGHT, "light.b"), ("d1", "d2")]
    assert den.groups == [], "the plan changes nothing until it is saved"


def test_other_names_go_with_what_is_unmerged() -> None:
    """BW-REQ-2578: kept, unless the Place already calls something else that."""
    named = VocabularyGroup("Lamp", "lighting", (LIGHT,), (), ("Light", "Glow"))
    overlay = Holder("merged~x", "merged~x", None, groups=[named])
    den = Holder("den", "den", None, groups=[VocabularyGroup("Glow", "media", ("media_player.x",))])
    everywhere = {item.key: places.DESTINATION_ALL for item in places.unmerge_items(overlay)}
    planned = places.plan_unmerge(
        [den, Holder("study", "study", None)], overlay, everywhere, lambda _area: True
    )
    assert [[(g.name, g.also_called) for g in holder.groups] for holder in planned] == [
        [("Glow", ()), ("Lamp", ("Light",))],
        [("Lamp", ("Light", "Glow"))],
    ]
