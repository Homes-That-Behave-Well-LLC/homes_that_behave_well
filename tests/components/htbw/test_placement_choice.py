"""Where a capability belongs, as the household chose it in Capability permissions (DL-247).

An administrator may choose Home, Person, Room or Ignore for any capability, or leave what
BehavesWell suggests (DL-246). The choice grants nothing and removes no stored permission.
Synthetic data only.
"""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.function_permissions import (
    FunctionOutcome,
    evaluate_function,
    function_permissions,
)
from custom_components.htbw.placement import apply_placements, placements
from custom_components.htbw.subjects import _capability_candidates, room_capabilities
from custom_components.htbw.websocket import (
    COMMAND_ROOMS_CREATE,
    COMMAND_SETTINGS_CAPABILITIES_REFRESH,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
)

from .test_conversation_agents import _call, _ok, ai  # noqa: F401
from .test_person_reset import _content, client  # noqa: F401

EVENT = {"at": "2026-01-01T00:00:00+00:00", "actor": "synthetic-admin"}


def _light(hass: HomeAssistant, area: str | None = None) -> er.RegistryEntry:
    registry = er.async_get(hass)
    entry = registry.async_get_or_create("light", "synthetic", "lamp", original_name="Lamp")
    return registry.async_update_entity(entry.entity_id, name="Lamp", area_id=area)


def _function(view: dict[str, Any], function: str) -> dict[str, Any]:
    found: dict[str, Any] = next(f for f in view["functions"] if f["function"] == function)
    return found


def test_a_choice_is_kept_with_who_made_it_and_can_go_back_to_the_suggestion() -> None:
    """BW-REQ-2412: the record itself; an unchanged choice keeps its evidence."""
    content: dict[str, Any] = {}
    apply_placements(content, changes={"lighting": "home"}, **EVENT)
    apply_placements(content, changes={"lighting": "home"}, actor="other", at="later")
    assert content["capability_placement"] == {"lighting": {"place": "home", "changed": EVENT}}
    apply_placements(content, changes={"lighting": None}, **EVENT)
    assert placements(content) == {}
    with pytest.raises(ValueError, match="Unknown place"):
        apply_placements(content, changes={"lighting": "garage"}, **EVENT)
    for bad in ([], {"lighting": "home"}, {"lighting": {"place": "garage", "changed": EVENT}}):
        with pytest.raises(ValueError, match="Malformed"):
            placements({"capability_placement": bad})


async def test_an_administrator_chooses_and_nothing_is_granted_or_removed(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """BW-REQ-2412: saved with Capability permissions; the stored permissions are untouched."""
    _light(hass)
    await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    either = {"view": ["household", "guest"], "control": ["household"]}
    await _ok(client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": {"lighting": either}})
    held = _content(setup_integration, STORE_TRUST)
    before = function_permissions(held)
    first = _function(await _ok(client, {"type": COMMAND_SETTINGS_ROLES_GET}), "lighting")
    assert (first["scopes"], first["place"]) == (["place"], None)
    saved = await _ok(
        client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "placements": {"lighting": "home"}}
    )
    assert _function(saved, "lighting")["place"] == "home"
    assert function_permissions(_content(setup_integration, STORE_TRUST)) == before
    back = await _ok(
        client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "placements": {"lighting": None}}
    )
    assert _function(back, "lighting")["place"] is None


async def test_ignoring_asks_first_when_access_is_lost_and_permits_nothing(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """DL-247 with DL-239 clause 8: reviewed, not in effect while ignored, then back again."""
    den = ar.async_get(hass).async_create("Den").id
    lamp = _light(hass, den)
    await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    either = {"view": ["household", "guest"], "control": ["household"]}
    save = {"permissions": {"lighting": either}, "placements": {"lighting": None}}
    await _ok(client, {"type": COMMAND_SETTINGS_ROLES_SAVE, **save})
    # Only what is set up somewhere can be lost (DL-273).
    group = {"name": "Lamp", "capability": "lighting", "entity_ids": [lamp.entity_id]}
    await _ok(client, {"type": COMMAND_ROOMS_CREATE, "area_id": den, "vocabulary": [group]})

    def _guest() -> FunctionOutcome:
        return evaluate_function(
            _content(setup_integration, STORE_HOUSEHOLD),
            _content(setup_integration, STORE_TRUST),
            {"lighting": {"view"}},
            resolved_person_id=None,
            function="lighting",
            operation="view",
        ).outcome

    ignore = {"type": COMMAND_SETTINGS_ROLES_SAVE, "placements": {"lighting": "ignore"}}
    review = (await _ok(client, ignore))["access_review"]
    assert None in {p["person_id"] for p in review["people"]}
    assert _guest() is FunctionOutcome.ROLE_PERMITS, "nothing changes until confirmed"
    await _ok(client, {**ignore, "confirmed_review": review["digest"]})
    assert _guest() is FunctionOutcome.FUNCTION_IGNORED
    await _ok(client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "placements": {"lighting": None}})
    assert _guest() is FunctionOutcome.ROLE_PERMITS


async def test_a_room_is_offered_what_the_household_gave_to_rooms(hass: HomeAssistant) -> None:
    """DL-247: Home, Person and Ignore take it out of Rooms; Room brings anything in."""
    den = ar.async_get(hass).async_create("Den").id
    lamp = _light(hass, den)
    calendar = er.async_get(hass).async_get_or_create("calendar", "synthetic", "family")
    offered = _capability_candidates(hass, {den}, {})
    assert [o["id"] for o in offered["lighting"]] == [lamp.entity_id]
    assert "calendar" not in offered
    for place in ("home", "person", "ignore"):
        assert "lighting" not in _capability_candidates(hass, {den}, {}, {"lighting": place})
    chosen = {"calendar": "place"}
    assert room_capabilities(hass, chosen)[0] == ("calendar",)
    moved = _capability_candidates(hass, {den}, {}, chosen)
    assert [o["id"] for o in moved["calendar"]] == [calendar.entity_id]


async def test_only_a_known_capability_and_place_are_accepted(client: Any) -> None:  # noqa: F811
    """BW-REQ-2412: Room Posture has its own setup, and an unknown place is refused."""
    for wrong in ({"room_posture": "home"}, {"Not A Capability": "home"}, {"lighting": "garage"}):
        response = await _call(client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "placements": wrong})
        assert not response["success"]
