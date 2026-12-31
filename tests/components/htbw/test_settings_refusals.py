"""Entire Home > Setup, Room Posture and conversation agents when something can't be read or saved.

A refusal changes nothing and names its reason; an unreadable record is never read as "none"
(DL-235 to DL-243, DL-251). Synthetic data only.
"""

from __future__ import annotations

import copy
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, patch

import probatio
import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, UnknownFlow
from pytest_homeassistant.common import MockConfigEntry, MockUser
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw import conversation_agents as agents_module
from custom_components.htbw import posture_control as posture
from custom_components.htbw import role_settings as settings
from custom_components.htbw.commissioning import CommissioningError
from custom_components.htbw.concierge_profiles import ConciergeError, person_key
from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST, STORE_TRUTH
from custom_components.htbw.person_setup import PersonSetupError
from custom_components.htbw.stores import StoreSet
from custom_components.htbw.websocket import COMMAND_CONCIERGE_SAVE

from .test_conversation_agents import (
    ALEX,
    _agents,
    _get,
    _permit,
    ai,  # noqa: F401
    client,  # noqa: F401
)
from .test_room_postures import (
    _call,
    _content,
    _ready,
    _set,
    home,  # noqa: F401
)

UNSAVED = AsyncMock(return_value=SimpleNamespace(verified=False, operation_ids=()))
DAMAGED: dict[str, Any] = {"roles": [], "people": [], "postures": [], "capability_catalog": []}
MEMBER = MockUser(name="Synthetic", is_owner=False)


def _unsaved() -> Any:
    return patch.object(StoreSet, "async_commit", UNSAVED)


def _failing(module: Any, error: Exception) -> Any:
    return patch.object(module, "async_commit_household", AsyncMock(side_effect=error))


# Entire Home > Setup ------------------------------------------------------------------------------
def _save(hass: HomeAssistant, entry: Any, user: Any, **changes: Any) -> Any:
    values: dict[str, Any] = {"adds": {}, "renames": {}, "retires": [], "permissions": {}}
    return settings.async_save_settings(hass, entry, user, **{**values, **changes})


def _save_postures(hass: HomeAssistant, entry: Any, user: Any, **changes: Any) -> Any:
    values: dict[str, Any] = {"adds": {}, "renames": {}, "retires": []}
    return settings.async_save_postures(hass, entry, user, **{**values, **changes})


async def _refused(code: str, change: Any) -> None:
    with pytest.raises(settings.SettingsError) as err:
        await change
    assert err.value.code == code


