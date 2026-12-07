"""#212: Voice Identity branch placement, restore governance, and no /data fallback.

All Voiceprints here are synthetic (fake encoder over numpy-generated audio).
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from conftest import (
    OTHER_ROOT_ID,
    ROOT_ID,
    FakeEncoder,
    api_get,
    fake_identity,
    provision_branch,
    synthetic_recordings,
)

from htbw_voice_evidence import const
from htbw_voice_evidence.external_storage import discover_branch
from htbw_voice_evidence.lifecycle import VoiceprintLifecycle
from htbw_voice_evidence.storage import (
    RECORD_FILE,
    BiometricStorageUnavailableError,
    EvidenceStore,
    VoiceprintState,
    person_key,
)

PERSON = "person-0001"
OTHER = "person-0002"


def _files(root: Path) -> list[str]:
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())


# Discovery by the household-selected root identifier (Contract A amendment) ------------
def test_discovery_finds_the_selected_root(share_dir: Path) -> None:
    branch = provision_branch(share_dir)
    result = discover_branch(share_dir, ROOT_ID)
    assert result.branch == branch
    assert result.reason_code is None


@pytest.mark.parametrize(
    "root_id", [None, "", "not-an-id", "/share/household_nas", ROOT_ID.upper()]
)
def test_discovery_without_a_valid_selection_is_not_provisioned(share_dir: Path, root_id) -> None:
    provision_branch(share_dir)
    result = discover_branch(share_dir, root_id)
    assert result.branch is None
    assert result.reason_code == const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED


def test_discovery_without_share_mount_is_unavailable(tmp_path: Path) -> None:
    result = discover_branch(tmp_path / "no-share-mapped", ROOT_ID)
    assert result.branch is None
    assert result.reason_code == const.REASON_EXTERNAL_STORAGE_UNAVAILABLE


def test_selected_root_without_branch_is_not_provisioned(share_dir: Path) -> None:
    # The selected root exists, but Voice Identity has no branch (yet, or any more).
    root = share_dir / "household_nas" / "HTBW"
    root.mkdir(parents=True)
    (root / ".htbw-root.json").write_text(json.dumps({"version": 1, "root_id": ROOT_ID}))
    assert discover_branch(share_dir, ROOT_ID).reason_code == (
        const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED
    )


@pytest.mark.parametrize(
    "marker",
    [
        None,
        "not json",
        json.dumps({"version": 2, "root_id": ROOT_ID}),
        "[]",
        json.dumps({"version": 1}),  # a version-1 marker HTBW has not migrated
    ],
)
def test_selected_root_needs_a_valid_marker_with_its_identifier(share_dir: Path, marker) -> None:
    branch = provision_branch(share_dir)
    marker_path = branch.parent / ".htbw-root.json"
    if marker is None:
        marker_path.unlink()
    else:
        marker_path.write_text(marker)
    result = discover_branch(share_dir, ROOT_ID)
    assert result.branch is None
    assert result.reason_code == const.REASON_EXTERNAL_STORAGE_UNAVAILABLE


def test_selected_root_is_used_among_several_distinct_roots(share_dir: Path) -> None:
    stale = provision_branch(share_dir, "files", root_id=None)  # pre-identifier, stale
    other = provision_branch(share_dir, "other_nas", root_id=OTHER_ROOT_ID)
    (other / "voiceprints").mkdir()
    selected = provision_branch(share_dir, "has_share")
    before = sorted(str(p) for p in share_dir.rglob("*"))
    assert discover_branch(share_dir, ROOT_ID).branch == selected
    assert discover_branch(share_dir, OTHER_ROOT_ID).branch == other
    # Discovery never touched the stale or unrelated roots.
    assert sorted(str(p) for p in share_dir.rglob("*")) == before
    assert stale.is_dir()


def test_selected_root_unavailable_never_substitutes_another(share_dir: Path) -> None:
    provision_branch(share_dir, "files", root_id=None)
    provision_branch(share_dir, "other_nas", root_id=OTHER_ROOT_ID)
    result = discover_branch(share_dir, ROOT_ID)
    assert result.branch is None
    assert result.reason_code == const.REASON_EXTERNAL_STORAGE_UNAVAILABLE


def test_distinct_roots_sharing_an_identifier_fail_closed(share_dir: Path) -> None:
    # e.g. a copied marker: the same identifier on two different storage roots.
    provision_branch(share_dir, "nas_one")
    provision_branch(share_dir, "nas_two")
    result = discover_branch(share_dir, ROOT_ID)
    assert result.branch is None
    assert result.reason_code == const.REASON_EXTERNAL_STORAGE_AMBIGUOUS
    assert result.candidates == 2
    # The equivalence probe leaves nothing behind.
    assert not list(share_dir.rglob(".htbw-ve-equivalence-*"))


def test_two_mounts_of_one_root_are_proven_equivalent(share_dir: Path) -> None:
    branch = provision_branch(share_dir, "nas_a")
    try:
        (share_dir / "nas_b").symlink_to(share_dir / "nas_a", target_is_directory=True)
    except OSError:
        pytest.skip("symlinks unavailable")
    result = discover_branch(share_dir, ROOT_ID)
    assert result.branch == branch
    assert result.candidates == 2
    assert not list((share_dir / "nas_a").rglob(".htbw-ve-equivalence-*"))


def test_unwritable_duplicates_fail_closed(share_dir: Path, monkeypatch) -> None:
    import os as os_module

    provision_branch(share_dir, "nas_one")
    provision_branch(share_dir, "nas_two")

    def refuse(*_args, **_kwargs):
        raise PermissionError("read-only")

    monkeypatch.setattr(os_module, "open", refuse)
    result = discover_branch(share_dir, ROOT_ID)
    assert result.branch is None
    assert result.reason_code == const.REASON_EXTERNAL_STORAGE_UNAVAILABLE


def test_discovery_skips_hidden_entries(share_dir: Path) -> None:
    provision_branch(share_dir, ".snapshot")
    branch = provision_branch(share_dir)
    assert discover_branch(share_dir, ROOT_ID).branch == branch


# Placement and no /data fallback ------------------------------------------------------
async def test_biometric_artifacts_live_only_in_the_branch(runtime_factory, data_dir, branch):
    runtime = await runtime_factory()
    assert runtime.availability() == ("available", None)
    runtime.lifecycle.apply_retention(True)
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())

    key = person_key(PERSON)
    assert (branch / "voiceprints" / key / RECORD_FILE).is_file()
    assert (branch / "recordings" / "retained" / key).is_dir()
    data_files = _files(data_dir)
    assert not any(name.startswith(("voiceprints", "recordings")) for name in data_files)
    # Operational state stays in the App's private /data (DL-151 Decision 7).
    assert "auth/api_secret" in data_files
    assert "state/app_state.json" in data_files
    assert not any(name.startswith(("auth", "models", "state")) for name in _files(branch))


async def test_without_a_branch_nothing_biometric_is_written(runtime_factory, data_dir, branch):
    shutil.rmtree(branch)
    runtime = await runtime_factory()
    assert runtime.availability() == (
        "unavailable",
        const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED,
    )
    with pytest.raises(BiometricStorageUnavailableError):
        runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    assert not any(name.startswith(("voiceprints", "recordings")) for name in _files(data_dir))
    _, body, _ = await api_get(runtime, "/v1/status", runtime.secrets.current())
    assert body["status"] == "unavailable"
    assert body["reason_code"] == const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED
    assert body["storage"] == {"state": "unavailable"}
    assert body["voiceprints"] == []
    _, health, _ = await api_get(runtime, "/v1/health", runtime.secrets.current())
    assert health["checks"]["external_storage"] is False


async def test_ambiguous_branches_leave_the_app_unavailable(runtime_factory, share_dir):
    provision_branch(share_dir, "second_nas")
    runtime = await runtime_factory()
    assert runtime.availability() == ("unavailable", const.REASON_EXTERNAL_STORAGE_AMBIGUOUS)


async def test_branch_provisioned_later_is_attached(runtime_factory, share_dir, branch):
    shutil.rmtree(branch)
    runtime = await runtime_factory()
    assert runtime.availability()[1] == const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED
    provision_branch(share_dir)
    await runtime.refresh_external_storage()
    assert runtime.availability() == ("available", None)


async def test_branch_removed_or_unusable_is_detached(runtime_factory, branch):
    runtime = await runtime_factory()
    assert runtime.availability() == ("available", None)
    shutil.rmtree(branch / "voiceprints")
    await runtime.refresh_external_storage()
    assert runtime.availability() == ("unavailable", const.REASON_EXTERNAL_STORAGE_UNAVAILABLE)
    shutil.rmtree(branch)
    await runtime.refresh_external_storage()
    assert runtime.availability() == (
        "unavailable",
        const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED,
    )
    assert runtime.status_payload()["voiceprints"] == []


async def test_unvalidated_voiceprints_are_never_reported(runtime_factory):
    runtime = await runtime_factory()
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    runtime.voiceprints_validated = False
    assert runtime.availability() == ("unavailable", const.REASON_STARTING)
    assert runtime.status_payload()["voiceprints"] == []


async def test_retention_no_is_applied_to_a_newly_attached_branch(
    runtime_factory, share_dir, branch
):
    runtime = await runtime_factory()
    runtime.lifecycle.apply_retention(True)
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    runtime.lifecycle.apply_retention(False)
    # A restored copy of the branch still holds retained recordings from when policy was YES.
    restored = share_dir / "restored_copy"
    shutil.copytree(branch.parents[1], restored)
    shutil.rmtree(branch.parents[1])
    retained = restored / "HTBW" / "voice_identity" / "recordings" / "retained" / person_key(PERSON)
    retained.mkdir(parents=True)
    (retained / "manifest.json").write_text(json.dumps({"files": []}))
    await runtime.refresh_external_storage()
    assert runtime.availability() == ("available", None)
    assert not retained.exists()


# Legacy Phase 2 /data artifacts -------------------------------------------------------
async def test_legacy_data_voiceprints_are_never_promoted_or_touched(
    runtime_factory, data_dir, tmp_path
):
    legacy_store = EvidenceStore(data_dir, biometric_root=data_dir)
    legacy_store.initialize()
    legacy_store.initialize_biometric()
    VoiceprintLifecycle(legacy_store, FakeEncoder).create_voiceprint(PERSON, synthetic_recordings())
    before = {name: (data_dir / name).read_bytes() for name in _files(data_dir)}

    runtime = await runtime_factory()
    assert runtime.availability() == ("available", None)
    assert runtime.status_payload()["voiceprints"] == []
    assert runtime.store.legacy_artifact_counts() == {"voiceprints": 1, "retained_recordings": 0}
    for name, content in before.items():
        if name.startswith("voiceprints"):
            assert (data_dir / name).read_bytes() == content


# Restore governance (#209, #212) ------------------------------------------------------
async def _enroll_then_stop(runtime_factory, encoder_version: str = "fake-1"):
    runtime = await runtime_factory(
        encoder_factory=lambda _b, _i: FakeEncoder(fake_identity(encoder_version))
    )
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings(1))
    runtime.lifecycle.create_voiceprint(OTHER, synthetic_recordings(2))
    await runtime.stop()
    return runtime


async def test_restored_pre_migration_voiceprint_never_becomes_current(runtime_factory, branch):
    """Acceptance test: an incompatible pre-migration Voiceprint stays non-current."""
    await _enroll_then_stop(runtime_factory, "fake-1")
    record_path = branch / "voiceprints" / person_key(PERSON) / RECORD_FILE
    assert json.loads(record_path.read_text())["state"] == "current"  # as backed up

    runtime = await runtime_factory(
        encoder_factory=lambda _b, _i: FakeEncoder(fake_identity("fake-2"))
    )
    entries = {e["person_id"]: e for e in runtime.status_payload()["voiceprints"]}
    assert entries[PERSON]["voiceprint_state"] == "incompatible"
    assert entries[OTHER]["voiceprint_state"] == "incompatible"
    stored = runtime.store.get_voiceprint(PERSON)
    assert stored.state is VoiceprintState.INCOMPATIBLE
    assert stored.state_reason == "migration_not_authorized"


async def test_restored_record_relabelled_as_current_is_rejected(runtime_factory, branch):
    await _enroll_then_stop(runtime_factory, "fake-1")
    active = fake_identity("fake-2")
    record_path = branch / "voiceprints" / person_key(PERSON) / RECORD_FILE
    record = json.loads(record_path.read_text())
    # A tampered/obsolete record claiming the active compatibility identity.
    record["compatibility_id"] = active.compatibility_id
    record_path.write_text(json.dumps(record))

    runtime = await runtime_factory(encoder_factory=lambda _b, _i: FakeEncoder(active))
    stored = runtime.store.get_voiceprint(PERSON)
    assert stored.state is VoiceprintState.INCOMPATIBLE
    assert stored.state_reason == "encoder_identity_mismatch"
    entries = {e["person_id"]: e for e in runtime.status_payload()["voiceprints"]}
    assert entries[PERSON]["voiceprint_state"] == "incompatible"


async def test_restored_corrupt_artifact_is_marked_incompatible(runtime_factory, branch):
    await _enroll_then_stop(runtime_factory)
    vp_dir = branch / "voiceprints" / person_key(PERSON)
    artifact = vp_dir / json.loads((vp_dir / RECORD_FILE).read_text())["artifact_file"]
    artifact.write_bytes(artifact.read_bytes()[:-8] + b"corrupt!")

    runtime = await runtime_factory()
    stored = runtime.store.get_voiceprint(PERSON)
    assert stored.state is VoiceprintState.INCOMPATIBLE
    assert stored.state_reason == "artifact_integrity_failed"
    entries = {e["person_id"]: e for e in runtime.status_payload()["voiceprints"]}
    assert entries[PERSON]["voiceprint_state"] == "incompatible"
    assert entries[OTHER]["voiceprint_state"] == "current"


async def test_restored_record_under_another_person_is_rejected(runtime_factory, branch):
    await _enroll_then_stop(runtime_factory)
    voiceprints = branch / "voiceprints"
    # Swap the two Persons' record files: each now sits under the wrong person key.
    a = voiceprints / person_key(PERSON) / RECORD_FILE
    b = voiceprints / person_key(OTHER) / RECORD_FILE
    a_bytes, b_bytes = a.read_bytes(), b.read_bytes()
    a.write_bytes(b_bytes)
    b.write_bytes(a_bytes)

    runtime = await runtime_factory()
    assert runtime.status_payload()["voiceprints"] == []
    assert runtime.store.get_voiceprint(PERSON) is None
    # Neither misplaced record nor its artifact was deleted by startup cleanup.
    assert a.read_bytes() == b_bytes
    assert b.read_bytes() == a_bytes
    assert len(list(a.parent.iterdir())) == 2
    assert len(list(b.parent.iterdir())) == 2


def test_validate_voiceprint_reports_shape_and_compatibility(store) -> None:
    encoder = FakeEncoder()
    lifecycle = VoiceprintLifecycle(store, lambda: encoder)
    record = lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    identity = encoder.identity
    kwargs = {
        "compatibility_id": identity.compatibility_id,
        "encoder_family": identity.encoder_family,
        "encoder_version": identity.encoder_version,
        "audio_contract_version": identity.audio_contract_version,
    }
    assert store.validate_voiceprint(record, **kwargs) is None
    assert (
        store.validate_voiceprint(record, **{**kwargs, "compatibility_id": "other"})
        == "compatibility_mismatch"
    )
    vp_dir = store.voiceprints_dir / person_key(PERSON)
    (vp_dir / record.artifact_file).unlink()
    assert store.validate_voiceprint(record, **kwargs) == "artifact_unreadable"


# Root selection at runtime (Contract A amendment, #212 HA-DEV remediation) -------------
def _tree(root: Path) -> list[tuple[str, bytes]]:
    return sorted(
        (str(p.relative_to(root)), p.read_bytes()) for p in root.rglob("*") if p.is_file()
    )


async def test_stale_root_beside_the_selected_one_is_ignored(runtime_factory, share_dir, branch):
    """The HA-DEV case: an earlier selection's root, with App layout, stays untouched."""
    stale = provision_branch(share_dir, "files", root_id=None)
    for sub in ("voiceprints", "recordings/incoming", "recordings/retained"):
        (stale / sub).mkdir(parents=True)
    stale_before = _tree(stale.parents[1])
    runtime = await runtime_factory()
    assert runtime.store.biometric_root == branch
    assert runtime.availability() == ("available", None)
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    assert _tree(stale.parents[1]) == stale_before


