"""A Person's own devices and services (WP-25, CAP-022; DL-139, DL-242 to DL-244, DL-247).

Foundation holds which external resource is a Person's own (DL-139). The association is an
access-granting record, so it lives in ``htbw.trust`` beside consent and the caretaker grants
(DEC-08, DL-193), is never recovered from a configuration copy, and keeps its history. Each
is set up as a Room's vocabulary is: the category, what it is called, then what belongs to it.
One record is one resource under one name:

.. code-block:: text

    {"connections": {"connection~<hex>": {
        "type": "external_resource", "person": <native person id>,
        "capability": "<capability id>", "name": "<what it is called>",
        "resource": "<registry id>", "status": "active" | "ended",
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
- **What belongs to People** (DL-246, DL-247): a capability the household gave to People, else
  one that is a Person's by nature or by Home Assistant's category. AI is not among them: it
  answers through the Home's AI source.
- **Offered by role** (BW-REQ-2342, BW-REQ-2388): a capability is offered only while the
  Person's role may view or control it. Losing that keeps what is connected, without effect.
- **Nothing beyond the acting account.** Only what the account making the choice may already
  read in Home Assistant is offered to it.
- **One owner** (BW-REQ-2392): a resource is the Home's or one Person's. Sharing a Person's
  own with somebody else is a delegated grant's job, never a second connection.
- **A name is only a name.** Renaming keeps the record; it neither starts nor ends access.
- **Authored, never inferred, never replaced.** A missing resource stays connected and is
  shown unavailable. Disconnecting ends the record here and touches nothing at the provider.
- **Connecting is not authorization.** Operational Trust still decides every request.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Set
from dataclasses import dataclass
from typing import Any

from homeassistant.auth.models import User
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .capability_catalog import async_capability_names
from .const import STORE_TRUST
from .function_permissions import OPERATIONS, FunctionOutcome, evaluate_function
from .home_resources import (
    ERR_INVALID as VOCABULARY_INVALID,
)
from .home_resources import (
    ERR_NOT_OFFERED as VOCABULARY_NOT_OFFERED,
)
from .home_resources import (
    HomeResourceError,
    NamedResources,
    checked_vocabulary,
    home_resources,
    owner_offers,
)
from .models import HTBWConfigEntry
from .person_setup import household_content
from .placement import placements
from .security_levels import drop_unheld
from .vocabulary import CONF_ALSO_CALLED, SCOPE_PERSON, also_called_field, stored_also_called

SECTION_CONNECTIONS = "connections"
CONNECTION_ID_PREFIX = "connection~"
TYPE_EXTERNAL_RESOURCE = "external_resource"
STATUS_ACTIVE = "active"
STATUS_ENDED = "ended"
ENDED_BY_PERSON = "disconnected"
ENDED_PERSON_REMOVED = "person_removed"
ENDED_SETUP_RESET = "setup_reset"
ENDED_RESTORE_CHECK = "restore_check"  # Ended again after a restore (DL-190).
ENDED_CAPABILITY_MOVED = "capability_moved"  # Its capability now belongs elsewhere (DL-276).
_ENDED_BASES = (
    ENDED_BY_PERSON,
    ENDED_PERSON_REMOVED,
    ENDED_SETUP_RESET,
    ENDED_RESTORE_CHECK,
    ENDED_CAPABILITY_MOVED,
)

ERR_NOT_AUTHORIZED = "connection_not_authorized"
ERR_CARETAKER = "connection_caretaker_required"
ERR_NOT_PERMITTED = "connection_not_permitted"
ERR_NOT_OFFERED = "connection_not_offered"
ERR_INVALID = "invalid_connections"
ERR_UNAVAILABLE = "connections_unavailable"
ERR_NOT_SAVED = "connections_not_saved"

# Who is acting, as the panel is told it.

_FIELDS = {
    "type",
    "person",
    "capability",
    "name",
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
    capability: str
    name: str
    resource: str
    active: bool
    version: str
    also_called: tuple[str, ...] = ()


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
    owner: dict[str, str] = {}
    called: dict[tuple[str, str], tuple[str, str]] = {}
    seen: set[tuple[str, str, str]] = set()
    for key, raw in stored.items():
        if (
            not isinstance(key, str)
            or not key.startswith(CONNECTION_ID_PREFIX)
            or not isinstance(raw, dict)
            or set(raw) - {CONF_ALSO_CALLED} != _FIELDS
            or raw["type"] != TYPE_EXTERNAL_RESOURCE
            or raw["status"] not in (STATUS_ACTIVE, STATUS_ENDED)
            or not all(
                isinstance(raw[f], str) and raw[f]
                for f in ("person", "capability", "name", "resource", "version")
            )
            or not _event(raw["connected"], {"at", "actor"})
        ):
            raise ValueError("Malformed connection")
        try:
            others = stored_also_called(raw)
        except TypeError as err:
            raise ValueError("Malformed connection") from err
        active = raw["status"] == STATUS_ACTIVE
        if active:
            # One owner for each resource, one capability for each of a Person's names, and
            # one record for a resource under a name.
            person, key_name = raw["person"], raw["name"].casefold()
            group = (raw["capability"], raw["name"])
            record = (person, key_name, raw["resource"])
            if (
                raw["ended"] is not None
                or owner.setdefault(raw["resource"], person) != person
                or called.setdefault((person, key_name), group) != group
                or record in seen
            ):
                raise ValueError("Malformed or repeated active connection")
            seen.add(record)
        elif (
            not _event(raw["ended"], {"at", "actor", "basis"})
            or raw["ended"]["basis"] not in _ENDED_BASES
        ):
            raise ValueError("Malformed ended connection")
        result.append(
            PersonConnection(
                key,
                raw["person"],
                raw["capability"],
                raw["name"],
                raw["resource"],
                active,
                raw["version"],
                others,
            )
        )
    return result


def connected_resources(content: Mapping[str, Any]) -> frozenset[str]:
    """Every resource that is some Person's own now, naming nobody; ``ValueError`` if malformed."""
    return frozenset(c.resource for c in connections(content) if c.active)


