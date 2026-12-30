"""Permission Change Impact Review (WP-24; DL-239 clause 8; #225).

A change that removes access somebody has now is answered with who loses what and changes
nothing until exactly that is confirmed. Synthetic data only.
"""

from __future__ import annotations

import copy
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from pytest_homeassistant.common import CLIENT_ID, MockConfigEntry, MockUser
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw import person_lifecycle
from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.person_connections import connections
from custom_components.htbw.person_setup import relationships
from custom_components.htbw.websocket import (
    COMMAND_CARETAKER_ASSIGN,
    COMMAND_CONCIERGE_SAVE,
    COMMAND_CONNECTIONS_SAVE,
    COMMAND_ROOMS_CREATE,
    COMMAND_SETTINGS_CAPABILITIES_REFRESH,
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_ROLES_SAVE,
    COMMAND_SETUP_UPDATE,
)

from .access_review import confirming
from .test_conversation_agents import _agents, _call, _ok, ai  # noqa: F401
from .test_home_resources import _entity
from .test_person_reset import ALEX, SAM, _content, client  # noqa: F401
from .test_person_setup import _person

ROBIN = "synthetic_robin"


async def _permit(client: Any, function: str, *roles: str, **extra: Any) -> dict[str, Any]:  # noqa: F811
    """One capability's viewers and controllers."""
    held = {"view": list(roles), "control": list(roles)}
    return await _call(
        client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": {function: held}, **extra}
    )


async def _role(client: Any, person_id: str, role: str | None, **extra: Any) -> dict[str, Any]:  # noqa: F811
    return await _call(
        client,
        {"type": COMMAND_SETUP_UPDATE, "person_id": person_id, "household_role": role, **extra},
    )


def _people(response: dict[str, Any]) -> dict[str | None, dict[str, Any]]:
    assert response["success"], response
    return {p["person_id"]: p for p in response["result"]["access_review"]["people"]}


def _stored(entry: MockConfigEntry) -> tuple[Any, Any]:
    return copy.deepcopy((_content(entry, STORE_HOUSEHOLD), _content(entry, STORE_TRUST)))


