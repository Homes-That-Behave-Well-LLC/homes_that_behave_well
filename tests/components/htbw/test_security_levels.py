"""The security level of each capability and service (WP-24, CAP-023; DL-76, DL-248, DL-258).

Verifies BW-REQ-2421: each service a Person or the Home has set up shows the level it needs,
starting from its capability's, and an administrator can change it. Synthetic data only.
"""

from __future__ import annotations

import copy
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.htbw import security_levels
from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.home_resources import NamedResources
from custom_components.htbw.security_levels import (
    CLASS_LEVELS,
    OWNER_HOME,
    SecurityLevelError,
    applicable_operations,
    apply_capability_levels,
    apply_security_levels,
    async_save_security_levels,
    capability_levels,
    class_level,
    levels_view,
    required_level,
)
from custom_components.htbw.vocabulary import CATALOG
from custom_components.htbw.websocket import (
    COMMAND_SECURITY_LEVELS_SAVE,
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
    COMMAND_SETUP_RESET,
)

from .test_person_connections import (
    ALEX,
    SAM,
    Home,
    _call,
    _content,
    _entity,
    _get,
    _group,
    _save,
    _save_groups,
    home,  # noqa: F401
)

AT = "2026-01-01T00:00:00+00:00"
WORK = NamedResources("Work", "calendar", ("c1", "c2"))


def _set(content: dict[str, Any], changes: Any, owner: str = ALEX, group: Any = WORK) -> None:
    apply_security_levels(
        content, owner=owner, groups=[group], changes=changes, actor="synthetic", at=AT
    )


def _level(content: dict[str, Any], owner: str = ALEX, resource: str = "c1") -> str:
    return required_level(
        content, owner=owner, capability="calendar", resource=resource, operation="view"
    )


# The rules (pure) ----------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("capability", "operation", "level"),
    [
        ("lighting", "control", "open"),
        ("climate", "control", "open"),
        ("covers", "control", "open"),
        ("weather", "view", "open"),
        ("temperature", "view", "open"),
        ("humidity", "view", "open"),
        ("pm25", "view", "open"),
        ("occupancy", "view", "open"),
        ("binary_sensor.motion", "view", "open"),
        ("calendar", "view", "confirm"),
        ("mail", "view", "confirm"),
        ("valve", "control", "confirm"),
        ("water_heater", "control", "confirm"),
        ("lock", "view", "confirm"),
        ("sensor.battery", "view", "confirm"),
        ("not a capability!", "view", "confirm"),
        ("lock", "control", "strict"),
        ("alarm_control_panel", "control", "strict"),
        ("door_access", "control", "strict"),
        ("siren", "control", "strict"),
        ("lawn_mower", "control", "strict"),
    ],
)
def test_where_each_capability_starts(capability: str, operation: str, level: str) -> None:
    """DL-258: the starting levels; one that declares nothing is never open."""
    assert class_level(capability, operation) == level


def test_a_service_follows_its_capability_until_it_has_its_own() -> None:
    """DL-258: one choice for the capability, and an exception where somebody made one."""
    content: dict[str, Any] = {}

    def _capability(level: str | None) -> None:
        apply_capability_levels(
            content, changes={"calendar": {"view": level}}, actor="synthetic", at=AT
        )

    _capability("strict")
    assert capability_levels(content, "calendar")["view"] == {
        "level": "strict",
        "suggested": "confirm",
        "chosen": True,
    }
    (shown,) = levels_view(content, ALEX, [WORK])
    assert shown["levels"]["view"] == {"level": "strict", "suggested": "strict", "chosen": False}
    _set(content, {"Work": {"view": "confirm"}})
    assert _level(content) == "confirm" and _level(content, OWNER_HOME) == "strict"
    _set(content, {"Work": {"view": None}})
    assert _level(content) == "strict", "cleared, it follows the capability again"
    _capability(None)
    assert _level(content) == "confirm" and content["security_levels"] == {}
    _capability(None)
    for bad in ({"lock": {}}, {"lock": {"view": "certain"}}, {"mail": {"control": "open"}}):
        with pytest.raises(SecurityLevelError):
            apply_capability_levels(content, changes=bad, actor="synthetic", at=AT)
    assert content["security_levels"] == {}


def test_every_capability_declares_a_class_with_a_default() -> None:
    """DL-76: no capability is outside the classes, and Governance never is one."""
    assert "governance" not in CLASS_LEVELS
    assert {definition.risk for definition in CATALOG.values()} <= set(CLASS_LEVELS)
    assert applicable_operations("mail") == ("view",)
    assert applicable_operations("interface") == ()
    assert applicable_operations("not a capability!") == ()


