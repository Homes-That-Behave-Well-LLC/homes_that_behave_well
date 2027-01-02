"""People for the BehavesWell Core panel (WP-20, CAP-020; Issue #267).

Home Assistant is authoritative for People and Users (DL-31, DL-166 clause 5): every Person
is read live from its native ``person`` entity, by its native identifier, and nothing is
copied or stored (foundation contract, *People boundary*: "Core stores person_id only and
reads the name live"). Creating, editing and deleting a Person, and adding a sign-in, are
Home Assistant's own commands, sent by the panel with the household's own session
(DL-149 Tier 1); Home Assistant enforces who may use each one (DL-227). BehavesWell Core
writes no Person record here. The Person's own Voice Identity consent (DL-56, WP-21, #225)
is held in ``htbw.trust`` and changed only through ``person_lifecycle``.

Results are minimized (Owner decision O3): no Home Assistant user identifier is ever
returned, only whether a Person is the caller's own. Sign-in details (whether a Person has
a Home Assistant account, its username, administrator and local-only settings) are
returned only to administrators, as Home Assistant's own user list (``config/auth/list``)
is administrator-only. A Person's Voice Identity readiness names the first unmet
prerequisite (``voice_enrollment``). The Person-specific steps (consent, an existing
Voiceprint, consent and when it was decided, deletion status and the actions offered) are shown
only to that Person, and to a caretaker only while the server finds current delegated
authority for them (DL-232 clauses 4 and 5; ``person_lifecycle.delegated_authority``): an
active relationship with standing and a DL-57 grant naming the operation (DL-233). Who
else may see a Person's information waits for policy and disclosure evaluation (WP-24)
and is never inferred from administrator status alone (core-object-experience-standard.md
section 8, L-6). Everyone else sees only the household-wide prerequisites.
"""

from __future__ import annotations

from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant, State

from .assets import assets
from .assist_pin import pin_view
from .authorization import (
    ATTR_PERSON_ID,
    ATTR_USER_ID,
    PERSON_DOMAIN,
    SubjectRelationship,
    subject_relationship,
)
from .consent import ConsentDecision, ConsentError, ConsentState, captured, summary
from .const import CONF_RETAIN_ENROLLMENT_RECORDINGS, RETENTION_RETAIN
from .delegated_access import CONSENT_OPERATIONS
from .household_roles import GUEST_ROLE, active_roles, caretaker_eligible_roles
from .models import HTBWConfigEntry
from .person_access import (
    ACCESS_CARETAKER,
    ACCESS_SELF,
    may_change,
    may_choose_caretakers,
    page_access,
)
from .person_lifecycle import (
    confirmation_needed,
    consent_paused,
    consent_waiting,
    delegated_authority,
    person_exists,
    read_consent,
    read_grants,
    restore_pending,
    self_consent_blocked,
)
from .person_reset import is_set_up
from .person_setup import (
    NO_SETUP,
    CaretakerRelationship,
    PersonSetup,
    caretaker_managed,
    household_content,
    inactive_reason,
    is_caretaker,
    people_setup,
    relationships,
)
from .storage import household_setting
from .tracker_evidence import tracker_view
from .voice_accuracy import accuracy_offer
from .voice_assistant_capture import assistants
from .voice_enrollment import (
    enrollment_offer,
    enrollment_readiness,
    household_enrollment_blocker,
)
from .voice_learning import learning_view

# Shown in place of a Person-specific Voice Identity step to anyone but that Person.
VOICE_IDENTITY_PRIVATE = "private"

# Home Assistant's own Person entity attributes (person/entity.py).
ATTR_DEVICE_TRACKERS = "device_trackers"
ATTR_EDITABLE = "editable"
ATTR_ENTITY_PICTURE = "entity_picture"
# Home Assistant's own sign-in provider: its credentials carry the username.
HOME_ASSISTANT_AUTH_PROVIDER = "homeassistant"


def _person_id(state: State) -> str | None:
    value = state.attributes.get(ATTR_PERSON_ID)
    return value if isinstance(value, str) and value else None


def _picture(state: State) -> str | None:
    value = state.attributes.get(ATTR_ENTITY_PICTURE)
    return value if isinstance(value, str) and value else None


