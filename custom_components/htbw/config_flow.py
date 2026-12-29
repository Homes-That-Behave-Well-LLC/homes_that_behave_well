"""Config and options flows for HTBW Core.

Configuration hierarchy (WP-13; DEC-03, DL-191):

- One household HTBW config entry, without subentries. It holds installation and
  provider-connection settings only -- the External Storage Path and the Voice Evidence
  App connection provisioned by Supervisor Discovery -- and the Store initialization
  markers. Its options flow is the one household gear.
- The configuration surface does not determine where a setting is held (PE-03, DL-203).
  The options flow also edits the Household Settings held in htbw.household: Voice
  Identity household enablement and "Retain Enrollment Recordings" (DL-145 SS2, placed in
  the Integration Options Flow by DL-148). A save commits htbw.household first, with one
  verified write, and then the entry; a household write that cannot be verified saves
  nothing. The retention choice made when the Integration is added stays in the entry
  only until setup moves it into htbw.household.
- Integration Settings are a native menu of focused sections (DL-211): foundational
  dependencies first (Connected Storage), then BehavesWell platform extensions (Voice
  Evidence). Connected Storage is locked while a governed extension that depends on it
  is enabled, turning off, or has incomplete cleanup (``extensions.py``); each extension
  is turned off in its own section, and nothing is disabled or deleted automatically.
- Places, Merged Places, vocabulary and Room Interaction are household configuration
  in the htbw.household Store, commissioned only in the BehavesWell Core Places
  workspace (``websocket.py``). No subentry type is offered, so the integration page
  shows no Room rows, no Add Room and no Room cog.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import probatio
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import selector
from homeassistant.helpers.service_info.hassio import HassioServiceInfo

from .commissioning import CommissioningError
from .const import (
    CONF_API_SECRET,
    CONF_APP_SLUG,
    CONF_EXTERNAL_STORAGE_PATH,
    CONF_HOST,
    CONF_PORT,
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    CONF_VOICE_EVIDENCE,
    CONF_VOICE_IDENTITY_ENABLED,
    DOMAIN,
    HOUSEHOLD_ENTRY_VERSION,
    HOUSEHOLD_TITLE,
    HOUSEHOLD_UNIQUE_ID,
    RETENTION_DELETE,
    RETENTION_RETAIN,
    VOICE_IDENTITY_CAPABILITY_ID,
    ExternalStorageOutcome,
)
from .extensions import (
    STEP_VOICE_EVIDENCE,
    DependencyState,
    StorageDependency,
    blocking_dependencies,
    describe_blocking,
    voice_evidence_status,
)
from .external_storage import (
    CapabilityNotEmptyError,
    ExternalStorageUnavailableError,
    discover_share_candidates_sync,
    is_media_path_sync,
)
from .household import async_commit_settings
from .repairs_support import async_project_voice_identity_disable_issue
from .storage import HOUSEHOLD_SETTINGS, household_setting
from .voice_evidence import voice_identity_enabled

CONF_CONFIRM = "confirm"
STEP_CONNECTED_STORAGE = "connected_storage"
STEP_CONNECTED_STORAGE_LOCKED = "connected_storage_locked"
STEP_VOICE_IDENTITY_DISABLE = "voice_identity_disable"


def _retention_schema(default: str | None = None) -> probatio.Schema:
    """The household's explicit DL-145 choice; deliberately no implicit default."""
    return probatio.Schema(_retention_field(default))


def _retention_field(default: str | None) -> dict[Any, Any]:
    """The household's DL-145 retention choice, defaulted to its saved value."""
    key = (
        probatio.Required(CONF_RETAIN_ENROLLMENT_RECORDINGS, default=default)
        if default is not None
        else probatio.Required(CONF_RETAIN_ENROLLMENT_RECORDINGS)
    )
    return {
        key: selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[RETENTION_RETAIN, RETENTION_DELETE],
                translation_key="retain_enrollment_recordings",
                mode=selector.SelectSelectorMode.LIST,
            )
        )
    }