def test_a_choice_is_kept_for_each_operation_with_who_and_when() -> None:
    """DL-36: viewing and controlling are separate; saving the same again records nothing."""
    content: dict[str, Any] = {}
    _set(content, {"Work": {"view": "strict"}})
    assert _level(content) == _level(content, resource="c2") == "strict"
    assert content["security_levels"]["c1"]["levels"] == {"view": "strict"}
    _set(content, {"Work": {"view": "strict"}})
    assert len(content["security_levels"]["c1"]["history"]) == 1
    _set(content, {"Work": {"control": "open"}})
    held = content["security_levels"]["c1"]
    assert held["levels"] == {"view": "strict", "control": "open"}
    assert [h["levels"] for h in held["history"]] == [{"view": "strict"}, held["levels"]]
    assert held["changed"] == {"at": AT, "actor": "synthetic"}


def test_another_owners_level_is_never_used() -> None:
    """What was chosen for one owner says nothing about the next."""
    content: dict[str, Any] = {}
    _set(content, {"Work": {"view": "strict"}}, OWNER_HOME)
    assert _level(content, OWNER_HOME) == "strict"
    assert _level(content) == "confirm"
    _set(content, {"Work": {"view": "open"}})
    assert content["security_levels"]["c1"]["owner"] == ALEX
    assert len(content["security_levels"]["c1"]["history"]) == 1
    assert _level(content, OWNER_HOME) == "confirm"


def test_an_entry_is_as_strict_as_its_strictest() -> None:
    """Something added to an entry later never lowers what the entry shows."""
    content: dict[str, Any] = {}
    _set(content, {"Work": {"view": "open"}}, group=NamedResources("Work", "calendar", ("c1",)))
    (shown,) = levels_view(content, ALEX, [WORK])
    assert shown["levels"]["view"] == {"level": "confirm", "suggested": "confirm", "chosen": True}
    assert levels_view(content, ALEX, [NamedResources("Odd", "not a capability!", ("x",))]) == []


@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"Play": {"view": "open"}},
        {"Work": {}},
        {"Work": {"delete": "open"}},
        {"Work": {"view": "certain"}},
    ],
)
def test_a_refused_change_changes_nothing(changes: Any) -> None:
    """An unknown entry, operation or level is never guessed at."""
    content: dict[str, Any] = {}
    with pytest.raises(SecurityLevelError) as err:
        _set(content, changes)
    assert err.value.code == "invalid_security_level"
    assert content == {}


def test_malformed_levels_are_never_read_in_part() -> None:
    """Fail closed: nothing falls back to a weaker default."""
    good: dict[str, Any] = {}
    _set(good, {"Work": {"view": "strict"}})
    broken: list[Any] = [[], {"c1": "strict"}]
    for field, value in (
        ("owner", ""),
        ("levels", {}),
        ("owner", "capability"),
        ("levels", {"view": "certain"}),
        ("changed", {}),
        ("history", None),
        ("history", [{}]),
    ):
        section = copy.deepcopy(good["security_levels"])
        section["c1"][field] = value
        broken.append(section)
    for section in broken:
        with pytest.raises(ValueError):
            _level({"security_levels": section})


# With Home Assistant ------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def assistant(request: pytest.FixtureRequest) -> None:
    """A voice assistant, wherever Home Assistant runs: without one no level is offered."""
    if "home" in request.fixturenames:
        _entity(request.getfixturevalue("hass"), "assist_satellite.den")


async def _levels(client: Any, person_id: str | None, changes: Any) -> dict[str, Any]:
    return await _call(
        client, {"type": COMMAND_SECURITY_LEVELS_SAVE, "person_id": person_id, "changes": changes}
    )


async def test_an_administrator_sets_what_a_persons_calendar_needs(home: Home) -> None:  # noqa: F811
    """BW-REQ-2421: shown to the Person, changed only by an administrator, kept on a rename."""
    calendar = home.ids["alex"]
    await _save_groups(home.alex, [_group("Work", "calendar", calendar)])
    (entry,) = (await _get(home.alex))["security_levels"]
    assert entry["levels"]["view"] == {
        "level": "confirm",
        "suggested": "confirm",
        "chosen": False,
    }
    refused = await _levels(home.alex, ALEX, {"Work": {"view": "open"}})
    assert refused["error"]["code"] == "unauthorized"
    before = copy.deepcopy(_content(home.entry, STORE_HOUSEHOLD))
    saved = await _levels(home.admin, ALEX, {"Work": {"view": "strict"}})
    assert saved["result"]["security_levels"][0]["levels"]["view"]["level"] == "strict"
    assert _content(home.entry, STORE_HOUSEHOLD) == before, "kept with the permissions"
    await _save_groups(home.alex, [_group("Office", "calendar", calendar)])
    (entry,) = (await _get(home.alex))["security_levels"]
    assert (entry["name"], entry["levels"]["view"]["level"]) == ("Office", "strict")
    stale = await _levels(home.admin, ALEX, {"Work": {"view": "open"}})
    assert stale["error"]["code"] == "invalid_security_level"
    assert "security_levels" not in await _get(home.alex, SAM), "nobody else's is shown"