def _trackers(state: State) -> list[str]:
    value = state.attributes.get(ATTR_DEVICE_TRACKERS)
    return [t for t in value if isinstance(t, str)] if isinstance(value, list) else []


def _summary(state: State, user: User) -> dict[str, Any]:
    summary: dict[str, Any] = {
        "person_id": _person_id(state),
        "name": state.name,
        "is_self": state.attributes.get(ATTR_USER_ID) == user.id,
        "picture": _picture(state),
        "device_trackers": len(_trackers(state)),
        # False for a Person defined in Home Assistant's YAML configuration.
        "editable": bool(state.attributes.get(ATTR_EDITABLE, False)),
    }
    if user.is_admin:
        summary["can_sign_in"] = bool(state.attributes.get(ATTR_USER_ID))
    return summary


def _people(hass: HomeAssistant) -> list[State]:
    return [state for state in hass.states.async_all(PERSON_DOMAIN) if _person_id(state)]


def list_people(hass: HomeAssistant, entry: HTBWConfigEntry, user: User) -> list[dict[str, Any]]:
    """Every native Person, by name. Read live; nothing is copied."""
    people = [_summary(state, user) for state in _people(hass)]
    for person in people:
        # Only for an administrator, and only when it can be read.
        if (set_up := is_set_up(hass, entry, user, person["person_id"])) is not None:
            person["set_up"] = set_up
    return sorted(people, key=lambda person: (person["name"].casefold(), person["person_id"]))


async def _account(hass: HomeAssistant, state: State) -> dict[str, Any]:
    """The Person's Home Assistant sign-in, as Home Assistant's user list shows it."""
    user_id = state.attributes.get(ATTR_USER_ID)
    if not isinstance(user_id, str) or not user_id:
        return {"linked": False}
    account = await hass.auth.async_get_user(user_id)
    if account is None:
        return {"linked": True, "found": False}
    username = next(
        (
            cred.data.get("username")
            for cred in account.credentials
            if cred.auth_provider_type == HOME_ASSISTANT_AUTH_PROVIDER
        ),
        None,
    )
    return {
        "linked": True,
        "found": True,
        "name": account.name,
        "username": username,
        "administrator": account.is_admin,
        "local_only": account.local_only,
        "active": account.is_active,
    }


def person_names(hass: HomeAssistant) -> dict[str, str]:
    names: dict[str, str] = {}
    for state in _people(hass):
        if (pid := _person_id(state)) is not None:
            names[pid] = state.name
    return names


def _attribute(hass: HomeAssistant, result: dict[str, Any]) -> None:
    """Name the caretaker who recorded the current state, read live (never stored)."""
    decided_by = result.get("decided_by")
    if isinstance(decided_by, dict) and decided_by.get("caretaker"):
        decided_by["name"] = person_names(hass).get(decided_by["caretaker"])


def _own_consent(
    entry: HTBWConfigEntry, person_id: str, hass: HomeAssistant | None = None
) -> dict[str, Any]:
    """The Person's own consent, deletion status and the decisions open to them now."""
    available, record = read_consent(entry, person_id)
    if not available:
        # The trust Store cannot be read: unknown, and nothing can be decided (C3).
        # Withdrawing is never held up by a restore check (DL-190).
        return {
            "state": "unknown",
            "decided_at": None,
            "deletion": None,
            "restore_check": restore_pending(entry),
            "actions": ["withdraw"] if consent_waiting(entry, person_id) else [],
        }
    result = summary(record)
    if hass is not None:
        _attribute(hass, result)
    state = ConsentState(result["state"])
    outstanding = record is not None and record.deletion_outstanding
    # A Person who requires a caretaker does not give or decline consent alone (DL-231).
    caretaker = self_consent_blocked(entry, person_id)
    result["caretaker_required"] = caretaker
    actions: list[str] = []
    if state is not ConsentState.GRANTED and not outstanding and not caretaker:
        actions.append("grant")
    result["confirm"] = confirmation_needed(entry, record)
    result["paused"] = consent_paused(entry, record)
    if result["confirm"] and not caretaker:
        actions.append("confirm")
    if state is ConsentState.GRANTED:
        actions.append("withdraw")
    if outstanding:
        actions.append("retry_deletion")
    result["actions"] = actions
    # Consent discloses the household's recording retention (DL-145 SS3; identity
    # contract, *Consent and retention at handoff*).
    retained = household_setting(entry, CONF_RETAIN_ENROLLMENT_RECORDINGS) == RETENTION_RETAIN
    result["recordings"] = "retain" if retained else "delete"
    return result


