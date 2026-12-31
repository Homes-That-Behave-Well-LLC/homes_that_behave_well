"""A restored backup never brings back what was removed since (DL-190; WP-24, #251; G-1, #226).

Home Assistant's own backup hooks and storage are used: a backup is what the Stores held
between the hooks, and a restore puts exactly that back before the next start. The revocation
reference is a real file in a temporary Connected Storage folder. Synthetic data only.
"""

from __future__ import annotations

import copy
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import area_registry
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry, MockUser
from pytest_homeassistant.components.repairs import (
    process_repair_fix_flow,
    start_repair_fix_flow,
)
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant.typing import ClientSessionGenerator, WebSocketGenerator

from custom_components.htbw import backup, restore_check
from custom_components.htbw.assist_pin import pins
from custom_components.htbw.commissioning import CommissioningError
from custom_components.htbw.consent import ConsentState
from custom_components.htbw.const import (
    CONF_EXTERNAL_STORAGE_PATH,
    CONF_RESTORE_KEY,
    CONF_VOICE_IDENTITY_ENABLED,
    DOMAIN,
    STORE_TRUST,
)
from custom_components.htbw.diagnostics import async_get_config_entry_diagnostics
from custom_components.htbw.function_permissions import function_permissions
from custom_components.htbw.household import async_commit_settings
from custom_components.htbw.person_connections import connections
from custom_components.htbw.repairs import async_create_fix_flow
from custom_components.htbw.restore_check import (
    ISSUE_CHANGES,
    ISSUE_CONSENT,
    ISSUE_NOTICE,
    ISSUE_PAUSED,
    ISSUE_REFERENCE,
    ISSUE_WAITING,
    REFERENCE_FILE,
    UNVERIFIED_FILE,
)
from custom_components.htbw.restore_state import integrity, paused, under_review
from custom_components.htbw.voice_enrollment import voice_identity_consent
from custom_components.htbw.voice_evidence import voice_identity_enabled
from custom_components.htbw.websocket import (
    COMMAND_CARETAKER_ASSIGN,
    COMMAND_CARETAKER_REVOKE,
    COMMAND_CONNECTIONS_SAVE,
    COMMAND_OPERATIONAL_TRUST_SAVE,
    COMMAND_PIN_SAVE,
    COMMAND_ROOMS_CREATE,
    COMMAND_SETTINGS_HOME_SAVE,
    COMMAND_SETTINGS_ROLES_SAVE,
    COMMAND_SETUP_UPDATE,
)

from .test_caretaker_grants import _caretakers, _fail_trust_writes, _member
from .test_contract_d import DELETE_URL, FakeApp
from .test_person_connections import _entity, _permit
from .test_person_setup import OTHER, SELF, _consent, _household, _record, _voice, _ws
from .test_stores import _issue, _restart
from .test_voice_identity import URL, _branch, _options, _storage

CARETAKER = "synthetic_alex"
ISSUES = (
    ISSUE_WAITING,
    ISSUE_NOTICE,
    ISSUE_CHANGES,
    ISSUE_PAUSED,
    ISSUE_CONSENT,
    ISSUE_REFERENCE,
)


@pytest.fixture(autouse=True)
def app(aioclient_mock: AiohttpClientMocker, tmp_path: Path) -> FakeApp:
    """The Voice Evidence App, answered locally (no network)."""
    fake = FakeApp(people=[], branch=_branch(tmp_path))
    aioclient_mock.get(URL, side_effect=fake.status)
    aioclient_mock.post(DELETE_URL, side_effect=fake.delete)
    return fake


@dataclass
class Home:
    """The household, its administrator (who is SELF) and its storage."""

    hass: HomeAssistant
    storage: dict[str, Any]
    entry: MockConfigEntry
    admin: Any
    http: Any
    root: Path

    @property
    def trust(self) -> dict[str, Any]:
        content: dict[str, Any] = self.entry.runtime_data.stores.stores[STORE_TRUST].document[
            "content"
        ]
        return content

    @property
    def log(self) -> Path:
        return self.root / "HTBW" / restore_check.REFERENCE_CAPABILITY_ID / REFERENCE_FILE

    @property
    def issues(self) -> set[str]:
        return {issue for issue in ISSUES if _issue(self.hass, issue) is not None}

    async def backup(self) -> dict[str, Any]:
        await backup.async_pre_backup(self.hass)
        copied = {k: copy.deepcopy(v) for k, v in self.storage.items() if k.startswith(DOMAIN)}
        await backup.async_post_backup(self.hass)
        await self.hass.async_block_till_done()
        return copied

    async def restore(self, copied: dict[str, Any]) -> None:
        await self.hass.config_entries.async_unload(self.entry.entry_id)
        self.storage.update(copy.deepcopy(copied))
        await _restart(self.hass, self.entry)

    async def fix(self, issue: str, *steps: dict[str, Any]) -> dict[str, Any]:
        """Start one Repairs fix flow and answer its steps in order."""
        result = await start_repair_fix_flow(self.http, DOMAIN, issue)
        for step in steps:
            result = await process_repair_fix_flow(self.http, result["flow_id"], step)
        await self.hass.async_block_till_done()
        return result


