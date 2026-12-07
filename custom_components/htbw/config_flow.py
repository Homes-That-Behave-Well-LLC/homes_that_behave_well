"""Config, options, and Room subentry flows for HTBW Core.

Configuration hierarchy (Issue #162, Owner decision B):

- One household HTBW config entry: the Integration configuration authority. It
  holds household/Integration-scoped settings only -- "Retain Enrollment
  Recordings" (DL-145 SS2, placed in the Integration Options Flow by DL-148)
  and the Voice Evidence App connection provisioned by Supervisor Discovery.
- One native config subentry per HTBW Room: the Room Configuration authority.
  Implements SS5 (Foundation Room Setup requirements), SS4.1 (atomic records),
  and SS18 (native selectors) of
  docs/architecture/foundation-room-interaction-roles-specification.md exactly
  as #201 did; only the persistence carrier changed.

Adding a Room collects the native Area context plus the two
historically-integrated functions (voice_input, spoken_response_output), so
optional setup does not block an initial, minimal configuration. `interface`
and `physical_remote` are configured afterwards by reconfiguring the Room,
consistent with "do not make optional functions block initial setup."
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import replace
from typing import Any

import probatio
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.core import callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import selector
from homeassistant.helpers.service_info.hassio import HassioServiceInfo

from .const import (
    CONF_API_SECRET,
    CONF_APP_SLUG,
    CONF_EXTERNAL_STORAGE_PATH,
    CONF_HOST,
    CONF_PORT,
    CONF_RETAIN_ENROLLMENT_RECORDINGS,
    CONF_ROOM_ID,
    CONF_VOICE_EVIDENCE,
    CONF_VOICE_IDENTITY_ENABLED,
    DOMAIN,
    HOUSEHOLD_TITLE,
    HOUSEHOLD_UNIQUE_ID,
    RETENTION_DELETE,
    RETENTION_RETAIN,
    SUBENTRY_TYPE_ROOM,
    VOICE_IDENTITY_CAPABILITY_ID,
    ExternalStorageOutcome,
    InteractionFunction,
    ParticipationState,
    ReferenceType,
)
from .external_storage import (
    CapabilityNotEmptyError,
    ExternalStorageUnavailableError,
    discover_share_candidates_sync,
    is_media_path_sync,
)
from .models import RoomInteractionFunctionAssignment
from .repairs_support import async_project_voice_identity_disable_issue
from .storage import load_assignments, room_subentries, room_subentry_data
from .voice_evidence import voice_identity_enabled

CONF_CONFIRM = "confirm"

CONF_VOICE_INPUT = InteractionFunction.VOICE_INPUT.value
CONF_SPOKEN_RESPONSE_OUTPUT = InteractionFunction.SPOKEN_RESPONSE_OUTPUT.value
CONF_INTERFACE = InteractionFunction.INTERFACE.value
CONF_PHYSICAL_REMOTE = InteractionFunction.PHYSICAL_REMOTE.value
CONF_VOICE_INPUT_DEVICES = "voice_input_devices"
CONF_SPOKEN_RESPONSE_OUTPUT_DEVICES = "spoken_response_output_devices"
CONF_PHYSICAL_REMOTE_DEVICES = "physical_remote_devices"

_FIELD_REFERENCES = {
    CONF_VOICE_INPUT: (InteractionFunction.VOICE_INPUT, ReferenceType.ENTITY_ID),
    CONF_SPOKEN_RESPONSE_OUTPUT: (
        InteractionFunction.SPOKEN_RESPONSE_OUTPUT,
        ReferenceType.ENTITY_ID,
    ),
    CONF_INTERFACE: (InteractionFunction.INTERFACE, ReferenceType.DEVICE_ID),
    CONF_PHYSICAL_REMOTE: (InteractionFunction.PHYSICAL_REMOTE, ReferenceType.ENTITY_ID),
    CONF_VOICE_INPUT_DEVICES: (InteractionFunction.VOICE_INPUT, ReferenceType.DEVICE_ID),
    CONF_SPOKEN_RESPONSE_OUTPUT_DEVICES: (
        InteractionFunction.SPOKEN_RESPONSE_OUTPUT,
        ReferenceType.DEVICE_ID,
    ),
    CONF_PHYSICAL_REMOTE_DEVICES: (InteractionFunction.PHYSICAL_REMOTE, ReferenceType.DEVICE_ID),
}


def _build_initial_schema() -> probatio.Schema:
    return probatio.Schema(
        {
            probatio.Required("area_id"): selector.AreaSelector(selector.AreaSelectorConfig()),
            probatio.Optional(CONF_VOICE_INPUT): selector.EntitySelector(
                selector.EntitySelectorConfig(multiple=True)
            ),
            probatio.Optional(CONF_SPOKEN_RESPONSE_OUTPUT): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="media_player", multiple=True)
            ),
        }
    )


def _build_options_schema(current: dict[str, list[str]]) -> probatio.Schema:
    fields = probatio.Schema(
        {
            probatio.Optional(
                CONF_VOICE_INPUT,
                description={"suggested_value": current.get(CONF_VOICE_INPUT)},
            ): selector.EntitySelector(selector.EntitySelectorConfig(multiple=True)),
            probatio.Optional(
                CONF_SPOKEN_RESPONSE_OUTPUT,
                description={"suggested_value": current.get(CONF_SPOKEN_RESPONSE_OUTPUT)},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="media_player", multiple=True)
            ),
            probatio.Optional(
                CONF_INTERFACE,
                description={"suggested_value": current.get(CONF_INTERFACE)},
            ): selector.DeviceSelector(selector.DeviceSelectorConfig(multiple=True)),
            probatio.Optional(
                CONF_PHYSICAL_REMOTE,
                description={"suggested_value": current.get(CONF_PHYSICAL_REMOTE)},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["remote", "event", "button"], multiple=True)
            ),
            **{
                probatio.Optional(
                    key, description={"suggested_value": current.get(key)}
                ): selector.DeviceSelector(selector.DeviceSelectorConfig(multiple=True))
                for key in (
                    CONF_VOICE_INPUT_DEVICES,
                    CONF_SPOKEN_RESPONSE_OUTPUT_DEVICES,
                    CONF_PHYSICAL_REMOTE_DEVICES,
                )
            },
        }
    )
    return probatio.Schema(
        {
            probatio.Optional(function.value): section(
                probatio.Schema(
                    {
                        key: value
                        for key, value in fields.schema.items()
                        if _FIELD_REFERENCES[key.schema][0] is function
                    }
                ),
                {"collapsed": False},
            )
            for function in InteractionFunction
        }
    )


def _assignments_from_user_input(
    room_id: str,
    user_input: dict[str, Any],
    current: list[RoomInteractionFunctionAssignment] | None = None,
) -> list[RoomInteractionFunctionAssignment]:
    """Build assignment records from selector output.

    Only functions the resident actually selected a reference for become
    records -- an omitted/cleared function is simply absent, never a
    silently-inferred assignment (spec SS5 "no silent assignment"; SS6).
    """
    previous: dict[
        tuple[InteractionFunction, ReferenceType, str], list[RoomInteractionFunctionAssignment]
    ] = defaultdict(list)
    for assignment in current or []:
        previous[(assignment.function, assignment.reference_type, assignment.reference_id)].append(
            assignment
        )
    assignments: list[RoomInteractionFunctionAssignment] = []
    selected: set[tuple[InteractionFunction, ReferenceType, str]] = set()
    for field, (function, reference_type) in _FIELD_REFERENCES.items():
        for reference_id in dict.fromkeys(user_input.get(field, [])):
            key = (function, reference_type, reference_id)
            selected.add(key)
            old_records = previous.get(key, [])
            assignment = RoomInteractionFunctionAssignment(
                room_id=room_id,
                function=function,
                reference_type=reference_type,
                reference_id=reference_id,
            )
            if old_records:
                assignments.extend(
                    old
                    if old.participation_state is ParticipationState.PARTICIPATING
                    else replace(assignment, assigned_at=old.assigned_at)
                    for old in old_records
                )
            else:
                assignments.append(assignment)
    assignments.extend(
        a
        for a in current or []
        if a.participation_state is not ParticipationState.PARTICIPATING
        and (a.function, a.reference_type, a.reference_id) not in selected
    )
    return assignments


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
    storage_key = probatio.Optional(
        CONF_EXTERNAL_STORAGE_PATH, default=external_storage_path_default or ""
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


def _current_by_field(
    assignments: list[RoomInteractionFunctionAssignment],
) -> dict[str, list[str]]:
    return {
        field: [
            a.reference_id
            for a in assignments
            if a.function is function
            and a.reference_type is reference_type
            and a.participation_state is ParticipationState.PARTICIPATING
        ]
        for field, (function, reference_type) in _FIELD_REFERENCES.items()
    }


class HTBWConfigFlow(ConfigFlow, domain=DOMAIN):
    """Config flow for the single household HTBW entry."""

    VERSION = 2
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

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Rooms are native config subentries of the household entry."""
        return {SUBENTRY_TYPE_ROOM: RoomSubentryFlow}


