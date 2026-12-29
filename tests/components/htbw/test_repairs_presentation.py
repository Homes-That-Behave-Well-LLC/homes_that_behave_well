"""WP-13 IC-2 remediation (#232), Defect A: every Place recovery dialog explains itself.

Home Assistant's repair dialog falls back to a generic title, the raw option key, an empty
field label and error, and a generic Submit when a translation is missing, which is what
the household must never see. These checks keep every string the fix flows can show
present, specific and consistent with what the flows provide. Synthetic data only.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from custom_components.htbw.vocabulary import CATALOG

INTEGRATION = Path(__file__).parents[3] / "custom_components" / "htbw"
STRINGS: dict[str, Any] = json.loads((INTEGRATION / "strings.json").read_text(encoding="utf-8"))
AREA_CASES = ("place_area_missing", "merged_place_area_missing")
# What recovery.placeholders() and the reattach step provide.
PLACEHOLDERS = {"name", "areas", "missing", "vocabulary", "resources", "interaction", "names"}
REATTACH_ERRORS = (
    "unknown_area",
    "already_configured",
    "already_merged",
    "no_floor",
    "floor_mismatch",
    "already_resolved",
    "not_saved",
)
REMOVE_DESCRIPTION = (
    "BehavesWell has preserved configuration for a Place whose Home Assistant Area is no "
    "longer available. Removing it permanently discards the saved BehavesWell configuration, "
    "including vocabulary and Room Interaction assignments. This action cannot be undone. "
    "This action does not delete Home Assistant Areas, devices, or their native assignments."
)
CHECKBOX = "I understand that this saved BehavesWell configuration will be permanently removed."


def _fields(text: str) -> set[str]:
    return set(re.findall(r"{(\w+)}", text))


def test_every_capability_has_a_name_in_repairs() -> None:
    """The restore list names capabilities as the panel does (DL-254)."""
    names = STRINGS["selector"]["capability"]["options"]
    assert set(names) == set(CATALOG)
    panel = (INTEGRATION / "frontend" / "strings.js").read_text("utf-8")
    assert all(f'    {key}: "{name}",' in panel for key, name in names.items())


def test_translations_match_strings() -> None:
    assert json.loads((INTEGRATION / "translations" / "en.json").read_text("utf-8")) == STRINGS


@pytest.mark.parametrize("key", AREA_CASES)
def test_the_area_repair_names_the_place_and_says_what_happened(key: str) -> None:
    issue = STRINGS["issues"][key]
    init = issue["fix_flow"]["step"]["init"]
    assert issue["title"] == init["title"] == "{name} needs attention"
    text = init["description"]
    for phrase in (
        "**{name}**",
        "was removed from Home Assistant",
        "**What is preserved:**",
        "Room Interaction assignments",
        "if you recreate the original Home Assistant Area and its identity is restored",
        "never the name",
        "device-to-Area assignments",
        "does not restore them",
    ):
        assert phrase in text, phrase
    assert init["menu_options"]["remove"] == "Remove Permanently"
    assert "{name}" in init["menu_options"]["reattach"]
    assert set(init["menu_option_descriptions"]) == {"reattach", "remove"}


@pytest.mark.parametrize("key", AREA_CASES)
def test_reattach_labels_the_selector_the_button_and_every_refusal(key: str) -> None:
    flow = STRINGS["issues"][key]["fix_flow"]
    step = flow["step"]["reattach"]
    assert "{name}" in step["title"] and "{name}" in step["description"]
    assert step["data"]["area_id"] == "Replacement Area"
    assert step["data_description"]["area_id"]
    assert step["submit"]
    for code in REATTACH_ERRORS:
        assert "nothing was changed" in flow["error"][code].lower(), code
    for code in ("already_configured", "already_merged", "no_floor", "floor_mismatch"):
        assert "{chosen}" in flow["error"][code], code


def test_the_merged_place_explains_the_member_and_the_same_floor_rule() -> None:
    flow = STRINGS["issues"]["merged_place_area_missing"]["fix_flow"]
    assert "{missing}" in flow["step"]["init"]["description"]
    assert "{missing}" in flow["step"]["reattach"]["description"]
    assert "**Same-Floor rule:**" in flow["step"]["reattach"]["description"]
    assert "same Floor" in flow["error"]["floor_mismatch"]
    assert "same Floor" in flow["error"]["no_floor"]


@pytest.mark.parametrize("key", AREA_CASES)
def test_remove_permanently_warns_with_the_required_wording(key: str) -> None:
    step = STRINGS["issues"][key]["fix_flow"]["step"]["remove"]
    assert step["title"] == "Remove saved configuration for {name}?"
    assert step["description"].startswith(REMOVE_DESCRIPTION)
    assert step["data"]["confirm"] == CHECKBOX
    assert step["submit"] == "Remove Permanently"


@pytest.mark.parametrize("key", AREA_CASES)
def test_only_provided_placeholders_are_used(key: str) -> None:
    flow = STRINGS["issues"][key]["fix_flow"]
    texts = [STRINGS["issues"][key]["title"]]
    for step_id, step in flow["step"].items():
        for value in (step.get("title", ""), step.get("description", "")):
            texts.append(value)
        texts.extend(step.get("menu_options", {}).values())
        texts.extend(step.get("menu_option_descriptions", {}).values())
        assert not any(_fields(v) for v in step.get("data", {}).values()), step_id
        assert not _fields(step.get("submit", "")), step_id
    texts.extend(flow["abort"].values())
    for text in texts:
        assert _fields(text) <= PLACEHOLDERS, text
    for text in flow["error"].values():
        assert _fields(text) <= PLACEHOLDERS | {"chosen"}, text


@pytest.mark.parametrize("key", ("place_deleted", "merged_place_deleted"))
def test_record_recovery_buttons_are_labelled(key: str) -> None:
    steps = STRINGS["issues"][key]["fix_flow"]["step"]
    assert steps["restore"]["submit"] == "Restore"
    assert steps["remove"]["submit"] == "Remove Permanently"


def test_every_informational_repair_says_how_recovery_is_established() -> None:
    """BW-REQ-2349 (DL-240): a Repairs issue explains what is wrong, why, what is affected, what
    restores it and how recovery is established. Every issue without a fix flow ends by saying
    when it clears, and only once the recovery has been confirmed; a fix flow explains itself in
    its own steps (checked above)."""
    issues = STRINGS["issues"]
    informational = {k: v["description"] for k, v in issues.items() if "description" in v}
    assert informational, "no informational issues found"
    # Guided authorization finishes with a restart; it says what happens then instead.
    unclear = [
        key
        for key, text in informational.items()
        if "clears by itself once" not in text and key != "external_storage_path_not_allowed"
    ]
    assert unclear == []
    storage_notice = informational["external_storage_path_not_allowed"]
    assert "recognizes your storage automatically" in storage_notice
