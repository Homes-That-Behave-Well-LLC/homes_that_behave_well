"""Tests for HTBW Core config, household options and discovery flows."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import patch

import probatio
import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers import selector
from homeassistant.helpers.service_info.hassio import HassioServiceInfo
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.htbw.const import (
    CONF_EXTERNAL_STORAGE_PATH,
    CONF_RESTORE_KEY,
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    CONF_STORE_MARKERS,
    CONF_VOICE_EVIDENCE,
    CONF_VOICE_IDENTITY_ENABLED,
    DOMAIN,
    HOUSEHOLD_ENTRY_VERSION,
    HOUSEHOLD_UNIQUE_ID,
)
from custom_components.htbw.storage import stored_settings

from .conftest import (
    DEN_ROOM_ID,
    INITIALIZED_MARKERS,
    den,
    household_entry,
    offered_fields,
    open_options_section,
)

SECRET = "A" * 43


# --- Household entry ---------------------------------------------------------


async def test_user_flow_creates_household_with_explicit_retention_choice(
    hass: HomeAssistant,
) -> None:
    """The household entry records the DL-145 choice first, with no implicit default.

    BW-REQ-2049 (DL-203): the choice passes through the entry only until setup moves it
    into htbw.household; the entry is left holding no Household Setting.
    """
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    key = next(iter(result["data_schema"].schema))
    assert key.schema == CONF_RETAIN_ENROLLMENT_RECORDINGS
    assert key.default is probatio.UNDEFINED

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_RETAIN_ENROLLMENT_RECORDINGS: "retain"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    entry = result["result"]
    assert entry.unique_id == HOUSEHOLD_UNIQUE_ID
    assert entry.version == HOUSEHOLD_ENTRY_VERSION
    assert entry.options == {}
    assert stored_settings(entry) == {CONF_RETAIN_ENROLLMENT_RECORDINGS: "retain"}
    assert entry.data[CONF_STORE_MARKERS] == INITIALIZED_MARKERS
    assert entry.subentries == {}


async def test_second_household_entry_is_refused(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1


async def test_household_options_change_retention_only(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    """The Integration Options Flow holds household settings only, never Room settings.

    BW-REQ-2049 (DL-203): the Household Settings are saved in htbw.household, the External
    Storage Path in the entry.
    """
    before = den(setup_integration).data
    result = await open_options_section(hass, setup_integration, "voice_evidence")
    assert result["type"] is FlowResultType.FORM
    # No Voice Evidence App is installed, so "Enable Core access" is not offered (DL-211),
    # and Voice Evidence never offers a storage field (DL-212).
    assert offered_fields(result) == [CONF_RETAIN_ENROLLMENT_RECORDINGS]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_RETAIN_ENROLLMENT_RECORDINGS: "retain"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert setup_integration.options == {CONF_EXTERNAL_STORAGE_PATH: ""}
    assert stored_settings(setup_integration) == {
        CONF_RETAIN_ENROLLMENT_RECORDINGS: "retain",
        CONF_VOICE_IDENTITY_ENABLED: False,
    }
    assert den(setup_integration).data == before
    assert CONF_RETAIN_ENROLLMENT_RECORDINGS not in den(setup_integration).data


async def test_household_options_offers_a_dropdown_of_attached_share_storage(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    """Spec: pick already-attached Share-usage storage instead of typing it."""
    with patch(
        "custom_components.htbw.config_flow.discover_share_candidates_sync",
        return_value=["/share/nas-mount-1", "/share/nas-mount-2"],
    ):
        result = await open_options_section(hass, setup_integration, "connected_storage")

    storage_field = next(
        key for key in result["data_schema"].schema if key.schema == CONF_EXTERNAL_STORAGE_PATH
    )
    field_selector = result["data_schema"].schema[storage_field]
    assert isinstance(field_selector, selector.SelectSelector)
    assert field_selector.config["custom_value"] is True
    assert field_selector.config["options"] == ["/share/nas-mount-1", "/share/nas-mount-2"]


async def test_household_options_dropdown_includes_a_currently_configured_custom_path(
    hass: HomeAssistant, tmp_path: Path
) -> None:
    """A previously typed path outside /share still appears as the selected option."""
    entry = household_entry(
        options={
            CONF_RETAIN_ENROLLMENT_RECORDINGS: "delete",
            CONF_EXTERNAL_STORAGE_PATH: str(tmp_path),
        }
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    with patch(
        "custom_components.htbw.config_flow.discover_share_candidates_sync",
        return_value=["/share/nas-mount-1"],
    ):
        result = await open_options_section(hass, entry, "connected_storage")

    storage_field = next(
        key for key in result["data_schema"].schema if key.schema == CONF_EXTERNAL_STORAGE_PATH
    )
    field_selector = result["data_schema"].schema[storage_field]
    assert isinstance(field_selector, selector.SelectSelector)
    assert str(tmp_path) in field_selector.config["options"]


async def test_household_options_saves_an_unauthorized_path_and_guides_authorization(
    hass: HomeAssistant, setup_integration: MockConfigEntry, tmp_path: Path
) -> None:
    """Spec (#211 remediation, Owner Decision 2026-11-09): the household's choice is

    always saved, even if Home Assistant has not yet allowlisted it -- HTBW explains
    the one-time step through a Repair instead of rejecting the form and making the
    household pick the storage again later.
    """
    result = await open_options_section(hass, setup_integration, "connected_storage")
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_EXTERNAL_STORAGE_PATH: str(tmp_path)}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert setup_integration.options[CONF_EXTERNAL_STORAGE_PATH] == str(tmp_path)

    issue = ir.async_get(hass).async_get_issue(DOMAIN, "external_storage_path_not_allowed")
    assert issue is not None
    assert issue.translation_placeholders is not None
    assert issue.translation_placeholders["path"] == str(tmp_path)
    assert issue.learn_more_url is not None
    assert "htbw-in-home-assistant.md" in issue.learn_more_url

    # The dropdown still shows the saved (not-yet-authorized) path as the current
    # selection -- the household never has to choose it again. It is suggested, not
    # defaulted, so that clearing it is not silently undone (WP-13, #232).
    result = await open_options_section(hass, setup_integration, "connected_storage")
    storage_field = next(
        key for key in result["data_schema"].schema if key.schema == CONF_EXTERNAL_STORAGE_PATH
    )
    assert storage_field.description == {"suggested_value": str(tmp_path)}


async def test_household_options_rejects_a_media_usage_path(
    hass: HomeAssistant, setup_integration: MockConfigEntry, tmp_path: Path
) -> None:
    """A Media-usage path never silently substitutes for Share (spec SS5/SS17/SS25).

    The path is entered only in Connected Storage (DL-212).
    """
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    hass.config.media_dirs = {"local": str(tmp_path)}
    result = await open_options_section(hass, setup_integration, "connected_storage")
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_EXTERNAL_STORAGE_PATH: str(tmp_path)}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_EXTERNAL_STORAGE_PATH: "media_path_not_supported"}
    assert setup_integration.options.get(CONF_EXTERNAL_STORAGE_PATH, "") == ""


def _discovery(**config: Any) -> HassioServiceInfo:
    return HassioServiceInfo(
        config={"host": "local-htbw-voice-evidence", "port": 8099, "api_secret": SECRET, **config},
        name="BehavesWell Voice Evidence",
        slug="local_htbw_voice_evidence",
        uuid="discovery-uuid",
    )


async def test_discovery_creates_household_after_retention_choice(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(
        "http://local-htbw-voice-evidence:8099/v1/status", exc=ConnectionError("not running")
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_HASSIO}, data=_discovery()
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "hassio_confirm"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_RETAIN_ENROLLMENT_RECORDINGS: "delete"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    entry = result["result"]
    assert entry.data[CONF_VOICE_EVIDENCE] == {
        "host": "local-htbw-voice-evidence",
        "port": 8099,
        "api_secret": SECRET,
        "app_slug": "local_htbw_voice_evidence",
    }
    assert entry.options == {}
    assert stored_settings(entry) == {CONF_RETAIN_ENROLLMENT_RECORDINGS: "delete"}


async def test_repeated_discovery_reconciles_the_one_household_entry(
    hass: HomeAssistant, setup_integration: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    """Discovery is idempotent: it updates the App connection, never adds an entry."""
    aioclient_mock.get(
        "http://local-htbw-voice-evidence:8099/v1/status", exc=ConnectionError("not running")
    )
    for secret in (SECRET, "B" * 43, "B" * 43):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": config_entries.SOURCE_HASSIO},
            data=_discovery(api_secret=secret),
        )
        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == "already_configured"
        await hass.async_block_till_done()
        assert setup_integration.data[CONF_VOICE_EVIDENCE]["api_secret"] == secret
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1
    assert [r.key for r in setup_integration.runtime_data.records] == [DEN_ROOM_ID]
    assert CONF_VOICE_EVIDENCE not in den(setup_integration).data


@pytest.mark.parametrize(
    "config",
    [{"api_secret": "short"}, {"api_secret": None}, {"host": ""}, {"port": "x"}, {"port": 0}],
)
async def test_invalid_discovery_is_rejected(hass: HomeAssistant, config: dict[str, Any]) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_HASSIO}, data=_discovery(**config)
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "invalid_discovery_info"
    assert hass.config_entries.async_entries(DOMAIN) == []


# --- No Room configuration in the entry (WP-13, DEC-03, DL-191) -------------


async def test_places_are_not_configured_on_the_integration_page(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    """Configuration placement: Places live in htbw.household, set up in the Places
    workspace; the entry offers no subentry types and holds no Place."""
    from custom_components.htbw.config_flow import HTBWConfigFlow  # noqa: PLC0415

    assert HTBWConfigFlow.VERSION == HOUSEHOLD_ENTRY_VERSION == 3
    assert HTBWConfigFlow.async_get_supported_subentry_types(setup_integration) == {}
    assert setup_integration.subentries == {}
    assert DEN_ROOM_ID not in str(dict(setup_integration.data))
    assert DEN_ROOM_ID not in str(dict(setup_integration.options))


# --- Gold reconfiguration-flow exemption (WP-14, DEC-07, DL-216) -------------


async def test_reconfiguration_flow_exemption_holds(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    """BW-REQ-1970: reconfiguration-flow is EXEMPT only while the entry holds no
    household-entered setup data (DL-216, home-assistant-quality.md).

    Entry data may hold only the Voice Evidence connection that Supervisor Discovery
    supplies and reconciles, the Store initialization markers and the key Core makes for
    its restore check (DL-190). The one setup
    question (the DL-145 retention choice) lives in htbw.household and is changed in
    Integration Settings, never in entry data. If this test fails, the exemption no
    longer fits: re-assess the rule and add the NF-5 household reconfigure step.
    """
    from custom_components.htbw.config_flow import HTBWConfigFlow  # noqa: PLC0415

    assert "async_step_reconfigure" not in vars(HTBWConfigFlow)
    assert set(setup_integration.data) <= {
        CONF_STORE_MARKERS,
        CONF_VOICE_EVIDENCE,
        CONF_RESTORE_KEY,
    }
    assert CONF_RETAIN_ENROLLMENT_RECORDINGS not in setup_integration.data
    assert CONF_VOICE_IDENTITY_ENABLED not in setup_integration.data
