"""Household Settings held in htbw.household (PE-03, DL-203; WP-13 IC-3, Issue #262).

Verifies, in foundation-contract.md *Configuration placement* and *Configuration surfaces
(PE-03)*: BW-REQ-2050 (the entry keeps installation and provider-connection settings; an
installation choice passes through it only until htbw.household holds it), BW-REQ-2051
(htbw.household holds Voice Identity household enablement and the retention policy, and
recovery covers them), BW-REQ-2249 (the native options flow stays the surface; the
External Storage Path stays in the entry) and BW-REQ-2250 (htbw.household is committed
first, then the entry; a refused household write saves nothing; a disable completes its
governed removal first). Synthetic data only.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.htbw.commissioning import CommissioningError
from custom_components.htbw.const import (
    CONF_EXTERNAL_STORAGE_PATH,
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    CONF_VOICE_IDENTITY_ENABLED,
    STORE_HOUSEHOLD,
)
from custom_components.htbw.diagnostics import async_get_config_entry_diagnostics
from custom_components.htbw.household import async_commit_settings
from custom_components.htbw.recovery import fingerprint, rebuild_household
from custom_components.htbw.storage import household_setting, stored_settings
from custom_components.htbw.voice_evidence import voice_identity_enabled

from .conftest import household_entry, offered_fields, open_options_section
from .test_voice_identity import URL, _entry, _start_disable, _status

RETAIN = CONF_RETAIN_ENROLLMENT_RECORDINGS
ENABLED = CONF_VOICE_IDENTITY_ENABLED


def _track_reloads(hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    reloads: list[str] = []
    original = hass.config_entries.async_reload

    async def reload(entry_id: str) -> bool:
        reloads.append(entry_id)
        return await original(entry_id)

    monkeypatch.setattr(hass.config_entries, "async_reload", reload)
    return reloads


async def _setup_with_entry_settings(
    hass: HomeAssistant, entry: Any, options: dict[str, Any]
) -> None:
    """Set up an entry whose options hold Household Settings, as the config flow leaves them
    (or as an entry from before DL-203 holds them)."""
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options=options)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


# --- The move into htbw.household at setup (BW-REQ-2050, BW-REQ-2051) ---------------------


async def test_settings_in_the_entry_move_into_the_household_store_at_setup(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Committed with one verified write, then removed from the entry, without a reload;
    provider-connection settings stay in the entry."""
    reloads = _track_reloads(hass, monkeypatch)
    entry = household_entry(options={})
    await _setup_with_entry_settings(
        hass, entry, {RETAIN: "retain", ENABLED: True, CONF_EXTERNAL_STORAGE_PATH: ""}
    )
    assert entry.state is ConfigEntryState.LOADED
    assert stored_settings(entry) == {RETAIN: "retain", ENABLED: True}
    assert entry.options == {CONF_EXTERNAL_STORAGE_PATH: ""}
    assert voice_identity_enabled(entry) is True
    assert reloads == []


async def test_a_setting_already_in_the_household_store_wins(
    hass: HomeAssistant,
) -> None:
    """CR-1: once htbw.household holds a setting, the entry's copy is never read."""
    entry = household_entry(options={RETAIN: "delete", ENABLED: False})
    await _setup_with_entry_settings(hass, entry, {RETAIN: "retain", ENABLED: True})
    assert stored_settings(entry) == {RETAIN: "delete", ENABLED: False}
    assert entry.options == {}
    assert voice_identity_enabled(entry) is False


async def test_a_move_that_cannot_be_saved_keeps_the_settings_in_the_entry(
    hass: HomeAssistant,
) -> None:
    """An unverified write moves nothing: the entry keeps the settings and they are still
    read from it, so Voice Identity is never turned off without its governed removal."""
    entry = household_entry(options={})
    with patch(
        "custom_components.htbw.household.async_commit_settings",
        AsyncMock(side_effect=CommissioningError("not_saved")),
    ):
        await _setup_with_entry_settings(hass, entry, {RETAIN: "retain", ENABLED: True})
    assert entry.state is ConfigEntryState.LOADED
    assert entry.options == {RETAIN: "retain", ENABLED: True}
    assert stored_settings(entry) is None
    assert voice_identity_enabled(entry) is True
    assert household_setting(entry, RETAIN) == "retain"


