"""Websocket commands for the BehavesWell Core application panel (Issue #226).

Every command requires a household user (authenticated, active, non-system), which
Home Assistant's ``ws_require_user(allow_system_user=False)`` enforces. Writes also
require an administrator (``require_admin``). Every write is validated in full, then
committed with one verified write to ``htbw.household`` (``household.async_commit``,
CR-2); a write that cannot be verified is reported as not saved. Results are minimized
(Owner decision O3): never another user's Home Assistant user ID, secrets, credentials,
storage paths or privileged configuration.

Native Areas and People are never created here: the panel calls Home Assistant's own
``config/area_registry/create`` and ``person/create`` (DL-149 Tier 1). There are no
delete commands; Rooms are removed only through Repairs after their native Area was
deleted, and native records never by BehavesWell Core. A Merged Place is created and
dissolved here (DL-162); unmerging only ever adds configuration to member Rooms and
removes the Merged Place's own record.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import asdict, replace
from datetime import datetime, timedelta
from typing import Any

import probatio
from homeassistant.auth.models import User
from homeassistant.components import websocket_api
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from .asset_duty_ideas import async_suggest_duties
from .asset_files import storage_root
from .asset_proposal import async_propose_profile
from .asset_records import (
    assets_view,
    async_asset_checked,
    async_asset_view,
    async_decline_advice,
    async_remove_asset,
    async_save_asset,
    insurance_rows,
)
from .asset_research import async_research_asset, may_research, may_show_photos
from .assets import ERR_NO_ASSET, AssetError
from .assist_pin import async_save_pin
from .assist_setup import AssistSetupError, assist_view, async_add_to_assist
from .authorization import linked_person_id
from .capability_catalog import async_capability_names
from .capability_moves import async_capability_context
from .change_history import HISTORY_PLACE, SavedBy
from .commissioning import (
    CommissioningError,
    Holder,
    MergedPlace,
    commissioning_counts,
    create_merged,
    holder_data,
    load_holder,
    merged_record,
    name_replication,
    parse_merged,
    place_holders,
    place_record_for,
    plan_place_save,
    save_place,
    union_function_names,
    union_groups,
    unmerge,
    unmerge_items,
    validate_name,
)
from .concierge_profiles import (
    FOLLOW_CHOICES,
    KEY_GUEST,
    NO_PROFILE,
    ConciergeError,
    person_key,
    profiles,
)
from .consent import ConsentDecision, ConsentError
from .const import DOMAIN, MERGED_ID_PREFIX, RECORD_PLACE, InteractionFunction
from .conversation_agents import (
    ERR_NOT_ADMIN,
    async_save_concierge,
    concierge_view,
    may_change_concierge,
)
from .delegated_access import GRANTABLE_OPERATIONS
from .environment import NATIVE_PURPOSES, choice_eligible, recordable_purposes
from .foundation import reference_exists
from .function_permissions import OPERATIONS as FUNCTION_OPERATIONS
from .home_resources import HomeResourceError, async_save_home_resources
from .household import async_commit
from .interaction import (
    TOGETHER_ROLES,
    DefaultChoice,
    InteractionError,
    validate_interaction,
)
from .inventory import build_inventory
from .light_levels import LightLevelError, async_set_light, lights_view
from .models import HTBWConfigEntry
from .music_requests import async_stop_following, following_view, playing_view
from .music_requests import offered as music_offered
from .music_source import Item, async_playlists
from .operational_trust_setup import async_save_operational_trust, operational_trust_view
from .overview import async_overview_view
from .people import get_person, list_people
from .permission_impact import AccessReviewRequired
from .person_connections import (
    ConnectionsError,
    async_connections_view,
    async_save_connections,
)
from .person_lifecycle import (
    async_assign_caretaker,
    async_decide,
    async_retry_deletion,
    async_revoke_caretaker,
    async_set_caretaker_operations,
    async_update_setup,
)
from .person_reset import async_reset_setup, voice_deletion_outstanding
from .person_setup import CARETAKER_SCOPES, PersonSetupError, household_content
from .placement import PLACE_CHOICES
from .posture_control import (
    PostureControlError,
    async_set_participation,
    async_set_posture,
    posture_view,
)
from .role_settings import (
    SettingsError,
    async_refresh_capabilities,
    async_save_asset_types,
    async_save_postures,
    async_save_settings,
    async_settings_view,
    new_capability_count,
)
from .room_config import FIELD_REFERENCES, unsupported_assignments, validate_selections
from .room_presence import place_presence_view, room_presence_view
from .room_volumes import (
    VOLUMES,
    RoomVolumeError,
    async_set_volume,
    speaker_entity,
    volumes_view,
)
from .security_levels import SecurityLevelError
from .speaker import voice_reach
from .speaker_groups import (
    async_align_soon,
    may_play_together,
    together_choice,
    together_view,
)
from .storage import PlaceRecord, new_place_id, put
from .subjects import (
    get_place,
    household_entry,
    household_placements,
    list_places,
    room_capabilities,
)
from .subjects import reference_label as unmerge_label
from .tracker_records import RELIABILITIES
from .tracker_save import async_save_trackers
from .vocabulary import VocabularyError, VocabularyGroup, validate_function_names, validate_groups
from .voice_accuracy import (
    async_agree,
    async_forget_added,
    async_forget_results,
    async_keep_commands,
    async_results,
    async_test_command,
)
from .voice_enrollment import async_capture_phrase
from .voice_learning import async_save_learning

COMMAND_APP_INFO = "htbw/app/info"
COMMAND_PLACES_LIST = "htbw/places/list"
COMMAND_PLACES_GET = "htbw/places/get"
COMMAND_ROOMS_CREATE = "htbw/rooms/create"
COMMAND_ROOMS_UPDATE = "htbw/rooms/update"
COMMAND_MERGED_CREATE = "htbw/merged_places/create"
COMMAND_MERGED_UPDATE = "htbw/merged_places/update"
COMMAND_MERGED_UNMERGE_PLAN = "htbw/merged_places/unmerge_plan"
COMMAND_MERGED_UNMERGE = "htbw/merged_places/unmerge"
COMMAND_INVENTORY = "htbw/capabilities/inventory"
COMMAND_ENVIRONMENT_UPDATE = "htbw/places/environment/update"
COMMAND_PEOPLE_LIST = "htbw/people/list"
COMMAND_PEOPLE_GET = "htbw/people/get"
COMMAND_VOICE_CONSENT = "htbw/people/voice_identity/consent"
COMMAND_TRACKERS_SAVE = "htbw/people/tracker_evidence/save"
COMMAND_PIN_SAVE = "htbw/people/pin/save"
COMMAND_VOICE_LEARNING = "htbw/people/voice_learning/save"
COMMAND_ASSIST_ADD = "htbw/assist/add"
COMMAND_ROOM_PRESENCE = "htbw/people/room_presence/subscribe"
COMMAND_FOLLOW_STOP = "htbw/people/follow/stop"
COMMAND_HOME_PLAYING = "htbw/home/playing/subscribe"
COMMAND_PLACE_PRESENCE = "htbw/places/room_presence/subscribe"
ROOM_PRESENCE_INTERVAL = timedelta(seconds=5)
COMMAND_VOICE_CAPTURE = "htbw/people/voice_identity/capture"
COMMAND_ACCURACY_AGREE = "htbw/people/voice_accuracy/agree"
COMMAND_ACCURACY_CAPTURE = "htbw/people/voice_accuracy/capture"
COMMAND_ACCURACY_RESULTS = "htbw/people/voice_accuracy/results"
COMMAND_ACCURACY_DELETE = "htbw/people/voice_accuracy/delete"
COMMAND_ACCURACY_KEEP = "htbw/people/voice_accuracy/keep"
COMMAND_ACCURACY_RESET = "htbw/people/voice_accuracy/reset"
COMMAND_VOICE_RETRY = "htbw/people/voice_identity/retry_deletion"
COMMAND_SETUP_UPDATE = "htbw/people/setup/update"
COMMAND_SETUP_RESET = "htbw/people/setup/reset"
COMMAND_CARETAKER_ASSIGN = "htbw/people/caretakers/assign"
COMMAND_CARETAKER_REVOKE = "htbw/people/caretakers/revoke"
COMMAND_CARETAKER_PERMISSIONS = "htbw/people/caretakers/permissions"
COMMAND_SETTINGS_ROLES_GET = "htbw/settings/roles/get"
COMMAND_SETTINGS_ROLES_SAVE = "htbw/settings/roles/save"
COMMAND_SETTINGS_POSTURES_SAVE = "htbw/settings/postures/save"
COMMAND_SETTINGS_ASSET_TYPES_SAVE = "htbw/settings/asset_types/save"
COMMAND_SETTINGS_CAPABILITIES_REFRESH = "htbw/settings/capabilities/refresh"
COMMAND_SETTINGS_HOME_SAVE = "htbw/settings/home/save"
COMMAND_CONCIERGE_GET = "htbw/concierge/get"
COMMAND_CONCIERGE_SAVE = "htbw/concierge/save"
COMMAND_PLAYLIST_GET = "htbw/people/playlist/get"
COMMAND_PLAYLIST_SAVE = "htbw/people/playlist/save"
COMMAND_CONNECTIONS_GET = "htbw/people/connections/get"
COMMAND_CONNECTIONS_SAVE = "htbw/people/connections/save"
COMMAND_OPERATIONAL_TRUST_GET = "htbw/operational_trust/get"
COMMAND_OPERATIONAL_TRUST_SAVE = "htbw/operational_trust/save"
COMMAND_OVERVIEW_GET = "htbw/overview/get"
COMMAND_ASSETS_LIST = "htbw/assets/list"
COMMAND_ASSETS_GET = "htbw/assets/get"
COMMAND_ASSETS_SAVE = "htbw/assets/save"
COMMAND_ASSETS_REMOVE = "htbw/assets/remove"
COMMAND_ASSETS_RESEARCH = "htbw/assets/research"
COMMAND_ASSETS_CHECKED = "htbw/assets/checked"
COMMAND_ASSETS_PROFILE = "htbw/assets/profile"
COMMAND_ASSETS_ADVICE = "htbw/assets/advice"
COMMAND_ASSETS_INSURANCE = "htbw/assets/insurance"
COMMAND_ASSETS_DUTIES = "htbw/assets/duties"
COMMAND_PLACE_POSTURES_SETUP = "htbw/places/postures/setup"
COMMAND_PLACE_POSTURE_SET = "htbw/places/postures/set"
COMMAND_PLACE_VOLUME_SET = "htbw/places/volumes/set"
COMMAND_PLACE_LIGHT_SET = "htbw/places/lights/set"

ERR_NOT_LOADED = "not_loaded"
ERR_NOT_FOUND = "not_found"
ERR_ALREADY_CONFIGURED = "already_configured"
ERR_INVALID_FORMAT = "invalid_format"
ERR_UNSUPPORTED_REFERENCE_TYPE = "unsupported_reference_type"
ERR_UNREADABLE_ROOM = "unreadable_room"
ERR_ENVIRONMENT_NATIVE = "environment_native"
ERR_ENVIRONMENT_INELIGIBLE = "environment_ineligible"

_ROOM_WRITE_SCHEMA: dict[Any, Any] = {
    probatio.Required("area_id"): str,
    probatio.Optional("selections", default=dict): {str: [str]},
    # Household vocabulary (DL-163); omitted means unchanged.
    probatio.Optional("vocabulary"): list,
    probatio.Optional("function_names"): dict,
    # Room Interaction default choices (DL-169); omitted functions keep their marks.
    probatio.Optional("defaults"): dict,
}


@callback
def async_register_websocket_commands(hass: HomeAssistant) -> None:
    """Register the panel's websocket commands (once per Home Assistant instance)."""
    for handler in (
        ws_app_info,
        ws_places_list,
        ws_places_get,
        ws_rooms_create,
        ws_rooms_update,
        ws_merged_create,
        ws_merged_update,
        ws_merged_unmerge_plan,
        ws_merged_unmerge,
        ws_capability_inventory,
        ws_environment_update,
        ws_people_list,
        ws_people_get,
        ws_voice_consent,
        ws_trackers_save,
        ws_pin_save,
        ws_voice_learning,
        ws_assist_add,
        ws_voice_capture,
        ws_accuracy_agree,
        ws_accuracy_capture,
        ws_accuracy_results,
        ws_accuracy_delete,
        ws_accuracy_keep,
        ws_accuracy_reset,
        ws_voice_retry,
        ws_setup_update,
        ws_setup_reset,
        ws_caretaker_assign,
        ws_caretaker_revoke,
        ws_caretaker_permissions,
        ws_settings_roles_get,
        ws_settings_roles_save,
        ws_settings_postures_save,
        ws_settings_asset_types_save,
        ws_settings_capabilities_refresh,
        ws_settings_home_save,
        ws_concierge_get,
        ws_concierge_save,
        ws_playlist_get,
        ws_playlist_save,
        ws_connections_get,
        ws_connections_save,
        ws_operational_trust_get,
        ws_operational_trust_save,
        ws_overview_get,
        ws_assets_list,
        ws_assets_get,
        ws_assets_save,
        ws_assets_removal,
        ws_assets_research,
        ws_assets_profile,
        ws_assets_insurance,
        ws_assets_duties,
        ws_assets_checked,
        ws_assets_advice,
        ws_room_presence_subscribe,
        ws_follow_stop,
        ws_place_presence_subscribe,
        ws_home_playing_subscribe,
        ws_place_postures_setup,
        ws_place_posture_set,
        ws_place_volume_set,
        ws_place_light_set,
    ):
        websocket_api.async_register_command(hass, handler)


