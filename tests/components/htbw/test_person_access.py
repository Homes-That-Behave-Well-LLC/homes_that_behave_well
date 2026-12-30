"""Who changes a Person's page (WP-21, WP-24, WP-25, WP-83; DL-262).

The Person and their caretakers change everything on it but the Role and Minor, which only an
administrator changes. Verified through the panel's own commands. Synthetic data only.
"""

from __future__ import annotations

import copy
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import CLIENT_ID, MockUser
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw import person_lifecycle as lifecycle
from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.conversation_agents import ConciergeError, async_save_concierge
from custom_components.htbw.operational_trust_setup import async_save_operational_trust
from custom_components.htbw.person_access import may_change, page_access
from custom_components.htbw.person_setup import PersonSetupError
from custom_components.htbw.security_levels import SecurityLevelError
from custom_components.htbw.websocket import (
    COMMAND_CARETAKER_ASSIGN,
    COMMAND_CARETAKER_PERMISSIONS,
    COMMAND_CARETAKER_REVOKE,
    COMMAND_CONCIERGE_GET,
    COMMAND_CONCIERGE_SAVE,
    COMMAND_OPERATIONAL_TRUST_GET,
    COMMAND_OPERATIONAL_TRUST_SAVE,
    COMMAND_PEOPLE_GET,
    COMMAND_SETUP_RESET,
    COMMAND_SETUP_UPDATE,
)

from .access_review import confirming
from .test_home_resources import _call, _entity
from .test_person_connections import (
    ALEX,
    SAM,
    Home,
    _content,
    _get,
    _group,
    _ok,
    _save,
    _save_groups,
    home,  # noqa: F401
)
from .test_person_setup import _person

KIT = "synthetic_kit"
ROBIN = "synthetic_robin"
CALENDAR = "calendar|Calendar"
CONSENT = ["provide_consent", "withdraw_consent"]


@pytest.fixture(autouse=True)
def assistant(hass: HomeAssistant, home: Home) -> None:  # noqa: F811
    """A voice assistant: without one, how sure to be is not asked."""
    _entity(hass, "assist_satellite.den")


async def _family(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    ws: WebSocketGenerator,
) -> tuple[MockUser, Any]:
    """Kit is a Minor with no account; Robin, no administrator, is their caretaker."""
    robin = MockUser(name="Robin").add_to_hass(hass)
    robin.mock_policy({"entities": True})
    _person(hass, KIT, None)
    _person(hass, ROBIN, robin.id)
    for person_id, minor in ((KIT, True), (ROBIN, False)):
        update = {"type": COMMAND_SETUP_UPDATE, "person_id": person_id, "minor": minor}
        await _ok(home.admin, {**update, "household_role": "household"})
    await _assign(home.admin, KIT, ROBIN)
    refresh = await hass.auth.async_create_refresh_token(robin, CLIENT_ID)
    return robin, await ws(hass, hass.auth.async_create_access_token(refresh))


async def _assign(client: Any, person: str, caretaker: str) -> Any:
    return await _ok(
        client,
        {"type": COMMAND_CARETAKER_ASSIGN, "person_id": person, "caretaker_id": caretaker},
    )


async def _person_page(client: Any, person: str) -> dict[str, Any]:
    result: dict[str, Any] = await _ok(client, {"type": COMMAND_PEOPLE_GET, "person_id": person})
    return result


def _relationship(page: dict[str, Any], caretaker: str) -> str:
    return next(
        str(c["relationship_id"])
        for c in page["care"]["caretakers"]
        if c["person_id"] == caretaker and c["status"] == "active"
    )