async def test_selection_survives_an_app_restart(runtime_factory, share_dir, branch):
    provision_branch(share_dir, "other_nas", root_id=OTHER_ROOT_ID)
    runtime = await runtime_factory()
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    await runtime.stop()
    restarted = await runtime_factory()  # options file persists, as the Supervisor's does
    assert restarted.storage_root_id == ROOT_ID
    assert restarted.store.biometric_root == branch
    assert restarted.store.get_voiceprint(PERSON) is not None


async def test_without_a_mirrored_selection_nothing_is_attached(runtime_factory, data_dir, branch):
    (data_dir / "options.json").unlink()
    runtime = await runtime_factory()
    assert runtime.store.biometric_root is None
    assert runtime.availability() == (
        "unavailable",
        const.REASON_EXTERNAL_STORAGE_NOT_PROVISIONED,
    )


async def test_changed_selection_moves_nothing_and_merges_nothing(
    runtime_factory, share_dir, branch, mock_supervisor
):
    mock, client = mock_supervisor
    other = provision_branch(share_dir, "other_nas", root_id=OTHER_ROOT_ID)
    runtime = await runtime_factory(supervisor=client)
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    first_before = _tree(branch.parents[1])

    mock.options = {"retain_enrollment_recordings": False, "voice_identity_root_id": OTHER_ROOT_ID}
    await runtime.poll_options_once()
    assert runtime.storage_root_id == OTHER_ROOT_ID
    assert runtime.store.biometric_root == other
    _, body, _ = await api_get(runtime, "/v1/status", runtime.secrets.current())
    assert body["storage_selection"] == {"root_id": OTHER_ROOT_ID}
    # The other root's evidence is neither moved nor merged nor touched.
    assert body["voiceprints"] == []
    assert _tree(branch.parents[1]) == first_before


async def test_household_delete_is_restricted_to_the_selected_root(
    runtime_factory, share_dir, branch
):
    other = provision_branch(share_dir, "other_nas", root_id=OTHER_ROOT_ID)
    (other / "voiceprints" / "someone").mkdir(parents=True)
    (other / "voiceprints" / "someone" / "record.json").write_text("{}")
    other_before = _tree(other.parents[1])
    runtime = await runtime_factory()
    runtime.lifecycle.create_voiceprint(PERSON, synthetic_recordings())
    assert runtime.delete_household()["outcome"] == "deleted"
    assert _tree(branch) == []
    assert _tree(other.parents[1]) == other_before


async def test_status_reports_the_applied_selection_never_a_path(runtime_factory, branch):
    runtime = await runtime_factory()
    _, body, _ = await api_get(runtime, "/v1/status", runtime.secrets.current())
    assert body["storage_selection"] == {"root_id": ROOT_ID}
    assert str(branch) not in json.dumps(body)
    assert "share" not in json.dumps(body["storage_selection"])