def _delegated_consent(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any] | None:
    """The consent a caretaker may manage now, or None (DL-232 clauses 4 and 5).

    Shown only when the server finds current authority for at least one decision the
    state allows; the same check runs again when the decision is sent. A former
    caretaker, an unrelated member or an administrator by that flag gets None.
    """
    available, record = read_consent(entry, person_id)
    if not available:
        return None
    result = summary(record)
    state = ConsentState(result["state"])
    outstanding = record is not None and record.deletion_outstanding
    offered: list[ConsentDecision] = []
    if state is not ConsentState.GRANTED and not outstanding:
        offered.append(ConsentDecision.GRANT)
    result["confirm"] = confirmation_needed(entry, record)
    result["paused"] = consent_paused(entry, record)
    if result["confirm"]:
        offered.append(ConsentDecision.CONFIRM)
    if state is ConsentState.GRANTED:
        offered.append(ConsentDecision.WITHDRAW)
    actions: list[str] = []
    for decision in offered:
        try:
            delegated_authority(hass, entry, user, person_id, decision)
        except ConsentError:
            continue
        actions.append(decision.value)
    if not actions:
        return None
    _attribute(hass, result)
    result["actions"] = actions
    result["delegated"] = True
    retained = household_setting(entry, CONF_RETAIN_ENROLLMENT_RECORDINGS) == RETENTION_RETAIN
    result["recordings"] = "retain" if retained else "delete"
    return result


def _enrollment(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any]:
    """Whether this user may start Voice Enrollment now, and if not, why (DL-263)."""
    offer = enrollment_offer(hass, entry, user, person_id)
    return {
        "available": offer.available,
        "allowed": offer.allowed,
        "blocker": offer.blocker.value if offer.blocker is not None else None,
    }


