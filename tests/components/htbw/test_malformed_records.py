"""Stored records that must be refused, never guessed at (fail closed; DL-203, DL-231, DL-233).

Each case starts from a record that reads correctly and changes one thing, so the refusal is
caused by that change alone. Pure: no Home Assistant is needed. Synthetic data only.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

import pytest

from custom_components.htbw.delegated_access import (
    CONSENT_OPERATIONS,
    SECTION_GRANTS,
    GrantError,
    apply_operations,
    apply_relationship_ended,
    grants,
)
from custom_components.htbw.household_roles import (
    SECTION_ROLES,
    RoleError,
    apply_role_changes,
    role_registry,
)
from custom_components.htbw.person_setup import (
    NO_SETUP,
    SECTION_PEOPLE,
    SECTION_RELATIONSHIPS,
    PersonSetupError,
    apply_assignment,
    apply_revocation,
    apply_setup,
    people_setup,
    read_setup,
    relationships,
)
from custom_components.htbw.room_postures import (
    POSTURE_ID_PREFIX,
    SECTION_POSTURES,
    SEEDED_POSTURES,
    PostureError,
    apply_posture_changes,
    posture_registry,
)
from custom_components.htbw.storage import records_from_content, stored_settings

AT = "2026-01-01T00:00:00+00:00"
ACTOR = "synthetic-admin"
BY = {"at": AT, "actor": ACTOR}
ALEX, SAM = "synthetic_alex", "synthetic_sam"
ROLE = "role~synthetic"
POSTURE = f"{POSTURE_ID_PREFIX}synthetic"

Change = Callable[[dict[str, Any]], Any]


def _set(**values: Any) -> Change:
    return lambda record: record.update(values)


# Roles and Room Postures ------------------------------------------------------------------
def _named(section: str, key: str) -> dict[str, Any]:
    record = {"name": "Resident", "status": "active", "created": BY, "changed": None}
    return {section: {key: {**record, "retired": None}}}


@pytest.mark.parametrize(
    "change",
    [
        _set(name=None),
        _set(name="   "),
        _set(status="unknown"),
        _set(status=[]),
        _set(status="retired"),
        _set(retired=BY),
        _set(created={"at": AT}),
        _set(changed={"at": AT, "actor": ""}),
    ],
)
@pytest.mark.parametrize(
    ("section", "key", "read"),
    [(SECTION_ROLES, ROLE, role_registry), (SECTION_POSTURES, POSTURE, posture_registry)],
)
def test_a_malformed_role_or_posture_is_refused(
    section: str, key: str, read: Callable[[dict[str, Any]], dict[str, Any]], change: Change
) -> None:
    """DL-235, DL-236: a vocabulary entry that cannot be read refuses the whole vocabulary."""
    content = _named(section, key)
    assert key in read(content)
    change(content[section][key])
    with pytest.raises(ValueError, match="alformed|needs a name"):
        read(content)


@pytest.mark.parametrize(
    ("section", "key", "read"),
    [(SECTION_ROLES, ROLE, role_registry), (SECTION_POSTURES, POSTURE, posture_registry)],
)
def test_a_vocabulary_that_is_not_one_is_refused(
    section: str, key: str, read: Callable[[dict[str, Any]], dict[str, Any]]
) -> None:
    """DL-235, DL-236: a list, an unknown identifier, or a name in use twice."""
    with pytest.raises(ValueError, match="must be a mapping"):
        read({section: []})
    record = _named(section, key)[section][key]
    with pytest.raises(ValueError, match="identifier"):
        read({section: {"unknown": record}})
    with pytest.raises(ValueError, match="share a name"):
        read({section: {key: record, f"{key}_2": {**record, "name": "RESIDENT"}}})


def test_a_role_whose_caretaker_choice_is_not_yes_or_no_is_refused() -> None:
    """DL-237: caretaker eligibility is never inferred from another value."""
    content = _named(SECTION_ROLES, ROLE)
    content[SECTION_ROLES][ROLE]["caretaker_eligible"] = "yes"
    with pytest.raises(ValueError, match="eligibility"):
        role_registry(content)


@pytest.mark.parametrize(
    "changes",
    [
        {"retires": ["role~missing"]},
        {"renames": {"role~missing": "Other"}},
        {"renames": {ROLE: "  "}},
        {"renames": {ROLE: "Other"}, "retires": [ROLE]},
        {"eligibility": {ROLE: "yes"}},
        {"eligibility": {"role~missing": True}},
    ],
)
def test_a_role_change_that_cannot_be_made_is_refused(changes: dict[str, Any]) -> None:
    """DL-235, DL-237: an unknown or retiring role, an empty name, or an unclear choice."""
    asked = {"adds": {}, "renames": {}, "retires": [], "assigned": [], **changes}
    with pytest.raises(RoleError):
        apply_role_changes(_named(SECTION_ROLES, ROLE), actor=ACTOR, at=AT, **asked)


@pytest.mark.parametrize(
    "changes",
    [
        {"retires": [f"{POSTURE_ID_PREFIX}missing"]},
        {"renames": {f"{POSTURE_ID_PREFIX}missing": "Other"}},
        {"renames": {SEEDED_POSTURES[0]: ""}},
    ],
)
def test_a_posture_change_that_cannot_be_made_is_refused(changes: dict[str, Any]) -> None:
    """DL-236: an unknown posture or an empty name."""
    asked = {"adds": {}, "renames": {}, "retires": [], "in_use": [], **changes}
    with pytest.raises(PostureError):
        apply_posture_changes({}, actor=ACTOR, at=AT, **asked)


# Person Setup and caretakers --------------------------------------------------------------
def _cared_for() -> dict[str, Any]:
    """Alex, with the Household role, is Sam's caretaker."""
    content: dict[str, Any] = {}
    apply_setup(
        content, person_id=ALEX, changes={"household_role": "household"}, actor=ACTOR, at=AT
    )
    apply_assignment(
        content, subject_id=SAM, caretaker_id=ALEX, scopes=["voice_identity"], actor=ACTOR, at=AT
    )
    return content