async def test_settings_that_cannot_be_read_or_saved_change_nothing(
    hass: HomeAssistant, setup_integration: MockConfigEntry, hass_admin_user: MockUser
) -> None:
    """DL-235, DL-247: each save names what failed, and nothing is half made."""
    entry, admin = setup_integration, hass_admin_user
    before = {
        key: copy.deepcopy(_content(entry, key))
        for key in (STORE_HOUSEHOLD, STORE_TRUST, STORE_TRUTH)
    }
    add = {"adds": {"new:1": "Cousin"}}
    permit = {"permissions": {"lighting": {"view": ["household"]}}}
    place = {"placed": {"lighting": "home"}}
    await _refused(settings.ERR_NOT_ADMIN, _save(hass, entry, MEMBER, **add))
    for bad in (
        {"adds": {"cousin": "Cousin"}},
        {"permissions": {"Not a capability": {}}},
        {"permissions": {"lighting": {"view": ["nobody"]}}},
        {"permissions": {"lighting": {"unknown": ["household"]}}},
        {"placed": {"room_posture": "home"}},
        {"placed": {"lighting": "garage"}},
    ):
        await _refused(settings.ERR_INVALID, _save(hass, entry, admin, **bad))
    for content in (None, DAMAGED):
        with patch.object(settings, "household_content", return_value=content):
            await _refused(settings.ERR_UNAVAILABLE, _save(hass, entry, admin, **add))
            posture_change = {"adds": {"new:1": "Nap"}}
            await _refused(
                settings.ERR_UNAVAILABLE, _save_postures(hass, entry, admin, **posture_change)
            )
            await _refused(
                settings.ERR_UNAVAILABLE, settings.async_refresh_capabilities(hass, entry, admin)
            )
    with patch.object(settings, "trust_content", return_value=None):
        await _refused(settings.ERR_PERMISSIONS_NOT_SAVED, _save(hass, entry, admin, **permit))
    with patch.object(settings, "async_require_confirmation", AsyncMock(side_effect=ValueError)):
        await _refused(settings.ERR_UNAVAILABLE, _save(hass, entry, admin, **add))
    with _unsaved():
        await _refused(settings.ERR_PERMISSIONS_NOT_SAVED, _save(hass, entry, admin, **permit))
    with patch.object(StoreSet, "async_commit", AsyncMock(side_effect=ValueError)):
        await _refused(settings.ERR_PERMISSIONS_NOT_SAVED, _save(hass, entry, admin, **permit))
    with _failing(settings, PersonSetupError("not_saved")):
        await _refused(settings.ERR_ROLES_NOT_SAVED, _save(hass, entry, admin, **add))
        await _refused(settings.ERR_PLACEMENTS_NOT_SAVED, _save(hass, entry, admin, **place))
        await _refused(
            settings.ERR_POSTURES_NOT_SAVED,
            _save_postures(hass, entry, admin, adds={"new:1": "Nap"}),
        )
        await _refused(
            settings.ERR_CATALOG_NOT_SAVED, settings.async_refresh_capabilities(hass, entry, admin)
        )
    await _refused(settings.ERR_INVALID, _save_postures(hass, entry, admin, adds={"nap": "Nap"}))
    await _refused("no_such_posture", _save_postures(hass, entry, admin, retires=["posture~x"]))
    with patch.object(settings, "truth_readable", return_value=False):
        await _refused(
            settings.ERR_UNAVAILABLE, _save_postures(hass, entry, admin, retires=["night"])
        )
    with _failing(settings, settings.PostureError("posture_in_use")):
        await _refused("posture_in_use", _save_postures(hass, entry, admin, retires=["night"]))
    assert before == {key: _content(entry, key) for key in before}


