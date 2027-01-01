"""The Operational Trust question where something is set up (WP-24, CAP-023; DL-259).

One reader and one writer for every place something is set up: the Home (Entire Home > Setup), a
Room or Merged Place, a Person, and Guest. What is asked is in ``security_levels``; this finds
what each of them has.

- **Administrators change it** for the Home, Rooms and Guest. A Person's own is changed by
  whoever may change their page (``person_access``, DL-262), and nobody else sees it.
- **General Knowledge** has no device or service of its own: each Person and Guest the role
  permits has one entry. So have the Home's energy, and Room Posture in a Place that uses it.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .commissioning import (
    Holder,
    load_holder,
    merged_record,
    merged_records,
    parse_merged,
    place_holders,
    place_record_for,
    place_records,
    union_groups,
)
from .const import STORE_TRUST
from .conversation_agents import permitted
from .home_resources import NamedResources, home_resources
from .models import HTBWConfigEntry
from .person_access import ACCESS_NONE, is_administrator, may_change, page_access
from .person_connections import held_vocabulary
from .person_lifecycle import trust_content
from .person_setup import household_content
from .placement import placements
from .posture_control import live_capabilities, participating_places
from .security_levels import (
    ERR_INVALID,
    ERR_NOT_ADMIN,
    ERR_NOT_SAVED,
    ERR_UNAVAILABLE,
    OWNER_GUEST,
    OWNER_HOME,
    OWNER_PLACE,
    SecurityLevelError,
    apply_security_levels,
    levels_view,
    own_resource,
    voice_available,
)
from .vocabulary import SCOPE_HOME, SCOPE_PERSON, SCOPE_PLACE, VocabularyGroup

GENERAL_KNOWLEDGE = "ai_conversation"
_ENERGY = "household_energy"
_TRACKERS = "shared_trackers"
_MUSIC = "music"
_POSTURE = "room_posture"
_PERSON = "person:"
_PLACE = "place:"


def _own(capability: str, owner: str) -> NamedResources:
    # No name: the panel shows the capability's own.
    return NamedResources("", capability, (own_resource(capability, owner),))


def shared_resources(hass: HomeAssistant, groups: list[VocabularyGroup]) -> list[NamedResources]:
    """A Room's groups by registry id, as the Home's and a Person's are kept."""
    registry = er.async_get(hass)

    def _key(entity_id: str) -> str:
        found = registry.async_get(entity_id)
        return found.id if found is not None else entity_id

    return [
        NamedResources(
            g.name, g.capability, (*map(_key, g.entity_ids), *g.device_ids), g.also_called
        )
        for g in groups
    ]


def shared_devices(hass: HomeAssistant, entry: HTBWConfigEntry) -> list[NamedResources]:
    """What every Room and Merged Place has; a record that cannot be read has nothing."""
    result: list[NamedResources] = []
    for record in (*place_records(entry), *merged_records(entry)):
        try:
            result += shared_resources(hass, load_holder(record.key, record).groups)
        except KeyError, TypeError, ValueError:
            continue
    return [*result, _own(_POSTURE, OWNER_PLACE)]


def _place_groups(
    hass: HomeAssistant, entry: HTBWConfigEntry, place_id: str
) -> list[NamedResources]:
    holders: list[Holder]
    if (record := merged_record(entry, place_id)) is not None:
        members, overlay = place_holders(hass, entry, parse_merged(record))
        holders = [*members, overlay]
    elif (record := place_record_for(entry, place_id)) is not None:
        holders = [load_holder(place_id, record)]
    else:
        return []
    placed = placements(household_content(entry) or {})
    groups = [
        g for g in union_groups(holders) if placed.get(g.capability, SCOPE_PLACE) == SCOPE_PLACE
    ]
    posture = [_own(_POSTURE, OWNER_PLACE)] if place_id in participating_places(entry) else []
    return [*shared_resources(hass, groups), *posture]


