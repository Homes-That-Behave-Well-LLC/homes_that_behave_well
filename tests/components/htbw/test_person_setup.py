"""WP-21 Person Setup: DL-56 Voice Identity consent and the Person lifecycle (Issue #225).

The consent record is held in ``htbw.trust``; every decision is the Person's own; withdrawal,
Remove my Voiceprint and a Person deleted in Home Assistant run Contract D through the one
lifecycle coordinator. The Voice Evidence App is the stateful fake of ``test_contract_d``
over the mocked HTTP client, so the real ``VoiceEvidenceManager`` runs end to end and the
Integration never touches a biometric file. Synthetic data only.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant.common import MockConfigEntry, MockUser
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.htbw import consent
from custom_components.htbw.consent import (
    ConsentDecision,
    ConsentError,
    ConsentState,
    DeletionStatus,
    apply_decision,
    find,
    record_deletion_result,
    request_voiceprint_removal,
)
from custom_components.htbw.const import DOMAIN, STORE_TRUST
from custom_components.htbw.diagnostics import async_get_config_entry_diagnostics
from custom_components.htbw.person_lifecycle import KIND_VOICE_CONTRACT_D
from custom_components.htbw.stores import pending_issue_id
from custom_components.htbw.voice_enrollment import (
    EnrollmentBlocker,
    evaluate_enrollment_readiness,
)
from custom_components.htbw.websocket import (
    COMMAND_PEOPLE_GET,
    COMMAND_VOICE_CONSENT,
    COMMAND_VOICE_REMOVE,
    COMMAND_VOICE_RETRY,
)

from .test_contract_d import DELETE_URL, FakeApp
from .test_voice_identity import READY, URL, _branch, _entry, _setup

SELF = "synthetic_a"
OTHER = "synthetic_b"
AT = "2026-01-01T00:00:00+00:00"


# The record itself (pure) --------------------------------------------------------------
def _decide(content: dict[str, Any], decision: ConsentDecision, person: str = SELF) -> str:
    return apply_decision(
        content, person_id=person, decision=decision, actor="synthetic-user", at=AT
    )


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ([ConsentDecision.GRANT], ConsentState.GRANTED),
        ([ConsentDecision.DECLINE], ConsentState.DECLINED),
        ([ConsentDecision.DECLINE, ConsentDecision.GRANT], ConsentState.GRANTED),
        ([ConsentDecision.GRANT, ConsentDecision.WITHDRAW], ConsentState.WITHDRAWN),
    ],
)
def test_consent_decisions_follow_the_dl56_states(
    path: list[ConsentDecision], expected: ConsentState
) -> None:
    """Verifies BW-REQ-0530 (no consent without an explicit grant) and BW-REQ-1217."""
    content: dict[str, Any] = {}
    assert consent.current_state(find(content, SELF)) is ConsentState.NOT_GIVEN
    for decision in path:
        _decide(content, decision)
    record = find(content, SELF)
    assert record is not None and record.state is expected
    assert [event["event"] for event in record.history] == [
        {"grant": "granted", "decline": "declined", "withdraw": "withdrawn"}[d] for d in path
    ]
    # Every change gets its own opaque version (DL-104); nothing is ever rewritten.
    assert len({event["version"] for event in record.history}) == len(path)
    assert record.version == record.history[-1]["version"]


@pytest.mark.parametrize(
    ("path", "refused"),
    [
        ([], ConsentDecision.WITHDRAW),
        ([ConsentDecision.GRANT], ConsentDecision.GRANT),
        ([ConsentDecision.GRANT], ConsentDecision.DECLINE),
        ([ConsentDecision.DECLINE], ConsentDecision.DECLINE),
        ([ConsentDecision.DECLINE], ConsentDecision.WITHDRAW),
    ],
)
def test_a_decision_that_does_not_apply_is_refused(
    path: list[ConsentDecision], refused: ConsentDecision
) -> None:
    content: dict[str, Any] = {}
    for decision in path:
        _decide(content, decision)
    before = repr(content)
    with pytest.raises(ConsentError):
        _decide(content, refused)
    assert repr(content) == before


def test_withdrawal_keeps_the_structural_floor_and_no_biometric_content() -> None:
    """Verifies BW-REQ-1217 (DL-47 floor survives) and BW-REQ-1218 (no silent expiry)."""
    content: dict[str, Any] = {}
    _decide(content, ConsentDecision.GRANT)
    key = _decide(content, ConsentDecision.WITHDRAW)
    stored = content["consent"][key]
    # That consent existed, its scope, who recorded it, when it ended, deletion triggered.
    assert stored["purpose"] == "voice_enrollment"
    assert [e["event"] for e in stored["history"]] == ["granted", "withdrawn"]
    assert all(e["actor"] == "synthetic-user" and e["at"] == AT for e in stored["history"])
    assert stored["deletion"]["status"] == "pending"
    assert stored["deletion"]["trigger"] == "withdrawal"
    assert set(stored) == {
        "person_id",
        "participation",
        "purpose",
        "state",
        "version",
        "history",
        "deletion",
    }
    # Consent cannot be given again until the deletion is confirmed (I1).
    with pytest.raises(ConsentError, match="deletion_outstanding"):
        _decide(content, ConsentDecision.GRANT)
    record_deletion_result(content, key=key, status=DeletionStatus.DELETED, at=AT, reason=None)
    _decide(content, ConsentDecision.GRANT)
    assert [e["event"] for e in content["consent"][key]["history"]] == [
        "granted",
        "withdrawn",
        "granted",
    ]


def test_records_are_per_person_and_never_cross() -> None:
    content: dict[str, Any] = {}
    _decide(content, ConsentDecision.GRANT, SELF)
    _decide(content, ConsentDecision.DECLINE, OTHER)
    own, other = find(content, SELF), find(content, OTHER)
    assert own is not None and own.state is ConsentState.GRANTED
    assert other is not None and other.state is ConsentState.DECLINED
    with pytest.raises(ConsentError, match="consent_not_granted"):
        request_voiceprint_removal(content, person_id=OTHER, at=AT)


def test_an_outstanding_deletion_blocks_enrollment() -> None:
    """Re-enrollment only after deletion is confirmed (Contract D; I1)."""
    readiness = evaluate_enrollment_readiness(**READY, deletion_outstanding=True)
    assert readiness.blocker is EnrollmentBlocker.DELETION_PENDING


# Through the panel, with the real Voice Evidence manager ---------------------------------
@pytest.fixture
def app(aioclient_mock: AiohttpClientMocker, tmp_path: Path) -> FakeApp:
    fake = FakeApp(people=[SELF, OTHER], branch=_branch(tmp_path))
    aioclient_mock.get(URL, side_effect=fake.status)
    aioclient_mock.post(DELETE_URL, side_effect=fake.delete)
    return fake


def _person(hass: HomeAssistant, person_id: str, user_id: str | None) -> None:
    attrs: dict[str, Any] = {"id": person_id, "friendly_name": person_id, "editable": True}
    if user_id is not None:
        attrs["user_id"] = user_id
    entity = er.async_get(hass).async_get_or_create(
        "person", "person", person_id, suggested_object_id=person_id
    )
    assert entity.entity_id == f"person.{person_id}"
    hass.states.async_set(entity.entity_id, "home", attrs)


async def _household(
    hass: HomeAssistant, tmp_path: Path, user: MockUser, *, provisioned: bool = True
) -> MockConfigEntry:
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    _person(hass, SELF, user.id)
    _person(hass, OTHER, "another-user-id")
    return await _setup(hass, _entry(tmp_path, enabled=True, provisioned=provisioned))


async def _ws(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    response: dict[str, Any] = await client.receive_json()
    return response


async def _voice(client: Any, person_id: str = SELF) -> dict[str, Any]:
    response = await _ws(client, {"type": COMMAND_PEOPLE_GET, "person_id": person_id})
    assert response["success"], response
    voice: dict[str, Any] = response["result"]["voice_identity"]
    return voice


async def _consent(client: Any, decision: str, person_id: str = SELF) -> dict[str, Any]:
    return await _ws(
        client, {"type": COMMAND_VOICE_CONSENT, "person_id": person_id, "decision": decision}
    )


def _record(entry: MockConfigEntry, person_id: str = SELF) -> consent.ConsentRecord | None:
    document = entry.runtime_data.stores.stores[STORE_TRUST].document
    return find(document["content"], person_id)


def _pending(entry: MockConfigEntry) -> list[dict[str, Any]]:
    operations: list[dict[str, Any]] = entry.runtime_data.stores.stores[
        STORE_TRUST
    ].pending_operations
    return operations


def _unresolved_issue(hass: HomeAssistant) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, pending_issue_id(STORE_TRUST))


async def test_a_person_gives_and_declines_their_own_consent(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """Verifies BW-REQ-0530 and BW-REQ-1215: consent is the Person's own, held in Trust."""
    app.people = []
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)

    voice = await _voice(client)
    assert voice["blocker"] == EnrollmentBlocker.CONSENT_NOT_GRANTED.value
    assert voice["consent"]["state"] == "not_given"
    assert voice["consent"]["actions"] == ["grant", "decline"]

    declined = await _consent(client, "decline")
    assert declined["success"], declined
    assert declined["result"]["voice_identity"]["consent"]["state"] == "declined"
    assert declined["result"]["voice_identity"]["consent"]["actions"] == ["grant"]

    granted = await _consent(client, "grant")
    voice = granted["result"]["voice_identity"]
    assert voice["consent"]["state"] == "granted"
    assert voice["consent"]["actions"] == ["withdraw"]
    # Consent is the last Person prerequisite here: no Voiceprint, so enrollment is ready.
    assert voice["blocker"] is None
    assert hass_admin_user.id not in str(granted)
    record = _record(entry)
    assert record is not None and record.state is ConsentState.GRANTED
    assert record.history[-1]["actor"] == hass_admin_user.id
    assert record.history[-1]["surface"] == "person_setup"


