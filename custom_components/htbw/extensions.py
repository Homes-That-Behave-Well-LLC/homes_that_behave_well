"""Governed BehavesWell platform extensions and the Connected Storage Dependency Lock.

Integration Settings (the household entry's native options flow) are organized as
foundational dependencies first, then BehavesWell platform extensions (PE-03, DL-203;
DL-211). This module is the single governed inventory of the extensions Core supports:
only an extension declared here, under its approved contract (the Specialized App
Standard), can be shown, enabled, or block a Connected Storage change. Installed Home
Assistant integrations are never trusted dynamically, and no extension is declared here
before its lifecycle contract is approved (Extended Explainability is not, DL-211).

Connected Storage Dependency Lock (Owner decision, DL-211): the selected Connected
Storage location cannot be changed, replaced or cleared while any governed extension
that depends on it is enabled, is being turned off, has incomplete cleanup, or has a
state Core cannot establish. Each extension is turned off through its own approved
lifecycle; nothing is disabled or deleted automatically when storage changes. Core
re-evaluates the lock whenever a change is submitted, never trusting the form alone.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN, VoiceEvidenceOutcome
from .repairs_support import ISSUE_VOICE_IDENTITY_DISABLE_FAILED
from .voice_evidence import voice_identity_enabled

STEP_VOICE_EVIDENCE = "voice_evidence"


class DependencyState(StrEnum):
    """An extension's state for the Connected Storage Dependency Lock."""

    INACTIVE = "inactive"  # not enabled for Core: does not block
    ENABLED = "enabled"
    DISABLING = "disabling"  # its approved disablement lifecycle is running
    CLEANUP_INCOMPLETE = "cleanup_incomplete"  # a disablement failed and needs retrying
    UNRESOLVED = "unresolved"  # Core cannot establish the state: treated as blocking


BLOCKING_STATES = frozenset(
    {
        DependencyState.ENABLED,
        DependencyState.DISABLING,
        DependencyState.CLEANUP_INCOMPLETE,
        DependencyState.UNRESOLVED,
    }
)


@dataclass(frozen=True, slots=True)
class StorageDependency:
    """One governed extension's dependency on the selected Connected Storage location.

    ``state`` reports the extension's current lock state from Core's own records;
    ``section_step`` is the extension's Integration Settings section, where its own
    disablement lifecycle runs (``disablement``); ``recovery`` names how a failed
    disablement is recovered. All are declared by the extension's approved contract.
    """

    extension_id: str
    name: str
    storage_use: str
    state: Callable[[HomeAssistant, ConfigEntry], DependencyState]
    section_step: str
    disablement: str
    recovery: str


def _voice_evidence_state(hass: HomeAssistant, entry: ConfigEntry) -> DependencyState:
    """Voice Evidence (Voice Identity) from Core's records; unknown blocks."""
    runtime = getattr(entry, "runtime_data", None)
    if runtime is None:
        return DependencyState.UNRESOLVED
    evidence = getattr(runtime, "voice_evidence", None)
    if evidence is not None and evidence.removal_in_progress:
        return DependencyState.DISABLING
    try:
        enabled = voice_identity_enabled(entry)
    except Exception:  # noqa: BLE001 - an unreadable setting must never unlock storage
        return DependencyState.UNRESOLVED
    # A failed turn-off leaves Voice Identity on with its Repairs issue: reported as
    # incomplete cleanup, the more precise reason, ahead of plain "enabled".
    if ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_VOICE_IDENTITY_DISABLE_FAILED):
        return DependencyState.CLEANUP_INCOMPLETE
    if enabled:
        return DependencyState.ENABLED
    return DependencyState.INACTIVE


