"""Home Assistant App packaging: config.yaml, translations, repository manifest."""

from __future__ import annotations

import struct
from pathlib import Path

import pytest
import yaml

from htbw_voice_evidence.const import APP_VERSION, DEFAULT_PORT, DISCOVERY_SERVICE

APP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = APP_DIR.parents[1]


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_config_yaml_follows_owner_decisions() -> None:
    config = load(APP_DIR / "config.yaml")
    assert config["slug"] == "htbw_voice_evidence"
    assert config["name"] == "BehavesWell Voice Evidence"
    assert config["version"] == APP_VERSION == "0.5.1"
    assert set(config["arch"]) == {"amd64", "aarch64"}
    assert config["discovery"] == [DISCOVERY_SERVICE]
    assert config["stdin"] is True
    assert config["init"] is False
    assert config["options"] == {"retain_enrollment_recordings": False}
    assert config["schema"] == {
        "retain_enrollment_recordings": "bool",
        "voice_identity_root_id": "match(^[0-9a-f]{32}$)?",
    }
    assert config["watchdog"] == f"tcp://[HOST]:[PORT:{DEFAULT_PORT}]"
    # #212: the Voice Identity branch is reached through the documented `share` folder
    # mapping (read-only by default, so writable explicitly); nothing else is mapped.
    assert config["map"] == [{"type": "share", "read_only": False}]
    # #209/#212: the public, re-downloadable model cache is excluded from App backups.
    # The bearer secret's existing treatment is deliberately unchanged.
    assert config["backup_exclude"] == ["models/*"]
    for forbidden in (
        "ports",
        "homeassistant_api",
        "hassio_api",
        "hassio_role",
        "auth_api",
        "host_network",
        "privileged",
        "full_access",
        "docker_api",
        "ingress",
        "backup",
        "backup_pre",
        "backup_post",
    ):
        assert forbidden not in config


@pytest.mark.parametrize("name", ["icon.png", "dark_icon.png"])
def test_app_icon_is_a_square_png_home_assistant_can_show(name: str) -> None:
    # Supervisor finds icon.png by name; 128 x 128 is the recommended size (#228).
    data = (APP_DIR / name).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", data[16:24]) == (128, 128)


def test_translation_states_htbw_management() -> None:
    translation = load(APP_DIR / "translations" / "en.yaml")
    description = translation["configuration"]["retain_enrollment_recordings"]["description"]
    assert (
        "Managed by HTBW — set in HTBW Household configuration; changes here are overwritten."
        in " ".join(description.split())
    )


def test_repository_manifest() -> None:
    manifest = load(REPO_ROOT / "repository.yaml")
    assert manifest["name"]


def test_dockerfile_uses_pinned_debian_base() -> None:
    dockerfile = (APP_DIR / "Dockerfile").read_text(encoding="utf-8")
    from_lines = [line for line in dockerfile.splitlines() if line.startswith("FROM ")]
    assert from_lines == ["FROM ghcr.io/home-assistant/base-debian:trixie-2026.11.0"]
    assert "python3 python3-venv" in dockerfile


def test_no_model_binary_in_app_tree() -> None:
    assert not list(APP_DIR.rglob("*.onnx"))
