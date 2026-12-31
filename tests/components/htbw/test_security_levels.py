"""Confirming who asks by voice: whether to, and how sure to be (WP-24, CAP-023; DL-76, DL-259).

Verifies BW-REQ-2421: each device or service the Home, a Room, a Person or Guest has set up shows
what confirms who asks for it, and an administrator can change it. Synthetic data only.
"""

from __future__ import annotations

import copy
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from pytest_homeassistant.common import MockUser

from custom_components.htbw import operational_trust_setup
from custom_components.htbw.const import STORE_HOUSEHOLD, STORE_TRUST
from custom_components.htbw.home_resources import NamedResources
from custom_components.htbw.operational_trust_setup import (
    async_save_operational_trust,
    shared_devices,
)
from custom_components.htbw.security_levels import (
    LEVELS,
    OWNER_GUEST,
    OWNER_HOME,
    SecurityLevelError,
    applicable_operations,
    apply_confirms,
    apply_security_levels,
    confirm_view,
    confirms,
    levels_view,
    own_capability,
    own_resource,
    required_level,
    strictest,
    suggested_confirm,
    suggested_level,
)
from custom_components.htbw.vocabulary import (
    CATALOG,
    RISK_CONVENIENCE,
    RISK_DISCLOSURE,
    RISK_FINANCIAL,
    RISK_SAFETY,
    RISK_SECURITY,
)
from custom_components.htbw.websocket import (
    COMMAND_MERGED_CREATE,
    COMMAND_OPERATIONAL_TRUST_GET,
    COMMAND_OPERATIONAL_TRUST_SAVE,
    COMMAND_PLACE_POSTURES_SETUP,
    COMMAND_ROOMS_CREATE,
    COMMAND_SETTINGS_CAPABILITIES_REFRESH,
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_ROLES_GET,
    COMMAND_SETTINGS_ROLES_SAVE,
    COMMAND_SETUP_RESET,
)

from .access_review import confirming
from .test_person_connections import (
    ALEX,
    SAM,
    Home,
    _call,
    _content,
    _entity,
    _group,
    _ok,
    _save,
    _save_groups,
    home,  # noqa: F401
)

AT = "2026-01-01T00:00:00+00:00"
WORK = NamedResources("Work", "calendar", ("c1", "c2"))
WORK_KEY = "calendar|Work"
ALEX_PAGE = f"person:{ALEX}"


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
        *((c, "control", None) for c in ("lighting", "climate", "covers", "ai_conversation")),
        *((c, "view", None) for c in ("weather", "news", "temperature", "humidity", "pm25")),
        *((c, "view", None) for c in ("occupancy", "binary_sensor.motion")),
        *((c, "view", "moderate") for c in ("calendar", "mail", "lists", "lock")),
        *((c, "view", "moderate") for c in ("sensor.power", "not a capability!")),
        *((c, "control", "moderate") for c in ("valve", "water_heater")),
        *((c, "control", "very_high+approval") for c in ("siren", "lawn_mower", "lock")),
        *((c, "control", "very_high+approval") for c in ("alarm_control_panel", "door_access")),
    ],
)
def test_where_each_capability_starts(capability: str, operation: str, level: str | None) -> None:
    """DL-259: None is Confirm person off; what declares nothing is always confirmed."""
    assert suggested_confirm(capability, operation) is (level is not None)
    assert suggested_level(capability, operation) == (level or "moderate")


def test_what_a_new_installation_confirms() -> None:
    """DL-261: Open starts off, Confirm and Strict start on, for all BehavesWell describes."""
    start = {
        operation: {c for c in CATALOG if suggested_confirm(c, operation)}
        & {c for c in CATALOG if operation in applicable_operations(c)}
        for operation in ("view", "control")
    }
    private = {"calendar", "todo", "ai_tasks", "notifications", "text_to_speech", "camera"}
    guarded = {"lock", "alarm_control_panel", "door_access", "siren", "lawn_mower"}
    guarded |= {"valve", "water_heater", "voice_assistant"}
    told = {"mail", "assets", "household_energy", "speech_to_text", "leak", "vibration"}
    told |= {"shared_trackers"}
    assert start == {"view": private | guarded | told, "control": private | guarded}
    everyday = ("sensor.battery", "binary_sensor.battery", "binary_sensor.motion")
    assert not any(suggested_confirm(c, "view") for c in everyday)


