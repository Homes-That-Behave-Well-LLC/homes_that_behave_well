"""The HTBW Core integration.

Configuration hierarchy (WP-13; DEC-03, DL-191): exactly one household HTBW config
entry, without subentries. It holds only installation and provider-connection settings
(the Voice Evidence App connection and the External Storage Path) and one initialization
marker per Store. The household configuration -- the Household Settings (Voice Identity
household enablement and "Retain Enrollment Recordings", PE-03, DL-203), Places, Merged
Places, vocabulary and Room Interaction -- is held in the htbw.household Store and changed
only through the governed commit path (``household.py``). Places need no reload; a
Household Settings change reloads the entry, as an options change does.

Room behaviour is the #201 vertical slice, unchanged: Foundation owns Room Interaction
Function Assignment relationships and proves the accepted (room_id, function) retrieval
boundary -- native Room/Area context, explicit configuration, Foundation-owned
persistence, and honest unavailable/missing behaviour.

Store persistence layer (WP-13A, DL-191): before anything else, setup loads and
classifies htbw.household, htbw.trust and the recovery Store against the initialization
markers in the entry (C1 to C9).

Earlier household entries (version 2) held Room configuration in config subentries.
That experimental configuration is not migrated (DEC-16, DL-201): such an entry is
refused at migration and never read, so it can never repopulate htbw.household.

The Voice Evidence App is an optional external dependency (DL-41, DL-50): its
absence, unreachability, or incompatibility is a named outcome and never fails
the household entry or any Room. The only entity is the assistant that Home Assistant lists
as BehavesWell Core (``conversation``, DL-287).
"""

from __future__ import annotations

import logging
from functools import partial

from homeassistant.config_entries import (
    SIGNAL_CONFIG_ENTRY_CHANGED,
    ConfigEntry,
    ConfigEntryChange,
)
from homeassistant.const import Platform
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.typing import ConfigType

