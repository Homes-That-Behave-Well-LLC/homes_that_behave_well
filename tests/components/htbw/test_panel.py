"""The BehavesWell Core application panel, its websocket command and authorization (#226).

Synthetic users and Persons only.
"""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration
from pytest_homeassistant.common import MockConfigEntry, MockUser
from pytest_homeassistant.typing import ClientSessionGenerator, WebSocketGenerator

from custom_components.htbw.authorization import (
    SubjectRelationship,
    is_household_user,
    linked_person_id,
    proxy_authority,
    subject_relationship,
)
from custom_components.htbw.const import DOMAIN
from custom_components.htbw.panel import (
    FRONTEND_DIR,
    PANEL_ELEMENT,
    PANEL_ICON,
    PANEL_TITLE,
    PANEL_URL_PATH,
    STATIC_URL,
    frontend_fingerprint,
)
from custom_components.htbw.websocket import COMMAND_APP_INFO


def _panel(hass: HomeAssistant) -> frontend.Panel:
    return hass.data[frontend.DATA_PANELS][PANEL_URL_PATH]


def _set_person(hass: HomeAssistant, slug: str, user_id: str | None) -> None:
    attributes = {"id": slug, "friendly_name": slug.title()}
    if user_id is not None:
        attributes["user_id"] = user_id
    hass.states.async_set(f"person.{slug}", "home", attributes)


# --- Panel registration ------------------------------------------------------