def test_every_capability_declares_a_class() -> None:
    """DL-76: no capability is outside the classes, and Governance never is one."""
    classes = {RISK_CONVENIENCE, RISK_DISCLOSURE, RISK_FINANCIAL, RISK_SAFETY, RISK_SECURITY}
    assert {definition.risk for definition in CATALOG.values()} <= classes
    assert applicable_operations("mail") == ("view",)
    assert applicable_operations("interface") == ()
    assert applicable_operations("not a capability!") == ()


def test_confirm_person_decides_whether_a_level_is_asked_at_all() -> None:
    """DL-259: the capability's choice is the trigger; the level is each thing's own."""
    content: dict[str, Any] = {}

    def _confirm(on: bool | None) -> None:
        apply_confirms(content, changes={"calendar": {"view": on}}, actor="synthetic", at=AT)

    assert _level(content) == "moderate"
    _set(content, {WORK_KEY: {"view": "high"}})
    _confirm(False)
    assert not confirms(content, "calendar", "view")
    assert _level(content) == "none"
    (shown,) = levels_view(content, ALEX, [WORK])
    assert set(shown["levels"]) == {"control"}, "controlling it is a choice of its own"
    _confirm(True)
    assert _level(content) == "high", "the level was kept"
    _confirm(None)
    assert confirm_view(content, "calendar")["view"] == {"on": True, "suggested": True}
    assert list(content["security_levels"]) == ["c1", "c2"]


def test_general_knowledge_can_be_confirmed_for_people_and_not_for_guest() -> None:
    """DL-259, the Owner's example: on for everybody, and None for Guest."""
    content: dict[str, Any] = {}
    ask = {"capability": "ai_conversation", "operation": "control"}
    alex, guest = (own_resource("ai_conversation", who) for who in (ALEX, OWNER_GUEST))
    assert own_capability(alex) == "ai_conversation" and own_capability("c1") is None
    assert required_level(content, owner=ALEX, resource=alex, **ask) == "none"
    apply_confirms(
        content, changes={"ai_conversation": {"control": True}}, actor="synthetic", at=AT
    )
    apply_security_levels(
        content,
        owner=OWNER_GUEST,
        groups=[NamedResources("", "ai_conversation", (guest,))],
        changes={"ai_conversation|": {"control": "none"}},
        actor="synthetic",
        at=AT,
    )
    assert required_level(content, owner=ALEX, resource=alex, **ask) == "moderate"
    assert required_level(content, owner=OWNER_GUEST, resource=guest, **ask) == "none"


@pytest.mark.parametrize(
    "bad", [{"lock": {}}, {"mail": {"control": True}}, {"not a capability!": {"view": True}}]
)
def test_confirm_person_is_only_for_what_applies(bad: Any) -> None:
    content: dict[str, Any] = {}
    with pytest.raises(SecurityLevelError):
        apply_confirms(content, changes=bad, actor="synthetic", at=AT)
    assert content == {}


def test_a_choice_is_kept_for_each_operation_with_who_and_when() -> None:
    """DL-36: viewing and controlling are separate; saving the same again records nothing."""
    content: dict[str, Any] = {}
    _set(content, {WORK_KEY: {"view": "high"}})
    assert _level(content) == _level(content, resource="c2") == "high"
    _set(content, {WORK_KEY: {"view": "high"}})
    assert len(content["security_levels"]["c1"]["history"]) == 1
    _set(content, {WORK_KEY: {"control": "none+approval"}})
    held = content["security_levels"]["c1"]
    assert held["levels"] == {"view": "high", "control": "none+approval"}
    assert [h["levels"] for h in held["history"]] == [{"view": "high"}, held["levels"]]
    assert held["changed"] == {"at": AT, "actor": "synthetic"}
    _set(content, {WORK_KEY: {"view": None, "control": None}})
    assert content["security_levels"] == {} and _level(content) == "moderate"


def test_another_owners_level_is_never_used() -> None:
    """What was chosen for one owner says nothing about the next."""
    content: dict[str, Any] = {}
    _set(content, {WORK_KEY: {"view": "high"}}, OWNER_HOME)
    assert _level(content, OWNER_HOME) == "high"
    assert _level(content) == "moderate"
    _set(content, {WORK_KEY: {"view": "none"}})
    assert content["security_levels"]["c1"]["owner"] == ALEX
    assert len(content["security_levels"]["c1"]["history"]) == 1
    assert _level(content, OWNER_HOME) == "moderate"


