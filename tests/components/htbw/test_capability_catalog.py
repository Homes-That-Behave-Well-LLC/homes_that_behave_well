"""One capability catalog, Refresh Capabilities and View/Control applicability (DL-237).

Room Vocabulary and Function Permissions use one authoritative catalog
(``vocabulary.CATALOG``) by the same stable identifiers. Which capabilities the household's
Home Assistant has is recorded only by an administrator's Refresh, checked against the
live entity registry: a Refresh grants nothing, a capability that disappears permits
nothing at once, one that returns permits nothing until a Refresh revalidates it, and an
operation a capability cannot perform is never available. Verifies the DL-237 obligations
listed in the test-requirement map. Synthetic data only.
"""

from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
from typing import Any

import pytest
from homeassistant.components.cover import CoverDeviceClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.htbw.capability_catalog import (
    PERMISSION_CAPABILITIES,
    CatalogEntry,
    apply_refresh,
    async_capability_names,
    build_live,
    differences,
    effective_operations,
    live_catalog,
    stored_catalog,
)
from custom_components.htbw.function_permissions import (
    FUNCTIONS,
    LEGACY_FUNCTIONS,
    FunctionOutcome,
    apply_function_permissions,
    evaluate_function,
    function_permissions,
)
from custom_components.htbw.storage import records_from_content
from custom_components.htbw.vocabulary import (
    CAPABILITIES,
    CATALOG,
    DOOR_ACCESS_CLASSES,
    FEATURE_CALENDAR_CREATE_EVENT,
    FEATURE_CAMERA_ON_OFF,
    FEATURE_SATELLITE_ANNOUNCE,
    FEATURE_TODO_CREATE_ITEM,
    SCOPE_PLACE,
    entity_capable,
)

AT = "2026-01-01T00:00:00+00:00"
LATER = "2026-02-01T00:00:00+00:00"
ACTOR = "synthetic-admin"
BOTH = frozenset({"view", "control"})


def _entry(view: bool = True, control: bool = True, *sources: str) -> CatalogEntry:
    return CatalogEntry(view=view, control=control, sources=sources or ("synthetic",))


def test_one_catalog_with_one_identity_for_both_presentations() -> None:
    """A, B: Room Vocabulary is a presentation of the catalog, not a second catalog."""
    assert all(CATALOG[c] is d for c, d in CAPABILITIES.items())
    assert set(CAPABILITIES) < set(CATALOG)
    # Function Permissions presents the same identifiers: those that can be viewed or used.
    assert set(FUNCTIONS) == set(PERMISSION_CAPABILITIES) <= set(CATALOG)
    assert {"lighting", "covers", "media", "climate", "temperature", "weather"} <= set(FUNCTIONS)
    # Nothing to view or operate is not a function; no Home Assistant domain name doubles
    # a catalog identifier.
    assert "interface" not in FUNCTIONS
    assert not set(LEGACY_FUNCTIONS) & set(FUNCTIONS)
    assert set(LEGACY_FUNCTIONS.values()) <= set(FUNCTIONS)
    # Every Place capability is offered to a Room, locks and fans as much as lights, and
    # nothing else is (DL-242). Room Posture is BehavesWell's own, with its own setting;
    # Assets are its own too, and each has a device a Room can choose (DL-322).
    assert set(CAPABILITIES) == {
        c for c, d in CATALOG.items() if d.scope == SCOPE_PLACE and not d.behaveswell
    } | {"assets"}
    assert {"lock", "fan", "switch", "camera", "vacuum", "valve"} <= set(CAPABILITIES)
    assert "room_posture" not in CAPABILITIES


