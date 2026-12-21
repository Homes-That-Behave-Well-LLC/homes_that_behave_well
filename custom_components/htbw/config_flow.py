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
- Places, Merged Places, vocabulary and Room Interaction are household configuration
  in the htbw.household Store, commissioned only in the BehavesWell Core Places
  workspace (``websocket.py``). No subentry type is offered, so the integration page
  shows no Room rows, no Add Room and no Room cog.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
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
from .external_storage import (
    CapabilityNotEmptyError,
    ExternalStorageUnavailableError,
    async_evaluate_storage_path,
    discover_share_candidates_sync,
    is_media_path_sync,
    provision_capability_sync,
)
from .household import async_commit_settings
from .repairs_support import async_project_voice_identity_disable_issue
from .storage import HOUSEHOLD_SETTINGS, household_setting
from .voice_evidence import voice_identity_enabled

CONF_CONFIRM = "confirm"
STEP_VOICE_IDENTITY_DISABLE = "voice_identity_disable"


@dataclass(frozen=True, slots=True)
class StorageDependency:
    """A household capability that needs the selected External Storage location.

    ``guided_removal_step`` names the options step of an approved lifecycle that
    removes the capability's use of the storage together with the selection; a
    dependency without one blocks clearing the selection (WP-13, #232).
    """

    name: str
    in_use: Callable[[ConfigEntry], bool]
    guided_removal_step: str | None = None


# Every capability that keeps data in the selected location. Voice Identity is the
# only one today (DL-151 SS2.3); a capability added later registers itself here.
STORAGE_DEPENDENCIES: tuple[StorageDependency, ...] = (
    StorageDependency("Voice Identity", voice_identity_enabled, STEP_VOICE_IDENTITY_DISABLE),
)


def _retention_schema(default: str | None = None) -> probatio.Schema:
    """The household's explicit DL-145 choice; deliberately no implicit default."""
    key = (
        probatio.Required(CONF_RETAIN_ENROLLMENT_RECORDINGS, default=default)
        if default is not None
        else probatio.Required(CONF_RETAIN_ENROLLMENT_RECORDINGS)
    )
    return probatio.Schema(
        {
            key: selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[RETENTION_RETAIN, RETENTION_DELETE],
                    translation_key="retain_enrollment_recordings",
                    mode=selector.SelectSelectorMode.LIST,
                )
            )
        }
    )