def held_vocabulary(content: Mapping[str, Any], person_id: str) -> list[NamedResources]:
    """What the Person has connected, as named groups in the order of their names."""
    groups: dict[tuple[str, str], list[str]] = {}
    others: dict[tuple[str, str], tuple[str, ...]] = {}
    for connection in connections(content):
        if connection.active and connection.person_id == person_id:
            key = (connection.name, connection.capability)
            groups.setdefault(key, []).append(connection.resource)
            others[key] = connection.also_called or others.get(key, ())
    return [
        NamedResources(name, capability, tuple(resources), others[name, capability])
        for (name, capability), resources in sorted(
            groups.items(), key=lambda item: item[0][0].casefold()
        )
    ]


def _drop_levels(content: dict[str, Any]) -> None:
    """A Person's security level goes when the service stops being theirs (DL-248)."""
    drop_unheld(content, {(c.person_id, c.resource) for c in connections(content) if c.active})


def _end(raw: dict[str, Any], *, actor: str, at: str, basis: str) -> None:
    raw["status"] = STATUS_ENDED
    raw["version"] = uuid.uuid4().hex
    raw["ended"] = {"at": at, "actor": actor, "basis": basis}


def apply_connections(
    content: dict[str, Any],
    *,
    person_id: str,
    vocabulary: list[dict[str, Any]],
    allowed: Mapping[str, Set[str]],
    actor: str,
    at: str,
) -> None:
    """Make what the Person has connected exactly this vocabulary.

    ``allowed`` is what may be newly connected, by capability. What is already connected may
    always be kept, renamed or ended. Raises ``ConnectionsError``, having changed nothing, or
    ``ValueError`` if what is stored is malformed.
    """
    held = held_vocabulary(content, person_id)
    mine = {resource for group in held for resource in group.resources}
    others = connected_resources(content) - mine
    try:
        groups = checked_vocabulary(
            vocabulary, held, {c: set(ids) - others for c, ids in allowed.items()}
        )
    except HomeResourceError as err:
        codes = {VOCABULARY_INVALID: ERR_INVALID, VOCABULARY_NOT_OFFERED: ERR_NOT_OFFERED}
        raise ConnectionsError(codes.get(err.code, err.code)) from err
    wanted = [(g["capability"], r, g["name"]) for g in groups for r in g["resources"]]
    section = content.setdefault(SECTION_CONNECTIONS, {})
    unmatched = []
    for raw in section.values():
        if raw["status"] == STATUS_ACTIVE and raw["person"] == person_id:
            if (same := (raw["capability"], raw["resource"], raw["name"])) in wanted:
                wanted.remove(same)
            else:
                unmatched.append(raw)
    for raw in unmatched:
        renamed = next((w for w in wanted if w[:2] == (raw["capability"], raw["resource"])), None)
        if renamed is None:
            _end(raw, actor=actor, at=at, basis=ENDED_BY_PERSON)
        else:
            wanted.remove(renamed)
            raw["name"] = renamed[2]
            raw["version"] = uuid.uuid4().hex
    for capability, resource, name in wanted:
        section[f"{CONNECTION_ID_PREFIX}{uuid.uuid4().hex}"] = {
            "type": TYPE_EXTERNAL_RESOURCE,
            "person": person_id,
            "capability": capability,
            "name": name,
            "resource": resource,
            "status": STATUS_ACTIVE,
            "version": uuid.uuid4().hex,
            "connected": {"at": at, "actor": actor},
            "ended": None,
        }
    # Every record of a name carries its other names, so whichever is kept still has them.
    called = {(g["capability"], g["name"]): g.get(CONF_ALSO_CALLED, []) for g in groups}
    for raw in section.values():
        if raw["status"] == STATUS_ACTIVE and raw["person"] == person_id:
            names = called[raw["capability"], raw["name"]]
            if names != raw.get(CONF_ALSO_CALLED, []):
                raw["version"] = uuid.uuid4().hex
            raw.pop(CONF_ALSO_CALLED, None)
            raw.update(also_called_field(names))
    _drop_levels(content)


