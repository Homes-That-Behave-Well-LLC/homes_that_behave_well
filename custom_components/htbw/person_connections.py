"""A Person's own calendars, lists and mailboxes (WP-25, CAP-022; DL-139, DL-242 to DL-244).

Foundation holds which external resource is a Person's own (DL-139). The association is an
access-granting record, so it lives in ``htbw.trust`` beside consent and the caretaker grants
(DEC-08, DL-193), is never recovered from a configuration copy, and keeps its history:

.. code-block:: text

    {"connections": {"connection~<hex>": {
        "type": "external_resource", "person": <native person id>, "kind": "calendars",
        "resource": "<entity registry id>", "status": "active" | "ended",
        "version": <opaque hex>, "connected": {"at", "actor"},
        "ended": null | {"at", "actor", "basis"}}}}

Rules this module enforces:

- **The Person or an administrator** (DL-244): the Person, signed in to their own Home
  Assistant account, or a Home Assistant administrator connects, disconnects and sees them.
  Anybody else is told neither what is connected nor whether anything is. Each record says
  who acted.
- **Who may not consent alone may not connect alone.** While a Person's consent is
  caretaker-managed (DL-234) they connect nothing new themselves; an administrator does it
  for them. They may always disconnect, because that only ever stops access.
- **Offered by role** (BW-REQ-2342, BW-REQ-2388): a kind is offered only while the Person's
  role may view or control its capability. Losing that keeps what is connected, without effect.
- **Nothing beyond the acting account.** Only an entity the account making the choice may
  already read in Home Assistant is offered to it.
- **One owner** (BW-REQ-2392): a resource is the Home's or one Person's. Sharing a Person's
  own with somebody else is a delegated grant's job, never a second connection.
- **Authored, never inferred, never replaced.** A missing resource stays connected and is
  shown unavailable. Disconnecting ends the record here and touches nothing at the provider.
- **Connecting is not authorization.** Operational Trust still decides every request.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.auth.models import User
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .authorization import SubjectRelationship, is_household_user, subject_relationship
from .const import STORE_TRUST
from .function_permissions import OPERATIONS, FunctionOutcome, evaluate_function
from .home_resources import home_resources
from .models import HTBWConfigEntry
from .person_setup import household_content
from .vocabulary import EXCLUDED_PLATFORMS, entity_capable

SECTION_CONNECTIONS = "connections"
CONNECTION_ID_PREFIX = "connection~"
TYPE_EXTERNAL_RESOURCE = "external_resource"
STATUS_ACTIVE = "active"
STATUS_ENDED = "ended"
ENDED_BY_PERSON = "disconnected"
ENDED_PERSON_REMOVED = "person_removed"
ENDED_SETUP_RESET = "setup_reset"
_ENDED_BASES = (ENDED_BY_PERSON, ENDED_PERSON_REMOVED, ENDED_SETUP_RESET)

# Each kind a Person may hold, named as Home resources name it, with the capability whose
# permission decides whether it is offered. In the order Person Setup shows them.
CONNECTION_KINDS: dict[str, str] = {"calendars": "calendar", "lists": "todo", "mailbox": "mail"}

ERR_NOT_AUTHORIZED = "connection_not_authorized"
ERR_CARETAKER = "connection_caretaker_required"
ERR_NOT_PERMITTED = "connection_not_permitted"
ERR_NOT_OFFERED = "connection_not_offered"
ERR_INVALID = "invalid_connections"
ERR_UNAVAILABLE = "connections_unavailable"
ERR_NOT_SAVED = "connections_not_saved"

# Who is acting, as the panel is told it.
ACCESS_SELF = "self"
ACCESS_ADMINISTRATOR = "administrator"
ACCESS_NONE = "none"

_FIELDS = {
    "type",
    "person",
    "kind",
    "resource",
    "status",
    "version",
    "connected",
    "ended",
}


class ConnectionsError(Exception):
    """A connection change that is not allowed or not saved; ``code`` says why."""

    def __init__(self, code: str) -> None:
        """Keep the error code."""
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class PersonConnection:
    """One stored connection, read-only."""

    key: str
    person_id: str
    kind: str
    resource: str
    active: bool
    version: str


def _event(raw: Any, fields: set[str]) -> bool:
    return (
        isinstance(raw, dict)
        and set(raw) == fields
        and all(isinstance(v, str) and v for v in raw.values())
    )


def connections(content: Mapping[str, Any]) -> list[PersonConnection]:
    """Every connection in ``htbw.trust`` content; ``ValueError`` if malformed (fail closed)."""
    stored = content.get(SECTION_CONNECTIONS, {})
    if not isinstance(stored, dict):
        raise ValueError(f"{SECTION_CONNECTIONS} must be a mapping")
    result: list[PersonConnection] = []
    owned: set[str] = set()
    for key, raw in stored.items():
        if (
            not isinstance(key, str)
            or not key.startswith(CONNECTION_ID_PREFIX)
            or not isinstance(raw, dict)
            or set(raw) != _FIELDS
            or raw["type"] != TYPE_EXTERNAL_RESOURCE
            or raw["kind"] not in CONNECTION_KINDS
            or raw["status"] not in (STATUS_ACTIVE, STATUS_ENDED)
            or not all(isinstance(raw[f], str) and raw[f] for f in ("person", "resource"))
            or not (isinstance(raw["version"], str) and raw["version"])
            or not _event(raw["connected"], {"at", "actor"})
        ):
            raise ValueError("Malformed connection")
        active = raw["status"] == STATUS_ACTIVE
        if active:
            if raw["ended"] is not None or raw["resource"] in owned:
                raise ValueError("Malformed or repeated active connection")
            owned.add(raw["resource"])
        elif (
            not _event(raw["ended"], {"at", "actor", "basis"})
            or raw["ended"]["basis"] not in _ENDED_BASES
        ):
            raise ValueError("Malformed ended connection")
        result.append(
            PersonConnection(
                key, raw["person"], raw["kind"], raw["resource"], active, raw["version"]
            )
        )
    return result


def connected_resources(content: Mapping[str, Any]) -> frozenset[str]:
    """Every resource that is some Person's own now, naming nobody; ``ValueError`` if malformed."""
    return frozenset(c.resource for c in connections(content) if c.active)