async def test_malformed_household_settings_fail_closed(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """Configuration is read whole or not at all: an invalid setting is never guessed."""
    entry = household_entry()
    hass_storage[STORE_HOUSEHOLD]["data"]["content"]["settings"] = {ENABLED: "yes"}
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_ERROR


async def test_an_invalid_setting_is_refused_before_anything_is_written(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    entry = household_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    before = dict(hass_storage[STORE_HOUSEHOLD]["data"])
    with pytest.raises(ValueError):
        await async_commit_settings(hass, entry, {ENABLED: "yes"})
    assert hass_storage[STORE_HOUSEHOLD]["data"] == before


# --- The options flow (BW-REQ-2249, BW-REQ-2250) -----------------------------------------


async def test_the_options_flow_saves_the_household_store_before_the_entry(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    """A save touching both: htbw.household first (the entry still unchanged at that
    moment), then the entry; the same fields as before (no interface redesign)."""
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = _entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    order: list[tuple[str, Any]] = []
    real_commit = async_commit_settings

    async def commit(hass_: HomeAssistant, entry_: Any, settings: Any) -> None:
        order.append(("household", entry_.options.get(CONF_EXTERNAL_STORAGE_PATH)))
        await real_commit(hass_, entry_, settings)

    # Connected Storage is configured only in its own section (DL-212).
    result = await open_options_section(hass, entry, "connected_storage")
    with patch("custom_components.htbw.config_flow.async_commit_settings", commit):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {CONF_EXTERNAL_STORAGE_PATH: str(tmp_path)}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert order == []  # the storage path alone is an entry option, not a Household Setting
    result = await open_options_section(hass, entry, "voice_evidence")
    assert offered_fields(result) == [RETAIN, ENABLED]
    with patch("custom_components.htbw.config_flow.async_commit_settings", commit):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {RETAIN: "delete", ENABLED: True}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert order == [("household", str(tmp_path))]
    assert entry.options == {CONF_EXTERNAL_STORAGE_PATH: str(tmp_path)}
    assert stored_settings(entry) == {RETAIN: "delete", ENABLED: True}
    assert voice_identity_enabled(entry) is True


async def test_an_unverified_household_write_saves_nothing(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    entry = _entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    options_before, settings_before = dict(entry.options), stored_settings(entry)
    result = await open_options_section(hass, entry, "voice_evidence")
    with patch(
        "custom_components.htbw.config_flow.async_commit_settings",
        AsyncMock(side_effect=CommissioningError("not_saved")),
    ):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {RETAIN: "retain", ENABLED: False},
        )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "household_settings_not_saved"}
    assert dict(entry.options) == options_before
    assert stored_settings(entry) == settings_before


async def test_a_settings_only_change_reloads_the_entry_once(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The entry is unchanged, so its update listener does not fire; the flow reloads the
    entry itself, so the change takes effect as an options change always did."""
    aioclient_mock.get(URL, json=_status())
    entry = _entry()
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options={CONF_EXTERNAL_STORAGE_PATH: ""})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    reloads = _track_reloads(hass, monkeypatch)
    options_before = dict(entry.options)
    result = await open_options_section(hass, entry, "voice_evidence")
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {RETAIN: "retain"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert reloads == [entry.entry_id]
    assert entry.state is ConfigEntryState.LOADED
    assert household_setting(entry, RETAIN) == "retain"
    assert dict(entry.options) == options_before == {CONF_EXTERNAL_STORAGE_PATH: ""}


async def test_a_disable_that_cannot_be_recorded_says_the_data_was_deleted(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> None:
    """The governed removal runs first; if Voice Identity cannot then be recorded as off,
    nothing claims it is off and the household is told exactly that."""
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    aioclient_mock.get(URL, json=_status())
    aioclient_mock.post(
        "http://local-htbw-voice-evidence:8099/v1/enrollments/delete",
        json={"scope": "household", "outcome": "deleted", "reason_code": None},
    )
    entry = _entry(tmp_path, enabled=True)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await _start_disable(hass, entry)
    with patch(
        "custom_components.htbw.config_flow.async_commit_settings",
        AsyncMock(side_effect=CommissioningError("not_saved")),
    ):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"confirm": True}
        )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "voice_identity_disable_not_saved"}
    assert voice_identity_enabled(entry) is True
    assert entry.options[CONF_EXTERNAL_STORAGE_PATH] == str(tmp_path)


# --- Recovery (BW-REQ-2051) and diagnostics ----------------------------------------------


def test_a_lost_household_rebuild_includes_the_settings() -> None:
    settings = {RETAIN: "retain", ENABLED: True}
    evidence = {"snapshot": settings, "fingerprint": fingerprint(settings), "generation": 4}
    rebuilt = rebuild_household({}, evidence)
    assert not isinstance(rebuilt, str)
    content, generation = rebuilt
    assert content["settings"] == settings and generation == 5
    assert rebuild_household({}, None) == "no_evidence"
    tampered = {**evidence, "snapshot": {RETAIN: "retain", ENABLED: False}}
    assert rebuild_household({}, tampered) == "record_invalid"


async def test_settings_evidence_follows_every_verified_change(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    from custom_components.htbw.recovery import STORAGE_KEY as RECOVERY_KEY  # noqa: PLC0415

    entry = household_entry(options={RETAIN: "delete"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await async_commit_settings(hass, entry, {ENABLED: False})
    section = hass_storage[RECOVERY_KEY]["data"]["entries"][entry.entry_id]
    assert section["settings"]["snapshot"] == {RETAIN: "delete", ENABLED: False}
    assert section["settings"]["generation"] == entry.runtime_data.stores.household.generation


async def test_diagnostics_say_where_the_settings_are_held(
    hass: HomeAssistant,
) -> None:
    entry = household_entry(options={RETAIN: "retain"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    household = (await async_get_config_entry_diagnostics(hass, entry))["household"]
    assert household[RETAIN] == "retain"
    assert household["settings_held_in"] == "htbw.household"