def test_view_and_control_apply_only_where_the_capability_supports_them() -> None:
    """C, D: read-only capabilities have no control; features gate operation."""
    assert (CATALOG["temperature"].view, CATALOG["temperature"].control) == (True, False)
    assert (CATALOG["weather"].view, CATALOG["weather"].control) == (True, False)
    assert (CATALOG["lighting"].view, CATALOG["lighting"].control) == (True, True)
    assert CATALOG["calendar"].control_feature == FEATURE_CALENDAR_CREATE_EVENT
    assert CATALOG["todo"].control_feature == FEATURE_TODO_CREATE_ITEM
    assert CATALOG["camera"].control_feature == FEATURE_CAMERA_ON_OFF
    assert CATALOG["voice_assistant"].control_feature == FEATURE_SATELLITE_ANNOUNCE
    household: dict[str, Any] = {}
    trust: dict[str, Any] = {}
    apply_function_permissions(
        trust,
        changes={"temperature": {"view": ["guest"], "control": ["guest"]}},
        roles={"household", "guest"},
        actor=ACTOR,
        at=AT,
    )

    def decide(operation: str) -> FunctionOutcome:
        return evaluate_function(
            household,
            trust,
            {"temperature": frozenset({"view"})},
            resolved_person_id=None,
            function="temperature",
            operation=operation,
        ).outcome

    assert decide("view") is FunctionOutcome.ROLE_PERMITS
    # A stored control choice never makes a read-only capability controllable.
    assert decide("control") is FunctionOutcome.NOT_APPLICABLE