async def test_a_persons_level_goes_with_the_service(home: Home) -> None:  # noqa: F811
    """Removed, or the setup reset: set up again, it starts from its class once more."""
    calendar = home.ids["alex"]
    for ending in ("removed", "reset"):
        await _save(home.alex, calendar=[calendar])
        await _levels(home.admin, ALEX, {"Calendar": {"view": "open"}})
        assert calendar in _content(home.entry)["security_levels"]
        if ending == "removed":
            await _save(home.alex)
        else:
            reset = await _call(home.admin, {"type": COMMAND_SETUP_RESET, "person_id": ALEX})
            assert reset["success"], reset
        assert calendar not in _content(home.entry)["security_levels"]


async def test_the_homes_services_have_levels_in_settings(home: Home) -> None:  # noqa: F811
    """BW-REQ-2421: weather starts open; an administrator can still ask for more."""
    await _call(
        home.admin,
        {
            "type": COMMAND_SETTINGS_HOME_SAVE,
            "changes": {"vocabulary": [_group("Outside", "weather", home.ids["weather"])]},
        },
    )
    view = (await _call(home.admin, {"type": COMMAND_SETTINGS_ROLES_GET}))["result"]
    assert view["security_levels"][0]["levels"] == {
        "view": {"level": "open", "suggested": "open", "chosen": False}
    }
    saved = await _levels(home.admin, None, {"Outside": {"view": "confirm"}})
    assert saved["result"]["security_levels"][0]["levels"]["view"]["level"] == "confirm"


async def test_an_administrator_sets_a_capabilitys_level_with_its_permissions(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """DL-258: on the capability's own card, in the same save; suggested again when cleared."""
    await _save(home.alex, calendar=[home.ids["alex"]])

    async def _choose(client: Any, level: Any) -> dict[str, Any]:
        return await _call(
            client,
            {"type": COMMAND_SETTINGS_ROLES_SAVE, "levels": {"calendar": {"view": level}}},
        )

    def _shown(view: dict[str, Any]) -> Any:
        return next(f for f in view["functions"] if f["function"] == "calendar")["levels"]["view"]

    assert (await _choose(home.alex, "open"))["error"]["code"] == "unauthorized"
    saved = await _choose(home.admin, "strict")
    assert _shown(saved["result"]) == {"level": "strict", "suggested": "confirm", "chosen": True}
    (entry,) = (await _get(home.alex))["security_levels"]
    assert entry["levels"]["view"]["level"] == "strict"
    assert (await _choose(home.admin, "certain"))["error"]["code"] == "invalid_settings"
    with patch("custom_components.htbw.role_settings._trust", return_value=None):
        assert (await _choose(home.admin, "open"))["error"]["code"] == "permissions_not_saved"
    saved = await _choose(home.admin, None)
    assert _shown(saved["result"])["chosen"] is False


async def test_without_a_voice_assistant_no_level_is_offered(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """DL-258: a level only ever applies to a voice request, so there is nothing to choose."""
    await _save(home.alex, calendar=[home.ids["alex"]])
    er.async_get(hass).async_remove("assist_satellite.den")
    await hass.async_block_till_done()
    assert (await _get(home.alex))["security_levels"] == []
    view = (await _call(home.admin, {"type": COMMAND_SETTINGS_ROLES_GET}))["result"]
    assert view["security_levels"] == []
    assert not any(function["levels"] for function in view["functions"])


async def test_nothing_is_saved_when_it_cannot_be_read_or_confirmed(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """Fail closed: each refusal says why, and the level in effect stays."""
    await _save(home.alex, calendar=[home.ids["alex"]])
    changes = {"Calendar": {"view": "open"}}
    before = copy.deepcopy(_content(home.entry))

    async def _refused(user: Any = None) -> str:
        with pytest.raises(SecurityLevelError) as err:
            await async_save_security_levels(
                hass, home.entry, user or await _admin(hass), ALEX, changes
            )
        return err.value.code

    assert await _refused(home.alex_user) == "not_authorized"
    with patch("custom_components.htbw.person_lifecycle.trust_content", return_value=None):
        assert await _refused() == "security_levels_unavailable"
    with patch.object(security_levels, "household_content", return_value=None):
        assert await _refused() == "security_levels_unavailable"
    with patch.object(security_levels, "apply_security_levels", side_effect=ValueError):
        assert await _refused() == "security_levels_unavailable"
    stores = home.entry.runtime_data.stores
    with patch.object(type(stores), "async_commit") as commit:
        commit.return_value.verified = False
        assert await _refused() == "security_levels_not_saved"
        assert commit.call_args.args[0] == STORE_TRUST
    assert _content(home.entry) == before


async def _admin(hass: HomeAssistant) -> Any:
    return next(
        u for u in await hass.auth.async_get_users() if u.is_admin and not u.system_generated
    )