def _held(content: Mapping[str, Any], person_id: str) -> dict[str, list[str]]:
    held: dict[str, list[str]] = {kind: [] for kind in CONNECTION_KINDS}
    for connection in connections(content):
        if connection.active and connection.person_id == person_id:
            held[connection.kind].append(connection.resource)
    return held


def _end(raw: dict[str, Any], *, actor: str, at: str, basis: str) -> None:
    raw["status"] = STATUS_ENDED
    raw["version"] = uuid.uuid4().hex
    raw["ended"] = {"at": at, "actor": actor, "basis": basis}


def apply_connections(
    content: dict[str, Any],
    *,
    person_id: str,
    changes: Mapping[str, list[str]],
    allowed: Mapping[str, set[str]],
    actor: str,
    at: str,
) -> None:
    """Make each named kind exactly the chosen resources; other kinds are left as they were.

    ``allowed`` is what may be newly connected, by kind. What is already connected may
    always be kept or ended. Raises ``ConnectionsError``, having changed nothing, or
    ``ValueError`` if what is stored is malformed.
    """
    held = _held(content, person_id)
    taken = connected_resources(content)
    if not changes or not set(changes) <= set(CONNECTION_KINDS):
        raise ConnectionsError(ERR_INVALID)
    added: list[tuple[str, str]] = []
    for kind, chosen in changes.items():
        if len(set(chosen)) != len(chosen):
            raise ConnectionsError(ERR_INVALID)
        new = [r for r in chosen if r not in held[kind]]
        if not set(new) <= allowed.get(kind, set()) - taken:
            raise ConnectionsError(ERR_NOT_OFFERED)
        added.extend((kind, resource) for resource in new)
    section = content.setdefault(SECTION_CONNECTIONS, {})
    for raw in section.values():
        if (
            raw["status"] == STATUS_ACTIVE
            and raw["person"] == person_id
            and raw["kind"] in changes
            and raw["resource"] not in changes[raw["kind"]]
        ):
            _end(raw, actor=actor, at=at, basis=ENDED_BY_PERSON)
    for kind, resource in added:
        section[f"{CONNECTION_ID_PREFIX}{uuid.uuid4().hex}"] = {
            "type": TYPE_EXTERNAL_RESOURCE,
            "person": person_id,
            "kind": kind,
            "resource": resource,
            "status": STATUS_ACTIVE,
            "version": uuid.uuid4().hex,
            "connected": {"at": at, "actor": actor},
            "ended": None,
        }
    connections(content)


