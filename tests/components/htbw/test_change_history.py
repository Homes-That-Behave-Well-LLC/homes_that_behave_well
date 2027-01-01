"""What each Save changed, and only that (DL-279; WP-30B).

Verifies BW-REQ-2533 to 2536: one record for each Save, with what was different before and
after, in the same verified write. Synthetic data only.
"""

from __future__ import annotations

import copy
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar

from custom_components.htbw.change_history import (
    HISTORY_LIMIT,
    SavedBy,
    change_history,
    compare,
    native_label,
    recorded,
)
from custom_components.htbw.commissioning import CommissioningError
from custom_components.htbw.concierge_profiles import (
    ConciergeError,
    apply_profile,
    person_key,
)
from custom_components.htbw.household import async_commit
from custom_components.htbw.household_roles import apply_role_changes, new_role_id
from custom_components.htbw.person_setup import apply_setup
from custom_components.htbw.placement import apply_placements, mark_new
from custom_components.htbw.storage import put

from .conftest import household_entry, room_record

AT = "2026-01-01T00:00:00+00:00"
BY = SavedBy("synthetic-user", AT)
WHO = {"actor": "synthetic-user", "at": AT}


def _label(reference: str) -> str:
    return f"the {reference}"


def _change(
    field: str, before: Any, after: Any, name: str | None = None, item: str | None = None
) -> dict[str, Any]:
    return {"field": field, "name": name, "item": item, "before": before, "after": after}


def _lamp(name: str, *entities: str, capability: str = "lighting") -> dict[str, Any]:
    return {"name": name, "capability": capability, "entity_ids": list(entities)}


def _used(function: str, reference: str, **more: Any) -> dict[str, Any]:
    return {
        "function": function,
        "reference_id": reference,
        "participation_state": "participating",
        **more,
    }


def _den(**data: Any) -> dict[str, Any]:
    return {"places": {"den": {"id": "place~1", "title": "Den", "data": {"room_id": "d", **data}}}}


def _diff(before: dict[str, Any], after: dict[str, Any], subject: str) -> list[dict[str, Any]]:
    changed = compare(before, after, _label)
    assert set(changed) <= {subject}, "nothing else changed"
    return changed.get(subject, [])


def test_a_rooms_vocabulary_says_only_what_is_different() -> None:
    """BW-REQ-2533, BW-REQ-2534: added, removed, renamed and re-pointed; the rest is left out."""
    before = _den(
        vocabulary=[
            _lamp("Humiditiy", "h", capability="humidity"),
            _lamp("Lamp", "a"),
            _lamp("Old", "b"),
            _lamp("Same", "c"),
        ]
    )
    after = _den(
        vocabulary=[
            _lamp("Humidity", "h", capability="humidity"),
            _lamp("Lamp", "a", "z"),
            _lamp("Same", "c"),
            _lamp("Fan", "f", capability="fans"),
        ]
    )
    assert _diff(before, after, "place:den") == [
        _change("vocabulary_name", "Humiditiy", "Humidity", "Humidity", "humidity"),
        _change("vocabulary", ["the a"], ["the a", "the z"], "Lamp", "lighting"),
        _change("vocabulary", None, ["the f"], "Fan", "fans"),
        _change("vocabulary", ["the b"], None, "Old", "lighting"),
    ]
    # Only the capital letter: still a rename. Another order: nothing.
    upper = _den(vocabulary=[_lamp("LAMP", "z", "a")])
    lower = _den(vocabulary=[_lamp("Lamp", "a", "z")])
    assert _diff(lower, upper, "place:den") == [
        _change("vocabulary_name", "Lamp", "LAMP", "LAMP", "lighting")
    ]
    assert compare(after, copy.deepcopy(after), _label) == {}


def test_other_names_are_a_change_of_their_own() -> None:
    """BW-REQ-2578: added, changed and removed with the entry's name; also after a rename."""
    plain = _den(vocabulary=[_lamp("Shade", "a")])
    named = _den(vocabulary=[_lamp("Shade", "a") | {"also_called": ["Blind"]}])
    moved = _den(vocabulary=[_lamp("Cover", "a") | {"also_called": ["Blind", "Curtain"]}])
    assert _diff(plain, named, "place:den") == [
        _change("vocabulary_also", None, ["Blind"], "Shade")
    ]
    assert _diff(named, plain, "place:den") == [
        _change("vocabulary_also", ["Blind"], None, "Shade")
    ]
    assert _diff(named, moved, "place:den") == [
        _change("vocabulary_name", "Shade", "Cover", "Cover", "lighting"),
        _change("vocabulary_also", ["Blind"], ["Blind", "Curtain"], "Cover"),
    ]
    assert _diff(_den(vocabulary=[]), named, "place:den") == [
        _change("vocabulary", None, ["the a"], "Shade", "lighting"),
        _change("vocabulary_also", None, ["Blind"], "Shade"),
    ]