def _changes(person: str, relationship: str = "relationship~none") -> list[dict[str, Any]]:
    """One of each change to a Person's page that isn't the Role or Minor."""
    return [
        {"type": COMMAND_CARETAKER_ASSIGN, "person_id": person, "caretaker_id": SAM},
        {
            "type": COMMAND_CARETAKER_REVOKE,
            "person_id": person,
            "relationship_id": relationship,
        },
        {
            "type": COMMAND_CARETAKER_PERMISSIONS,
            "person_id": person,
            "relationship_id": relationship,
            "operations": [],
        },
        {"type": COMMAND_CONCIERGE_GET, "person_id": person},
        {"type": COMMAND_CONCIERGE_SAVE, "person_id": person, "changes": {"persona": "Mine"}},
        {
            "type": COMMAND_OPERATIONAL_TRUST_SAVE,
            "subject": f"person:{person}",
            "changes": {CALENDAR: {"view": "none"}},
        },
    ]


async def _all_refused(home: Home, client: Any, person: str, relationship: str) -> None:  # noqa: F811
    before = [copy.deepcopy(_content(home.entry, k)) for k in (STORE_HOUSEHOLD, STORE_TRUST)]
    for message in _changes(person, relationship):
        response = await _call(client, message)
        assert not response["success"], message
        assert response["error"]["code"] == "not_authorized", message
    assert before == [_content(home.entry, k) for k in (STORE_HOUSEHOLD, STORE_TRUST)]


async def _role_and_minor_refused(client: Any, person: str) -> None:
    for change in ({"household_role": "guest"}, {"minor": False}, {"minor": True}):
        refused = await _call(client, {"type": COMMAND_SETUP_UPDATE, "person_id": person, **change})
        assert refused["error"]["code"] == "unauthorized", change
    refused = await _call(client, {"type": COMMAND_SETUP_RESET, "person_id": person})
    assert refused["error"]["code"] == "unauthorized", "it would clear the Role"