from .asset_files import AssetDocumentView
from .asset_records import async_seed_asset_label, async_sync_asset_devices
from .asset_status import AssetWatch
from .assist_pin import PinDesk
from .capability_catalog import async_track_capabilities
from .capability_review import async_track_new_capabilities
from .const import (
    DOMAIN,
    HOUSEHOLD_ENTRY_VERSION,
    HOUSEHOLD_UNIQUE_ID,
    VOICE_IDENTITY_CAPABILITY_ID,
    ReferenceType,
)
from .external_storage import async_setup_external_storage
from .household import async_adopt_installation_settings, async_refresh_runtime
from .household_energy import async_energy_manager
from .light_levels import RuntimeLights, async_follow_lights
from .models import HTBWConfigEntry, HTBWRuntimeData
from .music_follow import Followed
from .news_feed import async_listen
from .panel import async_register_panel, async_register_static_frontend, async_remove_panel
from .person_lifecycle import (
    async_end_consent_to_nothing,
    async_reconcile_removed_people,
    async_track_removed_people,
)
from .person_setup import household_content
from .recovery import async_get_recovery, async_remove_recovery
from .repairs_support import async_check_assignment_health, async_project_ai_source_issue
from .request_history import async_forget_old
from .restore_check import RestoreCheck, async_remove_reference
from .room_audio import async_follow_listening
from .room_presence import RoomTrail, async_follow_rooms
from .room_volumes import RuntimeVolumes, async_follow_volumes
from .speaker_groups import async_follow_groups, async_remove_all
from .stores import StoreSet, async_remove_stores
from .tracker_evidence import async_reconcile_trackers, async_track_trackers
from .voice_assistant_capture import HeldPhrases
from .voice_enrollment_view import VoiceEnrollmentView
from .voice_evidence import async_setup_voice_evidence, voice_identity_enabled
from .websocket import async_register_websocket_commands

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the application panel's frontend and register its websocket commands.

    Both are instance-wide and registered once; the panel itself belongs to the
    household entry (Issue #226).
    """
    await async_register_static_frontend(hass)
    async_register_websocket_commands(hass)
    hass.http.register_view(VoiceEnrollmentView())
    hass.http.register_view(AssetDocumentView())
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: HTBWConfigEntry) -> bool:
    """Refuse an entry from before the Store-backed configuration (DEC-16, DL-201).

    Version 1 (#201 per-Room entries) and version 2 (Room and Merged Place config
    subentries) held experimental configuration that the Owner decided is not migrated.
    Home Assistant shows the entry as failed to migrate; nothing in it is read, copied or
    deleted, and it never repopulates htbw.household. The household removes it and adds
    BehavesWell Core again, then commissions its Places afresh.
    """
    if entry.version >= HOUSEHOLD_ENTRY_VERSION:
        return True
    _LOGGER.error(
        "BehavesWell Core does not migrate configuration from entry version %s: earlier "
        "experimental Room configuration is not carried forward. Delete this entry and add "
        "BehavesWell Core again to commission Places",
        entry.version,
    )
    return False


async def async_track_references(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Track the referenced native entities again and reconcile assignment health.

    Called at setup and after every verified configuration change, which replaces the
    reload a configuration change used to need.
    """
    runtime_data = entry.runtime_data
    if runtime_data.unsubscribe_states is not None:
        runtime_data.unsubscribe_states()
        runtime_data.unsubscribe_states = None

    async def _async_handle_state_event(event: Event[EventStateChangedData]) -> None:
        if getattr(entry, "runtime_data", None) is not runtime_data:
            return
        if event.data["old_state"] is None or event.data["new_state"] is None:
            await async_check_assignment_health(hass, entry)

    entity_ids = {
        a.reference_id
        for a in runtime_data.assignments
        if a.reference_type is ReferenceType.ENTITY_ID
    }
    if entity_ids:
        runtime_data.unsubscribe_states = async_track_state_change_event(
            hass, entity_ids, _async_handle_state_event
        )
    await async_check_assignment_health(hass, entry)


async def async_setup_entry(hass: HomeAssistant, entry: HTBWConfigEntry) -> bool:
    """Set up the household HTBW entry from its Stores."""
    # Raises ConfigEntryError or ConfigEntryNotReady where the Store contract says so.
    # It runs before the update listener exists, so recording markers does not reload.
    recovery = async_get_recovery(hass, entry)
    stores = StoreSet(hass, entry, recovery)
    await stores.async_setup()

    runtime_data = HTBWRuntimeData(assignments=[], stores=stores, pin_desk=PinDesk())
    entry.runtime_data = runtime_data
    try:
        async_refresh_runtime(entry)
    except (KeyError, TypeError, ValueError) as err:
        raise ConfigEntryError(
            translation_domain=DOMAIN, translation_key="invalid_room_data"
        ) from err

    # The retention choice made when the Integration was added, and any other Household
    # Setting still in the entry, now moves into htbw.household (DL-203), before anything
    # reads it.
    await async_adopt_installation_settings(hass, entry)

    # External Storage first (WP-13, #232): the App's first status report is judged
    # against the household-selected root, so that root must be known before it.
    storage = await async_setup_external_storage(hass, entry)
    runtime_data.external_storage = storage
    # Then the restore check (DL-190): what a backup brought back is compared with what was
    # removed since, before anything sensitive is served or any branch is provisioned (G-1).
    restore = RestoreCheck(hass, entry, stores, storage)
    runtime_data.restore = restore
    stores.on_trust_saved = restore.trust_saved
    await restore.async_check()
    if voice_identity_enabled(entry) and not stores.restore_pending:
        storage.enabled_capabilities = (VOICE_IDENTITY_CAPABILITY_ID,)
        await storage.async_provision_enabled()
    storage.on_checked = restore.async_storage_checked
    runtime_data.voice_evidence = await async_setup_voice_evidence(hass, entry)
    runtime_data.held_phrases = HeldPhrases(hass)
    entry.async_on_unload(runtime_data.held_phrases.clear)
    runtime_data.voice_evidence.on_synchronized = partial(async_end_consent_to_nothing, entry)
    # The storage check above has established the selected root's identifier: mirror
    # it to the App now rather than at the next poll (Contract A amendment, #212).
    await runtime_data.voice_evidence.async_reconcile_storage_selection()

    @callback
    def _stop_tracking() -> None:
        if runtime_data.unsubscribe_states is not None:
            runtime_data.unsubscribe_states()
            runtime_data.unsubscribe_states = None

    entry.async_on_unload(_stop_tracking)
    await async_track_references(hass, entry)
    # Recovery evidence (P-09 adapted, DL-191): refreshed from the live configuration; a
    # record lost without a governed change, or whose native Area was deleted, including
    # while this entry was disabled, is reported through Repairs. Nothing is restored here.
    async with stores.configuration_lock:
        await recovery.async_reconcile(entry)
    # Reconciliation skeleton (CR-7): retry blocked writes, resume pending follow-ups.
    await stores.async_reconcile()
    # The Person lifecycle (WP-21, #225): a Person Home Assistant deleted while this entry
    # was not loaded has its granted Voice Identity consent withdrawn and Contract D
    # started; later deletions are followed from the entity registry.
    await async_reconcile_removed_people(hass, entry)
    async_track_removed_people(hass, entry)
    # A tracker no longer on its Person in Home Assistant stops being evidence of them (DL-271).
    await async_reconcile_trackers(hass, entry)
    async_track_trackers(hass, entry)
    # Where each allowed tracker has just been, for a moment and in memory only (DL-280).
    runtime_data.room_trail = RoomTrail()
    async_follow_rooms(hass, entry)
    # Each Room's Resume Volume, learned from what people set while music plays (DL-300).
    runtime_data.volumes = RuntimeVolumes()
    async_follow_volumes(hass, entry)
    runtime_data.lights = RuntimeLights()
    async_follow_lights(hass, entry)
    async_follow_listening(hass, entry)
    async_forget_old(hass, entry)
    # Music follows nobody until they ask (DL-312).
    runtime_data.followed = Followed()
    entry.async_on_unload(runtime_data.followed.stop)
    # Each Merged Place's speakers as one group (DL-301).
    async_follow_groups(hass, entry)
    # The live capability view (DL-237), kept current by Home Assistant's registries. What is
    # new is recorded by itself and used only once an administrator has reviewed it (DL-272).
    await async_track_capabilities(hass, entry)
    async_track_new_capabilities(hass, entry)
    # The meters chosen for Home Assistant's Energy dashboard, read-only (DL-252).
    runtime_data.energy = await async_energy_manager(hass)

    async def _async_handle_entity_registry_event(
        event: Event[er.EventEntityRegistryUpdatedData],
    ) -> None:
        """Reconcile both disappearance and restoration, without remapping a reference."""
        if getattr(entry, "runtime_data", None) is not runtime_data:
            return
        affected = {event.data["entity_id"], event.data.get("old_entity_id")}
        if any(
            a.reference_type is ReferenceType.ENTITY_ID and a.reference_id in affected
            for a in runtime_data.assignments
        ):
            await async_check_assignment_health(hass, entry)

    async def _async_handle_device_registry_event(
        event: Event[dr.EventDeviceRegistryUpdatedData],
    ) -> None:
        """Reconcile native device registry changes."""
        if getattr(entry, "runtime_data", None) is not runtime_data:
            return
        if any(
            a.reference_type is ReferenceType.DEVICE_ID
            and a.reference_id == event.data["device_id"]
            for a in runtime_data.assignments
        ):
            await async_check_assignment_health(hass, entry)

    async def _async_handle_area_registry_event(
        event: Event[ar.EventAreaRegistryUpdatedData],
    ) -> None:
        """A native Area deleted or created: open or close recovery cases (OP-04).

        Nothing is changed in the configuration and no Area is ever recreated.
        """
        if getattr(entry, "runtime_data", None) is not runtime_data:
            return
        if event.data["action"] in ("create", "remove"):
            async with stores.configuration_lock:
                await recovery.async_reconcile(entry)

    entry.async_on_unload(
        hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, _async_handle_entity_registry_event)
    )
    entry.async_on_unload(
        hass.bus.async_listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, _async_handle_device_registry_event)
    )
    entry.async_on_unload(
        hass.bus.async_listen(ar.EVENT_AREA_REGISTRY_UPDATED, _async_handle_area_registry_event)
    )

    @callback
    def _async_config_entry_changed(_change: ConfigEntryChange, _changed: ConfigEntry) -> None:
        """The Home's AI source removed, disabled, failed or working again (DL-240)."""
        if getattr(entry, "runtime_data", None) is runtime_data:
            async_project_ai_source_issue(hass, entry, household_content(entry))

    entry.async_on_unload(
        async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, _async_config_entry_changed)
    )
    async_project_ai_source_issue(hass, entry, household_content(entry))
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    entry.async_on_unload(async_listen(hass))

    # BehavesWell Core as an assistant (DL-287), where this Home Assistant has assistants.
    if "conversation" in hass.config.components:
        runtime_data.assist = True
        # As a speech-to-text choice, so that voices can be compared (DL-293).
        runtime_data.speech = "stt" in hass.config.components

    # Each Asset's own device, so that it can be chosen wherever a device can (DL-322), and the
    # label a new one starts with.
    await async_seed_asset_label(hass, entry)
    async_sync_asset_devices(hass, entry)
    # Its status and whether it is at risk are entities on that device (DL-331).
    runtime_data.asset_watch = AssetWatch(hass, entry)
    runtime_data.asset_watch.async_start()
    await hass.config_entries.async_forward_entry_setups(entry, _platforms(runtime_data))

    await async_register_panel(hass)

    @callback
    def _async_remove_panel_if_disabled() -> None:
        # A reload (household options changes reload the entry) keeps the panel
        # registered, so an open panel is never withdrawn mid-save; disabling or
        # deleting removes it.
        if entry.disabled_by is not None:
            async_remove_panel(hass)

    entry.async_on_unload(_async_remove_panel_if_disabled)

    return True