def test_the_rest_of_a_rooms_setup() -> None:
    """BW-REQ-2534: interaction, sources, names and postures; dates alone are no change."""
    before = _den(assignments=[_used("listen", "m", updated_at="1")])
    assert _diff(before, _den(assignments=[_used("listen", "m", updated_at="2")]), "x") == []
    after = _den(
        assignments=[
            _used("listen", "m"),
            _used("listen", "n", is_default=True),
            _used("speak", "s", participation_state="excluded"),
        ],
        function_names={"listen": "Ears"},
        environment_authority={"carbon_dioxide": "co2"},
        room_postures=True,
    )
    assert _diff(before, after, "place:den") == [
        _change("function_name", None, "Ears", item="listen"),
        _change("interaction", ["the m"], ["the m", "the n"], item="listen"),
        _change("interaction_default", None, "the n", item="listen"),
        _change("environment_source", None, "the co2", item="carbon_dioxide"),
        _change("room_postures", False, True),
    ]
    merged = {"merged": {"merged~1": {"title": "Great", "data": {"area_ids": ["den", "hall"]}}}}
    assert _diff({}, merged, "place:merged~1") == [
        _change("place_setup", False, True),
        _change("merged_name", None, "Great"),
        _change("merged_areas", None, ["the den", "the hall"]),
    ]
    assert _diff(merged, {}, "place:merged~1")[0] == _change("place_setup", True, False)


def test_the_homes_setup() -> None:
    """BW-REQ-2534: vocabulary, AI source, where each capability belongs, and roles."""
    before: dict[str, Any] = {}
    after: dict[str, Any] = {
        "home_resources": {
            "vocabulary": [{"name": "Outside", "capability": "weather", "resources": ["w"]}],
            "ai_source": ["ai"],
            "changed": WHO,
        }
    }
    apply_placements(after, changes={"news": "home"}, **WHO)
    mark_new(after, ["sensor.new"], **WHO)
    role = new_role_id()
    apply_role_changes(
        after,
        adds={role: "Nanny"},
        renames={"guest": "Visitor"},
        retires=[],
        assigned=set(),
        eligibility={role: True},
        **WHO,
    )
    assert sorted(_diff(before, after, "home"), key=str) == sorted(
        [
            _change("vocabulary", None, ["the w"], "Outside", "weather"),
            _change("ai_source", None, ["the ai"]),
            _change("belongs_to", None, "home", item="news"),
            _change("role", None, "Nanny", "Nanny"),
            _change("role_caretaker", None, True, "Nanny"),
            _change("role", "Guest", "Visitor", "Visitor"),
        ],
        key=str,
    )
    retired = copy.deepcopy(after)
    apply_role_changes(
        retired, adds={}, renames={}, retires=[role], assigned=set(), eligibility={}, **WHO
    )
    assert _diff(after, retired, "home") == [_change("role", "Nanny", None, "Nanny")]