async def async_integration_version(hass: HomeAssistant) -> str:
    """The installed BehavesWell Core version, from the manifest."""
    integration = await async_get_integration(hass, DOMAIN)
    return str(integration.version)


def _saved(connection: websocket_api.ActiveConnection, merged_id: str | None = None) -> SavedBy:
    """Whose Save this is, and the Merged Place it is made on (DL-279)."""
    via = f"{HISTORY_PLACE}{merged_id}" if merged_id is not None else None
    return SavedBy(connection.user.id, dt_util.utcnow().isoformat(), via=via)


@websocket_api.websocket_command({probatio.Required("type"): COMMAND_APP_INFO})
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_app_info(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return the version, the caller's admin status, and the caller's own Person.

    An administrator is also told how many capabilities wait for a review (DL-272).
    """
    user = connection.user
    info: dict[str, Any] = {
        "version": await async_integration_version(hass),
        "is_admin": user.is_admin,
        "person_id": linked_person_id(hass, user),
    }
    if user.is_admin and (entry := household_entry(hass)) is not None:
        info["new_capabilities"] = new_capability_count(entry)
    connection.send_result(msg["id"], info)


@websocket_api.websocket_command({probatio.Required("type"): COMMAND_PLACES_LIST})
@websocket_api.ws_require_user(allow_system_user=False)
@callback
def ws_places_list(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Every native Area, with its Room status (household users)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    connection.send_result(msg["id"], list_places(hass, entry))


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_PLACES_GET, probatio.Required("area_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_places_get(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """One Place; administrators also receive its references and edit candidates."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    place = get_place(hass, entry, msg["area_id"], is_admin=connection.user.is_admin)
    if place is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "No such Place")
        return
    # Room Posture (DL-236): participation, and the current posture for whoever may see it.
    place["posture"] = posture_view(hass, entry, msg["area_id"], connection.user)
    # Its speaker's volumes (DL-300), for whoever may see them.
    place["volumes"] = volumes_view(hass, entry, msg["area_id"], connection.user)
    # What each of its lights comes back to (DL-305), for whoever may see them.
    place["lights"] = lights_view(hass, entry, msg["area_id"], connection.user)
    # A Merged Place's speakers as one (DL-301), for the same people.
    place["together"] = {
        function.value: view
        for function in TOGETHER_ROLES
        if place["volumes"] is not None
        and (view := together_view(hass, entry, msg["area_id"], function)) is not None
    }
    for function in TOGETHER_ROLES:
        if (role := (place.get("interaction") or {}).get(function.value)) is None:
            continue
        # Whether its speakers may be used together (DL-308), for who sets it up.
        speakers = [
            s
            for c in role["candidates"]
            if (s := speaker_entity(hass, FIELD_REFERENCES[c["field"]][1], c["id"])) is not None
        ]
        choice = together_choice(
            hass, entry, msg["area_id"], speakers, function, follows="follows" in role
        )
        if choice is not None and len(speakers) == len(role["candidates"]):
            role["together"] = choice
    if "capability_ids" in place:
        # Home Assistant's own names for the derived capabilities (DL-242).
        place["capability_names"] = await async_capability_names(hass, place["capability_ids"])
        place |= await async_capability_context(hass, entry, place)
    connection.send_result(msg["id"], place)


