"""What an Overview shows of what is set up, and to whom (DL-273; WP-24, WP-25, WP-20).

Verifies BW-REQ-2421 where To view decides what is seen on screen. Synthetic data only.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from pytest_homeassistant.common import CLIENT_ID, MockConfigEntry, MockUser
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw.websocket import (
    COMMAND_CARETAKER_ASSIGN,
    COMMAND_OVERVIEW_GET,
    COMMAND_PLACE_POSTURES_SETUP,
    COMMAND_ROOMS_CREATE,
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_ROLES_SAVE,
    COMMAND_SETUP_UPDATE,
)

from .access_review import confirming
from .test_home_resources import _call, _entity
from .test_household_energy import _Manager, _preferences
from .test_person_connections import (  # noqa: F401
    ALEX,
    SAM,
    Home,
    _group,
    _ok,
    _save,
    _save_groups,
    home,
)
from .test_person_setup import _person
from .test_security_levels import ALEX_PAGE, _confirm, _put

ROBIN = "synthetic_robin"


async def _items(client: Any, subject: str = ALEX_PAGE) -> dict[str, tuple[str, list[str]]]:
    """Each item's name, whether its details are shown, and the entities they are about."""
    view = await _ok(client, {"type": COMMAND_OVERVIEW_GET, "subject": subject})
    return {
        item["name"]: (item["details"], [r["entity_id"] for r in item["resources"]])
        for item in view["items"]
    }


async def _client(
    hass: HomeAssistant, ws: WebSocketGenerator, person_id: str | None, **policy: Any
) -> Any:
    """A signed-in account that is this Person, or nobody, such as a wall tablet's."""
    user = MockUser(name="Synthetic").add_to_hass(hass)
    user.mock_policy(policy or {"entities": True})
    if person_id is not None:
        _person(hass, person_id, user.id)
    refresh = await hass.auth.async_create_refresh_token(user, CLIENT_ID)
    return await ws(hass, hass.auth.async_create_access_token(refresh))