def end_for_people(
    content: dict[str, Any],
    person_ids: set[str],
    *,
    actor: str,
    at: str,
    basis: str = ENDED_PERSON_REMOVED,
) -> None:
    """End every active connection of these People: deleted, or their setup reset (DL-139)."""
    connections(content)
    for raw in content.get(SECTION_CONNECTIONS, {}).values():
        if raw["status"] == STATUS_ACTIVE and raw["person"] in person_ids:
            _end(raw, actor=actor, at=at, basis=basis)


# --- With Home Assistant -------------------------------------------------------------------


def _access(hass: HomeAssistant, user: User, person_id: str) -> str:
    """Whether this user acts as the Person, as an administrator, or not at all (DL-244)."""
    from .person_lifecycle import person_exists  # noqa: PLC0415

    if subject_relationship(hass, user, person_id) is SubjectRelationship.SELF:
        return ACCESS_SELF
    if is_household_user(user) and user.is_admin and person_exists(hass, person_id):
        return ACCESS_ADMINISTRATOR
    return ACCESS_NONE


def _permitted(
    household: Mapping[str, Any], trust: Mapping[str, Any], person_id: str, capability: str
) -> bool:
    """Whether the Person's role may view or control the capability."""
    return any(
        evaluate_function(
            household,
            trust,
            {capability: OPERATIONS},
            resolved_person_id=person_id,
            function=capability,
            operation=operation,
        ).outcome
        is FunctionOutcome.ROLE_PERMITS
        for operation in OPERATIONS
    )


def _readable(hass: HomeAssistant, user: User) -> dict[str, dict[str, dict[str, Any]]]:
    """What Home Assistant offers by kind, limited to what this account may already read."""
    result: dict[str, dict[str, dict[str, Any]]] = {kind: {} for kind in CONNECTION_KINDS}
    for entry in er.async_get(hass).entities.values():
        if (
            entry.disabled_by is not None
            or entry.hidden_by is not None
            or entry.platform in EXCLUDED_PLATFORMS
            or not user.permissions.check_entity(entry.entity_id, POLICY_READ)
        ):
            continue
        state = hass.states.get(entry.entity_id)
        for kind, capability in CONNECTION_KINDS.items():
            if entity_capable(hass, entry.entity_id, capability):
                result[kind][entry.id] = {
                    "name": (state.name if state else None)
                    or entry.name
                    or entry.original_name
                    or entry.entity_id,
                    "source": entry.platform,
                    "available": True,
                }
    return result