async def test_household_entry_adds_one_sidebar_panel(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    panel = _panel(hass)
    assert panel.sidebar_title == PANEL_TITLE == "BehavesWell Core"
    assert panel.sidebar_icon == PANEL_ICON == "mdi:layers-triple"
    assert panel.require_admin is False
    assert panel.component_name == "custom"
    custom = panel.config["_panel_custom"]
    assert custom["name"] == PANEL_ELEMENT
    fingerprint = frontend_fingerprint(FRONTEND_DIR)
    assert custom["module_url"] == f"{STATIC_URL}/{fingerprint}/htbw-panel.js"
    assert custom["embed_iframe"] is False
    assert "js_url" not in custom


async def test_reload_reregisters_the_panel_without_duplication(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    assert await hass.config_entries.async_reload(setup_integration.entry_id)
    await hass.async_block_till_done()
    assert setup_integration.state is ConfigEntryState.LOADED
    panels = [p for p in hass.data[frontend.DATA_PANELS].values() if p.sidebar_title == PANEL_TITLE]
    assert len(panels) == 1


async def test_unload_for_a_reload_keeps_the_panel(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    # Every Room change reloads the entry; an open panel is never withdrawn mid-save.
    # Disabling or deleting the entry removes it (test_places.py).
    assert await hass.config_entries.async_unload(setup_integration.entry_id)
    await hass.async_block_till_done()
    assert frontend.async_panel_exists(hass, PANEL_URL_PATH)


async def test_panel_module_is_served(
    hass: HomeAssistant, setup_integration: MockConfigEntry, hass_client: ClientSessionGenerator
) -> None:
    client = await hass_client()
    module_url = _panel(hass).config["_panel_custom"]["module_url"]
    response = await client.get(module_url)
    assert response.status == 200
    assert 'customElements.define("htbw-panel"' in await response.text()
    # The modules it imports resolve beside it, under the same fingerprint.
    places = await client.get(module_url.replace("htbw-panel.js", "places.js"))
    assert places.status == 200
    # The unfingerprinted path is not served, so no browser can reuse a module from it.
    assert (await client.get(f"{STATIC_URL}/places.js")).status == 404


def test_the_fingerprint_follows_every_frontend_file(tmp_path: Path) -> None:
    # Owner-observed defect (#226, 2026-12-11): the browser kept a cached places.js
    # because its URL never changed. Any changed, added or renamed file changes the URL.
    (tmp_path / "htbw-panel.js").write_text("panel", encoding="utf-8")
    (tmp_path / "places.js").write_text('class="action"', encoding="utf-8")
    before = frontend_fingerprint(tmp_path)
    assert before == frontend_fingerprint(tmp_path)
    (tmp_path / "places.js").write_text('class="button accent"', encoding="utf-8")
    changed = frontend_fingerprint(tmp_path)
    assert changed != before
    (tmp_path / "places.js").rename(tmp_path / "merge.js")
    assert frontend_fingerprint(tmp_path) not in {before, changed}


# --- htbw/app/info ------------------------------------------------------------


async def test_app_info_reports_version_admin_and_own_person(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    _set_person(hass, "alex", hass_admin_user.id)
    _set_person(hass, "sam", "another-user-id")
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": COMMAND_APP_INFO})
    response = await client.receive_json()
    assert response["success"]
    version = (await async_get_integration(hass, DOMAIN)).version
    assert response["result"] == {
        "version": version,
        "is_admin": True,
        "person_id": "alex",
        "new_capabilities": 1,  # Assets; an administrator's alone (DL-272).
    }
    # Minimization (O3): no other user's identifiers are ever returned.
    assert "another-user-id" not in str(response)


async def test_app_info_allows_a_non_admin_household_user(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
) -> None:
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json_auto_id({"type": COMMAND_APP_INFO})
    response = await client.receive_json()
    assert response["success"]
    assert response["result"]["is_admin"] is False
    assert response["result"]["person_id"] is None


async def test_app_info_rejects_a_system_user(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    system_user = await hass.auth.async_create_system_user("Synthetic system user")
    refresh_token = await hass.auth.async_create_refresh_token(system_user)
    client = await hass_ws_client(hass, hass.auth.async_create_access_token(refresh_token))
    await client.send_json_auto_id({"type": COMMAND_APP_INFO})
    response = await client.receive_json()
    assert not response["success"]
    assert response["error"]["code"] == "not_system_user"


# --- Authorization -------------------------------------------------------------


async def test_relationship_is_self_only_for_the_linked_person(hass: HomeAssistant) -> None:
    alex = await hass.auth.async_create_user("Alex")
    sam = await hass.auth.async_create_user("Sam")
    _set_person(hass, "alex", alex.id)
    _set_person(hass, "sam", sam.id)
    _set_person(hass, "guest", None)

    assert linked_person_id(hass, alex) == "alex"
    assert subject_relationship(hass, alex, "alex") is SubjectRelationship.SELF
    assert subject_relationship(hass, alex, "sam") is SubjectRelationship.NONE
    assert subject_relationship(hass, alex, "guest") is SubjectRelationship.NONE
    assert subject_relationship(hass, alex, "unknown") is SubjectRelationship.NONE


async def test_linked_person_is_none_when_ambiguous_or_absent(hass: HomeAssistant) -> None:
    alex = await hass.auth.async_create_user("Alex")
    assert linked_person_id(hass, alex) is None
    _set_person(hass, "alex", alex.id)
    _set_person(hass, "alex_duplicate", alex.id)
    assert linked_person_id(hass, alex) is None


async def test_system_and_inactive_users_are_not_household_users(hass: HomeAssistant) -> None:
    system_user = await hass.auth.async_create_system_user("Synthetic system user")
    await hass.auth.async_create_user("Owner")  # the first user created is the owner
    inactive = await hass.auth.async_create_user("Inactive")
    await hass.auth.async_deactivate_user(inactive)
    _set_person(hass, "inactive", inactive.id)

    assert not is_household_user(system_user)
    assert not is_household_user(inactive)
    assert subject_relationship(hass, inactive, "inactive") is SubjectRelationship.NONE


async def test_proxy_authority_fails_closed_even_for_an_administrator(
    hass: HomeAssistant, hass_admin_user: MockUser
) -> None:
    _set_person(hass, "sam", "another-user-id")
    assert (
        proxy_authority(hass, hass_admin_user, "sam") is SubjectRelationship.PROXY_NOT_ESTABLISHED
    )