async def test_a_persons_own_is_theirs_unless_to_view_says_none(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """DL-273: named for the rest of the home, administrators included, with no details."""
    await _save(home.alex, calendar=[home.ids["alex"]], mail=[home.ids["mail"]])
    assert await _items(home.alex) == {
        "Calendar": ("shown", ["calendar.alex"]),
        "Mail": ("shown", ["sensor.inbox_unread"]),
    }
    hidden = {"Calendar": ("private", []), "Mail": ("private", [])}
    assert await _items(home.admin) == hidden
    tablet = await _client(hass, hass_ws_client, None)
    assert await _items(tablet) == {}, "Guest may not view either"

    await _put(home.alex, ALEX_PAGE, {"calendar|Calendar": {"view": "none"}})
    assert (await _items(home.admin))["Calendar"] == ("shown", ["calendar.alex"])
    # Not confirmed at all is open in the same way.
    assert (await _confirm(home.admin, "mail", view=False))["success"]
    assert (await _items(home.admin))["Mail"] == ("shown", ["sensor.inbox_unread"])
    either = {"view": ["household", "guest"], "control": []}
    await _ok(
        home.admin, {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": {"calendar": either}}
    )
    assert await _items(tablet) == {"Calendar": ("shown", ["calendar.alex"])}


async def test_a_caretaker_sees_it_even_when_they_are_an_administrator(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """DL-262, DL-273: looking after the page is what counts, not being an administrator."""
    await _save(home.alex, calendar=[home.ids["alex"]])
    assert (await _items(home.admin))["Calendar"][0] == "private"
    await _ok(home.admin, {"type": COMMAND_SETUP_UPDATE, "person_id": ALEX, "minor": True})
    await _ok(
        home.admin,
        {"type": COMMAND_CARETAKER_ASSIGN, "person_id": ALEX, "caretaker_id": SAM},
    )
    assert (await _items(home.admin))["Calendar"] == ("shown", ["calendar.alex"])


async def test_a_role_that_may_not_view_shows_nothing_of_a_persons(
    home: Home,  # noqa: F811
) -> None:
    await _save(home.alex, calendar=[home.ids["alex"]])
    none: dict[str, list[str]] = {"view": [], "control": []}
    response = await confirming(
        _call,
        home.admin,
        {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": {"calendar": none}},
    )
    assert response["success"], response
    assert await _items(home.alex) == {} and await _items(home.admin) == {}


async def test_the_homes_own_needs_somebody_known_when_it_confirms(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """DL-273: signed in as a Person is known; a shared tablet's account is not."""
    groups = [
        _group("Ours", "calendar", home.ids["sam"]),
        _group("Outside", "weather", home.ids["weather"]),
    ]
    both = {"view": ["household", "guest"], "control": []}
    await _ok(home.admin, {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"vocabulary": groups}})
    await _ok(
        home.admin,
        {
            "type": COMMAND_SETTINGS_ROLES_SAVE,
            "permissions": {"calendar": both, "weather": {"view": [], "control": []}},
        },
    )
    tablet = await _client(hass, hass_ws_client, None)
    assert await _items(home.alex, "home") == {"Ours": ("shown", ["calendar.sam"])}
    assert await _items(tablet, "home") == {"Ours": ("private", [])}
    # Whoever set it up still sees that it is there.
    assert (await _items(home.admin, "home"))["Outside"] == ("not_permitted", [])
    await _put(home.admin, "home", {"calendar|Ours": {"view": "none"}})
    assert await _items(tablet, "home") == {"Ours": ("shown", ["calendar.sam"])}
    # Home Assistant's own permission still applies.
    limited = await _client(hass, hass_ws_client, ROBIN, entities={"domains": {"light": True}})
    assert await _items(limited, "home") == {"Ours": ("private", [])}


async def test_a_place_shows_what_it_has_with_nothing_private_left_out(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """Devices by name, a missing one said to be missing, and moved capabilities gone."""
    den = ar.async_get(hass).async_create("Synthetic Den").id
    _entity(hass, "light.lamp")
    await hass.async_block_till_done()
    groups = [{"name": "Lamp", "capability": "lighting", "entity_ids": ["light.lamp"]}]
    await _ok(home.admin, {"type": COMMAND_ROOMS_CREATE, "area_id": den, "vocabulary": groups})
    either = {"view": ["household"], "control": ["household"]}
    await _ok(
        home.admin, {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": {"lighting": either}}
    )
    page = f"place:{den}"
    assert await _items(home.alex, page) == {"Lamp": ("shown", ["light.lamp"])}
    hass.states.async_remove("light.lamp")
    view = await _ok(home.alex, {"type": COMMAND_OVERVIEW_GET, "subject": page})
    assert view["items"][0]["resources"][0]["missing"] is True
    moved = await confirming(
        _call,
        home.admin,
        {"type": COMMAND_SETTINGS_ROLES_SAVE, "placements": {"lighting": "home"}},
    )
    assert moved["success"], moved
    assert await _items(home.alex, page) == {}


async def test_what_cannot_be_read_or_is_nowhere_is_said(home: Home) -> None:  # noqa: F811
    """Fail closed: unreadable records are never shown as nothing set up."""
    refused = await _call(home.alex, {"type": COMMAND_OVERVIEW_GET, "subject": "elsewhere"})
    assert refused["error"]["code"] == "invalid_security_level"
    for unreadable in (None, {"connections": []}):
        with patch("custom_components.htbw.overview.trust_content", return_value=unreadable):
            view = await _ok(home.alex, {"type": COMMAND_OVERVIEW_GET, "subject": ALEX_PAGE})
            assert view["items"] is None
    with patch("custom_components.htbw.websocket.household_entry", return_value=None):
        gone = await _call(home.alex, {"type": COMMAND_OVERVIEW_GET, "subject": "home"})
        assert not gone["success"]


@pytest.mark.parametrize("capability", ["interface"])
async def test_a_device_with_nothing_to_view_is_only_named(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    capability: str,
) -> None:
    from homeassistant.helpers import device_registry as dr  # noqa: PLC0415
    from pytest_homeassistant.common import MockConfigEntry  # noqa: PLC0415

    entry = MockConfigEntry(domain="wyoming")
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("wyoming", "one")}, name="Wall panel"
    )
    from custom_components.htbw.home_resources import NamedResources  # noqa: PLC0415

    group = NamedResources("Panel", capability, (device.id, "gone"))
    with patch(
        "custom_components.htbw.overview.subject_vocabulary", return_value=("place", [group])
    ):
        view = await _ok(home.alex, {"type": COMMAND_OVERVIEW_GET, "subject": "place:den"})
    (item,) = view["items"]
    assert item["details"] == "none"
    assert [(r["name"], r["missing"]) for r in item["resources"]] == [
        ("Wall panel", False),
        ("", True),
    ]


async def _home_part(client: Any) -> dict[str, Any]:
    view = await _ok(client, {"type": COMMAND_OVERVIEW_GET, "subject": "home"})
    part: dict[str, Any] = view["home"]
    return part


async def test_the_homes_meters_are_named_by_to_view_with_the_statistic_to_read(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    hass_ws_client: WebSocketGenerator,
) -> None:
    """DL-273, DL-252: which meters, for whoever may view them; never a reading, never stored."""
    entry = hass.config_entries.async_entries("htbw")[0]
    assert (await _home_part(home.admin))["energy"] is None, "no meter, no card"
    hass.config.components.add("energy")
    entry.runtime_data.energy = _Manager(
        _preferences(
            {"type": "water", "stat_energy_from": "sensor.water", "name": "Garden"},
            {"type": "gas", "stat_energy_from": "synthetic:gas"},
        )
    )
    both = {"view": ["household", "guest"], "control": []}
    await _ok(
        home.admin,
        {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": {"household_energy": both}},
    )
    shown = (await _home_part(home.alex))["energy"]
    assert shown["details"] == "shown"
    assert [(m["kind"], m["statistic"]) for m in shown["meters"]] == [
        ("water", "sensor.water"),
        ("gas", "synthetic:gas"),
    ]
    # Home Assistant's own permission decides which entities an account may read.
    limited = await _client(hass, hass_ws_client, ROBIN, entities={"domains": {"light": True}})
    seen = (await _home_part(limited))["energy"]
    assert [m["statistic"] for m in seen["meters"]] == ["synthetic:gas"]
    none: dict[str, list[str]] = {"view": [], "control": []}
    response = await confirming(
        _call,
        home.admin,
        {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": {"household_energy": none}},
    )
    assert response["success"], response
    assert (await _home_part(home.admin))["energy"] == {"details": "not_permitted", "meters": []}
    assert (await _home_part(home.alex))["energy"] is None


async def test_the_home_names_its_ai_source_and_its_postures_once_they_are_used(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DL-273: only what is set up; the AI source only for whoever may ask it something."""
    nothing = await _home_part(home.admin)
    assert not nothing.pop("assist")["available"]
    assert nothing == {"energy": None, "ai_source": None, "postures": []}
    source = MockConfigEntry(
        domain="synthetic_ai", title="Synthetic AI", state=ConfigEntryState.LOADED
    )
    source.add_to_hass(hass)
    monkeypatch.setattr(
        MockConfigEntry,
        "supported_subentry_types",
        property(lambda self: {"conversation": {}} if self.domain == "synthetic_ai" else {}),
    )
    await _ok(
        home.admin,
        {"type": COMMAND_SETTINGS_HOME_SAVE, "changes": {"ai_source": [source.entry_id]}},
    )
    # A provider whose web search BehavesWell can't turn on says nothing about it (DL-291).
    named = {"name": "Synthetic AI", "available": True, "web_search": None}
    assert (await _home_part(home.admin))["ai_source"] == named
    assert (await _home_part(home.alex))["ai_source"] in (named, None)
    den = ar.async_get(hass).async_create("Synthetic Den")
    await _ok(home.admin, {"type": COMMAND_ROOMS_CREATE, "area_id": den.id})
    await _ok(
        home.admin, {"type": COMMAND_PLACE_POSTURES_SETUP, "area_id": den.id, "enabled": True}
    )
    postures = (await _home_part(home.alex))["postures"]
    assert postures and all(p["posture_id"] and (p["name"] or p["default_name"]) for p in postures)
