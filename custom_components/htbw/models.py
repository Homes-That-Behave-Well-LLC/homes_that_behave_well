"""Data models for the HTBW Core integration.

The RoomInteractionFunctionAssignment record implements the accepted schema
in docs/architecture/foundation-room-interaction-roles-specification.md SS4.1
exactly. Field names and cardinality (one Room, one function, one
participating capability per record) are preserved, not improvised.
"""

from __future__ import annotations

from asyncio import Lock
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from homeassistant.config_entries import ConfigEntry

from .const import AssignmentResolution, InteractionFunction, ParticipationState, ReferenceType


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _stored_flag(value: Any) -> bool:
    """A stored boolean; anything else is malformed data, never coerced."""
    if not isinstance(value, bool):
        raise TypeError("is_default must be a boolean")
    return value


@dataclass(frozen=True, slots=True)
class RoomInteractionFunctionAssignment:
    """One atomic Foundation-owned RoomInteractionFunctionAssignment record.

    Spec SS4.1: "Each RoomInteractionFunctionAssignment record is atomic: one
    Room, one interaction function, one participating capability."
    Multiplicity for a given (room, function) is expressed as zero, one, or
    many separate records -- never a list-valued field inside one record.

    ``is_default`` (DL-169, approved optional key) marks the household's confirmed
    default for the function: at most one participating record per Room and
    function. It is stored only when true, so existing records keep their exact
    shape and need no migration; an absent key reads as false.
    """

    room_id: str
    function: InteractionFunction
    reference_type: ReferenceType
    reference_id: str
    participation_state: ParticipationState = ParticipationState.PARTICIPATING
    assigned_at: str = field(default_factory=_utc_now_iso)
    updated_at: str = field(default_factory=_utc_now_iso)
    is_default: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialize to the stored record shape."""
        data: dict[str, Any] = {
            "room_id": self.room_id,
            "function": self.function.value,
            "reference_type": self.reference_type.value,
            "reference_id": self.reference_id,
            "participation_state": self.participation_state.value,
            "assigned_at": self.assigned_at,
            "updated_at": self.updated_at,
        }
        if self.is_default:
            data["is_default"] = True
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RoomInteractionFunctionAssignment:
        """Deserialize from the stored record shape."""
        return cls(
            room_id=data["room_id"],
            function=InteractionFunction(data["function"]),
            reference_type=ReferenceType(data["reference_type"]),
            reference_id=data["reference_id"],
            participation_state=ParticipationState(data["participation_state"]),
            assigned_at=data["assigned_at"],
            updated_at=data["updated_at"],
            is_default=_stored_flag(data.get("is_default", False)),
        )


@dataclass(frozen=True, slots=True)
class AssignmentLookupResult:
    """Existence outcome for one explicitly participating record (spec SS7/SS8)."""

    status: AssignmentResolution
    assignment: RoomInteractionFunctionAssignment


@dataclass
class HTBWRuntimeData:
    """Household config-entry runtime state (current HA runtime-data convention).

    `records` is the household configuration as last verified in htbw.household
    (``storage.PlaceRecord``; WP-13): every Place and Merged Place. `assignments` is
    every Place's Room Interaction records, flattened; each record carries its own
    room_id, so (room_id, function) retrieval is unchanged. `rooms` maps a Place's
    area_id to that Place's records. Both are refreshed after every verified commit,
    without reloading the entry. `voice_evidence` is populated only for the household
    entry and holds no biometric material. `external_storage` is the Issue #211
    External Storage Foundation manager; it governs HTBW's own root/branches beneath
    the household's connected storage only, never sibling content. `stores` is the
    Store persistence layer (``stores.StoreSet``): htbw.household, htbw.trust and the
    recovery Store, with their load conditions.
    """

    assignments: list[RoomInteractionFunctionAssignment]
    rooms: dict[str, list[RoomInteractionFunctionAssignment]] = field(default_factory=dict)
    records: list[Any] = field(default_factory=list)
    voice_evidence: Any = None
    external_storage: Any = None
    stores: Any = None
    # What a restored backup may not bring back (``restore_check.RestoreCheck``, DL-190).
    restore: Any = None
    # Cancels the state tracking of the referenced entities; replaced on every refresh.
    unsubscribe_states: Any = None
    # The capabilities Home Assistant has now (``capability_catalog``, DL-237), rebuilt when
    # the entity registry changes; None until it is first built. Only the administrator's
    # Refresh records them; this live view can only narrow what that record makes available.
    capabilities: dict[str, Any] | None = None
    # Home Assistant's own Energy dashboard settings, only ever read (``household_energy``,
    # DL-252); None when they cannot be.
    energy: Any = None
    # Phrases a voice assistant recorded, waiting for Next (``voice_assistant_capture``, DL-267).
    held_phrases: Any = None
    # Who agreed to the voice accuracy test, as (user, Person), until a restart (DL-270).
    accuracy_agreed: set[tuple[str, str]] = field(default_factory=set)
    # Where each allowed tracker was in the last minutes (``room_presence``, DL-280); memory only.
    room_trail: Any = None
    # Who gave their PIN in which Assist conversation (``assist_pin.PinDesk``, DL-287); memory only.
    pin_desk: Any = None
    # Whether the Assist conversation entity was set up, so that it is unloaded too.
    assist: bool = False
    # The same for the speech-to-text entity (DL-293).
    speech: bool = False
    # Volumes waiting to be learned and speakers changed for a moment (``room_volumes``).
    volumes: Any = None
    # Light levels waiting to be learned, and whose change each is (``light_levels``).
    lights: Any = None
    # Places whose speakers are changed for a moment now, by Place (``room_audio``).
    audio: dict[str, Any] = field(default_factory=dict)
    # Whose music follows them from Room to Room (``music_follow``, DL-312); memory only.
    followed: Any = None
    # Each Asset's status, from the readings of its Room (``asset_status``, DL-331).
    asset_watch: Any = None
    # One change to the Merged Places' speaker groups at a time (``speaker_groups``).
    groups_lock: Lock = field(default_factory=Lock)
    # Voices just heard, until the assistant receives their words; seconds, in memory only.
    heard_voices: list[Any] = field(default_factory=list)
    # Conversation agents (DL-243): one change at a time, and why one could not be made.
    agents_lock: Lock = field(default_factory=Lock)
    agent_problems: dict[str, str] = field(default_factory=dict)


# Typed alias for this integration's config entries, per current Home
# Assistant runtime-data typing conventions.
type HTBWConfigEntry = ConfigEntry[HTBWRuntimeData]