async def test_settings_that_cannot_be_read_are_shown_unavailable_never_empty(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    """C3: unreadable roles are not "no roles", and unreadable permissions say so."""
    with patch.object(settings, "household_content", return_value=DAMAGED):
        assert settings.settings_view(hass, setup_integration) == {"available": False}
    with patch.object(settings, "function_permissions", side_effect=ValueError):
        view = settings.settings_view(hass, setup_integration)
    assert view["permissions_available"] is False


async def test_a_capability_whose_start_was_not_saved_gives_nobody_anything(
    hass: HomeAssistant, setup_integration: MockConfigEntry, hass_admin_user: MockUser
) -> None:
    """DL-251: the starting permission is reported only once it is saved."""
    hass.states.async_set("light.synthetic", "on")
    before = copy.deepcopy(_content(setup_integration, STORE_TRUST))
    start = {"lighting": {"view": ["household"], "control": ["household"]}}
    with patch.object(settings, "starting_permissions", return_value=start):
        for failure in (UNSAVED, AsyncMock(side_effect=ValueError)):
            with (
                patch.object(StoreSet, "async_commit", failure),
                patch.object(settings, "async_commit_household", AsyncMock()) as record,
            ):
                record.return_value = SimpleNamespace(
                    new=(), returned=(), unavailable=(), changed=()
                )
                await _refused(
                    settings.ERR_START_NOT_SAVED,
                    settings.async_refresh_capabilities(hass, setup_integration, hass_admin_user),
                )
    assert _content(setup_integration, STORE_TRUST) == before


# Room Posture -------------------------------------------------------------------------------
async def _posture_refused(code: str, change: Any) -> None:
    with pytest.raises(posture.PostureControlError) as err:
        await change
    assert err.value.code == code


async def test_a_posture_nobody_can_read_or_prove_is_never_changed(
    hass: HomeAssistant,
    home: dict[str, Any],  # noqa: F811
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-236, DL-238: each missing proof refuses; an unreadable posture isn't established."""
    entry, den, admin = home["entry"], home["den"], hass_admin_user
    socket = await hass_ws_client(hass)
    await _ready(hass, socket, den)
    assert (await _set(socket, den, "night"))["success"]
    before = copy.deepcopy(_content(entry, STORE_TRUTH))

    def change(user: Any = admin, area: str = den, to: str = "awake") -> Any:
        return posture.async_set_posture(hass, entry, user, area, to)

    def setup(enabled: bool = False, user: Any = admin) -> Any:
        return posture.async_set_participation(hass, entry, user, den, enabled)

    unlinked = MockUser(name="Synthetic")
    await _posture_refused(posture.ERR_NOT_AUTHORIZED, change(unlinked))
    await _posture_refused(posture.ERR_NOT_AUTHORIZED, change(MockUser(system_generated=True)))
    await _posture_refused(posture.ERR_NOT_AUTHORIZED, setup(user=MEMBER))
    await _posture_refused(posture.ERR_NOT_FOUND, change(area="merged~none"))
    await _posture_refused(posture.ERR_NOT_FOUND, change(area=home["hall"]))
    await _posture_refused(posture.ERR_NO_POSTURE, change(to="posture~none"))
    with patch.object(posture, "participates", side_effect=ValueError):
        await _posture_refused(posture.ERR_UNREADABLE, change())
        await _posture_refused(posture.ERR_UNREADABLE, setup())
        view = posture.posture_view(hass, entry, den, admin)
        assert view == {"supported": True, "readable": False}
        assert posture.participating_places(entry) == {}
    with patch.object(posture, "_active_ids", return_value=None):
        await _posture_refused(posture.ERR_UNREADABLE, change())
        assert posture.posture_view(hass, entry, den, admin)["readable"] is False
        assert posture.current_postures(entry) == {}
    with patch.object(posture, "household_content", return_value=DAMAGED):
        assert posture._active_ids(entry) is None
        posture.household_catalog(entry)  # unreadable: described from what is live
    with pytest.raises(ValueError):
        posture.write_postures(
            {"room_postures": []}, [den], "night", at="", actor=None, user="", via=None
        )
    damaged = SimpleNamespace(readable=True, document={"content": {"room_postures": []}})
    with patch.object(posture, "_truth_store", return_value=damaged):
        assert posture.stored_postures(entry) == {}
    with (
        patch(
            "custom_components.htbw.household.async_commit",
            AsyncMock(side_effect=CommissioningError("not_saved")),
        ),
        patch.object(posture, "_commit_truth", AsyncMock()),
    ):
        await _posture_refused(posture.ERR_NOT_SAVED, setup())
    assert _content(entry, STORE_TRUTH) == before


async def test_a_merged_place_shares_no_posture_until_every_area_can_be_read(
    hass: HomeAssistant,
    home: dict[str, Any],  # noqa: F811
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-238: turning it on is refused whole, and Areas that disagree share nothing."""
    entry, den, study, admin = home["entry"], home["den"], home["study"], hass_admin_user
    socket = await hass_ws_client(hass)
    await _ready(hass, socket, den)
    assert (await _set(socket, den, "night"))["success"]
    created = await _call(
        socket, {"type": "htbw/merged_places/create", "area_ids": [den, study], "name": "Great"}
    )
    merged_id = created["result"]["merged_id"]
    before = copy.deepcopy((_content(entry), _content(entry, STORE_TRUTH)))

    def enable(choice: str | None = "awake") -> Any:
        return posture.async_set_participation(hass, entry, admin, merged_id, True, choice)

    with patch.object(posture, "stored_postures", return_value=None):
        await _posture_refused(posture.ERR_UNAVAILABLE, enable())
    with patch.object(posture, "_active_ids", return_value=None):
        await _posture_refused(posture.ERR_UNREADABLE, enable())
    active = {"night": "Night", "awake": "Awake"}
    with patch.object(posture, "_active_ids", side_effect=[active, {}]):
        await _posture_refused(posture.ERR_NO_POSTURE, enable())
    await _posture_refused(posture.ERR_NO_POSTURE, enable("posture~none"))
    not_permitted = posture.FunctionOutcome.NOT_PERMITTED
    with patch.object(posture, "_decide", return_value=not_permitted):
        await _posture_refused(posture.ERR_NOT_AUTHORIZED, enable())
    with patch.object(posture, "participates", side_effect=[False, ValueError]):
        await _posture_refused(posture.ERR_UNREADABLE, enable())
    real = posture.merged_places(entry)
    with patch.object(posture, "merged_places", return_value=[(real[0][0], None)]):
        await _posture_refused(posture.ERR_UNREADABLE, enable())
        view = posture.posture_view(hass, entry, merged_id, admin)
        assert view == {"supported": True, "readable": False}
    assert (_content(entry), _content(entry, STORE_TRUTH)) == before
    with patch.object(posture, "participates", side_effect=ValueError):
        assert not posture._merged_participates(real[0][1])  # type: ignore[arg-type]
    records = {den: real[0][0]}
    with patch.object(posture, "participating_places", return_value=records):
        assert posture.current_postures(entry) == {}


# Conversation agents ------------------------------------------------------------------------
class _Manager:
    """A provider's flow manager that answers with what a test says."""

    def __init__(self, first: dict[str, Any], then: Any = None) -> None:
        self.async_init = AsyncMock(return_value=first)
        self.async_configure = AsyncMock(return_value=then)
        self.aborted: list[str] = []

    def async_abort(self, flow_id: str) -> None:
        self.aborted.append(flow_id)
        raise UnknownFlow


FORM = {
    "type": FlowResultType.FORM,
    "flow_id": "f1",
    "data_schema": probatio.Schema({probatio.Optional("prompt"): str}),
}


@pytest.mark.parametrize(
    ("first", "then", "problem", "aborted"),
    [
        ({"type": FlowResultType.ABORT, "flow_id": "f1"}, None, "provider_unavailable", []),
        ({"type": FlowResultType.MENU, "flow_id": "f1"}, None, "provider_unsupported", ["f1"]),
        ({**FORM, "data_schema": None}, None, "provider_unsupported", ["f1"]),
        (FORM, {"type": FlowResultType.ABORT, "reason": "other"}, "provider_failed", []),
        (FORM, {}, "provider_failed", ["f1"]),
    ],
)
async def test_a_provider_flow_that_ends_unexpectedly_makes_no_agent(
    hass: HomeAssistant,
    first: dict[str, Any],
    then: Any,
    problem: str,
    aborted: list[str],
) -> None:
    """DL-243: only a flow that finished as expected counts, and none is left open."""
    provider = MockConfigEntry(domain="synthetic_ai", state=ConfigEntryState.LOADED)
    provider.add_to_hass(hass)
    manager = _Manager(first, then)
    with (
        patch.object(hass.config_entries, "subentries", manager),
        pytest.raises(agents_module.AgentError) as err,
    ):
        await agents_module._async_complete_flow(hass, provider, prompt="Be kind.", web=False)
    assert err.value.code == problem
    assert manager.aborted == aborted


@pytest.mark.parametrize("offered", [{}, {"errors": {"base": "x"}}, {"data_schema": None}])
async def test_a_model_that_does_not_offer_web_search_makes_no_agent(
    hass: HomeAssistant, offered: dict[str, Any]
) -> None:
    """DL-291: asked for web search and not offered it, the flow is closed and says so."""
    provider = MockConfigEntry(domain="synthetic_ai", state=ConfigEntryState.LOADED)
    provider.add_to_hass(hass)
    manager = _Manager(FORM, {**FORM, **offered})
    with (
        patch.object(hass.config_entries, "subentries", manager),
        pytest.raises(agents_module.AgentError) as err,
    ):
        await agents_module._async_complete_flow(hass, provider, prompt="Be kind.", web=True)
    assert err.value.code == agents_module.PROBLEM_WEB_SEARCH
    assert manager.aborted == ["f1"]


async def test_an_agent_that_is_not_what_was_asked_for_is_not_kept(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    ai: MockConfigEntry,  # noqa: F811
) -> None:
    """DL-243: other instructions remove it; an agent nobody can point to is not claimed."""
    subentry_id = next(iter(ai.subentries))
    with pytest.raises(agents_module.AgentError, match="provider_failed"):
        agents_module._verified(hass, ai, subentry_id, "Other instructions.", web=False)
    assert subentry_id not in ai.subentries
    with (
        patch.object(agents_module, "_async_complete_flow", AsyncMock()),
        pytest.raises(agents_module.AgentError, match="provider_failed"),
    ):
        await agents_module._async_create(hass, ai, "Synthetic", "Be kind.", web=False)


async def test_agents_stay_as_they_are_while_the_settings_cannot_be_read(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    ai: MockConfigEntry,  # noqa: F811
    setup_integration: MockConfigEntry,
    hass_admin_user: MockUser,
) -> None:
    """DL-240 clause 2, C3: unknown is not "no longer permitted", so nothing is removed."""
    entry, before = setup_integration, _agents(ai)
    assert set(before) == {"Alex", "Guest"}
    for content in (None, {"concierge": []}):
        with patch.object(agents_module, "household_content", return_value=content):
            await agents_module.async_sync_agents(hass, entry, actor="synthetic")
            assert agents_module.concierge_view(hass, entry, hass_admin_user, ALEX) == {
                "available": False
            }
    with patch.object(agents_module, "trust_content", return_value=None):
        assert agents_module.permitted(entry, ALEX) is None
        await agents_module.async_sync_agents(hass, entry, actor="synthetic")
        view = agents_module.concierge_view(hass, entry, hass_admin_user, ALEX)
        assert view["agent"]["status"] == agents_module.STATUS_UNKNOWN
    with patch.object(agents_module, "person_names", return_value={}):
        await agents_module.async_sync_agents(hass, entry, actor="synthetic")
    assert _agents(ai) == before
    await agents_module.async_remove_agent(hass, entry, "synthetic_nobody", actor="synthetic")
    assert _agents(ai) == before
    with (
        _failing(agents_module, PersonSetupError("not_saved")),
        pytest.raises(ConciergeError) as err,
    ):
        await agents_module.async_save_concierge(
            hass, entry, hass_admin_user, ALEX, changes={"persona": "Be formal."}
        )
    assert err.value.code == agents_module.ERR_NOT_SAVED
    with pytest.raises(ConciergeError) as err:
        await agents_module.async_save_concierge(hass, entry, MEMBER, ALEX, changes={})
    assert err.value.code == agents_module.ERR_NOT_ADMIN


async def test_an_agent_that_could_not_be_recorded_is_not_left_behind(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    ai: MockConfigEntry,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """DL-243: BehavesWell keeps no agent it could not name later, and says so."""
    await _permit(client, "guest")
    assert set(_agents(ai)) == {"Guest"}
    with _failing(agents_module, PersonSetupError("not_saved")):
        await _permit(client, "guest", "household")
    assert set(_agents(ai)) == {"Guest"}
    view = await _get(client, ALEX)
    assert view["agent"]["problem"] == agents_module.PROBLEM_NOT_RECORDED
    # The AI source removed from Home Assistant: the problem is named, nothing is guessed.
    await hass.config_entries.async_remove(ai.entry_id)
    await agents_module.async_sync_agents(hass, setup_integration, actor="synthetic")
    problems = setup_integration.runtime_data.agent_problems
    assert problems[person_key(ALEX)] == agents_module.PROBLEM_UNAVAILABLE


async def test_a_change_that_lost_the_agent_forgets_it(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    ai: MockConfigEntry,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """DL-243: an agent removed for what the provider gave it is no longer recorded."""

    async def lose(_hass: Any, provider: Any, agent: str, _text: str, *, web: bool) -> Any:
        assert web is False
        agents_module._remove(hass, provider, agent)
        raise agents_module.AgentError(agents_module.PROBLEM_CONTROL)

    with patch.object(agents_module, "_async_change", lose):
        await _call(
            client,
            {
                "type": COMMAND_CONCIERGE_SAVE,
                "person_id": ALEX,
                "changes": {"persona": "Be formal."},
            },
        )
    assert set(_agents(ai)) == {"Guest"}
    view = await _get(client, ALEX)
    assert view["agent"]["status"] == agents_module.STATUS_NOT_CREATED
    assert view["agent"]["problem"] == agents_module.PROBLEM_CONTROL