def test_a_personas_words_are_never_copied() -> None:
    """BW-REQ-2535: that they changed is said, and nothing of what they say."""
    key, words = person_key("alex"), "Synthetic private words"
    contents: list[dict[str, Any]] = [{}]
    for changes in (
        {"persona": words},
        {"persona": f"{words}, again"},
        {"persona": None, "voice": {"engine": "e", "language": "en", "voice": "fable"}},
        {"voice": None},
    ):
        contents.append(copy.deepcopy(contents[-1]))
        apply_profile(contents[-1], key=key, changes=changes, **WHO)
    found = [_diff(a, b, "person:alex") for a, b in zip(contents, contents[1:], strict=False)]
    assert found == [
        [_change("persona", "suggested", "own")],
        [_change("persona", "own", "own_changed")],
        [_change("persona", "own", "suggested"), _change("voice", None, "fable")],
        [_change("voice", "fable", None)],
    ]
    assert words not in str(found)
    apply_setup(contents[0], person_id="alex", changes={"minor": True}, **WHO)
    assert _diff({}, contents[0], "person:alex") == [_change("minor", False, True)]
    named = copy.deepcopy(contents[0])
    named["home_resources"] = {"web_search": True, "changed": {"at": "x", "actor": "y"}}
    before = copy.deepcopy(named)
    chosen = {"by_name": True, "preferred_name": "Al", "web_search": True}
    apply_profile(named, key=key, changes=chosen, **WHO)
    assert _diff(before, named, "person:alex") == [
        _change("web_search", False, True),
        _change("by_name", False, True),
        _change("preferred_name", None, "Al"),
    ]
    assert _change("web_search", False, True) in _diff(contents[0], before, "home")
    quiet = copy.deepcopy(named)
    talk = {"say": True, "music": True, "room": False, "first": True}
    apply_profile(quiet, key=key, changes={"music_talk": talk}, **WHO)
    assert _diff(named, quiet, "person:alex") == [
        _change("music_room", True, False),
        _change("music_first", False, True),
    ]
    with pytest.raises(ConciergeError):
        apply_profile(quiet, key=key, changes={"music_talk": {"say": True}}, **WHO)
    guest: dict[str, Any] = {}
    apply_profile(guest, key="guest", changes={"persona": words}, **WHO)
    assert _diff({}, guest, "home") == [_change("persona", "suggested", "own", "Guest")]
    music = copy.deepcopy(guest)
    evening = {"uri": "library://playlist/1", "name": "Evening"}
    apply_profile(music, key="guest", changes={"playlist": evening, "music_talk": talk}, **WHO)
    assert _diff(guest, music, "home") == [
        _change("house_playlist", None, "Evening"),
        _change("music_room", True, False, "Guest"),
        _change("music_first", False, True, "Guest"),
    ]


def test_the_latest_are_kept_and_nothing_different_is_no_record() -> None:
    """BW-REQ-2536: bounded for each subject."""
    content = _den()
    recorded(lambda c: None, BY, _label)(content)
    recorded(lambda c: c.update(_den(room_postures=True)), None, _label)(content)
    assert change_history(content) == {}
    for n in range(HISTORY_LIMIT + 1):
        by = SavedBy("synthetic-user", f"save {n}", via="place:den")

        def _toggle(c: dict[str, Any], on: bool = n % 2 == 1) -> str:
            c["places"]["den"]["data"]["room_postures"] = on
            return "kept"

        assert recorded(_toggle, by, _label)(content) == "kept"
    saves = change_history(content)["place:den"]
    assert len(saves) == HISTORY_LIMIT
    assert (saves[0]["at"], saves[-1]["at"]) == ("save 1", f"save {HISTORY_LIMIT}")
    assert saves[0]["via"] is None, "a page isn't made through itself"


def test_a_malformed_history_is_refused() -> None:
    """BW-REQ-2532: read whole or not at all."""
    save = {**WHO, "basis": None, "via": None, "changes": [_change("minor", False, True)]}
    assert change_history({"change_history": {"home": [save]}})
    for broken in (
        [],
        {"home": {}},
        {"home": [{**save, "extra": 1}]},
        {"home": [{**save, "at": ""}]},
        {"home": [{**save, "changes": []}]},
        {"home": [{**save, "changes": [_change("minor", 1.5, True)]}]},
    ):
        with pytest.raises(ValueError):
            change_history({"change_history": broken})


async def test_a_save_that_is_not_made_is_not_recorded(hass: HomeAssistant) -> None:
    """BW-REQ-2533: recorded in the same verified write, so never for a failed one."""
    den = ar.async_get(hass).async_create("Synthetic Den")
    entry = household_entry(rooms=[room_record(den.id, "Synthetic Den", [])])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    (record,) = entry.runtime_data.records
    store = entry.runtime_data.stores.household
    changed = put(
        type(record)(
            record.kind,
            record.key,
            record.record_id,
            record.title,
            {**record.data, "room_postures": True},
        ),
        record,
    )
    with (
        patch.object(store, "_async_write_verified", return_value=False),
        pytest.raises(CommissioningError),
    ):
        await async_commit(hass, entry, [changed], by=BY)
    assert change_history(store.document["content"]) == {}
    await async_commit(hass, entry, [changed], by=BY)
    (save,) = change_history(store.document["content"])[f"place:{den.id}"]
    assert save["changes"] == [_change("room_postures", False, True)]


async def test_names_are_home_assistants_own(hass: HomeAssistant) -> None:
    """BW-REQ-2534: kept as they are called at the time."""
    label = native_label(hass)
    hass.states.async_set("light.lamp", "on", {"friendly_name": "Floor Lamp"})
    den = ar.async_get(hass).async_create("Synthetic Den")
    entry = household_entry()
    entry.add_to_hass(hass)
    assert label("light.lamp") == "Floor Lamp"
    assert label(den.id) == "Synthetic Den"
    assert label(entry.entry_id) == entry.title
    assert label("gone") == "gone"