@pytest.mark.parametrize(
    "change",
    [
        _set(type="friend_of"),
        _set(subject={"kind": "person"}),
        _set(subject={"kind": "robot", "id": SAM}),
        _set(subject={"kind": "person", "id": ""}),
        _set(caretaker=SAM),
        _set(caretaker_role=None),
        _set(scopes=[]),
        _set(scopes=["everything"]),
        _set(status="unknown"),
        _set(assigned={"at": AT}),
        _set(revoked={**BY, "basis": "revoked"}),
        _set(status="revoked", revoked=None),
        _set(status="revoked", revoked={**BY, "basis": "unknown"}),
        _set(subject={"kind": "animal", "id": "synthetic_pet"}),
    ],
)
def test_a_malformed_caretaker_relationship_is_refused(change: Change) -> None:
    """DL-231: a relationship that cannot be read never gives anyone standing."""
    content = _cared_for()
    (key,) = content[SECTION_RELATIONSHIPS]
    assert relationships(content)[0].caretaker_id == ALEX
    change(content[SECTION_RELATIONSHIPS][key])
    with pytest.raises(ValueError):  # noqa: PT011 - any refusal; the enum raises its own text
        relationships(content)


def test_relationships_that_are_not_a_set_of_them_are_refused() -> None:
    """DL-231: a list, or the same caretaker in force twice."""
    with pytest.raises(ValueError, match="must be a mapping"):
        relationships({SECTION_RELATIONSHIPS: []})
    content = _cared_for()
    (record,) = content[SECTION_RELATIONSHIPS].values()
    content[SECTION_RELATIONSHIPS]["relationship~again"] = copy.deepcopy(record)
    with pytest.raises(ValueError, match="Two active relationships"):
        relationships(content)


@pytest.mark.parametrize(
    "people",
    [
        [],
        {"": {}},
        {ALEX: []},
        {ALEX: {"unknown": True}},
        {ALEX: {"minor": "no"}},
        {ALEX: {"household_role": "household", "minor": False, "changed": {"at": AT}}},
    ],
)
def test_malformed_person_setup_is_refused_and_reads_as_unknown(people: Any) -> None:
    """DL-231: unreadable setup is unknown (None), which is not the same as nothing chosen."""
    content = {SECTION_PEOPLE: people}
    with pytest.raises(ValueError):  # noqa: PT011 - any refusal
        people_setup(content)
    household = SimpleNamespace(document={"content": content})
    entry = SimpleNamespace(
        runtime_data=SimpleNamespace(stores=SimpleNamespace(household=household))
    )
    assert read_setup(entry, ALEX) is None
    household.document = {"content": {}}
    assert read_setup(entry, ALEX) == NO_SETUP
    household.document = None
    assert read_setup(entry, ALEX) == NO_SETUP


