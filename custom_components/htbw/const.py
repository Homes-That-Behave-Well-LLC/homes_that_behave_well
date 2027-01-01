"""Constants for the HTBW Core integration.

Implements the accepted vocabulary from
docs/architecture/foundation-room-interaction-roles-specification.md and
DL-87, DL-88, DL-90, DL-91 (Issues #195, #198, #196, #199, all closed).
Nothing in this module introduces new architecture; it restates accepted
terms as Python constants/enums only.
"""

from __future__ import annotations

from enum import StrEnum

DOMAIN = "htbw"

# Config entry data/options keys.
CONF_ROOM_ID = "room_id"
CONF_ASSIGNMENTS = "assignments"

# Configuration hierarchy (WP-13; DEC-03, DL-191; foundation-contract.md "Configuration
# placement"): exactly one household HTBW config entry, without subentries. It holds only
# installation and provider-connection settings and the Store initialization markers.
# Places and Merged Places are records in the htbw.household Store.
HOUSEHOLD_UNIQUE_ID = "htbw_household"
HOUSEHOLD_TITLE = "HTBW"
# The household entry's major version. Version 3 is the Store-backed configuration
# (WP-13). Earlier entries held Room configuration in config subentries; that experimental
# configuration is not migrated (DEC-16, DL-201) and such an entry is refused, never read.
HOUSEHOLD_ENTRY_VERSION = 3
# A Place record: one native Area's BehavesWell configuration, keyed by area_id in
# htbw.household. Its stable recovery identity is PLACE_ID_PREFIX + a generated hex
# identifier, minted by Core and independent of the area_id (DEC-05, P-09 recovery identity).
RECORD_PLACE = "place"
PLACE_ID_PREFIX = "place~"
# A Merged Place record: the DL-159 Merged Room overlay over native Areas (DL-162). Its key,
# which is also its recovery identity, is MERGED_ID_PREFIX + a generated hex identifier;
# "~" never appears in a Home Assistant area_id, so the two cannot meet.
RECORD_MERGED = "merged"
MERGED_ID_PREFIX = "merged~"
CONF_AREA_IDS = "area_ids"
# Household vocabulary (DL-163), kept in Place and Merged Place record data.
CONF_VOCABULARY = "vocabulary"
CONF_FUNCTION_NAMES = "function_names"

# Household/Integration-scoped settings (DL-145 SS2, placed by DL-148).
CONF_RETAIN_ENROLLMENT_RECORDINGS = "retain_enrollment_recordings"
RETENTION_RETAIN = "retain"
RETENTION_DELETE = "delete"

# Household Voice Identity capability enablement (#212; DL-151 SS2.3/SS2.4, placed by
# DL-148 SS8 with the other household/Integration-scoped Voice Identity settings). It
# provisions or removes capability storage only: it is never Person consent (DL-56),
# authorizes nothing for any Person, and does not make enrollment available by itself.
CONF_VOICE_IDENTITY_ENABLED = "voice_identity_enabled"
# The Voice Identity branch beneath the HTBW root (DL-151 Decision 7). The App finds the
# same branch name itself; no storage path crosses the boundary (identity-contract I5).
VOICE_IDENTITY_CAPABILITY_ID = "voice_identity"
# App-not-installed guidance (#212 item 6). During Development/Preview the App is installed
# from this repository, added through the official My Home Assistant redirect. Kept in
# one place so #210's eventual distribution topology can replace it.
VOICE_EVIDENCE_INSTALL_URL = (
    "https://my.home-assistant.io/redirect/supervisor_add_addon_repository/"
    "?repository_url=https%3A%2F%2Fgithub.com%2FHomes-That-Behave-Well-LLC"
    "%2Fhomes_that_behave_well"
)

# Voice Evidence App connection, provisioned by Supervisor Discovery (#162 Choice A).
CONF_VOICE_EVIDENCE = "voice_evidence"
CONF_HOST = "host"
CONF_PORT = "port"
CONF_API_SECRET = "api_secret"
CONF_APP_SLUG = "app_slug"