# The governed inventory (DL-211). An extension that starts using Connected Storage is
# added here with its contract, together with the Connected Storage household text, its
# dependency validation, its cleanup, tests and documentation (extension lifecycle
# checklist, docs/governance/extension-lifecycle-checklist.md).
STORAGE_DEPENDENCIES: tuple[StorageDependency, ...] = (
    StorageDependency(
        extension_id="voice_evidence",
        name="Voice Evidence",
        storage_use="Voiceprints and retained enrollment recordings (Voice Identity folder)",
        state=_voice_evidence_state,
        section_step=STEP_VOICE_EVIDENCE,
        disablement="Turn off Voice Identity: Contract D household-scope deletion, verified, "
        "then removal of the empty Voice Identity folder (DL-151, #209)",
        recovery="Voice Identity stays on and a Repairs issue explains the failure; "
        "the household retries the same disablement",
    ),
)


def blocking_dependencies(
    hass: HomeAssistant,
    entry: ConfigEntry,
    dependencies: tuple[StorageDependency, ...] | None = None,
) -> list[tuple[StorageDependency, DependencyState]]:
    """The governed extensions that currently lock the Connected Storage location."""
    found: list[tuple[StorageDependency, DependencyState]] = []
    for dependency in STORAGE_DEPENDENCIES if dependencies is None else dependencies:
        try:
            state = dependency.state(hass, entry)
        except Exception:  # noqa: BLE001 - an unknown state must never unlock storage
            state = DependencyState.UNRESOLVED
        if state in BLOCKING_STATES:
            found.append((dependency, state))
    return found


STATE_LABELS: dict[DependencyState, str] = {
    DependencyState.ENABLED: "Enabled",
    DependencyState.DISABLING: "Turning off",
    DependencyState.CLEANUP_INCOMPLETE: "Turning off did not complete",
    DependencyState.UNRESOLVED: "State unknown",
}


def describe_blocking(blocking: list[tuple[StorageDependency, DependencyState]]) -> str:
    """One line per blocking extension, for the household explanation."""
    return "\n".join(f"- {dep.name}: {STATE_LABELS[state]}" for dep, state in blocking)


# Voice Evidence App states for its Integration Settings section (DL-211 section 16).
# Installed: an App connection was provisioned by Supervisor Discovery. Available: the
# App answers and is compatible; it may still be getting ready (model, encoder, or its
# Voice Identity folder, which Core creates only when Voice Identity is turned on).
_NOT_AVAILABLE = frozenset(
    {
        VoiceEvidenceOutcome.NOT_CONFIGURED,
        VoiceEvidenceOutcome.UNREACHABLE,
        VoiceEvidenceOutcome.AUTHENTICATION_FAILED,
        VoiceEvidenceOutcome.INCOMPATIBLE,
        VoiceEvidenceOutcome.APP_UNAVAILABLE,
    }
)


@dataclass(frozen=True, slots=True)
class ExtensionStatus:
    """The four distinct extension states the section shows (never interchangeable)."""

    installed: bool
    available: bool
    enabled: bool
    ready: bool

    def as_placeholders(self) -> dict[str, str]:
        """Plain yes/no values for the section description."""
        return {key: "yes" if value else "no" for key, value in self.as_dict().items()}

    def as_dict(self) -> dict[str, bool]:
        """The four states by name."""
        return {
            "installed": self.installed,
            "available": self.available,
            "enabled": self.enabled,
            "ready": self.ready,
        }


def voice_evidence_status(entry: ConfigEntry) -> ExtensionStatus:
    """Installed, available, enabled for Core and ready for use, from Core's records."""
    runtime: Any = getattr(entry, "runtime_data", None)
    evidence = getattr(runtime, "voice_evidence", None)
    installed = evidence is not None and evidence.app_configured()
    available = installed and evidence is not None and evidence.outcome not in _NOT_AVAILABLE
    try:
        enabled = voice_identity_enabled(entry)
    except Exception:  # noqa: BLE001 - shown as not enabled; the lock treats it as unknown
        enabled = False
    ready = (
        enabled
        and evidence is not None
        and evidence.outcome is VoiceEvidenceOutcome.AVAILABLE
        and not evidence.removal_in_progress
    )
    return ExtensionStatus(installed=installed, available=available, enabled=enabled, ready=ready)