async def test_no_one_decides_for_another_person_not_even_an_administrator(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
    hass_read_only_access_token: str,
) -> None:
    """Verifies BW-REQ-1215 (no proxy without a DL-57 grant; admin is never proxy)."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    admin = await hass_ws_client(hass)
    reader = await hass_ws_client(hass, hass_read_only_access_token)
    for client in (admin, reader):
        for message in (
            {"type": COMMAND_VOICE_CONSENT, "person_id": OTHER, "decision": "grant"},
            {"type": COMMAND_VOICE_REMOVE, "person_id": OTHER},
            {"type": COMMAND_VOICE_RETRY, "person_id": OTHER},
        ):
            response = await _ws(client, message)
            assert not response["success"]
            assert response["error"]["code"] == "proxy_not_established"
    assert _record(entry, OTHER) is None
    assert app.deletes == []
    # Another Person's consent is never shown to anyone else.
    assert "consent" not in await _voice(admin, OTHER)


async def test_withdrawal_runs_contract_d_and_records_the_app_confirmation(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """Verifies BW-REQ-0627 (withdrawal triggers deletion) through the App (Contract D)."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    await _consent(client, "grant")
    assert entry.runtime_data.voice_evidence.voiceprint_exists(SELF) is True

    withdrawn = await _consent(client, "withdraw")

    assert withdrawn["success"], withdrawn
    voice = withdrawn["result"]["voice_identity"]
    assert voice["consent"]["state"] == "withdrawn"
    assert voice["consent"]["deletion"]["status"] == "deleted"
    assert voice["blocker"] == EnrollmentBlocker.CONSENT_NOT_GRANTED.value
    assert app.deletes == [SELF]
    # Only this Person's evidence: the other Person's Voiceprint is untouched.
    assert app.people == [OTHER]
    assert _pending(entry) == []
    assert _unresolved_issue(hass) is None