def _platforms(runtime_data: HTBWRuntimeData) -> list[Platform]:
    return [
        Platform.BINARY_SENSOR,
        Platform.SENSOR,
        Platform.TODO,
        *([Platform.CONVERSATION] if runtime_data.assist else []),
        *([Platform.STT] if runtime_data.speech else []),
    ]


async def async_unload_entry(hass: HomeAssistant, entry: HTBWConfigEntry) -> bool:
    """Unload a config entry.

    Every listener and the Voice Evidence background synchronization were registered through
    entry.async_on_unload.
    """
    return await hass.config_entries.async_unload_platforms(entry, _platforms(entry.runtime_data))


async def async_remove_entry(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Remove the panel, the recovery evidence and the Stores when the household entry is deleted.

    Deleting the Integration is a deliberate administrator action that Home Assistant
    confirms itself. The household configuration in htbw.household (RM-1), its recovery
    evidence (RM-2; DL-179 M-6, Option A, approved by the Owner on 2026-12-11) and the
    trust records (RM-4) are deleted with it, so a reinstall starts afresh and nothing is
    resurrected. Losing one record is different: its evidence is kept for Repairs. WP-72
    completes the removal contract. Removing an entry refused at migration (version 2)
    removes the Stores and evidence its installation left, so they cannot reappear later.
    """
    if entry.unique_id == HOUSEHOLD_UNIQUE_ID:
        async_remove_panel(hass)
        await async_remove_all(hass)
        await async_remove_reference(hass, entry)
        await async_remove_recovery(hass, entry)
        await async_remove_stores(hass)


async def _async_update_listener(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Reload when the household options change (configuration changes need no reload)."""
    await hass.config_entries.async_reload(entry.entry_id)