def subject_vocabulary(
    hass: HomeAssistant, entry: HTBWConfigEntry, trust: Mapping[str, Any], subject: str
) -> tuple[str, list[NamedResources]]:
    """Whose it is, and everything set up there that still belongs there (DL-272).

    Raises ``ValueError`` if what is stored is unreadable.
    """
    household = household_content(entry)
    if household is None:
        raise ValueError("The household's records cannot be read")
    live = live_capabilities(entry)
    placed = placements(household)

    def _belonging(groups: list[NamedResources], scope: str) -> list[NamedResources]:
        return [g for g in groups if placed.get(g.capability, scope) == scope]

    if subject == OWNER_HOME:
        own = [_own(c, OWNER_HOME) for c in (_ENERGY, _TRACKERS, _MUSIC) if c in live]
        return OWNER_HOME, _belonging([*home_resources(household).vocabulary, *own], SCOPE_HOME)
    if subject.startswith(_PLACE):
        try:
            return OWNER_PLACE, _place_groups(hass, entry, subject.removeprefix(_PLACE))
        except (KeyError, TypeError) as err:
            raise ValueError("The Room's stored data is invalid") from err
    person_id = subject.removeprefix(_PERSON) if subject.startswith(_PERSON) else None
    if person_id is None and subject != OWNER_GUEST:
        raise SecurityLevelError(ERR_INVALID)
    owner = person_id or OWNER_GUEST
    knows = GENERAL_KNOWLEDGE in live and permitted(entry, person_id)
    held = held_vocabulary(trust, person_id) if person_id else []
    return owner, _belonging(
        [*([_own(GENERAL_KNOWLEDGE, owner)] if knows else []), *held], SCOPE_PERSON
    )


def _may_save(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    subject: str,
    trust: Mapping[str, Any] | None = None,
) -> bool:
    if subject.startswith(_PERSON):
        return may_change(hass, entry, user, subject.removeprefix(_PERSON), trust)
    return is_administrator(user)


def operational_trust_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, subject: str
) -> dict[str, Any]:
    """What confirms who asks there, for whoever may see that page.

    ``entries`` is None when it cannot be read. Anybody else is told of nothing.
    """
    if not is_administrator(user) and (
        not subject.startswith(_PERSON)
        or page_access(hass, entry, user, subject.removeprefix(_PERSON)) == ACCESS_NONE
    ):
        return {"entries": []}
    trust = trust_content(entry.runtime_data.stores)
    if trust is None:
        return {"entries": None}
    if not voice_available(live_capabilities(entry)):
        return {"entries": []}
    try:
        return {"entries": levels_view(trust, *subject_vocabulary(hass, entry, trust, subject))}
    except ValueError:
        return {"entries": None}


async def async_save_operational_trust(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    subject: str,
    changes: Mapping[str, Mapping[str, str | None]],
) -> None:
    """Save levels for what is set up there: one verified ``htbw.trust`` write.

    Raises ``SecurityLevelError``; ``not_authorized`` for whoever may not change them.
    """
    if not _may_save(hass, entry, user, subject):
        raise SecurityLevelError(ERR_NOT_ADMIN)
    stores = entry.runtime_data.stores
    if stores is None or trust_content(stores) is None:
        raise SecurityLevelError(ERR_UNAVAILABLE)
    at = datetime.now(UTC).isoformat()

    def _change(content: dict[str, Any]) -> None:
        if not _may_save(hass, entry, user, subject, content):
            raise SecurityLevelError(ERR_NOT_ADMIN)
        owner, groups = subject_vocabulary(hass, entry, content, subject)
        apply_security_levels(
            content, owner=owner, groups=groups, changes=changes, actor=user.id, at=at
        )

    # The lock the Home's, Rooms' and People's vocabularies are saved under too.
    async with stores.configuration_lock:
        try:
            result = await stores.async_commit(STORE_TRUST, _change)
        except ValueError as err:
            raise SecurityLevelError(ERR_UNAVAILABLE) from err
    if not result.verified:
        raise SecurityLevelError(ERR_NOT_SAVED)
