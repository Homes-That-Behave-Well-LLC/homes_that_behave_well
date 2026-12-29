"""Where a capability's permissions start (DL-251).

An administrator's Refresh gives each capability with no saved permission its start: the
Household role may view and control it, except that locks, alarm control panels and door
access start with view only (DL-256). No other role gains anything, and a saved choice
is never replaced. Synthetic data only.
"""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.htbw import role_settings
from custom_components.htbw.const import STORE_TRUST
from custom_components.htbw.function_permissions import (
    apply_function_permissions,
    function_permissions,
    starting_permissions,
)
from custom_components.htbw.websocket import (
    COMMAND_SETTINGS_CAPABILITIES_REFRESH,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
)

from .test_conversation_agents import _call, _ok, ai  # noqa: F401
from .test_household_roles import _fail_writes
from .test_person_reset import _content, client  # noqa: F401

AT = "2026-01-01T00:00:00+00:00"
BOTH = ("view", "control")


def _add(hass: HomeAssistant, *domains: str) -> None:
    for domain in domains:
        er.async_get(hass).async_get_or_create(domain, "synthetic", f"{domain}-1")


def _saved(entry: MockConfigEntry) -> dict[str, tuple[tuple[str, ...], tuple[str, ...]]]:
    held = function_permissions(_content(entry, STORE_TRUST))
    # The client fixture's own AI permission is not what these tests are about.
    return {f: (p.view, p.control) for f, p in held.items() if f != "ai_conversation"}


def test_household_starts_with_everything_but_control_of_locks_and_alarms() -> None:
    """Only what a capability supports is given, and only to the Household role."""
    available = {
        "lighting": BOTH,
        "temperature": ("view",),
        "lock": BOTH,
        "alarm_control_panel": BOTH,
        "door_access": BOTH,
        "covers": BOTH,
        "nothing": (),
    }
    assert starting_permissions({}, available) == {
        "alarm_control_panel": {"view": ["household"], "control": []},
        "covers": {"view": ["household"], "control": ["household"]},
        "door_access": {"view": ["household"], "control": []},
        "lighting": {"view": ["household"], "control": ["household"]},
        "lock": {"view": ["household"], "control": []},
        "temperature": {"view": ["household"], "control": []},
    }


def test_a_saved_choice_is_never_replaced_an_empty_one_included() -> None:
    """Turned off by the household stays off, whatever is refreshed later."""
    trust: dict[str, Any] = {}
    for chosen in (["household"], []):
        apply_function_permissions(
            trust,
            changes={"lighting": {"view": chosen, "control": []}},
            roles={"household"},
            actor="synthetic-admin",
            at=AT,
        )
    assert function_permissions(trust)["lighting"].view == ()
    assert starting_permissions(trust, {"lighting": BOTH}) == {}


async def test_a_refresh_starts_what_has_no_permission_and_says_so(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
) -> None:
    """Saved with its evidence, reported once, and later choices stay the household's."""
    _add(hass, "light", "lock")
    assert _saved(setup_integration) == {}, "nothing is permitted before a Refresh"
    first = await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    assert first["refresh"]["started"] == ["lighting", "lock"]
    assert _saved(setup_integration) == {
        "lighting": (("household",), ("household",)),
        "lock": (("household",), ()),
    }
    record = _content(setup_integration, STORE_TRUST)["function_permissions"]["lock"]
    assert record["changed"]["actor"] and len(record["history"]) == 1

    # The household's own choice: Household off, Guest on. A later Refresh leaves it alone and
    # starts only what is new.
    chosen = {
        "type": COMMAND_SETTINGS_ROLES_SAVE,
        "permissions": {"lighting": {"view": ["guest"], "control": []}},
    }
    answer = await _ok(client, chosen)
    if "access_review" in answer:
        review = answer["access_review"]["digest"]
        await _ok(client, {**chosen, "confirmed_review": review})
    _add(hass, "fan")
    await hass.async_block_till_done()
    view = await _ok(client, {"type": COMMAND_SETTINGS_ROLES_GET})
    assert view["catalog"]["refresh_suggested"] is True
    second = await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    assert second["refresh"]["started"] == ["fan"]
    assert second["catalog"]["refresh_suggested"] is False
    assert _saved(setup_integration)["lighting"] == (("guest",), ())


async def test_nobody_gains_anything_when_the_start_cannot_be_saved(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The failure is reported, nothing is permitted, and refreshing again finishes it."""
    _add(hass, "light")
    with monkeypatch.context() as patch:
        _fail_writes(setup_integration, STORE_TRUST, patch)
        failed = await _call(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
        assert failed["error"]["code"] == "start_not_saved"
    assert _saved(setup_integration) == {}
    view = await _ok(client, {"type": COMMAND_SETTINGS_ROLES_GET})
    assert view["catalog"]["refresh_suggested"] is True
    again = await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    assert again["refresh"]["started"] == ["lighting"]


async def test_nothing_starts_while_a_restore_is_being_reviewed(
    hass: HomeAssistant,
    client: Any,  # noqa: F811
    setup_integration: MockConfigEntry,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DL-251 clause 3 (e): a restored record never regains access through a Refresh."""
    _add(hass, "light")
    with monkeypatch.context() as patch:
        patch.setattr(role_settings, "under_review", lambda trust: True)
        held = await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    assert held["refresh"]["started"] == [] and _saved(setup_integration) == {}
    after = await _ok(client, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    assert after["refresh"]["started"] == ["lighting"]