@websocket_api.websocket_command({probatio.Required("type"): COMMAND_PEOPLE_LIST})
@websocket_api.ws_require_user(allow_system_user=False)
@callback
def ws_people_list(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Every native Person, read live (household users; WP-20)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    connection.send_result(msg["id"], {"people": list_people(hass, entry, connection.user)})


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_PEOPLE_GET, probatio.Required("person_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_people_get(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """One native Person: Home Assistant attributes and Voice Identity status (WP-20)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    person = await get_person(hass, entry, connection.user, msg["person_id"])
    if person is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "No such Person")
        return
    connection.send_result(msg["id"], person)


async def _async_person_change(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
    change: Any,
    extra: Any = None,
) -> None:
    """Run one Person change through ``person_lifecycle``, then return the Person.

    Voice Identity changes are self only (DL-187 clause 3), not administrator-gated,
    because they are the Person's own decisions and an administrator is never their
    proxy. The Role and Minor are administrative (DL-231); who may change caretakers is
    decided in ``person_access`` (DL-262). ``extra`` adds what only this change's answer says.
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        await change(entry)
    except AccessReviewRequired as err:
        # Nothing was changed: the panel shows this and sends the change again, confirmed.
        connection.send_result(msg["id"], {"access_review": err.review})
        return
    except (ConsentError, PersonSetupError) as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    person = await get_person(hass, entry, connection.user, msg["person_id"])
    if person is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "No such Person")
        return
    connection.send_result(msg["id"], {**person, **(extra(entry) if extra else {})})


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_VOICE_CONSENT,
        probatio.Required("person_id"): str,
        probatio.Required("decision"): probatio.In([d.value for d in ConsentDecision]),
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_voice_consent(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The Person's own Voice Identity consent decision (DL-56; WP-21)."""
    await _async_person_change(
        hass,
        connection,
        msg,
        lambda entry: async_decide(
            hass, entry, connection.user, msg["person_id"], ConsentDecision(msg["decision"])
        ),
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_TRACKERS_SAVE,
        probatio.Required("person_id"): str,
        probatio.Required("changes"): [
            {
                probatio.Required("entity_id"): str,
                probatio.Optional("name"): str,
                probatio.Optional("reliability"): probatio.Any(None, probatio.In(RELIABILITIES)),
            }
        ],
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_trackers_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The Person's Device Trackers card, saved as a whole (DL-271, DL-287)."""
    await _async_person_change(
        hass,
        connection,
        msg,
        lambda entry: async_save_trackers(
            hass, entry, connection.user, msg["person_id"], msg["changes"]
        ),
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_VOICE_LEARNING,
        probatio.Required("person_id"): str,
        probatio.Required("on"): bool,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_voice_learning(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Whether everyday requests may join the Person's voiceprint (DL-297)."""
    await _async_person_change(
        hass,
        connection,
        msg,
        lambda entry: async_save_learning(
            hass, entry, connection.user, msg["person_id"], msg["on"]
        ),
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_PIN_SAVE,
        probatio.Required("person_id"): str,
        probatio.Required("pin"): probatio.Any(str, None),
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_pin_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Set the Person's PIN for shared screens, or remove it with null (DL-287)."""
    await _async_person_change(
        hass,
        connection,
        msg,
        lambda entry: async_save_pin(hass, entry, connection.user, msg["person_id"], msg["pin"]),
    )


@websocket_api.websocket_command({probatio.Required("type"): COMMAND_ASSIST_ADD})
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_assist_add(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Add BehavesWell Core to Home Assistant's assistants (DL-286); returns where it stands."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        await async_add_to_assist(hass, entry, connection.user)
    except AssistSetupError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(msg["id"], assist_view(hass, entry, connection.user))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_VOICE_CAPTURE,
        probatio.Required("person_id"): str,
        probatio.Required("index"): int,
        probatio.Required("assistant"): str,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_voice_capture(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Record one enrollment phrase through a voice assistant (DL-267; WP-22).

    Answers when the assistant has heard it, with a token and never the sound.
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        token = await async_capture_phrase(
            hass, entry, connection.user, msg["person_id"], msg["index"], msg["assistant"]
        )
    except ConsentError as err:
        connection.send_error(msg["id"], err.code, "The phrase was not recorded")
        return
    connection.send_result(msg["id"], {"captured": token})


async def _async_accuracy(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
    action: Callable[[HTBWConfigEntry], Awaitable[dict[str, Any] | None]],
) -> None:
    """Run one step of the voice accuracy test (DL-270; WP-91)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        result = await action(entry)
    except ConsentError as err:
        connection.send_error(msg["id"], err.code, "The voice test step was not done")
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ACCURACY_AGREE, probatio.Required("person_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_accuracy_agree(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Take part in the voice accuracy test (DL-270)."""
    await _async_accuracy(
        hass,
        connection,
        msg,
        lambda entry: async_agree(hass, entry, connection.user, msg["person_id"]),
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_ACCURACY_CAPTURE,
        probatio.Required("person_id"): str,
        probatio.Required("command"): int,
        probatio.Required("distance"): str,
        probatio.Required("assistant"): str,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_accuracy_capture(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Record and score one command; answers with its two levels, never with the sound."""
    await _async_accuracy(
        hass,
        connection,
        msg,
        lambda entry: async_test_command(
            hass,
            entry,
            connection.user,
            msg["person_id"],
            msg["command"],
            msg["distance"],
            msg["assistant"],
        ),
    )


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ACCURACY_RESULTS, probatio.Required("person_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_accuracy_results(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The Person's own accuracy test counts and levels (DL-270, DL-292)."""
    await _async_accuracy(
        hass,
        connection,
        msg,
        lambda entry: async_results(hass, entry, connection.user, msg["person_id"]),
    )


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ACCURACY_DELETE, probatio.Required("person_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_accuracy_delete(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Delete the Person's accuracy test results (DL-270)."""
    await _async_accuracy(
        hass,
        connection,
        msg,
        lambda entry: async_forget_results(hass, entry, connection.user, msg["person_id"]),
    )


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ACCURACY_KEEP, probatio.Required("person_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_accuracy_keep(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Add the commands the Person read to their voiceprint (DL-292)."""
    await _async_accuracy(
        hass,
        connection,
        msg,
        lambda entry: async_keep_commands(hass, entry, connection.user, msg["person_id"]),
    )


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ACCURACY_RESET, probatio.Required("person_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_accuracy_reset(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Put the Person's voiceprint back to its enrollment phrases (DL-269)."""
    await _async_accuracy(
        hass,
        connection,
        msg,
        lambda entry: async_forget_added(hass, entry, connection.user, msg["person_id"]),
    )


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_VOICE_RETRY, probatio.Required("person_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_voice_retry(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Try the Person's outstanding voice data deletion again (Contract D; WP-21)."""
    await _async_person_change(
        hass,
        connection,
        msg,
        lambda entry: async_retry_deletion(hass, entry, connection.user, msg["person_id"]),
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_SETUP_UPDATE,
        probatio.Required("person_id"): str,
        probatio.Optional("household_role"): probatio.Any(None, str),
        probatio.Optional("minor"): bool,
        probatio.Optional("requires_caretaker"): bool,
        probatio.Optional("confirmed_review"): str,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_setup_update(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Set a Person's Household role, Minor or Requires Caretaker (DL-231; WP-21)."""
    changes: dict[str, Any] = {
        key: msg[key] for key in ("household_role", "minor", "requires_caretaker") if key in msg
    }
    await _async_person_change(
        hass,
        connection,
        msg,
        lambda entry: async_update_setup(
            hass, entry, connection.user, msg["person_id"], changes, msg.get("confirmed_review")
        ),
    )


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_SETUP_RESET, probatio.Required("person_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_setup_reset(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Remove a Person's BehavesWell Setup (administrators; DL-228, DL-244)."""
    await _async_person_change(
        hass,
        connection,
        msg,
        lambda entry: async_reset_setup(hass, entry, connection.user, msg["person_id"]),
        lambda entry: {
            "voice_deletion_outstanding": voice_deletion_outstanding(entry, msg["person_id"])
        },
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_CARETAKER_ASSIGN,
        probatio.Required("person_id"): str,
        probatio.Required("caretaker_id"): str,
        probatio.Optional("scopes", default=list(CARETAKER_SCOPES)): [
            probatio.In(CARETAKER_SCOPES)
        ],
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_caretaker_assign(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Assign a caretaker, responsible for the Person's consent (DL-231, DL-235)."""
    await _async_person_change(
        hass,
        connection,
        msg,
        lambda entry: async_assign_caretaker(
            hass,
            entry,
            connection.user,
            msg["person_id"],
            msg["caretaker_id"],
            msg["scopes"],
        ),
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_CARETAKER_REVOKE,
        probatio.Required("person_id"): str,
        probatio.Required("relationship_id"): str,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_caretaker_revoke(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Revoke one caretaker relationship; the others are untouched (DL-231)."""
    await _async_person_change(
        hass,
        connection,
        msg,
        lambda entry: async_revoke_caretaker(
            hass, entry, connection.user, msg["person_id"], msg["relationship_id"]
        ),
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_CARETAKER_PERMISSIONS,
        probatio.Required("person_id"): str,
        probatio.Required("relationship_id"): str,
        probatio.Required("operations"): [probatio.In(GRANTABLE_OPERATIONS)],
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_caretaker_permissions(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Set the operations one caretaker holds for the Person; none revokes (DL-233)."""
    await _async_person_change(
        hass,
        connection,
        msg,
        lambda entry: async_set_caretaker_operations(
            hass,
            entry,
            connection.user,
            msg["person_id"],
            msg["relationship_id"],
            msg["operations"],
        ),
    )


def _validated(
    connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> dict[str, list[str]] | None:
    try:
        return validate_selections(msg["selections"])
    except (probatio.Invalid, ValueError) as err:
        connection.send_error(msg["id"], ERR_INVALID_FORMAT, str(err))
        return None


def _vocabulary_input(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
    entry: HTBWConfigEntry,
    holders: list[Holder],
) -> tuple[list[VocabularyGroup], dict[str, str]] | None:
    """The submitted groups and function names, validated; omitted means unchanged."""
    try:
        groups = (
            validate_groups(
                hass,
                msg["vocabulary"],
                [g for holder in holders for g in holder.groups],
                *room_capabilities(hass, household_placements(entry)),
            )
            if "vocabulary" in msg
            else union_groups(holders)
        )
        names = (
            validate_function_names(msg["function_names"])
            if "function_names" in msg
            else union_function_names(holders)
        )
    except VocabularyError as err:
        connection.send_error(msg["id"], f"vocabulary_{err.code}", str(err))
        return None
    return groups, names


def _interaction_input(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
    holders: list[Holder],
    selections: dict[str, list[str]],
    groups: list[VocabularyGroup],
) -> dict[InteractionFunction, DefaultChoice] | None:
    """The submitted default choices, validated against commissioned resources (DL-169).

    Room Interaction commissions nothing itself: a reference new to the Place must be a
    commissioned, role-eligible member of the submitted Devices & Capabilities groups.
    """
    try:
        defaults = validate_interaction(
            hass,
            [a for holder in holders for a in holder.assignments],
            selections,
            groups,
            msg.get("defaults"),
        )
        for choice in defaults.values():
            if isinstance(choice, frozenset):
                # One Room's speakers together (DL-308), and only where they can play in sync.
                speakers = [s for kind, ref in choice if (s := speaker_entity(hass, kind, ref))]
                if len(holders) != 1 or len(speakers) != len(choice):
                    raise InteractionError("invalid", "together")
                entry = household_entry(hass)
                if entry is None or may_play_together(hass, entry, holders[0].key, speakers):
                    raise InteractionError("not_in_sync")
        return defaults
    except InteractionError as err:
        connection.send_error(msg["id"], f"interaction_{err.code}", str(err))
        return None


def _send_commissioning_error(
    connection: websocket_api.ActiveConnection, msg: dict[str, Any], err: CommissioningError
) -> None:
    connection.send_error(msg["id"], err.code, str(err))


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ROOMS_CREATE, **_ROOM_WRITE_SCHEMA}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_rooms_create(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Make an existing Area a Room: its Place record, created by this household save.

    The Place record is created by this save, never before (DL-162), with its identity
    minted first (CR-6). The commit refuses it if another request created the Place in
    the meantime, so a Place is never created twice.
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    area_id = msg["area_id"]
    area = ar.async_get(hass).async_get_area(area_id)
    if area is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "No such Area")
        return
    if place_record_for(entry, area_id) is not None:
        connection.send_error(msg["id"], ERR_ALREADY_CONFIGURED, "This Area is already a Room")
        return
    if (selections := _validated(connection, msg)) is None:
        return
    holder = load_holder(area_id, None)
    if (vocabulary := _vocabulary_input(hass, connection, msg, entry, [holder])) is None:
        return
    if (
        defaults := _interaction_input(hass, connection, msg, [holder], selections, vocabulary[0])
    ) is None:
        return
    (planned,) = plan_place_save(hass, [holder], None, selections, *vocabulary, defaults=defaults)
    record = PlaceRecord(RECORD_PLACE, area_id, new_place_id(), area.name, holder_data(planned))
    try:
        await async_commit(hass, entry, [put(record, None)], by=_saved(connection))
    except CommissioningError as err:
        if err.code == "changed":
            connection.send_error(msg["id"], ERR_ALREADY_CONFIGURED, "This Area is already a Room")
            return
        _send_commissioning_error(connection, msg, err)
        return
    async_align_soon(hass, entry)
    connection.send_result(msg["id"], {"area_id": area_id})


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ROOMS_UPDATE, **_ROOM_WRITE_SCHEMA}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_rooms_update(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Change an existing Room: its Room Interaction and household vocabulary."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    area_id = msg["area_id"]
    record = place_record_for(entry, area_id)
    if record is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "No such Room")
        return
    try:
        holder = load_holder(area_id, record)
    except KeyError, TypeError, ValueError:
        connection.send_error(msg["id"], ERR_UNREADABLE_ROOM, "The Room's stored data is invalid")
        return
    if unsupported_assignments(holder.assignments):
        connection.send_error(
            msg["id"], ERR_UNSUPPORTED_REFERENCE_TYPE, "The Room has an unsupported reference"
        )
        return
    if (selections := _validated(connection, msg)) is None:
        return
    if (vocabulary := _vocabulary_input(hass, connection, msg, entry, [holder])) is None:
        return
    if (
        defaults := _interaction_input(hass, connection, msg, [holder], selections, vocabulary[0])
    ) is None:
        return
    try:
        await async_commit(
            hass,
            entry,
            save_place(hass, [holder], None, selections, *vocabulary, defaults=defaults),
            by=_saved(connection),
        )
    except CommissioningError as err:
        _send_commissioning_error(connection, msg, err)
        return
    async_align_soon(hass, entry)
    connection.send_result(msg["id"], {"area_id": area_id})


# --- Merged Places (DL-162) -------------------------------------------------------------


def _merged(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> tuple[HTBWConfigEntry, MergedPlace, list[Holder], Holder] | None:
    """The household entry, the Merged Place and its holders; sends the error if none."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return None
    record = merged_record(entry, msg["merged_id"])
    if record is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "No such Merged Place")
        return None
    try:
        merged = parse_merged(record)
        members, overlay = place_holders(hass, entry, merged)
    except KeyError, TypeError, ValueError:
        connection.send_error(msg["id"], ERR_UNREADABLE_ROOM, "The stored data is invalid")
        return None
    if any(unsupported_assignments(h.assignments) for h in [*members, overlay]):
        connection.send_error(
            msg["id"], ERR_UNSUPPORTED_REFERENCE_TYPE, "A Room has an unsupported reference"
        )
        return None
    return entry, merged, members, overlay


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_MERGED_CREATE,
        probatio.Required("area_ids"): [str],
        probatio.Required("name"): str,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_merged_create(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Create a Merged Place from eligible Areas; the backend enforces every rule."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        merged_id, changes = create_merged(hass, entry, msg["area_ids"], msg["name"])
        protected = await async_commit(hass, entry, changes, by=_saved(connection, merged_id))
    except CommissioningError as err:
        _send_commissioning_error(connection, msg, err)
        return
    async_align_soon(hass, entry)
    connection.send_result(msg["id"], {"merged_id": merged_id, "recovery_protected": protected})


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_MERGED_UPDATE,
        probatio.Required("merged_id"): str,
        probatio.Optional("name"): str,
        **{k: v for k, v in _ROOM_WRITE_SCHEMA.items() if str(k) != "area_id"},
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_merged_update(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Save a Merged Place's configuration, distributed to its member Rooms (DL-162)."""
    if (found := _merged(hass, connection, msg)) is None:
        return
    entry, merged, members, overlay = found
    if not members:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "No member Area exists")
        return
    try:
        title = (
            validate_name(entry, msg["name"], merged_id=merged.merged_id) if "name" in msg else None
        )
    except CommissioningError as err:
        _send_commissioning_error(connection, msg, err)
        return
    if (selections := _validated(connection, msg)) is None:
        return
    if (vocabulary := _vocabulary_input(hass, connection, msg, entry, [*members, overlay])) is None:
        return
    holders = [*members, overlay]
    if (
        defaults := _interaction_input(hass, connection, msg, holders, selections, vocabulary[0])
    ) is None:
        return
    try:
        protected = await async_commit(
            hass,
            entry,
            save_place(
                hass, members, overlay, selections, *vocabulary, title=title, defaults=defaults
            ),
            by=_saved(connection, merged.merged_id),
        )
    except CommissioningError as err:
        _send_commissioning_error(connection, msg, err)
        return
    async_align_soon(hass, entry)
    connection.send_result(
        msg["id"], {"merged_id": merged.merged_id, "recovery_protected": protected}
    )


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_MERGED_UNMERGE_PLAN, probatio.Required("merged_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@callback
def ws_merged_unmerge_plan(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """What unmerging would do, for the household to review and confirm."""
    if (found := _merged(hass, connection, msg)) is None:
        return
    _, merged, members, overlay = found
    areas = ar.async_get(hass)
    connection.send_result(
        msg["id"],
        {
            "merged_id": merged.merged_id,
            "name": merged.name,
            "members": [
                {
                    "area_id": m.key,
                    "name": area.name if area else m.key,
                    "exists": area is not None,
                    "commissioning": commissioning_counts(hass, [m]),
                }
                for m in members
                for area in (areas.async_get_area(m.key),)
            ],
            "items": [
                {
                    "key": item.key,
                    "kind": item.kind,
                    "function": item.function,
                    "group_name": item.group_name,
                    "capability": item.capability,
                    "label": unmerge_label(hass, item.reference_type, item.reference_id),
                    "exists": reference_exists(hass, item.reference_type, item.reference_id),
                }
                for item in unmerge_items(overlay)
            ],
            "names": name_replication(members, overlay),
        },
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_MERGED_UNMERGE,
        probatio.Required("merged_id"): str,
        probatio.Optional("destinations", default=dict): {str: str},
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_merged_unmerge(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Dissolve a Merged Place losslessly, as one unit; or change nothing.

    A governed Unmerge is not a deletion: the Merged Place's recovery evidence is
    released in the same commit step (CR-3), so it is never reported as lost. If the
    commit is not verified, nothing changed and the evidence stays.
    """
    if (found := _merged(hass, connection, msg)) is None:
        return
    entry, merged, _, _ = found
    try:
        await async_commit(
            hass,
            entry,
            unmerge(hass, entry, merged, msg["destinations"]),
            by=_saved(connection, merged.merged_id),
            released={merged.merged_id: "unmerge"},
        )
    except CommissioningError as err:
        _send_commissioning_error(connection, msg, err)
        return
    async_align_soon(hass, entry)
    connection.send_result(msg["id"], {"area_ids": list(merged.area_ids)})


# --- Capability inventory (DL-170 A) ----------------------------------------------------


@websocket_api.websocket_command({probatio.Required("type"): COMMAND_INVENTORY})
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@callback
def ws_capability_inventory(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Every configured integration's exposed resources and their capability states.

    Read only and Administrator only: it names every integration and resource.
    """
    connection.send_result(msg["id"], build_inventory(hass))


# --- Environmental Primary Authority (DEC-13, DL-217) -----------------------------------


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_ENVIRONMENT_UPDATE,
        probatio.Required("place_id"): str,
        probatio.Required("authority"): {str: str},
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_environment_update(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Record an administrator's Primary Authority choice for a Place (DEC-13, DL-217).

    ``place_id`` is an Area's id or a Merged Place's id; ``authority`` maps each changed
    purpose to the chosen source. Only those purposes change; everything else in the
    record stays, and the write is the one verified commit (CR-2) with the record checked
    unchanged since it was read. A choice must be a commissioned, eligible and available
    source of that purpose. A Physical Place's Temperature and Humidity are refused: they
    stay the native Area settings, changed through Home Assistant's own Area update (DL-157).
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    place_id = msg["place_id"]
    merged = place_id.startswith(MERGED_ID_PREFIX)
    record = merged_record(entry, place_id) if merged else place_record_for(entry, place_id)
    if record is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "No such Place")
        return
    try:
        if merged:
            members, owner = place_holders(hass, entry, parse_merged(record))
            groups = union_groups([*members, owner])
        else:
            owner = load_holder(place_id, record)
            groups = owner.groups
    except KeyError, TypeError, ValueError:
        connection.send_error(msg["id"], ERR_UNREADABLE_ROOM, "The stored data is invalid")
        return
    choices: dict[str, str] = msg["authority"]
    if not choices:
        connection.send_error(msg["id"], ERR_INVALID_FORMAT, "No purpose to change")
        return
    allowed = recordable_purposes(merged=merged)
    for purpose, entity_id in choices.items():
        if purpose not in allowed:
            code = ERR_ENVIRONMENT_NATIVE if purpose in NATIVE_PURPOSES else ERR_INVALID_FORMAT
            connection.send_error(msg["id"], code, f"{purpose} cannot be recorded here")
            return
        if not choice_eligible(hass, groups, purpose, entity_id):
            connection.send_error(
                msg["id"], ERR_ENVIRONMENT_INELIGIBLE, f"{entity_id} is not an eligible source"
            )
            return
    updated = replace(owner, authority={**owner.authority, **choices})
    try:
        protected = await async_commit(
            hass,
            entry,
            [put(replace(record, data=holder_data(updated)), record)],
            by=_saved(connection),
        )
    except CommissioningError as err:
        _send_commissioning_error(connection, msg, err)
        return
    connection.send_result(msg["id"], {"place_id": place_id, "recovery_protected": protected})


@websocket_api.websocket_command({probatio.Required("type"): COMMAND_SETTINGS_ROLES_GET})
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_settings_roles_get(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Entire Home > Setup: household roles and function permissions (administrators; DL-235)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    connection.send_result(msg["id"], await async_settings_view(hass, entry))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_SETTINGS_ROLES_SAVE,
        probatio.Optional("adds", default=dict): {str: str},
        probatio.Optional("renames", default=dict): {str: str},
        probatio.Optional("retires", default=list): [str],
        probatio.Optional("permissions", default=dict): {
            # Any catalog identifier, described or derived (DL-242); the save checks it.
            str: {probatio.In(FUNCTION_OPERATIONS): [str]}
        },
        # Caretaker eligibility by role identifier or new-role key (DL-237).
        probatio.Optional("eligibility", default=dict): {str: bool},
        # Where capabilities belong; null goes back to what is suggested (DL-247).
        probatio.Optional("placements", default=dict): {
            str: probatio.Any(probatio.In(PLACE_CHOICES), None)
        },
        # Whether who asks is confirmed; null goes back to what is suggested (DL-259).
        probatio.Optional("confirms", default=dict): {str: {str: probatio.Any(bool, None)}},
        # New capabilities taken as suggested: exactly those the administrator saw (DL-272).
        probatio.Optional("accept", default=list): [str],
        # Learned behavior, by capability (DL-248, DL-300).
        probatio.Optional("learning", default=dict): {
            str: {probatio.Required("on"): bool, probatio.Required("minutes"): int}
        },
        # The access review the administrator confirmed (DL-239 clause 8).
        probatio.Optional("confirmed_review"): str,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_settings_roles_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Save role and function permission changes in one save; returns the settings again.

    Administrators only, enforced again in ``role_settings`` (DL-235).
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        await async_save_settings(
            hass,
            entry,
            connection.user,
            adds=msg["adds"],
            renames=msg["renames"],
            retires=msg["retires"],
            permissions=msg["permissions"],
            eligibility=msg["eligibility"],
            placed=msg["placements"],
            confirms=msg["confirms"],
            accept=msg["accept"],
            learning=msg["learning"],
            confirmed=msg.get("confirmed_review"),
        )
    except AccessReviewRequired as err:
        connection.send_result(msg["id"], {"access_review": err.review})
        return
    except SettingsError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(msg["id"], await async_settings_view(hass, entry))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_SETTINGS_POSTURES_SAVE,
        probatio.Optional("adds", default=dict): {str: str},
        probatio.Optional("renames", default=dict): {str: str},
        probatio.Optional("retires", default=list): [str],
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_settings_postures_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Save the Room Posture vocabulary's changes on their own; returns the settings again.

    Administrators only, enforced again in ``role_settings`` (DL-236).
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        await async_save_postures(
            hass,
            entry,
            connection.user,
            adds=msg["adds"],
            renames=msg["renames"],
            retires=msg["retires"],
        )
    except SettingsError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(msg["id"], await async_settings_view(hass, entry))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_SETTINGS_ASSET_TYPES_SAVE,
        probatio.Optional("adds", default=dict): {str: str},
        probatio.Optional("renames", default=dict): {str: str},
        probatio.Optional("retires", default=list): [str],
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_settings_asset_types_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Save the changes of the home's asset types on their own; returns the settings again.

    Administrators only, enforced again in ``role_settings`` (DL-329).
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        await async_save_asset_types(
            hass,
            entry,
            connection.user,
            adds=msg["adds"],
            renames=msg["renames"],
            retires=msg["retires"],
        )
    except SettingsError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(msg["id"], await async_settings_view(hass, entry))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_SETTINGS_HOME_SAVE,
        probatio.Required("changes"): {
            probatio.Optional("ai_source"): [str],
            probatio.Optional("assist_fallback"): [str],
            probatio.Optional("speech_to_text"): [str],
            probatio.Optional("web_search"): bool,
            probatio.Optional("asset_labels"): [str],
            probatio.Optional("asset_care"): dict,
            probatio.Optional("vocabulary"): [
                {
                    probatio.Required("name"): str,
                    probatio.Required("capability"): str,
                    probatio.Required("resources"): [str],
                    probatio.Optional("also_called"): [str],
                }
            ],
        },
        probatio.Optional("move_agents", default=False): bool,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_settings_home_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Save the Home's own resources on their own; returns the settings again (DL-243).

    Administrators only, enforced again in ``home_resources``. Grants nothing.
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        await async_save_home_resources(
            hass, entry, connection.user, msg["changes"], move_agents=msg["move_agents"]
        )
    except HomeResourceError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(msg["id"], await async_settings_view(hass, entry))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_CONCIERGE_GET,
        probatio.Required("person_id"): probatio.Any(str, None),
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@callback
def ws_concierge_get(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The Concierge settings of one Person, or of Guest when ``person_id`` is null (DL-243)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    if not may_change_concierge(hass, entry, connection.user, msg["person_id"]):
        connection.send_error(msg["id"], ERR_NOT_ADMIN, "This is not available")
        return
    connection.send_result(
        msg["id"], concierge_view(hass, entry, connection.user, msg["person_id"])
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_CONCIERGE_SAVE,
        probatio.Required("person_id"): probatio.Any(str, None),
        probatio.Optional("changes", default=dict): {
            probatio.In(("persona", "minor_instructions", "voice", "preferred_name")): probatio.Any(
                str, None
            ),
            probatio.In(("web_search", "by_name")): bool,
        },
        probatio.Optional("apply", default=False): bool,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_concierge_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Save a Persona or a Minor's instructions; returns the Concierge settings again.

    Who may is decided in ``conversation_agents`` (DL-262). The save stands even when
    the AI provider can't be reached; the view then says what is left to do.
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    person_id = msg["person_id"]
    try:
        await async_save_concierge(
            hass, entry, connection.user, person_id, changes=msg["changes"], apply=msg["apply"]
        )
    except ConciergeError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(msg["id"], concierge_view(hass, entry, connection.user, person_id))


async def _async_playlists_for(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> list[Item] | None:
    """This account's; for Guest only what the home itself may use, never somebody's private one."""
    return await async_playlists(
        hass, Context() if msg["person_id"] is None else connection.context(msg)
    )


async def _async_send_playlist(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """A Person's playlist or the house playlist, what is said, and every playlist offered."""
    if not music_offered(hass, entry):
        connection.send_result(msg["id"], {"offered": False})
        return
    key = KEY_GUEST if msg["person_id"] is None else person_key(msg["person_id"])
    try:
        held = profiles(household_content(entry) or {}).get(key, NO_PROFILE)
    except ValueError:
        connection.send_error(msg["id"], "unreadable", "The settings can't be read")
        return
    found = await _async_playlists_for(hass, connection, msg)
    connection.send_result(
        msg["id"],
        {
            "offered": True,
            "playlist": dict(held.playlist) if held.playlist else None,
            "talk": asdict(held.talk),
            # Guest's music follows nobody.
            **(
                {"follow_after": asdict(held.follow), "follow_choices": list(FOLLOW_CHOICES)}
                if msg["person_id"] is not None
                else {}
            ),
            # Only theirs to choose, so nobody else is offered it (DL-318).
            **(
                {"share_taste": held.share_taste}
                if msg["person_id"] is not None
                and linked_person_id(hass, connection.user) == msg["person_id"]
                else {}
            ),
            "choices": None if found is None else [{"uri": p.uri, "name": p.name} for p in found],
        },
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_PLAYLIST_GET,
        probatio.Required("person_id"): probatio.Any(str, None),
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_playlist_get(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The music choices of one Person, or Guest's (null), for whoever may change their page."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    if not may_change_concierge(hass, entry, connection.user, msg["person_id"]):
        connection.send_error(msg["id"], ERR_NOT_ADMIN, "This is not available")
        return
    await _async_send_playlist(hass, entry, connection, msg)


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_PLAYLIST_SAVE,
        probatio.Required("person_id"): probatio.Any(str, None),
        probatio.Optional("uri"): probatio.Any(str, None),
        probatio.Optional("talk"): {
            probatio.Required("say"): bool,
            probatio.Required("music"): bool,
            probatio.Required("room"): bool,
            probatio.Required("first"): bool,
        },
        probatio.Optional("follow_after"): {
            probatio.Required("high"): probatio.In(FOLLOW_CHOICES),
            probatio.Required("moderate"): probatio.In(FOLLOW_CHOICES),
            probatio.Required("low"): probatio.In(FOLLOW_CHOICES),
        },
        probatio.Optional("share_taste"): bool,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_playlist_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Choose a playlist offered, or none, and what is said; returns the same as reading it."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    if not may_change_concierge(hass, entry, connection.user, msg["person_id"]):
        connection.send_error(msg["id"], ERR_NOT_ADMIN, "This is not available")
        return
    changes: dict[str, Any] = {"music_talk": msg["talk"]} if "talk" in msg else {}
    if "follow_after" in msg:
        changes["follow_after"] = msg["follow_after"]
    if "share_taste" in msg:
        if linked_person_id(hass, connection.user) != msg["person_id"]:
            connection.send_error(msg["id"], ERR_NOT_ADMIN, "This is not available")
            return
        changes["share_taste"] = msg["share_taste"]
    if "uri" in msg:
        changes["playlist"] = None
    if msg.get("uri") is not None:
        found = await _async_playlists_for(hass, connection, msg) or []
        chosen = next(({"uri": p.uri, "name": p.name} for p in found if p.uri == msg["uri"]), None)
        if chosen is None or not music_offered(hass, entry):
            connection.send_error(msg["id"], "playlist_not_offered", "This is not available")
            return
        changes["playlist"] = chosen
    try:
        await async_save_concierge(hass, entry, connection.user, msg["person_id"], changes=changes)
    except ConciergeError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    await _async_send_playlist(hass, entry, connection, msg)


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_CONNECTIONS_GET,
        probatio.Required("person_id"): str,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_connections_get(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A Person's own devices and services (WP-25, DL-139, DL-244, DL-247).

    For the Person and administrators; anybody else is told only that they have no access.
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    connection.send_result(
        msg["id"], await async_connections_view(hass, entry, connection.user, msg["person_id"])
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_CONNECTIONS_SAVE,
        probatio.Required("person_id"): str,
        probatio.Required("vocabulary"): [
            {
                probatio.Required("name"): str,
                probatio.Required("capability"): str,
                probatio.Required("resources"): [str],
                probatio.Optional("also_called"): [str],
            }
        ],
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_connections_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Save a Person's connections; returns them again. The Person or an administrator."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    person_id = msg["person_id"]
    try:
        await async_save_connections(hass, entry, connection.user, person_id, msg["vocabulary"])
    except ConnectionsError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(
        msg["id"], await async_connections_view(hass, entry, connection.user, person_id)
    )


def _trust_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, subject: str
) -> dict[str, Any]:
    view = operational_trust_view(hass, entry, user, subject)
    person_id = subject.removeprefix("person:")
    if view["entries"] and person_id != subject:
        # What a voice request could reach at most, for them and their caretaker (DL-295).
        if (reach := voice_reach(hass, entry, user, person_id)) is not None:
            view["reach"] = reach
    return view


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_OPERATIONAL_TRUST_SAVE,
        probatio.Required("subject"): str,
        probatio.Required("changes"): {str: {str: probatio.Any(str, None)}},
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_operational_trust_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Save how sure to be who asks, for what is set up there (DL-259); returns it again.

    Who may is decided in ``operational_trust_setup`` (DL-262).
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    subject = msg["subject"]
    try:
        await async_save_operational_trust(hass, entry, connection.user, subject, msg["changes"])
    except SecurityLevelError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(msg["id"], _trust_view(hass, entry, connection.user, subject))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_OPERATIONAL_TRUST_GET,
        probatio.Required("subject"): str,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_operational_trust_get(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """How sure to be who asks, for what is set up at the Home, a Room, a Person or Guest.

    For an administrator, or a Person about their own; anybody else is told of nothing.
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        view = _trust_view(hass, entry, connection.user, msg["subject"])
    except SecurityLevelError as err:
        connection.send_error(msg["id"], err.code, "There is nothing to confirm here")
        return
    connection.send_result(msg["id"], view)


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_OVERVIEW_GET,
        probatio.Required("subject"): str,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_overview_get(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """What is set up at the Home, a Place, a Person or Guest, as this viewer may see it.

    To view decides what is shown (DL-273), in ``overview``; every household user may ask.
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        view = await async_overview_view(hass, entry, connection.user, msg["subject"])
    except SecurityLevelError as err:
        connection.send_error(msg["id"], err.code, "There is nothing to show here")
        return
    connection.send_result(msg["id"], view)


@websocket_api.websocket_command({probatio.Required("type"): COMMAND_ASSETS_LIST})
@websocket_api.ws_require_user(allow_system_user=False)
@callback
def ws_assets_list(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Every Asset this user may see; who may is decided in ``asset_records`` (DL-322)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    connection.send_result(msg["id"], _assets_page(hass, entry, connection.user))


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ASSETS_DUTIES, probatio.Required("asset_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_assets_duties(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Care duties the home's AI suggests for an Asset; nothing is saved (DL-334)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        found = await async_suggest_duties(hass, entry, connection.user, msg["asset_id"])
    except AssetError as err:
        connection.send_error(msg["id"], err.code, "This is not available")
        return
    connection.send_result(msg["id"], found)


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ASSETS_INSURANCE, probatio.Required("asset_ids"): [str]}
)
@websocket_api.ws_require_user(allow_system_user=False)
@callback
def ws_assets_insurance(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The rows of a list for an insurer; only for whoever may change Assets (DL-333)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        rows = insurance_rows(hass, entry, connection.user, msg["asset_ids"])
    except AssetError as err:
        connection.send_error(msg["id"], err.code, "This is not available")
        return
    connection.send_result(msg["id"], {"rows": rows})


def _research_offered(hass: HomeAssistant, entry: HTBWConfigEntry, user: User) -> dict[str, bool]:
    """Whether the page offers to ask the home's AI, and to show it photos (DL-324, DL-339)."""
    return {
        "can_research": may_research(hass, entry, user),
        "can_show_photos": may_show_photos(hass, entry, user),
    }


def _assets_page(hass: HomeAssistant, entry: HTBWConfigEntry, user: User) -> dict[str, Any]:
    """The list, and what the Add page needs before there is an Asset."""
    view = assets_view(hass, entry, user)
    if view["can_change"]:
        view |= _research_offered(hass, entry, user)
        view |= {"storage": storage_root(entry) is not None, "currency": hass.config.currency}
    return view


async def _async_send_asset(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
    asset_id: str,
) -> None:
    """One Asset; one that is missing and one that isn't theirs to see answer the same."""
    view = await async_asset_view(hass, entry, connection.user, asset_id)
    if view is None:
        connection.send_error(msg["id"], ERR_NO_ASSET, "There is nothing to show here")
        return
    if "edit" in view:
        view["edit"] |= _research_offered(hass, entry, connection.user)
    connection.send_result(msg["id"], view)


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ASSETS_GET, probatio.Required("asset_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_assets_get(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """One Asset's page, as this user may see it."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    await _async_send_asset(hass, entry, connection, msg, msg["asset_id"])


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_ASSETS_SAVE,
        probatio.Required("asset_id"): probatio.Any(str, None),
        probatio.Required("changes"): dict,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_assets_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Add an Asset (``asset_id`` null) or change one; returns its page again."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        asset_id = await async_save_asset(
            hass, entry, connection.user, msg["asset_id"], msg["changes"]
        )
    except AssetError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    await _async_send_asset(hass, entry, connection, msg, asset_id)


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ASSETS_REMOVE, probatio.Required("asset_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_assets_removal(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Remove an Asset; returns the ones that are left."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        await async_remove_asset(hass, entry, connection.user, msg["asset_id"])
    except AssetError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(msg["id"], _assets_page(hass, entry, connection.user))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_ASSETS_ADVICE,
        probatio.Required("key"): str,
        probatio.Required("declined"): bool,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_assets_advice(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Whether a recommended measure is for this household; returns the list again (DL-342)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        await async_decline_advice(
            hass, entry, connection.user, msg["key"], declined=msg["declined"]
        )
    except AssetError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(msg["id"], _assets_page(hass, entry, connection.user))


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ASSETS_CHECKED, probatio.Required("asset_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_assets_checked(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Say that an Asset was checked after water; returns its page again (DL-331)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        await async_asset_checked(hass, entry, connection.user, msg["asset_id"])
    except AssetError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    await _async_send_asset(hass, entry, connection, msg, msg["asset_id"])


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_ASSETS_RESEARCH,
        # None for one that is being added: then ``said`` is what was typed about it.
        probatio.Required("asset_id"): probatio.Any(str, None),
        probatio.Optional("said", default=dict): dict,
        probatio.Optional("photos", default=list): [str],
        # {"question", "answer"}: what the AI asked before, and what was said (DL-340).
        probatio.Optional("answers", default=list): list,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_assets_research(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """What the home's AI suggests about an Asset; nothing is saved (DL-324)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        found = await async_research_asset(
            hass,
            entry,
            connection.user,
            msg["asset_id"],
            said=msg["said"],
            photo_ids=msg["photos"],
            answers=msg["answers"],
        )
    except AssetError as err:
        connection.send_error(msg["id"], err.code, "This is not available")
        return
    connection.send_result(msg["id"], found)


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_ASSETS_PROFILE,
        probatio.Required("asset_id"): str,
        # {"purpose", "objection", "said"}: ask again about one line.
        probatio.Optional("challenge"): dict,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_assets_profile(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A care profile the home's AI proposes for an Asset; nothing is saved (DL-332)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    asset_id, user = msg["asset_id"], connection.user
    try:
        view = await async_asset_view(hass, entry, user, asset_id)
        readings = (view or {}).get("edit", {}).get("readings", [])
        found = await async_propose_profile(
            hass,
            entry,
            user,
            asset_id,
            {r["purpose"]: r["unit"] for r in readings},
            msg.get("challenge"),
        )
    except AssetError as err:
        connection.send_error(msg["id"], err.code, "This is not available")
        return
    connection.send_result(msg["id"], found)


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_ROOM_PRESENCE, probatio.Required("person_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@callback
def ws_room_presence_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Where a Person probably is, while their page is open: theirs and their caretaker's.

    Who may see it is asked again each time. With it, for the Person alone, the music that
    follows them (DL-315).
    """
    _follow_presence(hass, connection, msg, _person_now, msg["person_id"])


def _person_now(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any]:
    """What an open Person page follows; ``follow`` only while music follows its reader."""
    view = room_presence_view(hass, entry, user, person_id)
    follow = following_view(hass, entry, user, person_id)
    return view if follow is None else {**view, "follow": follow}


@websocket_api.websocket_command({probatio.Required("type"): COMMAND_FOLLOW_STOP})
@websocket_api.ws_require_user(allow_system_user=False)
@callback
def ws_follow_stop(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Leave the music that follows whoever is signed in where it is (DL-315)."""
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    connection.send_result(
        msg["id"], {"stays_in": async_stop_following(hass, entry, connection.user)}
    )


@websocket_api.websocket_command(
    {probatio.Required("type"): COMMAND_PLACE_PRESENCE, probatio.Required("area_id"): str}
)
@websocket_api.ws_require_user(allow_system_user=False)
@callback
def ws_place_presence_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Who is probably in a Place, while its page is open, as this account may know it (DL-281).

    Its speaker's volumes and its lights' levels come along, because one can be learned
    meanwhile (DL-300, DL-305), and what plays there (DL-317).
    """

    def _view(
        hass: HomeAssistant, entry: HTBWConfigEntry, user: User, place_id: str
    ) -> dict[str, Any]:
        return {
            **place_presence_view(hass, entry, user, place_id),
            "volumes": volumes_view(hass, entry, place_id, user),
            "lights": lights_view(hass, entry, place_id, user),
            "playing": playing_view(hass, entry, user, place_id),
        }

    _follow_presence(hass, connection, msg, _view, msg["area_id"])


@websocket_api.websocket_command({probatio.Required("type"): COMMAND_HOME_PLAYING})
@websocket_api.ws_require_user(allow_system_user=False)
@callback
def ws_home_playing_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """What plays in each Place, while Entire Home is open, as this account may ask (DL-317)."""

    def _view(
        hass: HomeAssistant, entry: HTBWConfigEntry, user: User, _home: str
    ) -> dict[str, Any]:
        return {"playing": playing_view(hass, entry, user)}

    _follow_presence(hass, connection, msg, _view, "home")


def _follow_presence(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
    work_out: Callable[[HomeAssistant, HTBWConfigEntry, User, str], dict[str, Any]],
    subject: str,
) -> None:
    """Send what ``work_out`` says now and whenever that differs.

    Worked out again every few seconds, because it also changes as a reading gets older.
    """
    sent: dict[str, Any] | None = None

    @callback
    def _send(_now: datetime | None = None) -> None:
        nonlocal sent
        entry = household_entry(hass)
        view = (
            {"access": "unavailable"}
            if entry is None
            else work_out(hass, entry, connection.user, subject)
        )
        if view != sent:
            sent = view
            connection.send_message(websocket_api.event_message(msg["id"], view))

    connection.subscriptions[msg["id"]] = async_track_time_interval(
        hass, _send, ROOM_PRESENCE_INTERVAL
    )
    connection.send_result(msg["id"])
    _send()


@websocket_api.websocket_command({probatio.Required("type"): COMMAND_SETTINGS_CAPABILITIES_REFRESH})
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_settings_capabilities_refresh(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Refresh Capabilities (administrators; DL-237): what changed, and the settings again.

    Administrators only, enforced again in ``role_settings``. What is new waits for a review
    (DL-272); no saved permission changes.
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        result = await async_refresh_capabilities(hass, entry, connection.user)
    except SettingsError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(
        msg["id"], {"refresh": result, **(await async_settings_view(hass, entry))}
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_PLACE_POSTURES_SETUP,
        probatio.Required("area_id"): str,
        probatio.Required("enabled"): bool,
        probatio.Optional("posture_id"): str,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_place_postures_setup(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Place Setup: whether a Place uses Room Postures (administrators; DL-236, DL-238).

    For a Merged Place whose Areas hold different postures, ``posture_id`` is the
    household's choice of the one they share.
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        await async_set_participation(
            hass,
            entry,
            connection.user,
            msg["area_id"],
            msg["enabled"],
            msg.get("posture_id"),
        )
    except PostureControlError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(msg["id"], posture_view(hass, entry, msg["area_id"], connection.user))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_PLACE_POSTURE_SET,
        probatio.Required("area_id"): str,
        probatio.Required("posture_id"): str,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_place_posture_set(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Place Overview: change a Place's current posture (DL-236, DL-238).

    A Merged Place's change reaches every one of its Areas.

    Any signed-in household user may ask; the server decides from the user's linked
    Person's role and the Room Posture function's Control permission (DL-235). Being an
    administrator permits nothing by itself.
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        await async_set_posture(hass, entry, connection.user, msg["area_id"], msg["posture_id"])
    except PostureControlError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(msg["id"], posture_view(hass, entry, msg["area_id"], connection.user))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_PLACE_VOLUME_SET,
        probatio.Required("area_id"): str,
        probatio.Required("volume"): probatio.In(VOLUMES),
        probatio.Required("value"): int,
        # One of those a Room uses together (DL-308); its own Resume Volume.
        probatio.Optional("speaker"): str,
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_place_volume_set(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Place Overview: change one of a Place's three volumes (DL-300).

    Any signed-in household user may ask; the server decides from the user's linked
    Person's role and the speaker capability's Control permission (DL-235).
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    try:
        await async_set_volume(
            hass,
            entry,
            connection.user,
            msg["area_id"],
            msg["volume"],
            msg["value"],
            msg.get("speaker"),
        )
    except RoomVolumeError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(msg["id"], volumes_view(hass, entry, msg["area_id"], connection.user))


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_PLACE_LIGHT_SET,
        probatio.Required("area_id"): str,
        probatio.Required("light"): str,
        probatio.Optional("level"): int,
        probatio.Optional("hs"): [probatio.Any(int, float)],
    }
)
@websocket_api.ws_require_user(allow_system_user=False)
@websocket_api.async_response
async def ws_place_light_set(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Place Overview: change the level or the color one light comes back to (DL-305).

    Decided as a volume is: the user's linked Person's role, and the Control permission.
    """
    if (entry := household_entry(hass)) is None:
        connection.send_error(msg["id"], ERR_NOT_LOADED, "BehavesWell Core is not loaded")
        return
    hs = msg.get("hs")
    try:
        if hs is not None and len(hs) != 2:  # noqa: PLR2004
            raise LightLevelError("invalid_level")
        await async_set_light(
            hass,
            entry,
            connection.user,
            msg["area_id"],
            msg["light"],
            level=msg.get("level"),
            hs=(float(hs[0]), float(hs[1])) if hs is not None else None,
        )
    except LightLevelError as err:
        connection.send_error(msg["id"], err.code, "This change is not available")
        return
    connection.send_result(msg["id"], lights_view(hass, entry, msg["area_id"], connection.user))