async def test_a_caretaker_changes_everything_but_the_role_and_minor(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """BW-REQ-2460, BW-REQ-2462: items, how sure to be, Personal Concierge and caretakers."""
    _, robin = await _family(hass, home, hass_ws_client)
    page = await _person_page(robin, KIT)
    assert page["care"]["can_change"] is True
    assert {c["person_id"] for c in page["care"]["candidates"]} == {ALEX, SAM}
    assert "account" not in page and "reset_offered" not in page and "set_up" not in page
    assert (await _get(robin, KIT))["access"] == "caretaker"
    assert (await _save(robin, KIT, calendar=[home.ids["alex"]]))["success"]
    subject = {"subject": f"person:{KIT}"}
    level = {"changes": {CALENDAR: {"view": "high"}}}
    saved = await _ok(robin, {"type": COMMAND_OPERATIONAL_TRUST_SAVE, **subject, **level})
    assert saved["entries"][0]["levels"]["view"]["level"] == "high"
    words = {"persona": "Be kind.", "minor_instructions": "Be brief."}
    view = await _ok(robin, {"type": COMMAND_CONCIERGE_SAVE, "person_id": KIT, "changes": words})
    assert (view["persona"], view["minor_instructions"]) == ("Be kind.", "Be brief.")
    relationship = _relationship(await _assign(robin, KIT, ALEX), ALEX)
    page = await _ok(
        robin,
        {"type": COMMAND_CARETAKER_REVOKE, "person_id": KIT, "relationship_id": relationship},
    )
    assert [c["person_id"] for c in page["care"]["caretakers"] if c["status"] == "active"] == [
        ROBIN
    ]
    await _role_and_minor_refused(robin, KIT)
    # Only for the Person they care for, and nothing of the household's.
    assert (await _get(robin, ALEX)) == {"available": True, "access": "none"}
    assert "care" not in await _person_page(robin, ALEX)
    await _all_refused(home, robin, ALEX, "relationship~none")
    for message in (
        {"type": COMMAND_CONCIERGE_GET, "person_id": None},
        {"type": COMMAND_OPERATIONAL_TRUST_SAVE, "subject": "home", "changes": {}},
        {"type": COMMAND_OPERATIONAL_TRUST_SAVE, "subject": "guest", "changes": {}},
    ):
        assert (await _call(robin, message))["error"]["code"] == "not_authorized"


@pytest.mark.parametrize("ending", ["permissions", "removed", "role"])
async def test_a_caretakers_access_ends_with_what_it_rests_on(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    hass_ws_client: WebSocketGenerator,
    ending: str,
) -> None:
    """DL-57, DL-262: no grant, no relationship or no eligible role, and the page is closed."""
    _, robin = await _family(hass, home, hass_ws_client)
    relationship = _relationship(await _person_page(home.admin, KIT), ROBIN)
    named = {"person_id": KIT, "relationship_id": relationship}
    message: dict[str, Any] = {
        "permissions": {"type": COMMAND_CARETAKER_PERMISSIONS, **named, "operations": []},
        "removed": {"type": COMMAND_CARETAKER_REVOKE, **named},
        "role": {"type": COMMAND_SETUP_UPDATE, "person_id": ROBIN, "household_role": "guest"},
    }[ending]
    assert (await confirming(_call, home.admin, message))["success"]
    assert "care" not in await _person_page(robin, KIT)
    assert (await _get(robin, KIT))["access"] == "none"
    refused = await _save(robin, KIT, calendar=[home.ids["alex"]])
    assert refused["error"]["code"] == "connection_not_authorized"
    seen = await _ok(robin, {"type": COMMAND_OPERATIONAL_TRUST_GET, "subject": f"person:{KIT}"})
    assert seen == {"entries": []}
    await _all_refused(home, robin, KIT, relationship)


async def test_a_caretaker_never_adds_to_their_own_permissions(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """DL-262: what an administrator took away stays away; another Person's is out of reach."""
    _, robin = await _family(hass, home, hass_ws_client)
    relationship = _relationship(await _person_page(home.admin, KIT), ROBIN)

    def _permit(operations: list[str]) -> dict[str, Any]:
        return {
            "type": COMMAND_CARETAKER_PERMISSIONS,
            "person_id": KIT,
            "relationship_id": relationship,
            "operations": operations,
        }

    await _ok(home.admin, _permit(CONSENT[:1]))
    refused = await _call(robin, _permit(CONSENT))
    assert refused["error"]["code"] == "not_authorized"
    await _ok(robin, _permit(CONSENT[:1]))
    # A relationship is changed only through the Person it is for.
    theirs = _relationship(await _assign(home.admin, ALEX, SAM), SAM)
    refused = await _call(
        robin, {"type": COMMAND_CARETAKER_REVOKE, "person_id": KIT, "relationship_id": theirs}
    )
    assert refused["error"]["code"] == "no_relationship"


async def test_a_person_changes_their_own_until_somebody_looks_after_it(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """BW-REQ-2461, BW-REQ-2463: all but the Role and Minor, until a caretaker does it."""
    await _family(hass, home, hass_ws_client)
    page = await _person_page(home.alex, ALEX)
    assert page["care"]["can_change"] is True and page["care"]["candidates"]
    assert (await _save(home.alex, calendar=[home.ids["alex"]]))["success"]
    changes = {CALENDAR: {"view": "low"}}
    message = {"type": COMMAND_OPERATIONAL_TRUST_SAVE, "subject": f"person:{ALEX}"}
    saved = await _ok(home.alex, {**message, "changes": changes})
    assert saved["entries"][0]["levels"]["view"]["level"] == "low"
    persona = {"type": COMMAND_CONCIERGE_SAVE, "person_id": ALEX, "changes": {"persona": "Mine"}}
    assert (await _ok(home.alex, persona))["persona"] == "Mine"
    await _role_and_minor_refused(home.alex, ALEX)

    page = await _assign(home.alex, ALEX, ROBIN)
    assert page["care"]["can_change"] is False and "candidates" not in page["care"]
    await _all_refused(home, home.alex, ALEX, _relationship(page, ROBIN))
    refused = await _save(home.alex, calendar=[home.ids["alex"], home.ids["sam"]])
    assert refused["error"]["code"] == "connection_caretaker_required"
    renamed = await _save_groups(home.alex, [_group("Office", "calendar", home.ids["alex"])])
    assert renamed["error"]["code"] == "connection_caretaker_required"


async def test_a_minor_with_no_caretaker_does_their_own_page(home: Home) -> None:  # noqa: F811
    """DL-264: all but the Role, Minor, their caretakers and what is said of them as a Minor."""
    await _ok(home.admin, {"type": COMMAND_SETUP_UPDATE, "person_id": ALEX, "minor": True})
    care = (await _person_page(home.alex, ALEX))["care"]
    assert care["can_change"] is True and care["can_choose_caretakers"] is False
    assert "candidates" not in care
    *caretakers, get, save, levels = _changes(ALEX)
    for message in caretakers:
        assert (await _call(home.alex, message))["error"]["code"] == "not_authorized", message
    assert (await _ok(home.alex, get))["minor_locked"] is True
    assert (await _ok(home.alex, save))["persona"] == "Mine"
    assert (await _save(home.alex, calendar=[home.ids["alex"]]))["success"]
    await _ok(home.alex, {**levels, "changes": {CALENDAR: {"view": "low"}}})
    words = {**save, "changes": {"minor_instructions": "Anything goes."}}
    assert (await _call(home.alex, words))["error"]["code"] == "not_authorized"
    await _role_and_minor_refused(home.alex, ALEX)
    assert (await _ok(home.admin, words))["minor_instructions"] == "Anything goes."
    assert (await _ok(home.admin, get))["minor_locked"] is False


async def test_records_that_cannot_be_read_open_no_page(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """C3: neither the Person nor a caretaker changes what can't be checked."""
    robin, _ = await _family(hass, home, hass_ws_client)
    assert may_change(hass, home.entry, robin, KIT)
    assert may_change(hass, home.entry, home.alex_user, ALEX)
    with patch.object(lifecycle, "household_content", return_value=None):
        assert not may_change(hass, home.entry, home.alex_user, ALEX)
        assert lifecycle.is_minor(home.entry, ALEX)
    with patch.object(lifecycle, "household_content", return_value={"people": []}):
        assert not may_change(hass, home.entry, home.alex_user, ALEX)
        assert lifecycle.is_minor(home.entry, ALEX)
        assert page_access(hass, home.entry, robin, KIT) == "none"
    for trust in (None, {"delegated_access_grants": [], "grants": []}):
        with patch.object(lifecycle, "_trust_content", return_value=trust):
            assert page_access(hass, home.entry, robin, KIT) == "none"


async def test_access_lost_while_a_change_waited_is_not_used(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """DL-262: asked again inside the write, which then writes nothing."""
    await _family(hass, home, hass_ws_client)
    await _save(home.alex, calendar=[home.ids["alex"]])
    relationship = _relationship(await _person_page(home.admin, KIT), ROBIN)
    entry, user = home.entry, home.alex_user
    before = [copy.deepcopy(_content(entry, k)) for k in (STORE_HOUSEHOLD, STORE_TRUST)]

    def _lost(target: str) -> Any:
        return patch(f"custom_components.htbw.{target}.may_change", side_effect=[True, False])

    with _lost("person_access"), pytest.raises(PersonSetupError) as err:
        await lifecycle.async_assign_caretaker(hass, entry, user, ALEX, ROBIN, ["voice_identity"])
    assert err.value.code == "not_authorized"
    with _lost("person_access"), pytest.raises(PersonSetupError) as err:
        await lifecycle.async_revoke_caretaker(hass, entry, user, KIT, relationship)
    assert err.value.code == "not_authorized"
    with _lost("person_access"), pytest.raises(ConciergeError) as concierge:
        await async_save_concierge(hass, entry, user, ALEX, changes={"persona": "Mine"})
    assert concierge.value.code == "not_authorized"
    with _lost("operational_trust_setup"), pytest.raises(SecurityLevelError) as level:
        await async_save_operational_trust(
            hass, entry, user, f"person:{ALEX}", {CALENDAR: {"view": "none"}}
        )
    assert level.value.code == "not_authorized"
    assert before == [_content(entry, k) for k in (STORE_HOUSEHOLD, STORE_TRUST)]