def _options_schema(
    retention_default: str | None,
    external_storage_path_default: str | None,
    share_candidates: Sequence[str],
    voice_identity_default: bool = False,
) -> probatio.Schema:
    """Household options: DL-145 retention plus the optional #211 External Storage path.

    The External Storage field offers a dropdown of Share-usage storage
    Home Assistant already has attached (``share_candidates``), with
    ``custom_value=True`` so the household can still type a different path
    -- for example on a non-Supervisor install, where no candidates exist
    and this falls back to an ordinary text field.
    """
    retention_key = (
        probatio.Required(CONF_RETAIN_ENROLLMENT_RECORDINGS, default=retention_default)
        if retention_default is not None
        else probatio.Required(CONF_RETAIN_ENROLLMENT_RECORDINGS)
    )
    # A suggested value, never a default (WP-13, #232): the frontend leaves a cleared
    # field out of the submission, and a schema default would silently put the
    # previous path back -- the household's explicit clear must reach the flow.
    storage_key = probatio.Optional(
        CONF_EXTERNAL_STORAGE_PATH,
        description={"suggested_value": external_storage_path_default or ""},
    )
    options = list(share_candidates)
    if external_storage_path_default and external_storage_path_default not in options:
        options.append(external_storage_path_default)
    storage_selector: selector.Selector[Any] = (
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
    return probatio.Schema(
        {
            retention_key: selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[RETENTION_RETAIN, RETENTION_DELETE],
                    translation_key="retain_enrollment_recordings",
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
            storage_key: storage_selector,
            probatio.Optional(
                CONF_VOICE_IDENTITY_ENABLED, default=voice_identity_default
            ): selector.BooleanSelector(),
        }
    )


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
    """Household/Integration-scoped options only. Room settings never appear here."""

    _pending_options: dict[str, Any]
    _pending_settings: dict[str, Any]

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Change "Retain Enrollment Recordings" (DL-145) and External Storage (#211, DL-151).

        External Storage asks only for the path HTBW should use beneath the
        household's already Home-Assistant-managed Share-usage connection --
        never NAS credentials, protocol, or mount options (DL-151 SS7). A
        Media-usage path is rejected inline (Media never silently
        substitutes for Share, spec SS5/SS17/SS25) -- that is a wrong
        choice, not a one-time Home Assistant permission gap.

        Home Assistant's own file-path allowlist (``is_allowed_path()``) is
        deliberately **not** checked here (Issue #211 remediation, Owner
        Decision 2026-11-09): the household's selection is always saved and
        preserved, even if Home Assistant has not yet authorized it.
        ExternalStorageManager.async_refresh() performs that check on every
        reload/reconciliation and raises a guided, plain-language Repair --
        naming the exact selected path and a one-time authorization step --
        rather than this form silently discarding the household's choice and
        making them pick it again later.
        """
        errors: dict[str, str] = {}
        placeholders = {"dependency": ""}
        current_path = (self.config_entry.options.get(CONF_EXTERNAL_STORAGE_PATH) or "").strip()
        if user_input is not None:
            # An omitted path is the household clearing it, never "unchanged" (#232).
            path = (user_input.get(CONF_EXTERNAL_STORAGE_PATH) or "").strip()
            if path:
                is_media = await self.hass.async_add_executor_job(
                    is_media_path_sync, path, dict(self.hass.config.media_dirs)
                )
                if is_media:
                    errors[CONF_EXTERNAL_STORAGE_PATH] = "media_path_not_supported"
            enable = user_input.get(CONF_VOICE_IDENTITY_ENABLED) is True
            was_enabled = voice_identity_enabled(self.config_entry)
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
                CONF_EXTERNAL_STORAGE_PATH: path,
            }
            if not errors and current_path and not path:
                blocking = self._blocking_storage_dependencies()
                if blocking:
                    errors[CONF_EXTERNAL_STORAGE_PATH] = "storage_in_use"
                    placeholders["dependency"] = ", ".join(blocking)
                elif was_enabled:
                    # Guided removal (Owner decision, #232): warn, then the existing
                    # governed Voice Identity removal; the path is cleared only after it.
                    self._pending_settings = {**settings, CONF_VOICE_IDENTITY_ENABLED: False}
                    self._pending_options = options
                    return await self.async_step_storage_clear()
            if not errors and was_enabled and path and path != current_path:
                # No silent relocation (connected-storage.md; DL-151 SS2.4; #212): while
                # Voice Identity is on, its storage location cannot move elsewhere.
                errors[CONF_EXTERNAL_STORAGE_PATH] = "voice_identity_storage_locked"
            if not errors and enable and not was_enabled:
                error = await self._async_provision_voice_identity(
                    path, storage_changed=path != current_path
                )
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
        share_candidates = await self.hass.async_add_executor_job(discover_share_candidates_sync)
        return self.async_show_form(
            step_id="init",
            data_schema=_options_schema(
                household_setting(self.config_entry, CONF_RETAIN_ENROLLMENT_RECORDINGS),
                current_path,
                share_candidates,
                voice_identity_enabled(self.config_entry),
            ),
            errors=errors,
            description_placeholders=placeholders,
        )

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

    def _blocking_storage_dependencies(self) -> list[str]:
        """Capabilities using the selected location that have no guided removal."""
        return [
            dependency.name
            for dependency in STORAGE_DEPENDENCIES
            if dependency.guided_removal_step is None and dependency.in_use(self.config_entry)
        ]

    async def async_step_storage_clear(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """First warning: clearing the path also turns off Voice Identity (#232).

        Nothing is deleted or changed here: Cancel ends the flow, Continue shows the
        existing Turn off Voice Identity warning.
        """
        return self.async_show_menu(
            step_id="storage_clear",
            menu_options=["storage_clear_cancel", STEP_VOICE_IDENTITY_DISABLE],
        )

    async def async_step_storage_clear_cancel(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Keep the current settings: nothing was changed."""
        return self.async_abort(reason="storage_clear_cancelled")

    async def _async_provision_voice_identity(
        self, path: str, *, storage_changed: bool
    ) -> str | None:
        """Enable: create the Voice Identity branch just in time (DL-151 SS2.3, #209).

        Requires healthy External Storage now; never pre-creates anything otherwise.
        Readiness of the App, consent, and enrollment are evaluated separately.

        When the same submission also selects a new path, that *proposed* path is
        checked exactly as the periodic check would (Home Assistant's allowlist
        included) and the branch is created there, before anything is saved; on any
        refusal nothing is saved (WP-13, #232). The options flow stays the only
        writer of these settings; saving commits htbw.household and then the entry
        (DL-203) and reloads the entry, whose storage check then adopts the root and
        mirrors its identifier to the App.
        """
        if storage_changed:
            return await self._async_provision_on_proposed_storage(path)
        manager = getattr(self.config_entry.runtime_data, "external_storage", None)
        if manager is None or not manager.is_available():
            return "voice_identity_requires_storage"
        try:
            await manager.async_provision_capability(VOICE_IDENTITY_CAPABILITY_ID)
        except ExternalStorageUnavailableError, OSError:
            return "voice_identity_storage_failed"
        return None

    async def _async_provision_on_proposed_storage(self, path: str) -> str | None:
        """Check a newly selected path and create the branch there, or say why not."""
        if not path:
            return "voice_identity_requires_storage"
        evaluation = await async_evaluate_storage_path(self.hass, path)
        if evaluation.outcome is ExternalStorageOutcome.PATH_NOT_ALLOWED:
            return "voice_identity_storage_not_allowed"
        if evaluation.root is None:
            return "voice_identity_storage_unhealthy"
        try:
            await self.hass.async_add_executor_job(
                provision_capability_sync, evaluation.root, VOICE_IDENTITY_CAPABILITY_ID
            )
        except OSError:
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
        Voice Identity folder (never a file); 7. Voice Identity is recorded as disabled,
        and, when the household reached this step by clearing External Storage Path
        (#232), the path is cleared in the same save -- never before deletion completed.
        That save commits htbw.household first, then the entry (DL-203).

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
