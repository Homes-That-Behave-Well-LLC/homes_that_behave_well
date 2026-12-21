"""Deployment traceability: version identifies the release, commit identifies the source.

WP-13 (#232), Owner direction: every runtime release deployed to HA-DEV has a
distinct, visible integration version (``manifest.json`` is the one authoritative
source), and the deployment record written by ``scripts/deploy-to-ha.ps1`` after a
verified deployment names the exact source commit. Verifies the record format the
script writes is the one diagnostics reads, and that diagnostics never guess a
source that was not recorded.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from homeassistant.core import HomeAssistant

from custom_components.htbw import diagnostics
from custom_components.htbw.const import DEPLOYMENT_RECORD_FILE, DEPLOYMENT_RECORD_KEYS

ROOT = Path(__file__).parents[3]
INTEGRATION = ROOT / "custom_components" / "htbw"
DEPLOY_SCRIPT = ROOT / "scripts" / "deploy-to-ha.ps1"
COMMIT = "0123456789abcdef0123456789abcdef01234567"


def _manifest_version() -> str:
    version: str = json.loads((INTEGRATION / "manifest.json").read_text(encoding="utf-8"))[
        "version"
    ]
    return version


def test_manifest_is_the_single_version_source() -> None:
    """MAJOR.MINOR.PATCH, and no second copy of it in the integration's code."""
    version = _manifest_version()
    assert re.fullmatch(r"\d+\.\d+\.\d+", version)
    for source in INTEGRATION.glob("*.py"):
        assert version not in source.read_text(encoding="utf-8"), source.name


def test_no_deployment_record_is_ever_committed() -> None:
    assert not (INTEGRATION / DEPLOYMENT_RECORD_FILE).exists()


def test_deploy_script_writes_the_record_diagnostics_read() -> None:
    script = DEPLOY_SCRIPT.read_text(encoding="utf-8")
    assert f'$RecordName = "{DEPLOYMENT_RECORD_FILE}"' in script
    for key in DEPLOYMENT_RECORD_KEYS:
        assert re.search(rf"^\s+{key}\s+=", script, re.MULTILINE), key
    # The version comes from the manifest being deployed, the commit from -Commit,
    # and a version already deployed from another commit is refused.
    assert "$Version = [string]$sourceManifest.version" in script
    assert "source_commit = $Commit" in script
    assert "Increment the manifest version." in script
    # Written only after the installed files and manifest version are verified.
    assert script.index("WriteAllText($RecordPath") > script.index("Installed manifest reports")


async def test_diagnostics_report_the_recorded_source(
    hass: HomeAssistant, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    record = tmp_path / DEPLOYMENT_RECORD_FILE
    record.write_text(
        json.dumps(
            {
                "version": _manifest_version(),
                "source_commit": COMMIT,
                "deployed_at": "2026-12-21T00:00:00Z",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(diagnostics, "DEPLOYMENT_RECORD_PATH", record)
    assert await diagnostics.async_deployment_diagnostics(hass) == {
        "recorded": True,
        "installed_version": _manifest_version(),
        "recorded_version": _manifest_version(),
        "source_commit": COMMIT,
        "deployed_at": "2026-12-21T00:00:00Z",
        "version_matches": True,
    }


async def test_diagnostics_flag_a_record_for_another_version(
    hass: HomeAssistant, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    record = tmp_path / DEPLOYMENT_RECORD_FILE
    record.write_text(
        json.dumps({"version": "0.0.1", "source_commit": COMMIT, "deployed_at": "x"}),
        encoding="utf-8",
    )
    monkeypatch.setattr(diagnostics, "DEPLOYMENT_RECORD_PATH", record)
    result = await diagnostics.async_deployment_diagnostics(hass)
    assert result["recorded"] is True
    assert result["version_matches"] is False


@pytest.mark.parametrize(
    "content",
    [
        None,
        "not json",
        json.dumps({"version": "1.0.0"}),
        json.dumps({"version": "1.0.0", "source_commit": "main", "deployed_at": "x"}),
    ],
    ids=["absent", "unreadable", "incomplete", "not_a_commit"],
)
async def test_diagnostics_never_guess_an_unrecorded_source(
    hass: HomeAssistant,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    content: str | None,
) -> None:
    record = tmp_path / DEPLOYMENT_RECORD_FILE
    if content is not None:
        record.write_text(content, encoding="utf-8")
    monkeypatch.setattr(diagnostics, "DEPLOYMENT_RECORD_PATH", record)
    assert await diagnostics.async_deployment_diagnostics(hass) == {
        "recorded": False,
        "installed_version": _manifest_version(),
    }