def test_an_entry_is_as_strict_as_its_strictest() -> None:
    """Something added to an entry later never lowers what the entry shows."""
    assert strictest(["none+approval", "high", "moderate"]) == "high+approval"
    content: dict[str, Any] = {}
    _set(content, {WORK_KEY: {"view": "none"}}, group=NamedResources("Work", "calendar", ("c1",)))
    (shown,) = levels_view(content, ALEX, [WORK])
    assert shown["levels"]["view"] == {"level": "moderate", "suggested": "moderate"}
    odd = [NamedResources("Odd", "not a capability!", ("x",)), NamedResources("E", "mail", ())]
    assert levels_view(content, ALEX, odd) == []


@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"calendar|Play": {"view": "none"}},
        {"Work": {"view": "none"}},
        {WORK_KEY: {}},
        {WORK_KEY: {"delete": "none"}},
        {WORK_KEY: {"view": "certain"}},
        {WORK_KEY: {"view": "on"}},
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
    _set(good, {WORK_KEY: {"view": "high"}})
    broken: list[Any] = [[], {"c1": "high"}]
    for field, value in (
        ("owner", ""),
        ("levels", {}),
        ("owner", "capability"),
        ("levels", {"view": "certain"}),
        ("levels", {"view": "off"}),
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
    bands = {"none", "low", "moderate", "high", "very_high"}
    assert bands | {f"{band}+approval" for band in bands} == LEVELS


# With Home Assistant ------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def assistant(request: pytest.FixtureRequest) -> None:
    """A voice assistant, wherever Home Assistant runs: without one nothing is asked."""
    if "home" in request.fixturenames:
        _entity(request.getfixturevalue("hass"), "assist_satellite.den")


async def _get(client: Any, subject: str) -> Any:
    return (await _ok(client, {"type": COMMAND_OPERATIONAL_TRUST_GET, "subject": subject}))[
        "entries"
    ]


async def _put(client: Any, subject: str, changes: Any) -> dict[str, Any]:
    return await _call(
        client, {"type": COMMAND_OPERATIONAL_TRUST_SAVE, "subject": subject, "changes": changes}
    )


async def _confirm(client: Any, capability: str, **on: bool | None) -> dict[str, Any]:
    return await _call(client, {"type": COMMAND_SETTINGS_ROLES_SAVE, "confirms": {capability: on}})


async def test_who_sets_what_a_persons_calendar_needs(home: Home) -> None:  # noqa: F811
    """BW-REQ-2421: changed by the Person or an administrator (DL-262), kept on a rename."""
    calendar = home.ids["alex"]
    await _save_groups(home.alex, [_group("Work", "calendar", calendar)])
    (entry,) = await _get(home.alex, ALEX_PAGE)
    assert entry["levels"]["view"] == {"level": "moderate", "suggested": "moderate"}
    own = await _put(home.alex, ALEX_PAGE, {WORK_KEY: {"view": "none"}})
    assert own["result"]["entries"][0]["levels"]["view"]["level"] == "none"
    before = copy.deepcopy(_content(home.entry, STORE_HOUSEHOLD))
    saved = await _put(home.admin, ALEX_PAGE, {WORK_KEY: {"view": "high+approval"}})
    assert saved["result"]["entries"][0]["levels"]["view"]["level"] == "high+approval"
    assert _content(home.entry, STORE_HOUSEHOLD) == before, "kept with the permissions"
    await _save_groups(home.alex, [_group("Office", "calendar", calendar)])
    (entry,) = await _get(home.alex, ALEX_PAGE)
    assert (entry["name"], entry["levels"]["view"]["level"]) == ("Office", "high+approval")
    stale = await _put(home.admin, ALEX_PAGE, {WORK_KEY: {"view": "none"}})
    assert stale["error"]["code"] == "invalid_security_level"
    for subject in (f"person:{SAM}", OWNER_HOME, OWNER_GUEST, "place:den", "elsewhere"):
        assert await _get(home.alex, subject) == [], "nobody else's is shown"


async def test_a_persons_level_goes_with_the_service(home: Home) -> None:  # noqa: F811
    """Removed, or the setup reset: set up again, it starts where it is suggested once more."""
    calendar = home.ids["alex"]
    for ending in ("removed", "reset"):
        await _save(home.alex, calendar=[calendar])
        await _put(home.admin, ALEX_PAGE, {"calendar|Calendar": {"view": "none"}})
        assert calendar in _content(home.entry)["security_levels"]
        if ending == "removed":
            await _save(home.alex)
        else:
            reset = await _call(home.admin, {"type": COMMAND_SETUP_RESET, "person_id": ALEX})
            assert reset["success"], reset
        assert calendar not in _content(home.entry)["security_levels"]


async def test_the_home_asks_only_where_confirm_person_is_on(home: Home) -> None:  # noqa: F811
    """BW-REQ-2421, DL-259: weather asks nothing until an administrator says to confirm."""
    await _ok(
        home.admin,
        {
            "type": COMMAND_SETTINGS_HOME_SAVE,
            "changes": {"vocabulary": [_group("Outside", "weather", home.ids["weather"])]},
        },
    )
    await _ok(home.admin, {"type": COMMAND_SETTINGS_CAPABILITIES_REFRESH})
    # DL-272: new until reviewed, and asked about nowhere before that.
    chosen = {"type": COMMAND_SETTINGS_ROLES_SAVE, "placements": {"weather": "home"}}
    assert (await _confirm(home.admin, "weather", view=True))["success"]
    assert await _get(home.admin, OWNER_HOME) == []
    await _ok(home.admin, chosen)
    assert len(await _get(home.admin, OWNER_HOME)) == 1
    await _confirm(home.admin, "weather", view=None)
    assert await _get(home.admin, OWNER_HOME) == []
    assert (await _confirm(home.alex, "weather", view=True))["error"]["code"] == "unauthorized"
    saved = await _confirm(home.admin, "weather", view=True)
    shown = next(f for f in saved["result"]["functions"] if f["function"] == "weather")
    assert shown["confirm"] == {"view": {"on": True, "suggested": False}}
    (entry,) = await _get(home.admin, OWNER_HOME)
    assert (entry["key"], entry["levels"]["view"]["level"]) == ("weather|Outside", "moderate")
    saved = await _put(home.admin, OWNER_HOME, {"weather|Outside": {"view": "high"}})
    assert saved["result"]["entries"][0]["levels"]["view"]["level"] == "high"
    with patch("custom_components.htbw.role_settings._trust", return_value=None):
        refused = await _confirm(home.admin, "weather", view=False)
        assert refused["error"]["code"] == "permissions_not_saved"
    refused = await _confirm(home.admin, "weather", control=True)
    assert refused["error"]["code"] == "invalid_settings"
    await _confirm(home.admin, "weather", view=None)
    assert await _get(home.admin, OWNER_HOME) == []


async def test_a_rooms_lock_has_one_level_wherever_it_is_shown(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """DL-259: the Room's own Setup asks; a Merged Place shows the same lock at the same level."""
    areas = ar.async_get(hass)
    floor = fr.async_get(hass).async_create("Ground").floor_id
    hall, porch = (areas.async_create(name, floor_id=floor).id for name in ("Hall", "Porch"))
    lock = _entity(hass, "lock.front")
    await hass.async_block_till_done()
    created = await _call(
        home.admin,
        {
            "type": COMMAND_ROOMS_CREATE,
            "area_id": hall,
            "vocabulary": [
                {"name": "Front door", "capability": "lock", "entity_ids": ["lock.front"]}
            ],
        },
    )
    assert created["success"], created
    page = f"place:{hall}"
    (entry,) = await _get(home.admin, page)
    assert entry["levels"]["control"]["level"] == "very_high+approval"
    assert entry["levels"]["view"]["level"] == "moderate"
    saved = await _put(home.admin, page, {"lock|Front door": {"control": "high"}})
    assert saved["success"], saved
    assert _content(home.entry)["security_levels"][lock]["owner"] == "place"
    merged = await _ok(
        home.admin, {"type": COMMAND_MERGED_CREATE, "area_ids": [hall, porch], "name": "Entry"}
    )
    (entry,) = await _get(home.admin, f"place:{merged['merged_id']}")
    assert entry["levels"]["control"]["level"] == "high"
    assert await _get(home.admin, "place:nowhere") == []
    assert lock in {r for group in shared_devices(hass, home.entry) for r in group.resources}


async def test_a_place_that_uses_postures_can_confirm_who_changes_them(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    den = ar.async_get(hass).async_create("Study").id
    await _ok(home.admin, {"type": COMMAND_ROOMS_CREATE, "area_id": den})
    await _ok(home.admin, {"type": COMMAND_PLACE_POSTURES_SETUP, "area_id": den, "enabled": True})
    assert await _get(home.admin, f"place:{den}") == [], "DL-261: it starts off"
    assert (await _confirm(home.admin, "room_posture", view=True, control=True))["success"]
    (entry,) = await _get(home.admin, f"place:{den}")
    assert (entry["name"], entry["capability"]) == ("", "room_posture")
    assert (await _confirm(home.admin, "room_posture", view=False, control=False))["success"]
    assert await _get(home.admin, f"place:{den}") == []


async def test_guest_and_each_person_have_general_knowledge_of_their_own(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """DL-259: on for everybody, None for Guest; only those whose role may ask have it."""
    _entity(hass, "conversation.assistant")
    await hass.async_block_till_done()
    both = {"view": ["household", "guest"], "control": ["household", "guest"]}
    permitted = await confirming(
        _call,
        home.admin,
        {"type": COMMAND_SETTINGS_ROLES_SAVE, "permissions": {"ai_conversation": both}},
    )
    assert permitted["success"], permitted
    assert await _get(home.admin, OWNER_GUEST) == []
    assert (await _confirm(home.admin, "ai_conversation", control=True))["success"]
    saved = await _put(home.admin, OWNER_GUEST, {"ai_conversation|": {"control": "none"}})
    assert saved["result"]["entries"][0]["levels"]["control"]["level"] == "none"
    (alex,) = await _get(home.alex, ALEX_PAGE)
    assert alex["levels"]["control"]["level"] == "moderate"
    saved = await _put(home.admin, ALEX_PAGE, {"ai_conversation|": {"control": "high"}})
    assert saved["success"], saved
    await _save(home.alex, calendar=[home.ids["alex"]])
    kept = next(e for e in await _get(home.alex, ALEX_PAGE) if not e["name"])
    assert kept["levels"]["control"]["level"] == "high", "another change keeps it"


async def test_without_a_voice_assistant_nothing_is_asked(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """DL-258 clause 4: this only ever applies to a voice request, so there is no choice."""
    await _save(home.alex, calendar=[home.ids["alex"]])
    er.async_get(hass).async_remove("assist_satellite.den")
    await hass.async_block_till_done()
    assert await _get(home.alex, ALEX_PAGE) == []
    view = await _ok(home.admin, {"type": COMMAND_SETTINGS_ROLES_GET})
    assert not any(function["confirm"] for function in view["functions"])


async def test_what_cannot_be_read_is_said_and_never_shown_as_nothing(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """Fail closed: None is unreadable, an empty list is nothing to confirm."""
    module = "custom_components.htbw.operational_trust_setup"
    for name in ("trust_content", "household_content"):
        with patch(f"{module}.{name}", return_value=None):
            assert await _get(home.admin, OWNER_HOME) is None
    hall = ar.async_get(hass).async_create("Hall").id
    await _ok(home.admin, {"type": COMMAND_ROOMS_CREATE, "area_id": hall})
    with patch(f"{module}.load_holder", side_effect=KeyError):
        assert await _get(home.admin, f"place:{hall}") is None
        assert [g.capability for g in shared_devices(hass, home.entry)] == ["room_posture"]
    unknown = await _call(home.admin, {"type": COMMAND_OPERATIONAL_TRUST_GET, "subject": "attic"})
    assert unknown["error"]["code"] == "invalid_security_level"


async def test_nothing_is_saved_when_it_cannot_be_read_or_confirmed(
    hass: HomeAssistant,
    home: Home,  # noqa: F811
) -> None:
    """Fail closed: each refusal says why, and the level in effect stays."""
    await _save(home.alex, calendar=[home.ids["alex"]])
    before = copy.deepcopy(_content(home.entry))
    admin = next(
        u for u in await hass.auth.async_get_users() if u.is_admin and not u.system_generated
    )

    async def _refused(user: Any = admin) -> str:
        with pytest.raises(SecurityLevelError) as err:
            await async_save_operational_trust(
                hass, home.entry, user, ALEX_PAGE, {"calendar|Calendar": {"view": "none"}}
            )
        return err.value.code

    assert await _refused(MockUser(name="Synthetic", is_owner=False)) == "not_authorized"
    for name, given in (
        ("trust_content", {"return_value": None}),
        ("household_content", {"return_value": None}),
        ("apply_security_levels", {"side_effect": ValueError}),
    ):
        with patch.object(operational_trust_setup, name, **given):
            assert await _refused() == "security_levels_unavailable"
    stores = home.entry.runtime_data.stores
    with patch.object(type(stores), "async_commit") as commit:
        commit.return_value.verified = False
        assert await _refused() == "security_levels_not_saved"
        assert commit.call_args.args[0] == STORE_TRUST
    assert _content(home.entry) == before