def _native_constants(component: str) -> Any:
    """A Home Assistant component's ``const`` module, read on its own.

    Importing a component package also imports its platform code (assist_satellite needs
    hassil, camera needs stream and numpy), which this test environment does not install;
    each ``const`` module imports only the standard library and ``homeassistant.util``.
    """
    package = importlib.util.find_spec(f"homeassistant.components.{component}")
    assert package is not None and package.submodule_search_locations
    spec = importlib.util.spec_from_file_location(
        f"htbw_test_{component}_const",
        Path(package.submodule_search_locations[0]) / "const.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_native_feature_bits_are_home_assistants() -> None:
    """D: the named feature bits equal Home Assistant's own entity feature flags."""
    satellite = _native_constants("assist_satellite").AssistSatelliteEntityFeature
    calendar = _native_constants("calendar").CalendarEntityFeature
    camera = _native_constants("camera").CameraEntityFeature
    todo = _native_constants("todo").TodoListEntityFeature

    assert FEATURE_SATELLITE_ANNOUNCE == satellite.ANNOUNCE
    assert FEATURE_CALENDAR_CREATE_EVENT == calendar.CREATE_EVENT
    assert FEATURE_CAMERA_ON_OFF == camera.ON_OFF
    assert FEATURE_TODO_CREATE_ITEM == todo.CREATE_TODO_ITEM


def test_a_refresh_records_what_changed_and_grants_nothing() -> None:
    """E, F, G: new is default-denied; grants are kept; unavailable is kept, not in effect."""
    content: dict[str, Any] = {}
    trust: dict[str, Any] = {}
    assert stored_catalog(content) == (None, {})
    result = apply_refresh(
        content,
        live={"lighting": _entry(), "temperature": _entry(control=False)},
        actor=ACTOR,
        at=AT,
    )
    assert (result.new, result.returned, result.unavailable) == (
        ("lighting", "temperature"),
        (),
        (),
    )
    refreshed, stored = stored_catalog(content)
    assert refreshed == {"at": AT, "actor": ACTOR}
    assert stored["lighting"].available and stored["lighting"].entry.control
    # A Refresh grants nothing: no function permission exists, so nobody may use it.
    assert function_permissions(trust) == {}
    catalog = effective_operations(stored, {"lighting": _entry()})
    assert (
        evaluate_function(
            {}, trust, catalog, resolved_person_id=None, function="lighting", operation="view"
        ).outcome
        is FunctionOutcome.NOT_PERMITTED
    )
    apply_function_permissions(
        trust,
        changes={"lighting": {"control": ["household"]}},
        roles={"household"},
        actor=ACTOR,
        at=AT,
    )
    granted = copy.deepcopy(trust)

    # Home Assistant loses lighting: at once nothing is available, before any Refresh.
    assert effective_operations(stored, {}) == {}
    result = apply_refresh(
        content, live={"temperature": _entry(control=False)}, actor=ACTOR, at=LATER
    )
    assert result.unavailable == ("lighting",)
    _, stored = stored_catalog(content)
    assert stored["lighting"].available is False
    assert content["capability_catalog"]["capabilities"]["lighting"]["changed"]["at"] == LATER
    # It returns: still nothing until a Refresh revalidates it, and its roles are kept.
    assert "lighting" not in effective_operations(stored, {"lighting": _entry()})
    result = apply_refresh(
        content,
        live={"lighting": _entry(), "temperature": _entry(control=False)},
        actor=ACTOR,
        at=LATER,
    )
    assert result.returned == ("lighting",)
    _, stored = stored_catalog(content)
    assert effective_operations(stored, {"lighting": _entry()})["lighting"] == BOTH
    assert trust == granted, "a Refresh never touches permissions"


def test_changed_support_is_recorded_and_the_live_view_only_narrows_it() -> None:
    """G: what a capability supports changes only by a Refresh; live can only narrow it."""
    content: dict[str, Any] = {}
    apply_refresh(content, live={"calendar": _entry(control=False)}, actor=ACTOR, at=AT)
    _, stored = stored_catalog(content)
    # Home Assistant now reports event creation: not in effect until a Refresh records it.
    assert effective_operations(stored, {"calendar": _entry()})["calendar"] == {"view"}
    assert differences(stored, {"calendar": _entry()}).changed == ("calendar",)
    apply_refresh(content, live={"calendar": _entry()}, actor=ACTOR, at=LATER)
    _, stored = stored_catalog(content)
    assert effective_operations(stored, {"calendar": _entry()})["calendar"] == BOTH
    # It stops reporting it: control ends at once.
    assert effective_operations(stored, {"calendar": _entry(control=False)})["calendar"] == {"view"}
    # The same capability from another integration is not another capability.
    assert differences(stored, {"calendar": _entry(True, True, "other")}).new == ()


def test_room_posture_follows_its_own_contract_and_needs_no_refresh() -> None:
    """DL-236 with DL-237: available while a Place uses Room Postures. Assets always are."""
    own = {"assets": BOTH}
    assert effective_operations({}, live_catalog({}, room_postures=False)) == own
    assert effective_operations({}, live_catalog({}, room_postures=True)) == {
        "room_posture": BOTH,
        **own,
    }


def test_the_record_is_read_whole_or_not_at_all() -> None:
    """S: a malformed record makes nothing available (callers fail closed)."""
    good: dict[str, Any] = {}
    apply_refresh(good, live={"lighting": _entry()}, actor=ACTOR, at=AT)
    records_from_content(good)
    broken = [
        {"capability_catalog": {"refreshed": {"at": AT, "actor": ACTOR}}},
        {"capability_catalog": {"refreshed": None, "capabilities": {}}},
    ]
    toaster = copy.deepcopy(good)
    # Not a capability identifier: neither described in the catalog nor shaped like a
    # derived one (DL-242), which is a Home Assistant domain or domain.device_class.
    toaster["capability_catalog"]["capabilities"]["Toaster Oven"] = toaster["capability_catalog"][
        "capabilities"
    ]["lighting"]
    broken.append(toaster)
    missing = copy.deepcopy(good)
    del missing["capability_catalog"]["capabilities"]["lighting"]["sources"]
    broken.append(missing)
    for content in broken:
        with pytest.raises(ValueError):
            stored_catalog(content)
        with pytest.raises(ValueError):
            records_from_content(content)


def test_permissions_saved_under_a_domain_name_are_read_and_kept_under_the_catalog_id() -> None:
    """U: Core 0.13.0 to 0.14.0 saved ``light``; nothing is lost, nothing stored twice."""
    trust: dict[str, Any] = {
        "function_permissions": {
            "light": {
                "view": ["household"],
                "control": [],
                "changed": {"at": AT, "actor": ACTOR},
                "history": [{"at": AT, "actor": ACTOR, "view": ["household"], "control": []}],
            }
        }
    }
    stored = function_permissions(trust)
    assert stored["lighting"].view == ("household",)
    apply_function_permissions(
        trust,
        changes={"media": {"view": ["household"]}},
        roles={"household"},
        actor=ACTOR,
        at=LATER,
    )
    assert "light" not in trust["function_permissions"]
    assert function_permissions(trust)["lighting"].view == ("household",)


async def test_the_live_view_comes_from_home_assistants_registry(hass: HomeAssistant) -> None:
    """C, D, G: enabled primary entities; control only with the native feature."""
    registry = er.async_get(hass)
    registry.async_get_or_create("light", "synthetic", "overhead")
    registry.async_get_or_create("calendar", "synthetic", "family", supported_features=0)
    registry.async_get_or_create(
        "sensor", "synthetic", "den_temperature", original_device_class="temperature"
    )
    disabled = registry.async_get_or_create("lock", "synthetic", "front")
    registry.async_update_entity(disabled.entity_id, disabled_by=er.RegistryEntryDisabler.USER)
    live = build_live(hass)
    assert set(live) == {"lighting", "calendar", "temperature"}
    assert live["lighting"] == CatalogEntry(True, True, ("synthetic",))
    assert live["temperature"].control is False
    assert live["calendar"].control is False, "creating events needs the native feature"
    registry.async_get_or_create(
        "calendar",
        "synthetic",
        "work",
        supported_features=FEATURE_CALENDAR_CREATE_EVENT,
    )
    assert build_live(hass)["calendar"].control is True


# --- DL-242: the catalog is what Home Assistant has --------------------------------------


async def test_every_household_capability_home_assistant_has_is_in_the_catalog(
    hass: HomeAssistant,
) -> None:
    """BW-REQ-2380, BW-REQ-2381, BW-REQ-2382, BW-REQ-2383: described capabilities first,
    then every other primary entity's capability, derived from Home Assistant's own
    classification; only Home Assistant's own machinery is left out, and a device's
    adjustments are part of its device."""
    devices = dr.async_get(hass)
    entry = MockConfigEntry(domain="synthetic")
    entry.add_to_hass(hass)
    feed = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={("synthetic", "forecast")},
        entry_type=dr.DeviceEntryType.SERVICE,
    )
    speaker = devices.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("synthetic", "speaker")}
    )
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "sensor", "synthetic", "wind", original_device_class="wind_speed", device_id=feed.id
    )
    registry.async_get_or_create(
        "sensor", "synthetic", "gust", original_device_class="wind_speed", device_id=feed.id
    )
    registry.async_get_or_create("media_player", "synthetic", "speaker", device_id=speaker.id)
    registry.async_get_or_create("number", "synthetic", "bass", device_id=speaker.id)
    registry.async_get_or_create("button", "synthetic", "doorbell_chime")
    registry.async_get_or_create("conversation", "synthetic", "assistant")
    registry.async_get_or_create("automation", "synthetic", "morning")
    registry.async_get_or_create(
        "sensor", "backup", "last_backup", original_device_class="timestamp"
    )
    registry.async_get_or_create("sensor", "ms365_mail", "inbox_unread")
    hass.services.async_register("button", "press", lambda call: None)
    live = build_live(hass)
    assert set(live) == {
        "media",
        "ai_conversation",
        "mail",
        "sensor.wind_speed",
        "button",
    }, "machinery, Home Assistant's own integrations and a speaker's bass are not capabilities"
    # A derived capability: one entry for both wind sensors, the Home's because an
    # unrecognized service in no Area starts there (DL-246); viewed, and not operated, since the
    # sensor domain offers no action.
    assert live["sensor.wind_speed"] == CatalogEntry(True, False, ("synthetic",), ("home",))
    # A standalone button is a Place capability, operated through its domain's action.
    assert live["button"] == CatalogEntry(True, True, ("synthetic",), ("place",))
    # Described Person capabilities keep their catalog scope.
    assert live["mail"].scopes == ("person", "home") and live["ai_conversation"].scopes == (
        "person",
    )
    assert live["media"].scopes == ("place",)