@pytest.fixture
async def home(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    tmp_path: Path,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> Home:
    """Consent, a caretaker, permissions and a connection, all in force."""
    assert await async_setup_component(hass, "repairs", {})
    calendar = _entity(hass, "calendar.own")
    _entity(hass, "sensor.inbox_unread", platform="ms365_mail")
    entry = await _household(hass, tmp_path, hass_admin_user)
    admin = await hass_ws_client(hass)
    await _member(hass, hass_ws_client, CARETAKER)
    for person_id in (SELF, CARETAKER):
        await _ws(
            admin,
            {
                "type": COMMAND_SETUP_UPDATE,
                "person_id": person_id,
                "household_role": "household",
            },
        )
    await _permit(admin, "household", "guest")
    for message in (
        {"type": COMMAND_CARETAKER_ASSIGN, "person_id": OTHER, "caretaker_id": CARETAKER},
        {
            "type": COMMAND_CONNECTIONS_SAVE,
            "person_id": SELF,
            "vocabulary": [{"name": "Own", "capability": "calendar", "resources": [calendar]}],
        },
    ):
        assert (await _ws(admin, message))["success"]
    assert (await _consent(admin, "grant"))["success"]
    await hass.async_block_till_done()
    return Home(hass, hass_storage, entry, admin, await hass_client(), tmp_path)


def _calendar_view(home: Home) -> tuple[str, ...]:
    return function_permissions(home.trust)["calendar"].view


async def _forget_storage(home: Home) -> None:
    """The household stops using Connected Storage, confirming that its record goes too."""
    result = await _options(home.hass, home.entry, voice_identity_enabled=False)
    await home.hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    await home.hass.async_block_till_done()
    result = await _storage(home.hass, home.entry, "")
    assert result["step_id"] == "connected_storage_confirm"
    await home.hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    await home.hass.async_block_till_done()


async def test_what_was_removed_after_the_backup_stays_removed(home: Home, app: FakeApp) -> None:
    """Scenario B; BW-REQ-2009, BW-REQ-2012, BW-REQ-2034: every kind of authorization is
    ended again by its own operation before anything is served, and the household is told."""
    copied = await home.backup()
    assert not home.issues and home.log.is_file()
    assert (await _consent(home.admin, "withdraw"))["success"]
    await _permit(home.admin, "household")
    assert (
        await _ws(
            home.admin, {"type": COMMAND_CONNECTIONS_SAVE, "person_id": SELF, "vocabulary": []}
        )
    )["success"]
    person = await _ws(home.admin, {"type": "htbw/people/get", "person_id": OTHER})
    relationship = _caretakers(person["result"])[CARETAKER]["relationship_id"]
    revoked = await _ws(
        home.admin,
        {"type": COMMAND_CARETAKER_REVOKE, "person_id": OTHER, "relationship_id": relationship},
    )
    assert revoked["success"], revoked
    await home.hass.async_block_till_done()
    app.people, app.deletes = [SELF], []

    await home.restore(copied)

    record = _record(home.entry)
    assert record is not None and record.state is ConsentState.WITHDRAWN
    assert record.history[-1]["basis"] == "restore_check"
    assert app.deletes == [SELF], "the voice profile is deleted by Contract D"
    assert _calendar_view(home) == ("household",)
    assert not any(c.active for c in connections(home.trust))
    assert all(g["status"] != "active" for g in home.trust["grants"].values())
    assert home.issues == {ISSUE_CHANGES}
    shown = await _voice(home.admin)
    assert shown["consent"]["decided_by"]["acting"] == "restore_check"
    # The next ordinary start changes nothing and repeats nothing.
    checks = copy.deepcopy(integrity(home.trust)["checks"])
    await _restart(home.hass, home.entry)
    assert integrity(home.trust)["checks"] == checks and home.issues == {ISSUE_CHANGES}
    form = await home.fix(ISSUE_CHANGES)
    assert form["step_id"] == "confirm"
    # One line for each thing that changed, and no word about anybody's consent (DL-254).
    listed = form["description_placeholders"]["changes"].splitlines()
    assert len(listed) == 4 and all("removed after the backup" in line for line in listed)
    assert any("Guest can view Calendar" in line for line in listed)
    assert any("uses Own (Calendar)" in line for line in listed)
    assert sum("as their caretaker" in line for line in listed) == 1
    assert home.issues == {ISSUE_CHANGES}, "opening the notice is not reading it"
    done = await process_repair_fix_flow(home.http, form["flow_id"], {})
    assert done["type"] == FlowResultType.CREATE_ENTRY
    assert not home.issues and not under_review(home.trust)


async def test_what_was_given_again_waits_for_confirmation(home: Home, app: FakeApp) -> None:
    """DL-254: paused, never ended; the voice profile stays, and each is decided on its own."""
    copied = await home.backup()
    for decision in ("withdraw", "grant"):
        assert (await _consent(home.admin, decision))["success"]
        await home.hass.async_block_till_done()
    await _permit(home.admin, "household")
    await _permit(home.admin, "household", "guest")
    calendar = connections(home.trust)[0].resource
    for vocabulary in ([], [{"name": "Own", "capability": "calendar", "resources": [calendar]}]):
        saved = await _ws(
            home.admin,
            {"type": COMMAND_CONNECTIONS_SAVE, "person_id": SELF, "vocabulary": vocabulary},
        )
        assert saved["success"], saved
    person = await _ws(home.admin, {"type": "htbw/people/get", "person_id": OTHER})
    relationship = _caretakers(person["result"])[CARETAKER]["relationship_id"]
    for message in (
        {"type": COMMAND_CARETAKER_REVOKE, "relationship_id": relationship},
        {"type": COMMAND_CARETAKER_ASSIGN, "caretaker_id": CARETAKER},
    ):
        assert (await _ws(home.admin, {**message, "person_id": OTHER}))["success"]
    await home.hass.async_block_till_done()
    app.people, app.deletes = [SELF], []

    await home.restore(copied)

    assert app.deletes == [], "the voice profile is kept"
    assert home.issues == {ISSUE_PAUSED, ISSUE_CONSENT}, "nothing else changed, so no list"
    voice = await _voice(home.admin)
    assert voice["consent"]["paused"] is True and voice["blocker"] == "consent_unconfirmed"
    assert voice_identity_consent(home.entry, SELF) is ConsentState.NOT_GIVEN
    form = await home.fix(ISSUE_PAUSED)
    assert form["step_id"] == "choose" and form["description_placeholders"]["count"] == "5"
    options = form["data_schema"][0]["selector"]["select"]["options"]
    labels = [o["label"] for o in options]
    assert "Guest can view Calendar" in labels and "Guest can view Mail" in labels
    assert len(options) == 4, "a caretaker's permissions are one choice"
    chosen = [o["value"] for o in options if o["label"] != "Guest can view Mail"]
    done = await process_repair_fix_flow(home.http, form["flow_id"], {"turn_on": chosen})
    assert done["type"] == FlowResultType.CREATE_ENTRY
    await home.hass.async_block_till_done()
    assert _calendar_view(home) == ("household", "guest")
    assert function_permissions(home.trust)["mail"].view == ("household",)
    assert [c.active for c in connections(home.trust)] == [True]
    assert [g["status"] for g in home.trust["grants"].values()] == ["active"]
    assert home.issues == {ISSUE_CONSENT}, "a Person's consent is theirs to confirm"
    assert (await _consent(home.admin, "confirm"))["success"]
    assert voice_identity_consent(home.entry, SELF) is ConsentState.GRANTED
    assert not paused(home.trust) and not home.issues


async def test_a_changed_role_or_minor_is_listed_and_an_unchanged_one_is_not(home: Home) -> None:
    """DL-254: the restored value stays, the reference holds no value, exceptions only."""
    copied = await home.backup()

    async def _set(person_id: str, **changes: Any) -> None:
        message = {"type": COMMAND_SETUP_UPDATE, "person_id": person_id, **changes}
        result = await _ws(home.admin, message)
        if not result["success"]:
            message["confirmed"] = result["error"]["translation_placeholders"]["review"]
            result = await _ws(home.admin, message)
        assert result["success"], result
        await home.hass.async_block_till_done()

    await _set(OTHER, minor=True)
    await _set(OTHER, household_role="household")
    await _set(CARETAKER, minor=True)
    await _set(CARETAKER, minor=False)
    assert b'"household"' not in home.log.read_bytes()
    await home.restore(copied)
    assert home.issues == {ISSUE_CHANGES, ISSUE_CONSENT}
    form = await home.fix(ISSUE_CHANGES)
    listed = form["description_placeholders"]["changes"].splitlines()
    assert len(listed) == 2, listed
    assert any("the role is Guest again" in line for line in listed)
    assert any("Minor is off again" in line for line in listed)


async def _level(home: Home, person_id: str | None, name: str, level: str) -> None:
    message = {
        "type": COMMAND_OPERATIONAL_TRUST_SAVE,
        "subject": f"person:{person_id}" if person_id else "home",
        "changes": {f"calendar|{name}": {"view": level}},
    }
    result = await _ws(home.admin, message)
    assert result["success"], result
    await home.hass.async_block_till_done()


async def _changes(home: Home) -> list[str]:
    form = await home.fix(ISSUE_CHANGES)
    listed: list[str] = form["description_placeholders"]["changes"].splitlines()
    return listed


async def test_a_security_level_the_restore_put_back_is_listed(home: Home) -> None:
    """DL-248 clause 7 and DL-254: the Home's and a Person's, each with the level it has again."""
    shared = _entity(home.hass, "calendar.shared")
    saved = await _ws(
        home.admin,
        {
            "type": COMMAND_SETTINGS_HOME_SAVE,
            "changes": {
                "vocabulary": [{"name": "Family", "capability": "calendar", "resources": [shared]}]
            },
        },
    )
    assert saved["success"], saved
    await _level(home, SELF, "Own", "none+approval")
    copied = await home.backup()
    await _level(home, SELF, "Own", "high")
    await _level(home, None, "Family", "high")
    assert b"high" not in home.log.read_bytes()
    await home.restore(copied)
    listed = await _changes(home)
    assert len(listed) == 2, listed
    assert any("Own" in line and "is None, with 2nd approval again" in line for line in listed)
    assert any("Family (Home)" in line and "is Moderate again" in line for line in listed)


async def test_a_security_level_that_ends_the_same_is_not_listed(home: Home) -> None:
    copied = await home.backup()
    await _level(home, SELF, "Own", "high")
    await _level(home, SELF, "Own", "moderate")
    await home.restore(copied)
    assert ISSUE_CHANGES not in home.issues


@pytest.mark.parametrize("at_backup", [None, False])
async def test_confirm_person_the_restore_put_back_is_listed(
    home: Home, at_backup: bool | None
) -> None:
    """DL-254 and DL-259: named as the capability, and which way it is again."""

    async def _confirm(on: bool | None) -> None:
        saved = await _ws(
            home.admin,
            {"type": COMMAND_SETTINGS_ROLES_SAVE, "confirms": {"calendar": {"view": on}}},
        )
        assert saved["success"], saved
        await home.hass.async_block_till_done()

    await _confirm(at_backup)
    copied = await home.backup()
    await _confirm(at_backup is False)
    await home.restore(copied)
    (listed,) = await _changes(home)
    state = "on" if at_backup is None else "off"
    assert f"Calendar: Confirm who is asking is {state} again for viewing it" in listed


async def test_a_rooms_and_guests_levels_the_restore_put_back_are_listed(home: Home) -> None:
    """DL-259: every place it is set, named as the household named it."""
    hall = area_registry.async_get(home.hass).async_create("Hall").id
    _entity(home.hass, "lock.front")
    _entity(home.hass, "conversation.assistant")
    await home.hass.async_block_till_done()
    group = {"name": "Front door", "capability": "lock", "entity_ids": ["lock.front"]}
    ask = {"view": [], "control": ["household", "guest"]}
    for message in (
        {"type": COMMAND_ROOMS_CREATE, "area_id": hall, "vocabulary": [group]},
        {
            "type": COMMAND_SETTINGS_ROLES_SAVE,
            "permissions": {"ai_conversation": ask},
            "confirms": {"ai_conversation": {"control": True}},
        },
    ):
        done = await _ws(home.admin, message)
        assert done["success"], done
    await home.hass.async_block_till_done()
    copied = await home.backup()
    for subject, key, level in (
        (f"place:{hall}", "lock|Front door", "high"),
        ("guest", "ai_conversation|", "none"),
    ):
        saved = await _ws(
            home.admin,
            {
                "type": COMMAND_OPERATIONAL_TRUST_SAVE,
                "subject": subject,
                "changes": {key: {"control": level}},
            },
        )
        assert saved["success"], saved
    await home.hass.async_block_till_done()
    await home.restore(copied)
    listed = await _changes(home)
    assert len(listed) == 2, listed
    assert any("Front door (Rooms)" in x and "Very high, with 2nd approval" in x for x in listed)
    assert any("(Guest)" in x and "is Moderate again" in x for x in listed)


async def test_a_security_level_goes_with_its_removed_connection(home: Home) -> None:
    """The removal is told, the level of what is no longer theirs is not."""
    await _level(home, SELF, "Own", "none")
    copied = await home.backup()
    await _level(home, SELF, "Own", "high")
    removed = await _ws(
        home.admin, {"type": COMMAND_CONNECTIONS_SAVE, "person_id": SELF, "vocabulary": []}
    )
    assert removed["success"], removed
    await home.hass.async_block_till_done()
    await home.restore(copied)
    listed = await _changes(home)
    assert len(listed) == 1 and "removed after the backup" in listed[0], listed


async def test_a_listed_level_can_lose_its_device_before_it_is_read(home: Home) -> None:
    copied = await home.backup()
    await _level(home, SELF, "Own", "high")
    await home.restore(copied)
    await _ws(home.admin, {"type": COMMAND_CONNECTIONS_SAVE, "person_id": SELF, "vocabulary": []})
    await home.hass.async_block_till_done()
    assert "no longer set up" in (await _changes(home))[0]


async def test_a_restore_that_changed_nothing_lists_nothing(home: Home) -> None:
    """Something was only added since: no list, and no general review either."""
    copied = await home.backup()
    assert (await _consent(home.admin, "withdraw"))["success"]
    await home.hass.async_block_till_done()
    await home.restore(copied)
    assert not home.issues, "the Person is told on their own page"
    voice = await _voice(home.admin)
    assert voice["consent"]["decided_by"]["acting"] == "restore_check"


async def test_without_connected_storage_the_household_is_asked_to_review(home: Home) -> None:
    """Scenario A; BW-REQ-2010, BW-REQ-2011, BW-REQ-2021 and BW-REQ-2041: the backup's
    permissions apply, no later removal is claimed, and consent is confirmed anew."""
    await _forget_storage(home)
    assert not home.log.exists() and home.log.parent.parent.is_dir()
    copied = await home.backup()
    await _permit(home.admin, "household")
    await home.restore(copied)
    assert _calendar_view(home) == ("household", "guest")
    assert home.issues == {ISSUE_NOTICE, ISSUE_CONSENT}
    # Refreshing gives nothing a starting permission until the review is done (DL-251).
    _entity(home.hass, "light.new_lamp")
    await _ws(home.admin, {"type": "htbw/settings/capabilities/refresh"})
    assert "lighting" not in function_permissions(home.trust)
    voice = await _voice(home.admin)
    assert voice["consent"]["confirm"] is True
    assert voice["consent"]["actions"] == ["confirm", "withdraw"]
    # Existing use may continue; only a new voice profile waits (BW-REQ-2040).
    assert voice_identity_consent(home.entry, SELF) is ConsentState.GRANTED
    confirmed = await _consent(home.admin, "confirm")
    assert confirmed["success"], confirmed
    record = _record(home.entry)
    assert record is not None and record.history[-1]["event"] == "confirmed"
    assert home.issues == {ISSUE_NOTICE}
    again = await _consent(home.admin, "confirm")
    assert again["error"]["code"] == "nothing_to_confirm"


async def test_only_the_person_or_their_caretaker_confirms(home: Home) -> None:
    await _forget_storage(home)
    await home.restore(await home.backup())
    refused = await _consent(home.admin, "confirm", CARETAKER)
    assert not refused["success"]
    enabled = await _voice(home.admin)
    assert "confirm" in enabled["consent"]["actions"]


async def test_enrollment_waits_for_the_confirmation(home: Home) -> None:
    """A restored consent alone never permits a new Voiceprint, with storage or without."""
    copied = await home.backup()
    await _permit(home.admin, "household")
    await home.hass.async_block_till_done()
    assert (await _voice(home.admin))["blocker"] is None
    await home.restore(copied)
    assert (await _voice(home.admin))["blocker"] == "consent_unconfirmed"
    assert (await _consent(home.admin, "confirm"))["success"]
    assert (await _voice(home.admin))["blocker"] is None


async def test_nothing_sensitive_is_served_until_the_storage_answers(home: Home) -> None:
    """BW-REQ-2023, BW-REQ-2024, BW-REQ-2032: closed, but a withdrawal is never delayed."""
    copied = await home.backup()
    await _permit(home.admin, "household")
    await home.hass.async_block_till_done()
    home.hass.config.allowlist_external_dirs = set()
    shutil.rmtree(_branch(home.root))
    await home.restore(copied)
    assert home.issues == {ISSUE_WAITING}
    assert not home.entry.runtime_data.stores.trust_available
    assert home.entry.state is ConfigEntryState.LOADED, "the home itself works as usual"
    voice = await _voice(home.admin)
    assert voice["consent"]["restore_check"] is True
    assert voice["consent"]["actions"] == ["withdraw"]
    refused = await _consent(home.admin, "grant")
    assert refused["error"]["code"] == "restore_check_in_progress"
    # A backup made meanwhile keeps the mark; finishing it doesn't settle anything.
    await home.backup()
    assert integrity(home.trust)["backup"] is not None
    still = await home.fix(ISSUE_WAITING, {"next_step_id": "retry"})
    assert still["reason"] == "still_waiting"
    assert (await _consent(home.admin, "withdraw"))["success"]
    assert (await _voice(home.admin))["consent"]["actions"] == []

    home.hass.config.allowlist_external_dirs = {str(home.root)}
    assert not _branch(home.root).exists(), "no branch is provisioned before the check"
    done = await home.fix(ISSUE_WAITING, {"next_step_id": "retry"})
    assert done["type"] == FlowResultType.CREATE_ENTRY
    assert home.entry.runtime_data.stores.trust_available
    assert _calendar_view(home) == ("household",)
    record = _record(home.entry)
    assert record is not None and record.state is ConsentState.WITHDRAWN
    assert _branch(home.root).is_dir()
    assert home.issues == {ISSUE_CHANGES}


async def test_an_administrator_may_continue_without_the_storage(home: Home) -> None:
    """The records are taken as restored, only after an explicit confirmation."""
    copied = await home.backup()
    await _permit(home.admin, "household")
    await home.hass.async_block_till_done()
    home.hass.config.allowlist_external_dirs = set()
    await home.restore(copied)
    form = await home.fix(ISSUE_WAITING, {"next_step_id": "continue_without"}, {"confirm": False})
    assert form["errors"] == {"confirm": "confirm_required"}
    done = await process_repair_fix_flow(home.http, form["flow_id"], {"confirm": True})
    assert done["type"] == FlowResultType.CREATE_ENTRY
    await home.hass.async_block_till_done()
    assert _calendar_view(home) == ("household", "guest")
    assert integrity(home.trust)["checks"][0]["coverage"] == "continued_without"
    assert home.issues == {ISSUE_NOTICE, ISSUE_CONSENT}


@pytest.mark.parametrize("keep", [True, False])
async def test_a_reference_that_cannot_be_trusted_pauses_for_review(home: Home, keep: bool) -> None:
    """Scenario C; BW-REQ-2013, BW-REQ-2020: paused, nothing deleted, then decided."""
    copied = await home.backup()
    await _permit(home.admin, "household")
    assert (await _consent(home.admin, "withdraw"))["success"]
    await home.hass.async_block_till_done()
    home.log.write_bytes(home.log.read_bytes() + b"damaged\n")
    await home.restore(copied)
    assert home.issues == {ISSUE_NOTICE, ISSUE_PAUSED, ISSUE_CONSENT}
    # Everything stays on record, and none of it is in effect.
    record = _record(home.entry)
    assert record is not None and record.state is ConsentState.GRANTED
    assert voice_identity_consent(home.entry, SELF) is ConsentState.NOT_GIVEN
    assert {k[0] for k in paused(home.trust)} == {
        record.key,
        "function~calendar",
        "function~mail",
    }
    assert home.log.with_name(UNVERIFIED_FILE).read_bytes().endswith(b"damaged\n")
    assert b"damaged" not in home.log.read_bytes(), "a new reference was started"
    form = await home.fix(ISSUE_PAUSED)
    chosen = [f"function~{f}|view|guest" for f in ("calendar", "mail")] if keep else []
    done = await process_repair_fix_flow(home.http, form["flow_id"], {"turn_on": chosen})
    await home.hass.async_block_till_done()
    assert done["type"] == FlowResultType.CREATE_ENTRY
    assert _calendar_view(home) == (("household", "guest") if keep else ("household",))
    # A Person's own consent is never decided by an administrator's review.
    assert {k[0] for k in paused(home.trust)} == {record.key}
    assert (await _consent(home.admin, "withdraw"))["success"]
    assert not paused(home.trust) and home.issues == {ISSUE_NOTICE}


async def test_a_backup_from_before_this_protection_pauses_what_was_removed(home: Home) -> None:
    """Such a backup carries no mark and brings no key back, but the reference is there."""
    copied = await home.backup()
    copied[STORE_TRUST]["data"]["content"].pop("integrity")
    await _permit(home.admin, "household")
    await home.hass.async_block_till_done()
    await home.hass.config_entries.async_unload(home.entry.entry_id)
    data = {k: v for k, v in home.entry.data.items() if k != CONF_RESTORE_KEY}
    home.hass.config_entries.async_update_entry(home.entry, data=data)
    await home.restore(copied)
    assert home.issues == {ISSUE_NOTICE, ISSUE_PAUSED, ISSUE_CONSENT}
    assert {(k[0], k[2]) for k in paused(home.trust)} == {
        ("function~calendar", "guest"),
        ("function~mail", "guest"),
    }
    assert home.log.with_name(UNVERIFIED_FILE).is_file()


async def test_a_backup_that_never_finished_is_not_a_restore(home: Home) -> None:
    """Home Assistant stopped in the middle of a backup: nothing is reported."""
    await backup.async_pre_backup(home.hass)
    await _restart(home.hass, home.entry)
    assert integrity(home.trust)["backup"] is None and not home.issues
    assert home.entry.runtime_data.stores.trust_available


async def test_turning_voice_identity_off_survives_a_restore(home: Home) -> None:
    """A household setting turned down after the backup is turned down again."""
    copied = await home.backup()
    result = await _options(home.hass, home.entry, voice_identity_enabled=False)
    await home.hass.config_entries.options.async_configure(result["flow_id"], {"confirm": True})
    await home.hass.async_block_till_done()
    assert not _branch(home.root).exists()
    await home.restore(copied)
    assert not voice_identity_enabled(home.entry)
    assert not _branch(home.root).exists(), "its branch is not created again"
    assert home.issues == {ISSUE_CHANGES, ISSUE_CONSENT}
    form = await home.fix(ISSUE_CHANGES)
    assert "Voice Identity: turned off" in form["description_placeholders"]["changes"]


async def test_a_restore_removes_every_pin(home: Home) -> None:
    """BW-REQ-2573: the backup holds an old PIN, so nobody has one until they set it again."""
    pin = {"type": COMMAND_PIN_SAVE, "person_id": SELF}
    assert (await _ws(home.admin, {**pin, "pin": "4826"}))["success"]
    await home.hass.async_block_till_done()
    copied = await home.backup()
    assert (await _ws(home.admin, {**pin, "pin": "7391"}))["success"]
    await _permit(home.admin, "household")
    await home.hass.async_block_till_done()
    assert list(pins(home.entry)) == [SELF]
    await home.restore(copied)
    assert pins(home.entry) == {}


async def test_no_longer_keeping_recordings_survives_a_restore(home: Home) -> None:
    await _options(
        home.hass, home.entry, voice_identity_enabled=True, retain_enrollment_recordings="retain"
    )
    await home.hass.async_block_till_done()
    copied = await home.backup()
    await _options(home.hass, home.entry, voice_identity_enabled=True)
    await home.hass.async_block_till_done()
    await home.restore(copied)
    settings = home.entry.runtime_data.stores.household.document["content"]["settings"]
    assert settings["retain_enrollment_recordings"] == "delete"
    form = await home.fix(ISSUE_CHANGES)
    assert "Keeping voice recordings" in form["description_placeholders"]["changes"]


async def test_a_reference_that_cannot_be_written_is_retried(
    home: Home, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2019: the removal is in effect at once; the entry follows when it can."""
    before = home.log.read_bytes()

    def _full(*_args: Any, **_kwargs: Any) -> None:
        raise OSError("synthetic: no space")

    with monkeypatch.context() as patch:
        patch.setattr(restore_check, "_write", _full)
        await _permit(home.admin, "household")
        await home.hass.async_block_till_done()
        assert _calendar_view(home) == ("household",)
        assert home.issues == {ISSUE_REFERENCE} and home.log.read_bytes() == before
    await home.entry.runtime_data.external_storage.async_refresh()
    await home.hass.async_block_till_done()
    assert not home.issues and home.log.read_bytes().startswith(before)
    assert len(home.log.read_bytes()) > len(before)


async def test_a_lost_reference_is_started_again(home: Home) -> None:
    home.log.unlink()
    await _restart(home.hass, home.entry)
    assert home.log.is_file() and not home.issues


async def test_a_backup_never_fails_because_of_behaveswell(
    home: Home, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Home Assistant fails the whole backup if a hook raises, so these never do."""
    check = home.entry.runtime_data.restore

    async def _broken(*_args: Any) -> None:
        raise RuntimeError("synthetic")

    async def _slow() -> None:
        raise TimeoutError

    async def _unsaved(_change: Any) -> bool:
        return False

    with monkeypatch.context() as patch:
        patch.setattr(home.entry.runtime_data.stores, "on_trust_saved", None)
        patch.setattr(check, "async_flush", _slow)
        await backup.async_pre_backup(home.hass)
        assert "did not answer in time" in caplog.text
        patch.setattr(check, "_async_mark", _unsaved)
        await backup.async_pre_backup(home.hass)
        await backup.async_post_backup(home.hass)
        assert "could not mark" in caplog.text and "could not clear" in caplog.text
        patch.setattr(check, "async_backup_started", _broken)
        patch.setattr(check, "async_backup_finished", _broken)
        await backup.async_pre_backup(home.hass)
        await backup.async_post_backup(home.hass)
    assert "could not prepare" in caplog.text and "could not resume" in caplog.text


async def test_leaving_a_storage_location_removes_the_reference_once_confirmed(
    home: Home, monkeypatch: pytest.MonkeyPatch
) -> None:
    """BW-REQ-2022 (RM-9): said first, then done; the household's other files stay."""
    keep = home.root / "household.txt"
    keep.write_text("synthetic")
    result = await _options(home.hass, home.entry, voice_identity_enabled=False)
    options = home.hass.config_entries.options
    await options.async_configure(result["flow_id"], {"confirm": True})
    await home.hass.async_block_till_done()
    result = await _storage(home.hass, home.entry, "")
    refused = await options.async_configure(result["flow_id"], {"confirm": False})
    assert refused["errors"] == {"base": "storage_change_not_confirmed"}

    async def _unreachable(*_args: Any, **_kwargs: Any) -> None:
        raise OSError("synthetic")

    with monkeypatch.context() as patch:
        patch.setattr(
            home.entry.runtime_data.external_storage, "async_deprovision_capability", _unreachable
        )
        failed = await options.async_configure(result["flow_id"], {"confirm": True})
    assert failed["errors"] == {"base": "restore_reference_not_removed"}
    assert home.entry.options[CONF_EXTERNAL_STORAGE_PATH] and home.log.is_file()
    done = await options.async_configure(result["flow_id"], {"confirm": True})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await home.hass.async_block_till_done()
    assert not home.log.parent.exists() and keep.is_file()


@pytest.mark.parametrize("reachable", [True, False])
async def test_removing_the_integration_removes_the_reference(
    home: Home, reachable: bool, caplog: pytest.LogCaptureFixture
) -> None:
    if not reachable:
        home.hass.config.allowlist_external_dirs = set()
    await home.hass.config_entries.async_remove(home.entry.entry_id)
    await home.hass.async_block_till_done()
    assert home.log.exists() is not reachable
    assert ("folder is still there" in caplog.text) is not reachable
    assert not home.issues


async def test_diagnostics_report_the_check_and_never_its_key(home: Home) -> None:
    await home.restore(await home.backup())
    report = await async_get_config_entry_diagnostics(home.hass, home.entry)
    check = report["restore_check"]
    assert check["compared"] is True and check["pending"] is False
    assert check["reference_written"] is True and check["append_failed"] is False
    assert home.entry.data[CONF_RESTORE_KEY] not in str(report)


@pytest.mark.parametrize(
    ("issue", "step"),
    [
        (ISSUE_NOTICE, "confirm"),
        (ISSUE_WAITING, "init"),
        (ISSUE_WAITING, "retry"),
        (ISSUE_WAITING, "continue_without"),
        (ISSUE_PAUSED, "init"),
        (ISSUE_PAUSED, "choose"),
    ],
)
async def test_an_answered_issue_asks_nothing(home: Home, issue: str, step: str) -> None:
    """A fix flow whose issue was settled meanwhile changes nothing."""
    flow = await async_create_fix_flow(home.hass, issue, {"entry_id": home.entry.entry_id})
    flow.hass, flow.handler, flow.flow_id = home.hass, DOMAIN, "synthetic"
    before = copy.deepcopy(home.trust)
    result = await getattr(flow, f"async_step_{step}")({})
    assert result["reason"] == "already_resolved" and home.trust == before


async def test_a_decision_that_cannot_be_saved_is_said_and_stays_open(
    home: Home, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _forget_storage(home)
    await home.restore(await home.backup())
    _fail_trust_writes(home.entry, monkeypatch)
    failed = await home.fix(ISSUE_NOTICE, {})
    assert failed["reason"] == "storage_failed" and ISSUE_NOTICE in home.issues


async def test_a_setting_turned_down_is_saved_even_if_the_reference_is_not_told(
    home: Home, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """The household's own setting never waits for the restore protection."""
    _fail_trust_writes(home.entry, monkeypatch)
    await async_commit_settings(home.hass, home.entry, {CONF_VOICE_IDENTITY_ENABLED: False})
    assert not voice_identity_enabled(home.entry)
    assert "could not record a setting for a later restore check" in caplog.text
    with pytest.raises(ValueError):
        await async_commit_settings(home.hass, home.entry, {"unknown": True})


async def test_settings_are_refused_while_their_store_cannot_be_used(home: Home) -> None:
    await home.hass.config_entries.async_unload(home.entry.entry_id)
    with pytest.raises(CommissioningError):
        await async_commit_settings(home.hass, home.entry, {CONF_VOICE_IDENTITY_ENABLED: False})
