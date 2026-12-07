"""Discovery of the Voice Identity branch in HTBW Connected Storage (DL-151, #212).

Placement (DL-151 Decision 7): production Voiceprints and retained enrollment recordings
live in a Voice-Identity-owned branch of the canonical HTBW Connected Storage root, on a
Share-usage network-storage connection. Home Assistant mounts a Share-usage connection
under ``/share/<name>``, which this App sees through its ``map: share`` declaration.

The branch is located here, inside the App's own container, from the governed root marker
HTBW writes. No storage path ever crosses the App/Integration boundary
(identity-contract.md, I5), and no configuration channel carries one.

This module only reads. It never creates the root, the marker or the branch: HTBW
provisions the branch just-in-time when the household enables Voice Identity
(DL-151 SS2.3), and removes it on disable (SS2.4).

Discovery fails closed: zero candidates and several candidates both leave biometric
storage unavailable, rather than choosing one.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from . import const

# Protected identifiers (DL-153): the governed root, its marker, and the branch name.
HTBW_ROOT_NAME = "HTBW"
HTBW_ROOT_MARKER = ".htbw-root.json"
HTBW_ROOT_MARKER_VERSION = 1
VOICE_IDENTITY_BRANCH = "voice_identity"


@dataclass(frozen=True)
class BranchDiscovery:
    """Result of one discovery pass: exactly one branch, or the reason there is none."""

    branch: Path | None
    reason_code: str | None
    candidates: int


def _valid_marker(root: Path) -> bool:
    try:
        payload = json.loads((root / HTBW_ROOT_MARKER).read_bytes())
    except (OSError, ValueError):
        return False
    return isinstance(payload, dict) and payload.get("version") == HTBW_ROOT_MARKER_VERSION


def discover_branch(share_dir: Path) -> BranchDiscovery:
    """Find ``<share_dir>/<connection>/HTBW/voice_identity`` beneath a valid root marker.

    Scans one level below ``share_dir`` (the level at which Home Assistant creates
    Share-usage connections), skipping hidden entries. Bounded and read-only.
    """
    try:
        connections = [
            entry
            for entry in share_dir.iterdir()
            if entry.is_dir() and not entry.name.startswith(".")
        ]
    except OSError:
        return BranchDiscovery(None, const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED, 0)

    branches: list[Path] = []
    for connection in sorted(connections):
        root = connection / HTBW_ROOT_NAME
        branch = root / VOICE_IDENTITY_BRANCH
        try:
            if branch.is_dir() and _valid_marker(root):
                branches.append(branch)
        except OSError:
            continue

    if not branches:
        return BranchDiscovery(None, const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED, 0)
    if len(branches) > 1:
        return BranchDiscovery(None, const.REASON_EXTERNAL_STORAGE_AMBIGUOUS, len(branches))
    return BranchDiscovery(branches[0], None, 1)