async def test_a_derived_capability_is_recorded_permitted_and_evaluated_like_any_other(
    hass: HomeAssistant,
) -> None:
    """BW-REQ-2380, BW-REQ-2383: a Refresh records a derived capability with its scope, it
    permits no role until one is chosen, and the evaluator decides it like any described one."""
    registry = er.async_get(hass)
    registry.async_get_or_create("button", "synthetic", "garage_chime")
    hass.services.async_register("button", "press", lambda call: None)
    live = build_live(hass)
    content: dict[str, Any] = {}
    result = apply_refresh(content, live=live, actor=ACTOR, at=AT)
    assert result.new == ("button",)
    assert content["capability_catalog"]["capabilities"]["button"]["scopes"] == ["place"]
    _refreshed, stored = stored_catalog(content)
    effective = effective_operations(stored, live)
    assert effective["button"] == BOTH
    household: dict[str, Any] = {}
    trust: dict[str, Any] = {}
    nobody = evaluate_function(
        household, trust, effective, resolved_person_id=None, function="button", operation="control"
    )
    assert nobody.outcome is FunctionOutcome.NOT_PERMITTED
    apply_function_permissions(
        trust, changes={"button": {"control": ["guest"]}}, roles={"guest"}, actor=ACTOR, at=AT
    )
    permitted = evaluate_function(
        household, trust, effective, resolved_person_id=None, function="button", operation="control"
    )
    assert permitted.outcome is FunctionOutcome.ROLE_PERMITS
    # A record written before DL-242, without a scope, is still read (as a Place capability).
    old: dict[str, Any] = copy.deepcopy(content)
    record = old["capability_catalog"]["capabilities"]["button"]
    del record["scopes"]
    assert stored_catalog(old)[1]["button"].entry.scopes == ("place",)
    # And one written before DL-246, with a single scope.
    record["scope"] = "person"
    assert stored_catalog(old)[1]["button"].entry.scopes == ("person",)
    record["scopes"] = []
    with pytest.raises(ValueError, match="scopes"):
        stored_catalog(old)


async def test_derived_capabilities_have_home_assistants_own_names(hass: HomeAssistant) -> None:
    """BW-REQ-2380: a derived capability is named by Home Assistant, never invented."""
    names = await async_capability_names(hass, ["sensor.wind_speed", "button", "lighting"])
    assert "lighting" not in names, "a described capability keeps the panel's own name"
    assert names.get("sensor.wind_speed") in (None, "Wind speed")
    assert names.get("button") in (None, "Button")


@pytest.mark.parametrize(
    ("device_class", "capability"),
    [
        *((c, "door_access") for c in ("door", "garage", "gate")),
        *((c.value, "covers") for c in CoverDeviceClass if c not in DOOR_ACCESS_CLASSES),
        (None, "covers"),
    ],
)
async def test_a_cover_is_a_shade_or_a_way_in_and_never_both(
    hass: HomeAssistant, device_class: str | None, capability: str
) -> None:
    """DL-256: the doors Home Assistant itself protects are apart from comfort."""
    entity = er.async_get(hass).async_get_or_create(
        "cover", "synthetic", "one", original_device_class=device_class
    )
    held = [c for c in ("covers", "door_access") if entity_capable(hass, entity.entity_id, c)]
    assert held == [capability]
