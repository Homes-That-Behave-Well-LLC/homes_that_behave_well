"""The identity level each protected service needs (WP-24, CAP-023; DL-36, DL-76, DL-248).

Verifies BW-REQ-2421: each service a Person or the Home has set up shows the level it needs,
starting from its risk class, and an administrator can change it. Synthetic data only.
"""

from __future__ import annotations

import copy
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant

from custom_components.htbw import identity_levels
from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.home_resources import NamedResources
from custom_components.htbw.identity_levels import (
    CLASS_BANDS,
    OWNER_HOME,
    IdentityLevelError,
    applicable_operations,
    apply_identity_levels,
    async_save_identity_levels,
    levels_view,
    required_band,
    starting_band,
)
from custom_components.htbw.vocabulary import CATALOG
from custom_components.htbw.websocket import (
    COMMAND_IDENTITY_LEVELS_SAVE,
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETUP_RESET,
)

from .test_person_connections import (
    ALEX,
    SAM,
    Home,
    _call,
    _content,
    _get,
    _group,
    _save,
    _save_groups,
    home,  # noqa: F401
)

AT = "2026-01-01T00:00:00+00:00"
WORK = NamedResources("Work", "calendar", ("c1", "c2"))


def _set(content: dict[str, Any], changes: Any, owner: str = ALEX, group: Any = WORK) -> None:
    apply_identity_levels(
        content, owner=owner, groups=[group], changes=changes, actor="synthetic", at=AT
    )


def _band(content: dict[str, Any], owner: str = ALEX, resource: str = "c1") -> str:
    return required_band(
        content, owner=owner, capability="calendar", resource=resource, operation="view"
    )


# The rules (pure) ----------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("capability", "operation", "owner", "band"),
    [
        ("calendar", "view", ALEX, "moderate"),
        ("mail", "view", OWNER_HOME, "moderate"),
        ("weather", "view", OWNER_HOME, "none"),
        ("news", "view", ALEX, "low"),
        ("climate", "control", OWNER_HOME, "none"),
        ("covers", "control", OWNER_HOME, "none"),
        ("alarm_control_panel", "control", OWNER_HOME, "high"),
        ("door_access", "control", OWNER_HOME, "high"),
        ("lock", "control", OWNER_HOME, "high"),
        ("lock", "view", OWNER_HOME, "moderate"),
        ("temperature", "view", OWNER_HOME, "none"),
        ("humidity", "view", OWNER_HOME, "none"),
        ("pm25", "view", OWNER_HOME, "none"),
        ("occupancy", "view", OWNER_HOME, "high"),
        ("valve", "control", OWNER_HOME, "moderate"),
        ("valve", "view", OWNER_HOME, "moderate"),
        ("water_heater", "control", OWNER_HOME, "moderate"),
        ("siren", "control", OWNER_HOME, "high"),
        ("sensor.battery", "view", OWNER_HOME, "moderate"),
        ("not a capability!", "view", OWNER_HOME, "moderate"),
    ],
)
def test_a_level_starts_from_the_risk_class(
    capability: str, operation: str, owner: str, band: str
) -> None:
    """DL-76: undeclared is Disclosure, and a Person's own always needs somebody known."""
    assert starting_band(capability, operation, owner) == band


def test_every_capability_declares_a_class_with_a_default() -> None:
    """DL-76 clause 3: all six classes, and no capability outside them."""
    assert len(CLASS_BANDS) == 6
    assert {definition.risk for definition in CATALOG.values()} <= set(CLASS_BANDS)
    assert applicable_operations("mail") == ("view",)
    assert applicable_operations("interface") == ()
    assert applicable_operations("not a capability!") == ()


def test_a_choice_is_kept_for_each_operation_with_who_and_when() -> None:
    """DL-36: viewing and controlling are separate; saving the same again records nothing."""
    content: dict[str, Any] = {}
    _set(content, {"Work": {"view": "high"}})
    assert _band(content) == _band(content, resource="c2") == "high"
    assert content["identity_levels"]["c1"]["levels"] == {"view": "high"}
    _set(content, {"Work": {"view": "high"}})
    assert len(content["identity_levels"]["c1"]["history"]) == 1
    _set(content, {"Work": {"control": "very_high"}})
    held = content["identity_levels"]["c1"]
    assert held["levels"] == {"view": "high", "control": "very_high"}
    assert [h["levels"] for h in held["history"]] == [{"view": "high"}, held["levels"]]
    assert held["changed"] == {"at": AT, "actor": "synthetic"}


def test_another_owners_level_is_never_used() -> None:
    """What was chosen for one owner says nothing about the next."""
    content: dict[str, Any] = {}
    _set(content, {"Work": {"view": "none"}}, OWNER_HOME)
    assert _band(content, OWNER_HOME) == "none"
    assert _band(content) == "moderate"
    _set(content, {"Work": {"view": "low"}})
    assert content["identity_levels"]["c1"]["owner"] == ALEX
    assert len(content["identity_levels"]["c1"]["history"]) == 1
    assert _band(content, OWNER_HOME) == "moderate"


def test_an_entry_is_as_strict_as_its_strictest() -> None:
    """Something added to an entry later never lowers what the entry shows."""
    content: dict[str, Any] = {}
    _set(content, {"Work": {"view": "low"}}, group=NamedResources("Work", "calendar", ("c1",)))
    (shown,) = levels_view(content, ALEX, [WORK])
    assert shown["levels"]["view"] == {"level": "moderate", "suggested": "moderate"}
    assert levels_view(content, ALEX, [NamedResources("Odd", "not a capability!", ("x",))]) == []