# Voice Evidence App boundary (identity-contract.md, Contract A).
VOICE_EVIDENCE_CONTRACT_MAJOR = 1
VOICE_EVIDENCE_REQUEST_TIMEOUT_SECONDS = 10
# Creating a Voiceprint encodes ten recordings, which a small computer does slowly.
VOICE_EVIDENCE_ENROLL_TIMEOUT_SECONDS = 180
VOICE_EVIDENCE_REFRESH_INTERVAL_SECONDS = 300
VOICE_EVIDENCE_UNREACHABLE_ISSUE_THRESHOLD = 3


class VoiceEvidenceOutcome(StrEnum):
    """Distinct DL-41 outcomes for the optional Voice Evidence App dependency.

    Each outcome names a different missing or failed dependency; none is an
    identity, trust, or permission failure, and none is ever emulated.
    """

    AVAILABLE = "available"
    # Not discovered: the App is not installed, or has not provisioned HTBW yet.
    NOT_CONFIGURED = "not_configured"
    UNREACHABLE = "unreachable"
    AUTHENTICATION_FAILED = "authentication_failed"
    INCOMPATIBLE = "incompatible"
    # Unavailable for a cause no narrower outcome names (e.g. its private storage).
    APP_UNAVAILABLE = "app_unavailable"
    # Narrower "unavailable" causes, from the App's Contract A reason_code (#209, #212).
    NOT_READY = "not_ready"
    MODEL_UNAVAILABLE = "model_unavailable"
    ENCODER_UNAVAILABLE = "encoder_unavailable"
    EXTERNAL_STORAGE_UNAVAILABLE = "external_storage_unavailable"


# The Voice Evidence App's Contract A reason codes -> DL-41 outcome.
# An unknown reason stays APP_UNAVAILABLE: never guessed into a narrower cause.
VOICE_EVIDENCE_REASON_OUTCOMES: dict[str, VoiceEvidenceOutcome] = {
    "starting": VoiceEvidenceOutcome.NOT_READY,
    "model_missing": VoiceEvidenceOutcome.MODEL_UNAVAILABLE,
    "model_downloading": VoiceEvidenceOutcome.MODEL_UNAVAILABLE,
    "model_download_failed": VoiceEvidenceOutcome.MODEL_UNAVAILABLE,
    "model_digest_mismatch": VoiceEvidenceOutcome.MODEL_UNAVAILABLE,
    "encoder_load_failed": VoiceEvidenceOutcome.ENCODER_UNAVAILABLE,
    "external_storage_not_provisioned": VoiceEvidenceOutcome.EXTERNAL_STORAGE_UNAVAILABLE,
    "external_storage_ambiguous": VoiceEvidenceOutcome.EXTERNAL_STORAGE_UNAVAILABLE,
    "external_storage_unavailable": VoiceEvidenceOutcome.EXTERNAL_STORAGE_UNAVAILABLE,
}

# Outcomes that can clear on their own (a restart, a first model download): raised
# through Repairs only after they persist, never on one observation (DL-41).
VOICE_EVIDENCE_TRANSIENT_OUTCOMES = frozenset(
    {
        VoiceEvidenceOutcome.UNREACHABLE,
        VoiceEvidenceOutcome.NOT_READY,
        VoiceEvidenceOutcome.MODEL_UNAVAILABLE,
    }
)


class InteractionFunction(StrEnum):
    """The accepted Interaction Function Assignment roles (DL-88, DL-90; ``music``, DL-314).

    Exactly these five values are accepted. Do not add aliases such as
    "speaker", "microphone", "display", or "remote_control" -- the
    canonical vocabulary is restated here, not reinterpreted.
    """

    VOICE_INPUT = "voice_input"
    SPOKEN_RESPONSE_OUTPUT = "spoken_response_output"
    MUSIC = "music"
    INTERFACE = "interface"
    PHYSICAL_REMOTE = "physical_remote"