def _storage_field(current_path: str | None, share_candidates: Sequence[str]) -> dict[Any, Any]:
    """The optional #211 Connected Storage path.

    A dropdown of the Share-usage storage Home Assistant already has attached
    (``share_candidates``), with ``custom_value=True`` so the household can still type
    a different path -- for example on a non-Supervisor install, where no candidates
    exist and this falls back to an ordinary text field.
    """
    # A suggested value, never a default (WP-13, #232): the frontend leaves a cleared
    # field out of the submission, and a schema default would silently put the
    # previous path back -- the household's explicit clear must reach the flow.
    key = probatio.Optional(
        CONF_EXTERNAL_STORAGE_PATH, description={"suggested_value": current_path or ""}
    )
    options = list(share_candidates)
    if current_path and current_path not in options:
        options.append(current_path)
    field: selector.Selector[Any] = (
        selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=sorted(options),
                custom_value=True,
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        )
        if options
        else selector.TextSelector()
    )
    return {key: field}


def _discovery_connection(discovery_info: HassioServiceInfo) -> dict[str, Any] | None:
    """Validate a Supervisor Discovery payload into the stored App connection."""
    config = discovery_info.config
    host, port, secret = config.get(CONF_HOST), config.get(CONF_PORT), config.get(CONF_API_SECRET)
    if not isinstance(host, str) or not host or not isinstance(secret, str) or len(secret) < 32:
        return None
    try:
        port_number = int(port)  # type: ignore[arg-type]
    except TypeError, ValueError:
        return None
    if not 0 < port_number < 65536:
        return None
    return {
        CONF_HOST: host,
        CONF_PORT: port_number,
        CONF_API_SECRET: secret,
        CONF_APP_SLUG: discovery_info.slug,
    }


class HTBWConfigFlow(ConfigFlow, domain=DOMAIN):
    """Config flow for the single household HTBW entry."""

    VERSION = HOUSEHOLD_ENTRY_VERSION
    MINOR_VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._discovered_connection: dict[str, Any] | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Create the household HTBW entry, recording the DL-145 retention choice first."""
        await self.async_set_unique_id(HOUSEHOLD_UNIQUE_ID)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(
                title=HOUSEHOLD_TITLE,
                data={},
                options={
                    CONF_RETAIN_ENROLLMENT_RECORDINGS: user_input[CONF_RETAIN_ENROLLMENT_RECORDINGS]
                },
            )
        return self.async_show_form(step_id="user", data_schema=_retention_schema())

    async def async_step_hassio(self, discovery_info: HassioServiceInfo) -> ConfigFlowResult:
        """Bind the Supervisor-discovered Voice Evidence App to the household entry.

        Idempotent: repeated discovery (including after secret rotation)
        reconciles the one household entry's App connection and never creates
        a second HTBW entry. The secret is never logged.
        """
        connection = _discovery_connection(discovery_info)
        if connection is None:
            return self.async_abort(reason="invalid_discovery_info")
        await self.async_set_unique_id(HOUSEHOLD_UNIQUE_ID)
        self._abort_if_unique_id_configured(updates={CONF_VOICE_EVIDENCE: connection})
        self._discovered_connection = connection
        return await self.async_step_hassio_confirm()

    async def async_step_hassio_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Create the household entry from discovery; the retention choice is required first."""
        assert self._discovered_connection is not None
        if user_input is not None:
            return self.async_create_entry(
                title=HOUSEHOLD_TITLE,
                data={CONF_VOICE_EVIDENCE: self._discovered_connection},
                options={
                    CONF_RETAIN_ENROLLMENT_RECORDINGS: user_input[CONF_RETAIN_ENROLLMENT_RECORDINGS]
                },
            )
        return self.async_show_form(step_id="hassio_confirm", data_schema=_retention_schema())

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> HTBWOptionsFlow:
        """Return the household (Integration-scoped) options flow."""
        return HTBWOptionsFlow()