async def test_a_role_change_says_what_is_lost_and_waits_for_confirmation(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    ai: MockConfigEntry,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """BW-REQ-2343: named first, changed only when confirmed, and nothing private deleted."""
    calendar = _entity(hass, "calendar.alex")
    either = {"view": ["household"], "control": []}
    await _ok(client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": {"calendar": either}})
    await _ok(
        client,
        {
            "type": COMMAND_CONNECTIONS_SAVE,
            "person_id": ALEX,
            "vocabulary": [{"name": "Work", "capability": "calendar", "resources": [calendar]}],
        },
    )
    await _ok(
        client,
        {"type": COMMAND_CONCIERGE_SAVE, "person_id": ALEX, "changes": {"persona": "Be brief."}},
    )
    assert set(_agents(ai)) == {ALEX, SAM}
    before = _stored(setup_integration)

    asked = await _role(client, ALEX, None)
    people = _people(asked)
    assert set(people) == {ALEX}
    lost = {c["function"]: c["lost"] for c in people[ALEX]["capabilities"]}
    assert lost["calendar"] == ["view"] and "control" in lost["ai_conversation"]
    assert people[ALEX]["connections"] == ["calendar"] and people[ALEX]["agent"] is True
    assert _stored(setup_integration) == before and set(_agents(ai)) == {ALEX, SAM}

    # Confirming anything but this review asks again and still changes nothing.
    assert ALEX in _people(await _role(client, ALEX, None, confirmed_review="other"))
    assert _stored(setup_integration) == before

    digest = asked["result"]["access_review"]["digest"]
    saved = await _role(client, ALEX, None, confirmed_review=digest)
    assert saved["success"] and "access_review" not in saved["result"]
    await hass.async_block_till_done()
    assert set(_agents(ai)) == {SAM}
    (kept,) = connections(_content(setup_integration, STORE_TRUST))
    assert kept.active, "the connection stays, unused"
    assert "Be brief." in str(_content(setup_integration, STORE_HOUSEHOLD))


async def test_a_permission_change_names_everybody_affected_guest_included(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """DL-239 clause 8: every Person holding the role, and Guest when its role loses it."""
    assert (await _permit(client, "ai_conversation", "household", "guest"))["success"]
    before = _stored(setup_integration)
    asked = await _permit(client, "ai_conversation")
    assert set(_people(asked)) == {None, ALEX, SAM}
    assert _stored(setup_integration) == before
    # What was confirmed must still be what is lost: Alex's role changed meanwhile.
    stale = asked["result"]["access_review"]["digest"]
    assert (await _call(client, {"type": COMMAND_SETUP_UPDATE, "person_id": ALEX, "minor": True}))[
        "success"
    ]
    guest_only = await _permit(client, "ai_conversation", "household")
    assert set(_people(guest_only)) == {None}
    assert None in _people(
        await _permit(client, "ai_conversation", "household", confirmed_review=stale)
    )


async def test_giving_access_or_renaming_asks_nothing(client: Any) -> None:  # noqa: F811
    """DL-239 clause 8: only a loss is reviewed; so is nothing Home Assistant doesn't have."""
    for response in (
        await _permit(client, "ai_conversation", "household", "guest"),
        await _permit(client, "not_installed_here", "household"),
        await _call(
            client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "renames": {"household": "Family"}}
        ),
    ):
        assert "access_review" not in (response.get("result") or {})


async def test_only_what_is_set_up_is_a_loss_and_the_review_says_where(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """BW-REQ-2343, DL-273: one that was only offered is ignored without a question."""
    lamp = _entity(hass, "light.lamp")
    mine, homes = _entity(hass, "calendar.alex"), _entity(hass, "calendar.home")
    either = {"view": ["household", "guest"], "control": ["household"]}
    await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    both = {"calendar": either, "lighting": either}

    def _choice(calendar: str | None, lamps: str | None) -> dict[str, Any]:
        placed = {"calendar": calendar, "lighting": lamps}
        return {"type": COMMAND_SETTINGS_ROLES_SAVE, "placements": placed}

    async def _place(calendar: str | None, lamps: str | None) -> dict[str, Any]:
        return await _call(client, _choice(calendar, lamps))

    chosen = await _place("person", "place")
    assert "access_review" not in chosen["result"]
    await _ok(client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": both})
    ignored = await _place("ignore", "ignore")
    assert ignored["success"] and "access_review" not in ignored["result"]
    await _place("person", "place")

    # Alex's own calendar is Alex's loss alone; a lamp in a Place is everybody's.
    await _ok(
        client,
        {
            "type": COMMAND_CONNECTIONS_SAVE,
            "person_id": ALEX,
            "vocabulary": [{"name": "Work", "capability": "calendar", "resources": [mine]}],
        },
    )
    asked = await _place("ignore", "place")
    assert set(_people(asked)) == {ALEX}
    (where,) = asked["result"]["access_review"]["where"]
    assert (where["home"], where["places"], where["people"]) == (False, [], [ALEX])

    den = ar.async_get(hass).async_create("Synthetic Den").id
    group = {"name": "Lamp", "capability": "lighting", "entity_ids": ["light.lamp"]}
    await _ok(client, {"type": COMMAND_ROOMS_CREATE, "area_id": den, "vocabulary": [group]})
    asked = await _place("person", "ignore")
    assert set(_people(asked)) == {None, ALEX, SAM}
    (where,) = asked["result"]["access_review"]["where"]
    assert (where["home"], where["places"], where["people"]) == (False, ["Synthetic Den"], [])
    assert lamp

    # What the Home has set up is everybody's too.
    moved = await confirming(_call, client, _choice("home", "place"))
    assert "access_review" not in moved["result"]
    await _ok(
        client,
        {
            "type": COMMAND_SETTINGS_HOME_SAVE,
            "changes": {
                "vocabulary": [{"name": "Ours", "capability": "calendar", "resources": [homes]}]
            },
        },
    )
    asked = await _place("ignore", "place")
    assert set(_people(asked)) == {None, ALEX, SAM}
    (where,) = asked["result"]["access_review"]["where"]
    assert (where["home"], where["people"]) == (True, []), "Alex's own no longer belongs to them"


async def test_losing_caretaker_standing_is_named(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """DL-239 clause 8 with DL-237: by becoming a Minor, or by the role's eligibility."""
    _person(hass, ROBIN, None)
    await _ok(client, {"type": COMMAND_SETUP_UPDATE, "person_id": ROBIN, "minor": True})
    await _ok(client, {"type": COMMAND_CARETAKER_ASSIGN, "person_id": ROBIN, "caretaker_id": ALEX})
    before = _stored(setup_integration)
    for change in (
        {"type": COMMAND_SETUP_UPDATE, "person_id": ALEX, "minor": True},
        {"type": COMMAND_SETTINGS_ROLES_SAVE, "eligibility": {"household": False}},
    ):
        people = _people(await _call(client, change))
        assert set(people) == {ALEX}
        assert len(people[ALEX]["caretaker_for"]) == 1 and people[ALEX]["capabilities"] == []
        assert _stored(setup_integration) == before
    assert len([r for r in relationships(before[0]) if r.active]) == 1


async def test_only_an_administrator_ever_sees_a_review(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """DL-245 clause 2: without the right, the change can't be started, so nothing is told."""
    user = MockUser(name="Robin").add_to_hass(hass)
    _person(hass, ROBIN, user.id)
    refresh = await hass.auth.async_create_refresh_token(user, CLIENT_ID)
    robin = await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))
    for refused in (await _role(robin, ALEX, None), await _permit(robin, "ai_conversation")):
        assert refused["error"]["code"] == "unauthorized" and "result" not in refused


async def test_unreadable_permissions_never_pass_unreviewed(
    client: Any,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DL-239 clause 8: when who loses what can't be told, the role is not changed."""
    for unreadable in (None, {"function_permissions": []}):
        monkeypatch.setattr(person_lifecycle, "trust_content", lambda _stores, u=unreadable: u)
        refused = await _role(client, ALEX, None)
        assert not refused["success"], refused
        assert refused["error"]["code"] == "not_saved"