class ReferenceType(StrEnum):
    """Native Home Assistant reference types (DL-87 rank 1, spec SS4.1/SS18.1).

    A RoomInteractionFunctionAssignment's participating_capability_reference
    is always one of these two native identifier kinds -- never a display
    name, IP address, hostname, or vendor-specific identifier.
    """

    ENTITY_ID = "entity_id"
    DEVICE_ID = "device_id"


class ParticipationState(StrEnum):
    """Room Configuration's existing three-state participation model.

    Restated unchanged from room-configuration.md / room-configuration-contract.md;
    this integration does not invent a fourth state.
    """

    PARTICIPATING = "participating"
    NOT_SELECTED = "not_selected"
    DELIBERATELY_EXCLUDED = "deliberately_excluded"


class AssignmentResolution(StrEnum):
    """Existence-only outcome for a participating record (spec SS7/SS8).
    RESOLVED: a record exists and its stored native reference still exists
        in the relevant Home Assistant registry. This is an existence
        check only -- it never asserts current runtime availability
        (on/off, reachable, powered); that remains a separate, later
        runtime concern outside Foundation's Truth boundary.
    MISSING: a record exists but its stored native reference no longer
        resolves in the registry -- a standing, Repairs-eligible defect.
    """

    RESOLVED = "resolved"
    MISSING = "missing"


# Prefix also identifies legacy per-function issues for reconciliation.
ISSUE_ID_PREFIX = "missing_reference_{entry_id}_"
ISSUE_VOICE_EVIDENCE_PREFIX = "voice_evidence_"

# External Storage Foundation (Issue #211, DL-151). Household/Integration-scoped
# (DL-148): the household supplies only the already-Home-Assistant-managed
# Share-usage path HTBW should use beneath, never NAS credentials.
CONF_EXTERNAL_STORAGE_PATH = "external_storage_path"
EXTERNAL_STORAGE_ROOT_NAME = "HTBW"
EXTERNAL_STORAGE_ROOT_MARKER = ".htbw-root.json"
# The opaque storage root identifier in the marker (Contract A amendment, #212): unique to
# the root, generated once when the root is established (or first migrated), never a path
# and never a credential. 32 lowercase hexadecimal characters.
EXTERNAL_STORAGE_ROOT_ID_KEY = "root_id"
EXTERNAL_STORAGE_ROOT_MARKER_VERSION = 1
EXTERNAL_STORAGE_HEALTH_PROBE_PREFIX = ".htbw-health-"
EXTERNAL_STORAGE_REFRESH_INTERVAL_SECONDS = 300
ISSUE_EXTERNAL_STORAGE_PREFIX = "external_storage_"
# A transient health check is reported only after it persists, exactly as
# Voice Evidence's own unreachable threshold (DL-41; never nag on one miss).
EXTERNAL_STORAGE_UNAVAILABLE_ISSUE_THRESHOLD = 3
# path_not_allowed is different: it is the expected, primary first-run state
# for a brand-new Share selection (Issue #211 remediation, Owner Decision
# 2026-11-09), not a flaky/transient condition -- the household is actively
# waiting for guidance right after saving their selection, so it is reported
# immediately rather than waiting out the standard 3-miss threshold.
EXTERNAL_STORAGE_AUTHORIZATION_ISSUE_THRESHOLD = 1
# The guided-authorization Repair's "learn more" link. Points at the
# household-facing walkthrough, never shown to the household as a raw path
# to re-type -- the exact selected path is interpolated into the issue text.
EXTERNAL_STORAGE_AUTHORIZATION_LEARN_MORE_URL = (
    "https://github.com/Homes-That-Behave-Well-LLC/homes_that_behave_well/blob/main/"
    "docs/user-guide/htbw-in-home-assistant.md#authorizing-external-storage-for-htbw"
)
# Home Assistant's own fixed, well-known Supervisor share folder -- always at
# this path inside Core's container on a Supervisor-backed install (HAOS,
# Supervised), never household-configurable. Every Share-usage network
# storage mount Home Assistant creates appears as a plain subdirectory here;
# listing them needs no Supervisor API access or special role (that API is
# documented as reachable only by Core's own hassio integration and Apps,
# https://contributors.home-assistant.io/apps/supervisor-api/, retrieved
# 2026-11-09), only an ordinary directory listing.
HOME_ASSISTANT_SHARE_ROOT = "/share"