def end_after_restore(content: dict[str, Any], key: str, *, actor: str, at: str) -> None:
    """End one connection again: it was ended after the restored backup was made."""
    _end(content[SECTION_CONNECTIONS][key], actor=actor, at=at, basis=ENDED_RESTORE_CHECK)
    _drop_levels(content)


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
    _drop_levels(content)


def end_for_capabilities(
    content: dict[str, Any], capabilities: Set[str], *, actor: str, at: str
) -> None:
    """End every active connection of these capabilities: they no longer belong to People."""
    connections(content)
    for raw in content.get(SECTION_CONNECTIONS, {}).values():
        if raw["status"] == STATUS_ACTIVE and raw["capability"] in capabilities:
            _end(raw, actor=actor, at=at, basis=ENDED_CAPABILITY_MOVED)
    _drop_levels(content)


# --- With Home Assistant -------------------------------------------------------------------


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


def _may_read(hass: HomeAssistant, user: User, identifier: str) -> bool:
    """Whether this account may already read the resource; a device, everything it provides."""
    registry = er.async_get(hass)
    if (entry := registry.entities.get_entry(identifier)) is not None:
        return user.permissions.check_entity(entry.entity_id, POLICY_READ)
    return user.permissions.access_all_entities(POLICY_READ) or all(
        user.permissions.check_entity(provided.entity_id, POLICY_READ)
        for provided in er.async_entries_for_device(registry, identifier)
    )