@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"Play": {"view": "low"}},
        {"Work": {}},
        {"Work": {"delete": "low"}},
        {"Work": {"view": "certain"}},
        {"Work": {"view": "none"}},
    ],
)
def test_a_refused_change_changes_nothing(changes: Any) -> None:
    """A Person's own is never open to somebody unknown, nor an unknown level guessed at."""
    content: dict[str, Any] = {}
    with pytest.raises(IdentityLevelError) as err:
        _set(content, changes)
    assert err.value.code == "invalid_identity_level"
    assert content == {}


def test_malformed_levels_are_never_read_in_part() -> None:
    """Fail closed: nothing falls back to a weaker default."""
    good: dict[str, Any] = {}
    _set(good, {"Work": {"view": "high"}})
    broken: list[Any] = [[], {"c1": "high"}]
    for field, value in (
        ("owner", ""),
        ("levels", {}),
        ("levels", {"view": "none"}),
        ("levels", {"view": "certain"}),
        ("changed", {}),
        ("history", None),
        ("history", [{}]),
    ):
        section = copy.deepcopy(good["identity_levels"])
        section["c1"][field] = value
        broken.append(section)
    for section in broken:
        with pytest.raises(ValueError):
            _band({"identity_levels": section})


# With Home Assistant ------------------------------------------------------------------------
async def _levels(client: Any, person_id: str | None, changes: Any) -> dict[str, Any]:
    return await _call(
        client, {"type": COMMAND_IDENTITY_LEVELS_SAVE, "person_id": person_id, "changes": changes}
    )


async def test_an_administrator_sets_what_a_persons_calendar_needs(home: Home) -> None:  # noqa: F811
    """BW-REQ-2421: shown to the Person, changed only by an administrator, kept on a rename."""
    calendar = home.ids["alex"]
    await _save_groups(home.alex, [_group("Work", "calendar", calendar)])
    (entry,) = (await _get(home.alex))["identity_levels"]
    assert entry["levels"]["view"] == {"level": "moderate", "suggested": "moderate"}
    refused = await _levels(home.alex, ALEX, {"Work": {"view": "low"}})
    assert refused["error"]["code"] == "unauthorized"
    before = copy.deepcopy(_content(home.entry, STORE_HOUSEHOLD))
    saved = await _levels(home.admin, ALEX, {"Work": {"view": "high"}})
    assert saved["result"]["identity_levels"][0]["levels"]["view"]["level"] == "high"
    assert _content(home.entry, STORE_HOUSEHOLD) == before, "kept with the permissions"
    await _save_groups(home.alex, [_group("Office", "calendar", calendar)])
    (entry,) = (await _get(home.alex))["identity_levels"]
    assert (entry["name"], entry["levels"]["view"]["level"]) == ("Office", "high")
    stale = await _levels(home.admin, ALEX, {"Work": {"view": "low"}})
    assert stale["error"]["code"] == "invalid_identity_level"
    assert "identity_levels" not in await _get(home.alex, SAM), "nobody else's is shown"


async def test_a_persons_level_goes_with_the_service(home: Home) -> None:  # noqa: F811
    """Removed, or the setup reset: set up again, it starts from its class once more."""
    calendar = home.ids["alex"]
    for ending in ("removed", "reset"):
        await _save(home.alex, calendar=[calendar])
        await _levels(home.admin, ALEX, {"Calendar": {"view": "low"}})
        assert calendar in _content(home.entry)["identity_levels"]
        if ending == "removed":
            await _save(home.alex)
        else:
            reset = await _call(home.admin, {"type": COMMAND_SETUP_RESET, "person_id": ALEX})
            assert reset["success"], reset
        assert calendar not in _content(home.entry)["identity_levels"]


async def test_the_homes_services_have_levels_in_settings(home: Home) -> None:  # noqa: F811
    """BW-REQ-2421: weather needs nobody known; an administrator can still ask for more."""
    await _call(
        home.admin,
        {
            "type": COMMAND_SETTINGS_HOME_SAVE,
            "changes": {"vocabulary": [_group("Outside", "weather", home.ids["weather"])]},
        },
    )
    view = (await _call(home.admin, {"type": COMMAND_SETTINGS_ROLES_GET}))["result"]
    assert view["identity_levels"][0]["levels"] == {"view": {"level": "none", "suggested": "none"}}
    saved = await _levels(home.admin, None, {"Outside": {"view": "low"}})
    assert saved["result"]["identity_levels"][0]["levels"]["view"]["level"] == "low"


async def test_nothing_is_saved_when_it_cannot_be_read_or_confirmed(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """Fail closed: each refusal says why, and the level in effect stays."""
    await _save(home.alex, calendar=[home.ids["alex"]])
    changes = {"Calendar": {"view": "low"}}
    before = copy.deepcopy(_content(home.entry))

    async def _refused(user: Any = None) -> str:
        with pytest.raises(IdentityLevelError) as err:
            await async_save_identity_levels(
                hass, home.entry, user or await _admin(hass), ALEX, changes
            )
        return err.value.code

    assert await _refused(home.alex_user) == "not_authorized"
    with patch("custom_components.htbw.person_lifecycle.trust_content", return_value=None):
        assert await _refused() == "identity_levels_unavailable"
    with patch.object(identity_levels, "household_content", return_value=None):
        assert await _refused() == "identity_levels_unavailable"
    with patch.object(identity_levels, "apply_identity_levels", side_effect=ValueError):
        assert await _refused() == "identity_levels_unavailable"
    stores = home.entry.runtime_data.stores
    with patch.object(type(stores), "async_commit") as commit:
        commit.return_value.verified = False
        assert await _refused() == "identity_levels_not_saved"
        assert commit.call_args.args[0] == STORE_TRUST
    assert _content(home.entry) == before


async def _admin(hass: HomeAssistant) -> Any:
    return next(
        u for u in await hass.auth.async_get_users() if u.is_admin and not u.system_generated
    )