def connections_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any]:
    """The Person's connections, for the Person or an administrator.

    Anyone else gets ``access: none`` and nothing more.
    """
    # Imported here: person_lifecycle ends a deleted Person's connections with this module.
    from .person_lifecycle import self_consent_blocked, trust_content  # noqa: PLC0415

    access = _access(hass, user, person_id)
    if access == ACCESS_NONE:
        return {"available": True, "access": access}
    household = household_content(entry)
    trust = trust_content(entry.runtime_data.stores)
    if household is None or trust is None:
        return {"available": False, "access": access}
    try:
        held = _held(trust, person_id)
        taken = connected_resources(trust)
        homes = home_resources(household).resources
        permitted = {
            kind: _permitted(household, trust, person_id, capability)
            for kind, capability in CONNECTION_KINDS.items()
        }
    except ValueError:
        return {"available": False, "access": access}
    managed = access == ACCESS_SELF and self_consent_blocked(entry, person_id)
    readable = _readable(hass, user)
    registry = er.async_get(hass).entities
    kinds = []
    for kind in CONNECTION_KINDS:
        if not permitted[kind] and not held[kind]:
            continue
        choices: dict[str, dict[str, Any]] = {}
        if permitted[kind] and not managed:
            choices = {
                identifier: choice
                for identifier, choice in readable[kind].items()
                if identifier not in taken and identifier not in homes
            }
        for identifier in held[kind]:
            known = registry.get_entry(identifier)
            choices[identifier] = readable[kind].get(identifier) or {
                "name": (known.name or known.original_name or known.entity_id) if known else None,
                "source": known.platform if known else None,
                "available": False,
            }
        kinds.append(
            {
                "kind": kind,
                "permitted": permitted[kind],
                "chosen": held[kind],
                "choices": sorted(
                    ({"id": identifier, **choice} for identifier, choice in choices.items()),
                    key=lambda c: (str(c["name"] or "").casefold(), str(c["id"])),
                ),
            }
        )
    return {"available": True, "access": access, "caretaker_managed": managed, "kinds": kinds}


async def async_save_connections(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    changes: Mapping[str, list[str]],
) -> None:
    """Save the Person's connections: one verified ``htbw.trust`` write.

    Authority, role and ownership are evaluated inside the write, under the configuration
    lock the Home's resources are saved under too, so one resource never gains two owners.
    """
    from .person_lifecycle import self_consent_blocked, trust_content  # noqa: PLC0415

    def _require_access() -> str:
        if (access := _access(hass, user, person_id)) == ACCESS_NONE:
            raise ConnectionsError(ERR_NOT_AUTHORIZED)
        return access

    _require_access()
    stores = entry.runtime_data.stores
    if stores is None or trust_content(stores) is None or household_content(entry) is None:
        raise ConnectionsError(ERR_UNAVAILABLE)
    at = dt_util.utcnow().isoformat()

    def _change(content: dict[str, Any]) -> None:
        access = _require_access()
        household = household_content(entry)
        if household is None:
            raise ConnectionsError(ERR_UNAVAILABLE)
        homes = home_resources(household).resources
        held = _held(content, person_id)
        readable = _readable(hass, user)
        allowed: dict[str, set[str]] = {}
        for kind, chosen in changes.items():
            if kind not in CONNECTION_KINDS:
                raise ConnectionsError(ERR_INVALID)
            if set(chosen) <= set(held[kind]):
                continue  # Only keeps or ends, which is always allowed.
            if access == ACCESS_SELF and self_consent_blocked(entry, person_id):
                raise ConnectionsError(ERR_CARETAKER)
            if not _permitted(household, content, person_id, CONNECTION_KINDS[kind]):
                raise ConnectionsError(ERR_NOT_PERMITTED)
            allowed[kind] = set(readable[kind]) - homes
        apply_connections(
            content, person_id=person_id, changes=changes, allowed=allowed, actor=user.id, at=at
        )

    async with stores.configuration_lock:
        try:
            result = await stores.async_commit(STORE_TRUST, _change)
        except ValueError as err:
            raise ConnectionsError(ERR_UNAVAILABLE) from err
    if not result.verified:
        raise ConnectionsError(ERR_NOT_SAVED)