def test_a_caretaker_is_not_assigned_or_ended_on_unclear_terms() -> None:
    """DL-231, DL-237: unreadable roles, and an ending with no known reason."""
    content = _cared_for()
    (key,) = content[SECTION_RELATIONSHIPS]
    with pytest.raises(PersonSetupError):
        apply_revocation(content, key=key, actor=ACTOR, at=AT, basis="unknown")
    assert relationships(content)[0].active
    content = {SECTION_ROLES: {"unknown": {}}}
    with pytest.raises(PersonSetupError):
        apply_assignment(
            content,
            subject_id=SAM,
            caretaker_id=ALEX,
            scopes=["voice_identity"],
            actor=ACTOR,
            at=AT,
        )
    assert SECTION_RELATIONSHIPS not in content


# A caretaker's grants ---------------------------------------------------------------------
def _granted() -> dict[str, Any]:
    content: dict[str, Any] = {}
    apply_operations(
        content,
        relationship_id="relationship~1",
        subject_id=SAM,
        grantee_id=ALEX,
        operations=CONSENT_OPERATIONS,
        actor=ACTOR,
        at=AT,
    )
    return content


@pytest.mark.parametrize(
    "change",
    [
        _set(capability="everything"),
        _set(version=""),
        _set(grantee=SAM),
        _set(operations=[]),
        _set(operations=["everything"]),
        _set(revoked={**BY, "basis": "revoked"}),
        _set(status="revoked"),
        _set(status="revoked", revoked={**BY, "basis": "unknown"}),
        _set(issued={"at": AT}),
        _set(history=[]),
        _set(history=["issued"]),
    ],
)
def test_a_malformed_grant_is_refused(change: Change) -> None:
    """DL-233: a grant that cannot be read authorizes nothing."""
    content = _granted()
    (key,) = content[SECTION_GRANTS]
    assert grants(content)[0].active
    change(content[SECTION_GRANTS][key])
    with pytest.raises(ValueError, match="alformed|never granted|names an operation"):
        grants(content)


def test_a_grant_never_moves_to_someone_else() -> None:
    """DL-233: one relationship's grant stays with its two Persons, and ends for a known reason."""
    with pytest.raises(ValueError, match="grants section"):
        grants({SECTION_GRANTS: []})
    content = _granted()
    before = copy.deepcopy(content)
    with pytest.raises(GrantError):
        apply_operations(
            content,
            relationship_id="relationship~1",
            subject_id=SAM,
            grantee_id="synthetic_other",
            operations=CONSENT_OPERATIONS,
            actor=ACTOR,
            at=AT,
        )
    with pytest.raises(GrantError):
        apply_relationship_ended(
            content, relationship_ids=["relationship~1"], actor=ACTOR, at=AT, basis="unknown"
        )
    assert content == before


# Places -----------------------------------------------------------------------------------
PLACE = {"id": "place~den", "title": "Den", "data": {}}
MERGED = {"title": "Downstairs", "data": {}}


@pytest.mark.parametrize(
    ("content", "problem"),
    [
        ({"places": []}, "must be a mapping"),
        ({"places": {"": PLACE}}, "key and a mapping"),
        ({"places": {"den": []}}, "key and a mapping"),
        ({"places": {"den": {**PLACE, "title": 1}}}, "title and data"),
        ({"places": {"den": {**PLACE, "id": "den"}}}, "Malformed Place"),
        ({"places": {"den": {**PLACE, "more": 1}}}, "Malformed Place"),
        ({"merged": {"downstairs": MERGED}}, "Malformed Merged Place"),
        ({"places": {"den": PLACE, "study": PLACE}}, "share an identity"),
    ],
)
def test_a_malformed_place_record_is_refused(content: dict[str, Any], problem: str) -> None:
    """The household configuration is read whole or not at all."""
    assert len(records_from_content({"places": {"den": PLACE}})) == 1
    with pytest.raises(ValueError, match=problem):
        records_from_content(content)


def test_unreadable_settings_read_as_not_chosen() -> None:
    """DL-203: settings that cannot be read are unknown, never a default."""
    document = {"content": {"settings": []}}
    stores = SimpleNamespace(household=SimpleNamespace(document=document))
    assert stored_settings(SimpleNamespace(runtime_data=SimpleNamespace(stores=stores))) is None
