"""Discovery of the Voice Identity branch in HTBW Connected Storage (DL-151, #212).

Placement (DL-151 Decision 7): production Voiceprints and retained enrollment recordings
live in a Voice-Identity-owned branch of the canonical HTBW Connected Storage root, on a
Share-usage network-storage connection. Home Assistant mounts a Share-usage connection
under ``/share/<name>``, which this App sees through its ``map: share`` declaration.

Root selection (identity-contract.md, Contract A, Owner-approved amendment 2026-12-07):
HTBW mirrors one opaque **storage root identifier** into this App's own options - never a
path (I5). The identifier is stored in the governed root marker HTBW writes. The App
attaches only the branch of the root whose marker carries exactly that identifier; every
other HTBW root, stale or unrelated, is never used and never touched.

This module only reads, except for one transient probe file used to verify that several
paths reaching the selected root are the same physical storage. It never creates the
root, the marker or the branch: HTBW provisions the branch just-in-time when the
household enables Voice Identity (DL-151 SS2.3), and removes it on disable (SS2.4).

Discovery fails closed: no selected identifier, no matching root, and distinct matching
roots all leave biometric storage unavailable, rather than choosing one.
"""

from __future__ import annotations

import json
import os
import re
import secrets
from dataclasses import dataclass
from pathlib import Path

from . import const

# Protected identifiers (DL-153): the governed root, its marker, and the branch name.
HTBW_ROOT_NAME = "HTBW"
HTBW_ROOT_MARKER = ".htbw-root.json"
HTBW_ROOT_MARKER_VERSION = 1
VOICE_IDENTITY_BRANCH = "voice_identity"
# The opaque storage root identifier HTBW generates (never a path, never a credential).
ROOT_ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")
_PROBE_PREFIX = ".htbw-ve-equivalence-"


@dataclass(frozen=True)
class BranchDiscovery:
    """Result of one discovery pass: exactly one branch, or the reason there is none."""

    branch: Path | None
    reason_code: str | None
    candidates: int


def valid_root_id(value: object) -> bool:
    return isinstance(value, str) and ROOT_ID_PATTERN.fullmatch(value) is not None


def _marker_root_id(root: Path) -> str | None:
    """The marker's root identifier, or None for an invalid or identifier-less marker."""
    try:
        payload = json.loads((root / HTBW_ROOT_MARKER).read_bytes())
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict) or payload.get("version") != HTBW_ROOT_MARKER_VERSION:
        return None
    root_id = payload.get("root_id")
    return root_id if valid_root_id(root_id) else None


def _same_storage(roots: list[Path]) -> bool | None:
    """Controlled probe: is every path in ``roots`` the same physical storage?

    Writes one uniquely named transient file through the first path, checks that every
    other path sees it with the same content, then removes it. Returns None when the
    probe cannot be written (storage unusable). Matching identifiers alone never prove
    equivalence: a copied marker would carry the same identifier.
    """
    token = secrets.token_hex(16)
    probe = roots[0] / f"{_PROBE_PREFIX}{token}"
    try:
        fd = os.open(probe, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="ascii") as handle:
            handle.write(token)
    except OSError:
        return None
    try:
        for other in roots[1:]:
            try:
                if (other / probe.name).read_text(encoding="ascii") != token:
                    return False
            except OSError:
                return False
        return True
    finally:
        try:
            probe.unlink()
        except OSError:
            pass


def discover_branch(share_dir: Path, root_id: str | None) -> BranchDiscovery:
    """Find the Voice Identity branch of the root whose marker carries ``root_id``.

    Scans one level below ``share_dir`` (the level at which Home Assistant creates
    Share-usage connections), skipping hidden entries. Outcomes:

    - no valid ``root_id`` configured: ``external_storage_not_provisioned`` (Voice
      Identity is not set up, or HTBW has not mirrored its selection yet);
    - no root carries it: ``external_storage_unavailable`` (never another root);
    - several paths carry it: one root only if the controlled probe proves they are the
      same storage, otherwise ``external_storage_ambiguous``;
    - the selected root has no branch (yet): ``external_storage_not_provisioned``.
    """
    if not valid_root_id(root_id):
        return BranchDiscovery(None, const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED, 0)
    try:
        connections = [
            entry
            for entry in share_dir.iterdir()
            if entry.is_dir() and not entry.name.startswith(".")
        ]
    except OSError:
        return BranchDiscovery(None, const.REASON_EXTERNAL_STORAGE_UNAVAILABLE, 0)

    roots: list[Path] = []
    for connection in sorted(connections):
        root = connection / HTBW_ROOT_NAME
        try:
            if root.is_dir() and _marker_root_id(root) == root_id:
                roots.append(root)
        except OSError:
            continue

    if not roots:
        return BranchDiscovery(None, const.REASON_EXTERNAL_STORAGE_UNAVAILABLE, 0)
    if len(roots) > 1:
        same = _same_storage(roots)
        if same is None:
            return BranchDiscovery(None, const.REASON_EXTERNAL_STORAGE_UNAVAILABLE, len(roots))
        if not same:
            return BranchDiscovery(None, const.REASON_EXTERNAL_STORAGE_AMBIGUOUS, len(roots))
    branch = roots[0] / VOICE_IDENTITY_BRANCH
    try:
        if not branch.is_dir():
            return BranchDiscovery(None, const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED, len(roots))
    except OSError:
        return BranchDiscovery(None, const.REASON_EXTERNAL_STORAGE_UNAVAILABLE, len(roots))
    return BranchDiscovery(branch, None, len(roots))