async def test_a_failed_deletion_stays_pending_is_repaired_and_never_shown_deleted(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """DL-41: a failure is named, reported in Repairs, retried, and never shown as deleted."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    await _consent(client, "grant")
    app.behaviour[SELF] = "fail"

    withdrawn = await _consent(client, "withdraw")

    voice = withdrawn["result"]["voice_identity"]
    # Withdrawal itself took effect at once: voice evidence is no longer eligible (I3).
    assert voice["consent"]["state"] == "withdrawn"
    assert voice["consent"]["deletion"] == {
        "status": "failed",
        "reason": "storage_error",
        "trigger": "withdrawal",
    }
    assert voice["consent"]["actions"] == ["retry_deletion"]
    assert [op["kind"] for op in _pending(entry)] == [KIND_VOICE_CONTRACT_D]
    assert _unresolved_issue(hass) is not None
    refused = await _consent(client, "grant")
    assert refused["error"]["code"] == "deletion_outstanding"

    # The App recovers; the Person tries again.
    app.behaviour.clear()
    retried = await _ws(client, {"type": COMMAND_VOICE_RETRY, "person_id": SELF})
    assert retried["success"], retried
    assert retried["result"]["voice_identity"]["consent"]["deletion"]["status"] == "deleted"
    assert _pending(entry) == []
    assert _unresolved_issue(hass) is None
    assert (await _consent(client, "grant"))["success"]


async def test_a_pending_deletion_resumes_when_home_assistant_starts_again(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """CR-4: the Contract D follow-up survives a restart and completes at setup."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    await _consent(client, "grant")
    app.reachable = False
    await _consent(client, "withdraw")
    record = _record(entry)
    assert record is not None and record.deletion_status is DeletionStatus.FAILED

    app.reachable = True
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    record = _record(entry)
    assert record is not None and record.deletion_status is DeletionStatus.DELETED
    assert _pending(entry) == []
    assert app.people == [OTHER]


async def test_without_an_app_connection_nothing_is_held_and_nothing_is_claimed_deleted(
    hass: HomeAssistant,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    entry = await _household(hass, tmp_path, hass_admin_user, provisioned=False)
    client = await hass_ws_client(hass)
    await _consent(client, "grant")
    withdrawn = await _consent(client, "withdraw")
    deletion = withdrawn["result"]["voice_identity"]["consent"]["deletion"]
    assert deletion["status"] == "not_required"
    assert deletion["reason"] == "app_not_configured"
    assert _pending(entry) == []


async def test_remove_my_voiceprint_keeps_consent_and_allows_enrolling_again(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """I1: delete first (Contract D), then established absence, then enrollment."""
    await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    granted = await _consent(client, "grant")
    voice = granted["result"]["voice_identity"]
    assert voice["blocker"] == EnrollmentBlocker.VOICEPRINT_EXISTS.value
    assert voice["consent"]["actions"] == ["withdraw", "remove_voiceprint"]

    removed = await _ws(client, {"type": COMMAND_VOICE_REMOVE, "person_id": SELF})

    assert removed["success"], removed
    voice = removed["result"]["voice_identity"]
    assert voice["consent"]["state"] == "granted"
    assert voice["consent"]["deletion"]["status"] == "deleted"
    assert voice["consent"]["deletion"]["trigger"] == "voiceprint_removal"
    assert voice["blocker"] is None
    assert app.deletes == [SELF]


@pytest.mark.parametrize("registry_first", [False, True])
async def test_a_person_deleted_in_home_assistant_has_consent_withdrawn_and_data_deleted(
    hass: HomeAssistant,
    registry_first: bool,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    """Contract D trigger: Person deletion, recorded with the DL-47 floor."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    await _consent(client, "grant")

    # Home Assistant deletes the Person: its state and its entity registry entry go. Home
    # Assistant removes the registry entry first, and the state may still be there then.
    if not registry_first:
        hass.states.async_remove(f"person.{SELF}")
    er.async_get(hass).async_remove(f"person.{SELF}")
    if registry_first:
        await hass.async_block_till_done()
        hass.states.async_remove(f"person.{SELF}")
    await hass.async_block_till_done()

    record = _record(entry)
    assert record is not None and record.state is ConsentState.WITHDRAWN
    assert record.history[-1]["basis"] == "person_removed"
    assert record.history[-1]["actor"] == "home_assistant"
    assert record.deletion_status is DeletionStatus.DELETED
    assert record.deletion is not None and record.deletion["trigger"] == "person_removed"
    assert app.deletes == [SELF]


async def test_a_person_not_loaded_yet_is_never_treated_as_deleted(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    await _consent(client, "grant")
    # The state disappears (Person integration reloading) but the registry entry stays.
    hass.states.async_remove(f"person.{SELF}")
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    record = _record(entry)
    assert record is not None and record.state is ConsentState.GRANTED
    assert app.deletes == []


async def test_unreadable_trust_records_are_unknown_and_nothing_can_be_decided(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """C3: trust-dependent functions fail closed; consent is never assumed."""
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    monkeypatch.setattr(
        type(entry.runtime_data.stores), "trust_available", property(lambda s: False)
    )
    voice = await _voice(client)
    assert voice["consent"] == {
        "state": "unknown",
        "decided_at": None,
        "deletion": None,
        "restore_check": False,
        "actions": [],
    }
    assert voice["blocker"] == EnrollmentBlocker.CONSENT_NOT_GRANTED.value
    refused = await _consent(client, "grant")
    assert refused["error"]["code"] == "trust_unavailable"


async def test_diagnostics_hold_no_consent_content(
    hass: HomeAssistant,
    app: FakeApp,
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_admin_user: MockUser,
) -> None:
    entry = await _household(hass, tmp_path, hass_admin_user)
    client = await hass_ws_client(hass)
    await _consent(client, "grant")
    diagnostics = str(await async_get_config_entry_diagnostics(hass, entry))
    for leaked in ("consent~", "person_setup", hass_admin_user.id):
        assert leaked not in diagnostics