def connections_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any]:
    """The Person's own vocabulary, for whoever may see their page, as a Place's is given.

    Anyone else gets ``access: none`` and nothing more.
    """
    # Imported here: person_lifecycle ends a deleted Person's connections with this module,
    # and subjects reads what these modules hold.
    from .person_access import (  # noqa: PLC0415
        ACCESS_NONE,
        ACCESS_SELF,
        is_administrator,
        page_access,
    )
    from .person_lifecycle import page_looked_after, trust_content  # noqa: PLC0415
    from .subjects import owner_setup  # noqa: PLC0415

    access = page_access(hass, entry, user, person_id)
    if access == ACCESS_NONE:
        return {"available": True, "access": access}
    household = household_content(entry)
    trust = trust_content(entry.runtime_data.stores)
    if household is None or trust is None:
        return {"available": False, "access": access}
    managed = (
        access == ACCESS_SELF and not is_administrator(user) and page_looked_after(entry, person_id)
    )
    try:
        held = held_vocabulary(trust, person_id)
        mine = {resource for group in held for resource in group.resources}
        taken = (connected_resources(trust) - mine) | home_resources(household).resources
        setup = owner_setup(
            hass,
            held,
            placements(household),
            None if managed else taken,
            scope=SCOPE_PERSON,
            permitted=lambda capability: _permitted(household, trust, person_id, capability),
            readable=lambda identifier: _may_read(hass, user, identifier),
        )
    except ValueError:
        return {"available": False, "access": access}
    return {
        "available": True,
        "access": access,
        "caretaker_managed": managed,
        **setup,
    }


async def async_connections_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, person_id: str
) -> dict[str, Any]:
    """``connections_view`` with Home Assistant's own name for each derived capability."""
    from .capability_moves import async_capability_context  # noqa: PLC0415

    view = connections_view(hass, entry, user, person_id)
    if "vocabulary" in view:
        held = [group["capability"] for group in view["vocabulary"]]
        view["capability_names"] = await async_capability_names(
            hass, [*view["capability_ids"], *held]
        )
        view |= await async_capability_context(hass, entry, view)
    return view


async def async_save_connections(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    person_id: str,
    vocabulary: list[dict[str, Any]],
) -> None:
    """Save the Person's connections: one verified ``htbw.trust`` write.

    Authority, role and ownership are evaluated inside the write, under the configuration
    lock the Home's resources are saved under too, so one resource never gains two owners.
    """
    from .person_access import (  # noqa: PLC0415
        ACCESS_NONE,
        ACCESS_SELF,
        is_administrator,
        page_access,
    )
    from .person_lifecycle import page_looked_after, trust_content  # noqa: PLC0415

    def _require_access(trust: Mapping[str, Any] | None = None) -> str:
        if (access := page_access(hass, entry, user, person_id, trust)) == ACCESS_NONE:
            raise ConnectionsError(ERR_NOT_AUTHORIZED)
        return access

    _require_access()
    stores = entry.runtime_data.stores
    if stores is None or trust_content(stores) is None or household_content(entry) is None:
        raise ConnectionsError(ERR_UNAVAILABLE)
    at = dt_util.utcnow().isoformat()

    def _change(content: dict[str, Any]) -> None:
        access = _require_access(content)
        household = household_content(entry)
        if household is None:
            raise ConnectionsError(ERR_UNAVAILABLE)
        kept = {(g.capability, r) for g in held_vocabulary(content, person_id) for r in g.resources}
        new = {
            g["capability"]
            for g in vocabulary
            for r in g["resources"]
            if (g["capability"], r) not in kept
        }
        # Somebody with a caretaker leaves all of it to them, an administrator aside (DL-264).
        if (
            access == ACCESS_SELF
            and not is_administrator(user)
            and page_looked_after(entry, person_id)
        ):
            raise ConnectionsError(ERR_CARETAKER)
        if not all(_permitted(household, content, person_id, capability) for capability in new):
            raise ConnectionsError(ERR_NOT_PERMITTED)
        homes = home_resources(household).resources
        offers = owner_offers(hass, placements(household), SCOPE_PERSON) if new else {}
        apply_connections(
            content,
            person_id=person_id,
            vocabulary=vocabulary,
            allowed={
                capability: {
                    r for r in offers.get(capability, set()) - homes if _may_read(hass, user, r)
                }
                for capability in new
            },
            actor=user.id,
            at=at,
        )

    async with stores.configuration_lock:
        try:
            result = await stores.async_commit(STORE_TRUST, _change)
        except ValueError as err:
            raise ConnectionsError(ERR_UNAVAILABLE) from err
    if not result.verified:
        raise ConnectionsError(ERR_NOT_SAVED)