def _assistants(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> list[dict[str, Any]]:
    """The voice assistants this user may record the phrases with (DL-267), or none."""
    if not enrollment_offer(hass, entry, user, person_id).available:
        return []
    return [
        {"entity_id": a.entity_id, "name": a.name, "area": a.area} for a in assistants(hass, user)
    ]


def _enrolled(entry: HTBWConfigEntry, person_id: str) -> bool | None:
    """Whether the App has the Person's Voiceprint; None while it can't say.

    Told apart from why enrolling isn't available, so a Minor whose caretaker has stepped down
    still sees that they are enrolled (DL-264).
    """
    evidence = entry.runtime_data.voice_evidence
    return evidence.voiceprint_exists(person_id) if evidence is not None else None


def _progress(entry: HTBWConfigEntry, person_id: str) -> dict[str, Any]:
    """Whether phrases are saved one at a time, and how far an unfinished enrollment got."""
    evidence = entry.runtime_data.voice_evidence
    unfinished = evidence.unfinished(person_id) if evidence is not None else None
    return {
        "resumable": evidence is not None and evidence.resumable(),
        "saved": unfinished.saved_recordings if unfinished is not None else 0,
        "expires_at": unfinished.expires_at if unfinished is not None else None,
    }


def _captured(hass: HomeAssistant, entry: HTBWConfigEntry, person_id: str) -> list[dict[str, Any]]:
    """What the phrases were recorded with, and by which caretaker, if one did it.

    Phrases alike are counted together, in the order they were first used.
    """
    names = person_names(hass)
    found: dict[tuple[Any, ...], dict[str, Any]] = {}
    for phrase in captured(read_consent(entry, person_id)[1]):
        caretaker = phrase.get("caretaker")
        key = (phrase.get("channel"), phrase.get("microphone"), caretaker)
        entry_view = found.setdefault(
            key,
            {
                "channel": key[0],
                "microphone": key[1],
                "by_caretaker": caretaker is not None,
                "caretaker": names.get(caretaker) if caretaker else None,
                "phrases": 0,
            },
        )
        entry_view["phrases"] += 1
    return list(found.values())


def _voice_identity(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any]:
    if subject_relationship(hass, user, person_id) is SubjectRelationship.SELF:
        readiness = enrollment_readiness(entry, person_id)
        return {
            "enrollment": _enrollment(hass, entry, user, person_id),
            "assistants": _assistants(hass, entry, user, person_id),
            "enrolled": _enrolled(entry, person_id),
            "progress": _progress(entry, person_id),
            "captured": _captured(hass, entry, person_id),
            "accuracy": accuracy_offer(hass, entry, user, person_id),
            "learning": learning_view(hass, entry, user, person_id),
            "blocker": readiness.blocker.value if readiness.blocker is not None else None,
            "consent": _own_consent(entry, person_id, hass),
        }
    if (delegated := _delegated_consent(hass, entry, user, person_id)) is not None:
        household = household_enrollment_blocker(entry)
        return {
            "enrollment": _enrollment(hass, entry, user, person_id),
            "assistants": _assistants(hass, entry, user, person_id),
            "enrolled": _enrolled(entry, person_id),
            "progress": _progress(entry, person_id),
            "captured": _captured(hass, entry, person_id),
            "accuracy": accuracy_offer(hass, entry, user, person_id),
            "learning": learning_view(hass, entry, user, person_id),
            "blocker": household.value if household is not None else None,
            "consent": delegated,
        }
    household = household_enrollment_blocker(entry)
    return {"blocker": household.value if household is not None else VOICE_IDENTITY_PRIVATE}


def _setup_view(
    setups: dict[str, PersonSetup], records: list[CaretakerRelationship], person_id: str
) -> dict[str, Any]:
    setup = setups.get(person_id, NO_SETUP)
    return {
        "household_role": setup.household_role,
        "minor": setup.minor,
        # The earlier stored Needs a Caretaker mark: shown so it can be cleared (DL-234).
        "requires_caretaker": setup.requires_caretaker,
        # Derived: a Minor, an active caretaker assignment, or that mark (DL-234).
        "caretaker_required": caretaker_managed(setups, records, person_id),
    }


def _care(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any]:
    """Person Setup and caretaker relationships (DL-231), for whoever may see the page (DL-262).

    Both projections, the Person's caretakers and whom the Person cares for, read the
    one relationship record set (DL-71). Names are read live; no user identifier is
    returned. Every relationship says whether it gives caretaker standing now and, if
    not, why, and which operations its DL-57 grant names (DL-233); its authority is in
    effect only with both. Whether the Person is a caretaker is derived from their active
    assignments, never stored (DL-232 clause 1), and receiving care never bars it
    (clause 2). An unreadable ``htbw.trust`` shows no operations (``grants_available``).
    """
    content = household_content(entry)
    try:
        setups = people_setup(content) if content is not None else {}
        records = relationships(content) if content is not None else []
        eligible = caretaker_eligible_roles(content if content is not None else {})
        held_assets = assets(content if content is not None else {})
    except ValueError:
        return {"available": False}
    names = person_names(hass) | {a.asset_id: a.name for a in held_assets.values()}
    held = read_grants(entry)
    in_force = {g.relationship_id: g for g in held or [] if g.active}

    def _exists(pid: str) -> bool:
        return person_exists(hass, pid)

    def _view(record: Any, other: str) -> dict[str, Any]:
        reason = inactive_reason(record, setups, _exists, eligible) if record.active else None
        view: dict[str, Any] = {
            "relationship_id": record.key,
            "kind": record.subject_kind if other == record.subject_id else "person",
            "person_id": other,
            "name": names.get(other),
            "scopes": list(record.scopes),
            "status": record.status.value,
            "standing": record.active and reason is None,
            "inactive_reason": reason.value if reason is not None else None,
            "assigned_at": record.assigned["at"],
            "revoked_at": record.revoked["at"] if record.revoked else None,
            "revoked_basis": record.revoked["basis"] if record.revoked else None,
        }
        grant = in_force.get(record.key) if record.active and record.for_person else None
        view["operations"] = list(grant.operations) if grant is not None else []
        view["permissions_changed_at"] = grant.changed_at if grant is not None else None
        # Assigning a Person's caretaker gives them the Voice Identity consent operations
        # (DL-235). False for a caretaker assigned before that, or whose grant could not
        # be saved: the administrator can give it from the same card.
        view["consent_responsibility"] = set(CONSENT_OPERATIONS) <= set(view["operations"])
        # Authority is in effect only with standing and a grant naming an operation.
        view["delegated_authority"] = (
            "established" if view["standing"] and view["operations"] else "not_established"
        )
        return view

    care: dict[str, Any] = {
        "available": True,
        "setup": _setup_view(setups, records, person_id),
        "caretakers": [
            _view(r, r.caretaker_id) for r in records if r.for_person and r.subject_id == person_id
        ],
        "caretaker_of": [
            _view(r, r.subject_id) for r in records if r.caretaker_id == person_id and r.active
        ],
        "is_caretaker": is_caretaker(records, person_id),
        "grants_available": held is not None,
    }
    # The household's own roles, from Entire Home > Setup (DL-235): stable identifiers, with the
    # household's name for each (None: a seeded role's default name). Shown to whoever sees
    # this card, so a renamed role reads the same everywhere.
    try:
        care["roles"] = [
            {"role_id": r.role_id, "name": r.name, "caretaker_eligible": r.caretaker_eligible}
            for r in active_roles(content if content is not None else {})
        ]
        # A Person with no role saved has the Guest role (DL-237).
        care["default_role"] = GUEST_ROLE
    except ValueError:
        return {"available": False}
    # Whether the viewer may change this page, except the Role and Minor (DL-262).
    care["can_change"] = may_change(hass, entry, user, person_id)
    care["can_choose_caretakers"] = may_choose_caretakers(hass, entry, user, person_id)
    if care["can_choose_caretakers"]:
        # Exactly what assigning a caretaker gives (DL-235), so the card can say so and
        # give it to a caretaker assigned before.
        care["consent_operations"] = list(CONSENT_OPERATIONS)
        # Choosing a caretaker is what says the Person has one (DL-234). A caretaker of a
        # Person is another Person whose role is caretaker-eligible and who is not a Minor
        # (DL-237).
        assigned = {
            r.caretaker_id
            for r in records
            if r.active and r.for_person and r.subject_id == person_id
        }
        care["candidates"] = sorted(
            (
                {"person_id": pid, "name": name}
                for pid, name in names.items()
                if pid != person_id
                and pid not in assigned
                and setups.get(pid, NO_SETUP).effective_role in eligible
                and not setups.get(pid, NO_SETUP).minor
            ),
            key=lambda c: (str(c["name"]).casefold(), c["person_id"]),
        )
    return care


async def get_person(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any] | None:
    """One native Person, its Home Assistant attributes and Voice Identity entry point.

    Read only; None if Home Assistant has no such Person.
    """
    state = next((s for s in _people(hass) if _person_id(s) == person_id), None)
    if state is None:
        return None
    trackers = []
    for entity_id in _trackers(state):
        tracker = hass.states.get(entity_id)
        trackers.append({"entity_id": entity_id, "name": tracker.name if tracker else None})
    person: dict[str, Any] = {
        **_summary(state, user),
        # Home Assistant's own presence for the Person (home, not_home, a zone, unknown),
        # as every Home Assistant user already sees it.
        "presence": state.state,
        "device_trackers": trackers,
        "voice_identity": _voice_identity(hass, entry, user, person_id),
    }
    if user.is_admin or page_access(hass, entry, user, person_id) in (
        ACCESS_SELF,
        ACCESS_CARETAKER,
    ):
        person["care"] = _care(hass, entry, user, person_id)
        # Which of their trackers may help recognize them (DL-271); private to others.
        person["tracker_evidence"] = tracker_view(hass, entry, user, person_id)
        # Whether they have a PIN for shared screens (DL-287); never the PIN.
        person["assist_pin"] = pin_view(hass, entry, user, person_id)
    if user.is_admin:
        person["account"] = await _account(hass, state)
        # Remove BehavesWell Setup, while there is something to remove (DL-228, DL-244).
        set_up = is_set_up(hass, entry, user, person_id)
        person["reset_offered"] = set_up is True
        if set_up is not None:
            person["set_up"] = set_up
    return person