class HTBWOptionsFlow(OptionsFlow):
    """Household/Integration-scoped options only. Room settings never appear here."""

    _pending_options: dict[str, Any]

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
        current_path = self.config_entry.options.get(CONF_EXTERNAL_STORAGE_PATH)
        if user_input is not None:
            path = user_input.get(CONF_EXTERNAL_STORAGE_PATH, "").strip()
            if path:
                is_media = await self.hass.async_add_executor_job(
                    is_media_path_sync, path, dict(self.hass.config.media_dirs)
                )
                if is_media:
                    errors[CONF_EXTERNAL_STORAGE_PATH] = "media_path_not_supported"
            enable = user_input.get(CONF_VOICE_IDENTITY_ENABLED) is True
            was_enabled = voice_identity_enabled(self.config_entry)
            options = {
                **self.config_entry.options,
                CONF_RETAIN_ENROLLMENT_RECORDINGS: user_input[CONF_RETAIN_ENROLLMENT_RECORDINGS],
                CONF_EXTERNAL_STORAGE_PATH: path,
                CONF_VOICE_IDENTITY_ENABLED: enable,
            }
            if not errors and was_enabled and path != (current_path or "").strip():
                # No silent relocation (connected-storage.md; DL-151 SS2.4; #212): while
                # Voice Identity is on, its storage location cannot change or be removed.
                # Disable it first (the App deletes its evidence), then change storage.
                errors[CONF_EXTERNAL_STORAGE_PATH] = "voice_identity_storage_locked"
            if not errors and enable and not was_enabled:
                error = await self._async_provision_voice_identity(path != (current_path or ""))
                if error is not None:
                    errors[CONF_VOICE_IDENTITY_ENABLED] = error
            if not errors and was_enabled and not enable:
                self._pending_options = options
                return await self.async_step_voice_identity_disable()
            if not errors:
                return self.async_create_entry(title="", data=options)
        share_candidates = await self.hass.async_add_executor_job(discover_share_candidates_sync)
        return self.async_show_form(
            step_id="init",
            data_schema=_options_schema(
                self.config_entry.options.get(CONF_RETAIN_ENROLLMENT_RECORDINGS),
                current_path,
                share_candidates,
                voice_identity_enabled(self.config_entry),
            ),
            errors=errors,
        )

    async def _async_provision_voice_identity(self, storage_changed: bool) -> str | None:
        """Enable: create the Voice Identity branch just in time (DL-151 SS2.3, #209).

        Requires healthy External Storage now; never pre-creates anything otherwise.
        Readiness of the App, consent, and enrollment are evaluated separately.
        """
        if storage_changed:
            return "voice_identity_storage_changed"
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
        Voice Identity folder (never a file); 7. Voice Identity is recorded as disabled.

        The Integration never deletes biometric files itself. On any failure nothing
        is claimed: Voice Identity stays enabled, the folder stays, and the failure is
        reported here and through Repairs.
        """
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input.get(CONF_CONFIRM) is not True:
                errors["base"] = "voice_identity_disable_not_confirmed"
            else:
                error, reason = await self._async_remove_voice_identity_storage()
                async_project_voice_identity_disable_issue(
                    self.hass, self.config_entry, reason if error else None
                )
                if error is None:
                    return self.async_create_entry(title="", data=self._pending_options)
                errors["base"] = error
        return self.async_show_form(
            step_id="voice_identity_disable",
            data_schema=probatio.Schema(
                {probatio.Required(CONF_CONFIRM, default=False): selector.BooleanSelector()}
            ),
            errors=errors,
        )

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


class RoomSubentryFlow(ConfigSubentryFlow):
    """Add or reconfigure one HTBW Room's Interaction Function Assignments."""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Add a Room (spec SS5): Area plus the two historically-integrated functions."""
        errors: dict[str, str] = {}
        if user_input is not None:
            area_id = user_input["area_id"]
            entry = self._get_entry()
            if any(s.unique_id == area_id for s in room_subentries(entry)):
                return self.async_abort(reason="already_configured")
            area_entry = ar.async_get(self.hass).async_get_area(area_id)
            if area_entry is None:
                errors["area_id"] = "area_not_found"
            else:
                assignments = _assignments_from_user_input(area_id, user_input)
                return self.async_create_entry(
                    title=area_entry.name,
                    data=room_subentry_data(area_id, assignments),
                    unique_id=area_id,
                )

        return self.async_show_form(
            step_id="user", data_schema=_build_initial_schema(), errors=errors
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Reconfigure any of the four Interaction Function Assignments (spec SS5)."""
        entry = self._get_entry()
        subentry = self._get_reconfigure_subentry()
        room_id = subentry.data[CONF_ROOM_ID]
        current_assignments = load_assignments(subentry)
        errors: dict[str, str] = {}
        for assignment in current_assignments:
            if assignment.participation_state is not ParticipationState.PARTICIPATING:
                continue
            if (assignment.function, assignment.reference_type) not in _FIELD_REFERENCES.values():
                errors["base"] = "unsupported_reference_type"

        if user_input is not None and not errors:
            # Sections change only the form payload, not the persisted assignment shape.
            selections = {
                field: user_input.get(function.value, {}).get(field, [])
                for field, (function, _) in _FIELD_REFERENCES.items()
            }
            assignments = _assignments_from_user_input(room_id, selections, current_assignments)
            return self.async_update_and_abort(
                entry, subentry, data=room_subentry_data(room_id, assignments)
            )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_build_options_schema(_current_by_field(current_assignments)),
            errors=errors,
        )