class ExternalStorageOutcome(StrEnum):
    """Distinct DL-41 outcomes for the optional External Storage capability.

    Each outcome names a different missing or failed condition; none is an
    identity, trust, or permission failure, and none is ever emulated by a
    silent fallback to Home Assistant config storage, App `/data`, or another
    unmanaged location (DL-151 SS2.8).
    """

    AVAILABLE = "available"
    NOT_CONFIGURED = "not_configured"
    PATH_NOT_ALLOWED = "path_not_allowed"
    MEDIA_PATH_NOT_SUPPORTED = "media_path_not_supported"
    UNAVAILABLE = "unavailable"
    READ_ONLY = "read_only"
    WRITE_FAILED = "write_failed"
    INVALID_ROOT = "invalid_root"


# Single source of truth for "this is a standing, administrator-correctable
# failure" (consecutive-failure counting in ExternalStorageManager._set and
# Repairs issue eligibility in repairs_support.py both read this same set, so
# a new outcome added to one can never silently drift from the other).
EXTERNAL_STORAGE_FAILURE_OUTCOMES = frozenset(
    {
        ExternalStorageOutcome.PATH_NOT_ALLOWED,
        ExternalStorageOutcome.MEDIA_PATH_NOT_SUPPORTED,
        ExternalStorageOutcome.UNAVAILABLE,
        ExternalStorageOutcome.READ_ONLY,
        ExternalStorageOutcome.WRITE_FAILED,
        ExternalStorageOutcome.INVALID_ROOT,
    }
)

# Store persistence layer (WP-13A, DEC-03, DL-191; foundation-contract.md "Configuration
# persistence and consistency"). Each Store has one initialization marker in the household
# entry's data: the store key and the schema version it was created with. The marker is
# what tells a first run from a lost Store, because Home Assistant's Store helper returns
# None for both a missing and a corrupt file.
CONF_STORE_MARKERS = "store_markers"
# The secret that authenticates the revocation reference (DL-190). Created with the first
# setup, restored with the entry, never shown.
CONF_RESTORE_KEY = "restore_key"
STORE_HOUSEHOLD = f"{DOMAIN}.household"
STORE_TRUST = f"{DOMAIN}.trust"
# Operational records (FR-05; DL-238): the minimum built so far is Room Posture current state.
STORE_TRUTH = f"{DOMAIN}.truth"
# Repeated unreadable loads before a Repairs issue is raised (C6).
STORE_UNREADABLE_ISSUE_THRESHOLD = 3


class StoreCondition(StrEnum):
    """The outcome of loading or writing one Store (C1 to C9)."""

    NOT_LOADED = "not_loaded"
    NEW = "new"  # C1: no marker and nothing stored; initialized on this setup
    READY = "ready"
    LOST = "lost"  # C2 to C5: a marker is set but the Store loads as nothing
    UNREADABLE = "unreadable"  # C6: a read error that is not corruption
    NEWER_VERSION = "newer_version"  # C7
    MIGRATION_FAILED = "migration_failed"  # C8
    INVALID = "invalid"  # stored, but not in this Store's shape; never overwritten
    # No marker, but the Store holds content: left by an earlier installation of the
    # Integration. Never adopted (reinstall never re-applies configuration or trust, RM-1,
    # RM-4) and never deleted without the household's explicit choice.
    RESIDUAL = "residual"
    WRITE_BLOCKED = "write_blocked"  # C9: a write failed or did not read back


# Deployment traceability (WP-13, #232): written beside the installed integration by
# scripts/deploy-to-ha.ps1 only after a verified deployment, never committed. The
# manifest version identifies the release; the source commit identifies the source.
DEPLOYMENT_RECORD_FILE = "deployment.json"
DEPLOYMENT_RECORD_KEYS = ("version", "source_commit", "deployed_at")