class HTBWOptionsFlow(OptionsFlow):
    """Household Integration Settings: a menu of focused sections (DL-211).

    Room settings never appear here. Connected Storage asks only for the path HTBW
    should use beneath the household's already Home-Assistant-managed Share-usage
    connection -- never NAS credentials, protocol, or mount options (DL-151 SS7). A
    Media-usage path is rejected inline (Media never silently substitutes for Share).

    Home Assistant's own file-path allowlist (``is_allowed_path()``) is deliberately
    **not** checked when the path alone is saved (Issue #211 remediation, Owner Decision
    2026-11-09): the household's selection is always saved and preserved, even if Home
    Assistant has not yet authorized it. ExternalStorageManager.async_refresh() performs
    that check on every reload and raises a guided, plain-language Repair naming the
    exact selected path and the one-time authorization step; no other path is ever
    substituted.
    """

    _pending_options: dict[str, Any]
    _pending_settings: dict[str, Any]
    _switch_offered: bool = False

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Integration Settings: foundational dependencies first, then extensions."""
        return self.async_show_menu(
            step_id="init", menu_options=[STEP_CONNECTED_STORAGE, STEP_VOICE_EVIDENCE]
        )

    def _current_path(self) -> str:
        return (self.config_entry.options.get(CONF_EXTERNAL_STORAGE_PATH) or "").strip()

    def _blocking(self) -> list[tuple[StorageDependency, DependencyState]]:
        return blocking_dependencies(self.hass, self.config_entry)

    async def _async_media_error(self, path: str) -> str | None:
        """A Media-usage path never substitutes for Share (spec SS5/SS17/SS25)."""
        if not path:
            return None
        is_media: bool = await self.hass.async_add_executor_job(
            is_media_path_sync, path, dict(self.hass.config.media_dirs)
        )
        return "media_path_not_supported" if is_media else None

    async def async_step_connected_storage(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Connected Storage: the foundational storage dependency (DL-211, #211).

        While a governed extension depends on the location (``extensions.py``), the
        section shows the location, why it is locked and which extension to turn off
        first, with a route to that extension's section, and accepts no change. A
        change is re-evaluated against the lock when it is submitted: a blocked change
        is rejected with the reason, and the saved location is kept. Clearing the
        location deletes nothing.
        """
        errors: dict[str, str] = {}
        current_path = self._current_path()
        blocking = self._blocking()
        if user_input is not None:
            # An omitted path is the household clearing it, never "unchanged" (#232).
            path = (user_input.get(CONF_EXTERNAL_STORAGE_PATH) or "").strip()
            if error := await self._async_media_error(path):
                errors[CONF_EXTERNAL_STORAGE_PATH] = error
            elif path != current_path and blocking:
                errors["base"] = "storage_locked"
            elif path != current_path and await self._async_reference_exists():
                self._pending_path = path
                return await self.async_step_connected_storage_confirm()
            else:
                return self._save_path(path)
        elif blocking:
            return self.async_show_menu(
                step_id=STEP_CONNECTED_STORAGE_LOCKED,
                menu_options=list(dict.fromkeys(dep.section_step for dep, _ in blocking)),
                description_placeholders={
                    "path": current_path or "-",
                    "blocking": describe_blocking(blocking),
                },
            )
        share_candidates = await self.hass.async_add_executor_job(discover_share_candidates_sync)
        return self.async_show_form(
            step_id=STEP_CONNECTED_STORAGE,
            data_schema=probatio.Schema(_storage_field(current_path, share_candidates)),
            errors=errors,
            description_placeholders={"blocking": describe_blocking(blocking)},
        )

    def _save_path(self, path: str) -> ConfigFlowResult:
        return self.async_create_entry(
            title="", data={**self.config_entry.options, CONF_EXTERNAL_STORAGE_PATH: path}
        )

    async def _async_reference_exists(self) -> bool:
        restore = getattr(self.config_entry.runtime_data, "restore", None)
        return restore is not None and await restore.async_exists()

    async def async_step_connected_storage_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Leaving a location removes the record of removed permissions there (DL-190, RM-9).

        Said first, and done only once confirmed. Nothing else in the location is touched.
        """
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input.get(CONF_CONFIRM) is not True:
                errors["base"] = "storage_change_not_confirmed"
            elif self._blocking():
                errors["base"] = "storage_locked"
            elif await self.config_entry.runtime_data.restore.async_remove_reference():
                return self._save_path(self._pending_path)
            else:
                errors["base"] = "restore_reference_not_removed"
        return self.async_show_form(
            step_id="connected_storage_confirm",
            data_schema=probatio.Schema({probatio.Required(CONF_CONFIRM, default=False): bool}),
            errors=errors,
        )

    async def async_step_connected_storage_locked(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The locked presentation of Connected Storage; the lock is evaluated again."""
        return await self.async_step_connected_storage()

    async def async_step_voice_evidence(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Voice Evidence: "Enable Core access" for the Voice Evidence App, and retention.

        The switch authorizes Core to use the App for Voice Identity; it does not install,
        start or configure the App and grants no Person access. It is offered only while
        the App is installed and available (or Voice Identity is already on, so it can be
        turned off). Turning it on needs the configured Connected Storage to be available;
        turning it off runs the existing governed deletion (``voice_identity_disable``).

        Voice Evidence consumes Connected Storage and never configures it (DL-212): the
        section shows the location and its health read-only and offers no storage field
        in any state. The location is selected, changed or cleared only in the Connected
        Storage section; the combined storage-and-enablement save is retired.
        """
        errors: dict[str, str] = {}
        current_path = self._current_path()
        was_enabled = voice_identity_enabled(self.config_entry)
        if user_input is not None:
            enable = (
                user_input.get(CONF_VOICE_IDENTITY_ENABLED) is True
                if self._switch_offered
                else was_enabled
            )
            if (
                enable
                and not was_enabled
                and not voice_evidence_status(self.config_entry).available
            ):
                errors[CONF_VOICE_IDENTITY_ENABLED] = "voice_evidence_app_not_available"
            settings = {
                CONF_RETAIN_ENROLLMENT_RECORDINGS: user_input[CONF_RETAIN_ENROLLMENT_RECORDINGS],
                CONF_VOICE_IDENTITY_ENABLED: enable,
            }
            options = {
                **{
                    key: value
                    for key, value in self.config_entry.options.items()
                    if key not in HOUSEHOLD_SETTINGS
                },
                CONF_EXTERNAL_STORAGE_PATH: current_path,
            }
            if not errors and enable and not was_enabled:
                error = await self._async_provision_voice_identity()
                if error is not None:
                    errors[CONF_VOICE_IDENTITY_ENABLED] = error
            if not errors and was_enabled and not enable:
                self._pending_settings = settings
                self._pending_options = options
                return await self.async_step_voice_identity_disable()
            if not errors:
                if await self._async_save_settings(settings, options):
                    return self.async_create_entry(title="", data=options)
                errors["base"] = "household_settings_not_saved"
        status = voice_evidence_status(self.config_entry)
        self._switch_offered = was_enabled or status.available
        fields = _retention_field(
            household_setting(self.config_entry, CONF_RETAIN_ENROLLMENT_RECORDINGS)
        )
        if self._switch_offered:
            fields[probatio.Optional(CONF_VOICE_IDENTITY_ENABLED, default=was_enabled)] = (
                selector.BooleanSelector()
            )
        return self.async_show_form(
            step_id=STEP_VOICE_EVIDENCE,
            data_schema=probatio.Schema(fields),
            errors=errors,
            description_placeholders={
                **status.as_placeholders(),
                "path": current_path or "not configured",
                "storage_health": self._storage_health(),
            },
        )

    def _storage_health(self) -> str:
        """Connected Storage health, read-only, for the Voice Evidence section."""
        manager = getattr(
            getattr(self.config_entry, "runtime_data", None), "external_storage", None
        )
        if manager is None:
            return "unknown"
        if manager.outcome is ExternalStorageOutcome.NOT_CONFIGURED:
            return "not configured"
        if manager.is_available():
            return "available"
        return "not available (see Settings > System > Repairs)"

    async def _async_save_settings(self, settings: dict[str, Any], options: dict[str, Any]) -> bool:
        """Commit the Household Settings to htbw.household, before the entry (DL-203).

        One verified write (CR-2); False if it could not be verified, and then nothing is
        saved. The caller saves the entry next: a changed entry reloads through the update
        listener, as before; when only Household Settings changed, the entry is reloaded
        here, so a settings change takes effect exactly as an options change did.
        """
        current = {key: household_setting(self.config_entry, key) for key in settings}
        if current == settings and not any(key in self.config_entry.options for key in settings):
            return True
        try:
            await async_commit_settings(self.hass, self.config_entry, settings)
        except CommissioningError, HomeAssistantError:
            return False
        if options == dict(self.config_entry.options):
            self.hass.config_entries.async_schedule_reload(self.config_entry.entry_id)
        return True

    async def _async_provision_voice_identity(self) -> str | None:
        """Enable: create the Voice Identity branch just in time (DL-151 SS2.3, #209).

        Requires the configured Connected Storage to be available now; never pre-creates
        anything otherwise. Readiness of the App, consent, and enrollment are evaluated
        separately. The storage location itself is configured only in the Connected
        Storage section (DL-212). Saving commits htbw.household and then the entry
        (DL-203) and reloads the entry, whose storage check then mirrors the root to the
        App.
        """
        manager = getattr(self.config_entry.runtime_data, "external_storage", None)
        if manager is None or not manager.is_available():
            return "voice_identity_requires_storage"
        try:
            await manager.async_provision_capability(VOICE_IDENTITY_CAPABILITY_ID)
        except ExternalStorageUnavailableError, OSError:
            return "voice_identity_storage_failed"
        return None

    async def async_step_voice_identity_disable(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Disable: explicitly destructive (DL-151 SS2.4, #209, Owner clarification).

        1. Explain the consequences; 2. the household confirms; 3. HTBW sends
        Contract D, household scope; 4-5. the App deletes all biometric evidence it
        owns (attributable or not, legacy included) and verifies none remains, and
        HTBW checks that answer and Contract A; 6. only then HTBW removes the now-empty
        Voice Identity folder (never a file); 7. Voice Identity is recorded as disabled;
        that save commits htbw.household first, then the entry (DL-203). The storage
        location is never changed here: Connected Storage becomes editable once the
        deletion is verified (Dependency Lock, DL-211; no cascade).

        The Integration never deletes biometric files itself. On any failure nothing
        is claimed: Voice Identity stays enabled, the folder stays, and the failure is
        reported here and through Repairs.
        """
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input.get(CONF_CONFIRM) is not True:
                errors["base"] = "voice_identity_disable_not_confirmed"
            else:
                error, reason = await self._async_guarded_removal()
                if error != "voice_identity_removal_in_progress":
                    # A concurrent attempt neither fails nor completes the running one.
                    async_project_voice_identity_disable_issue(
                        self.hass, self.config_entry, reason if error else None
                    )
                if error is None and await self._async_save_settings(
                    self._pending_settings, self._pending_options
                ):
                    return self.async_create_entry(title="", data=self._pending_options)
                errors["base"] = error or "voice_identity_disable_not_saved"
        # A checkbox, initially unchecked (plain ``bool`` renders as one; a
        # BooleanSelector would render a switch): explicit informed acknowledgment.
        return self.async_show_form(
            step_id=STEP_VOICE_IDENTITY_DISABLE,
            data_schema=probatio.Schema({probatio.Required(CONF_CONFIRM, default=False): bool}),
            errors=errors,
        )

    async def _async_guarded_removal(self) -> tuple[str | None, str | None]:
        """Run the removal once at a time; Voice Identity is unusable meanwhile (#232)."""
        evidence = getattr(self.config_entry.runtime_data, "voice_evidence", None)
        if evidence is None:
            return await self._async_remove_voice_identity_storage()
        if evidence.removal_in_progress:
            return "voice_identity_removal_in_progress", "removal_in_progress"
        evidence.removal_in_progress = True
        try:
            return await self._async_remove_voice_identity_storage()
        finally:
            evidence.removal_in_progress = False

    async def _async_remove_voice_identity_storage(self) -> tuple[str | None, str | None]:
        """Run steps 3-6. Returns ``(form_error, reason)``; ``(None, None)`` on success.

        Storage is checked first, so nothing is deleted when the folder could not be
        removed afterwards. When the App was ever installed, its household-scope
        deletion must succeed before anything else: unreachable, failing or
        unverifiable means stop. Without an App connection no App-owned evidence can
        exist, and the file-safe folder removal still refuses any leftover file.
        """
        runtime = self.config_entry.runtime_data
        manager = getattr(runtime, "external_storage", None)
        storage_configured = (
            manager is not None and manager.outcome is not ExternalStorageOutcome.NOT_CONFIGURED
        )
        if manager is not None and storage_configured and not manager.is_available():
            return "voice_identity_storage_unavailable", manager.outcome.value
        evidence = getattr(runtime, "voice_evidence", None)
        app_configured = evidence is not None and evidence.app_configured()
        if evidence is not None and app_configured:
            deleted, reason = await evidence.async_delete_household()
            if not deleted:
                return "voice_identity_delete_failed", reason
        if manager is None or not storage_configured:
            return None, None  # no External Storage, so no Voice Identity folder exists
        try:
            await manager.async_remove_empty_capability(VOICE_IDENTITY_CAPABILITY_ID)
        except CapabilityNotEmptyError:
            if not app_configured:
                # Files exist and only the App may delete them: it must be installed.
                return "voice_identity_app_unavailable", "app_not_configured"
            # Outside every App-owned biometric location: never deleted by HTBW.
            return "voice_identity_evidence_present", "unexpected_files_remain"
        except ExternalStorageUnavailableError, OSError:
            return "voice_identity_storage_unavailable", "folder_removal_failed"
        return None, None
