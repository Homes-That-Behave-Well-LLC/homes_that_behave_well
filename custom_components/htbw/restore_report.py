"""What a restore changed, in the household's words (DL-254; WP-24, #251).

Exceptions only: one line for each thing that is not as it was before the restore, and one
choice for each permission that is paused. Names are read live and never stored.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import translation

from .capability_catalog import async_capability_names
from .const import DOMAIN
from .delegated_access import GRANT_ID_PREFIX, grants
from .home_resources import NamedResources, home_resources
from .household_roles import SEED_NAMES, role_registry
from .person_connections import CONNECTION_ID_PREFIX, connections
from .person_setup import NO_SETUP, people_setup
from .restore_integrity import (
    KIND_NARROWING,
    KIND_REVOCATION,
    KIND_SECURITY_LEVEL,
    NARROWED_VOICE_IDENTITY,
    SETTING_ROLE,
)
from .restore_state import FUNCTION_RECORD_PREFIX, AuthorizationKey
from .security_levels import (
    OWNER_CAPABILITY,
    OWNER_GUEST,
    OWNER_HOME,
    OWNER_PLACE,
    chosen_level,
    confirms,
    keyed_capability,
    own_capability,
    security_levels,
    split_level,
)
from .vocabulary import is_derived_id


@dataclass(frozen=True, slots=True)
class PausedChoice:
    """One paused permission as an administrator decides it."""

    value: str
    label: str
    keys: frozenset[AuthorizationKey]


def _plain(text: str) -> str:
    """A household's own name, never read as Markdown."""
    return re.sub(r"([\\`*_\[\]<>#|~])", r"\\\1", text)


class _Words:
    """The names and phrases, in Home Assistant's configured language."""

    def __init__(
        self,
        texts: Mapping[str, str],
        derived: Mapping[str, str],
        people: Mapping[str, str],
        household: Mapping[str, Any],
        trust: Mapping[str, Any],
        shared: Iterable[NamedResources],
    ) -> None:
        self._texts = texts
        self._derived = derived
        self._people = people
        self._roles = role_registry(household)
        self._setups = people_setup(household)
        self._grants = {g.key: g for g in grants(trust)}
        self._connections = {c.key: c for c in connections(trust)}
        self._trust = trust
        self._held = {
            (OWNER_HOME, r): (group.name, group.capability)
            for group in home_resources(household).vocabulary
            for r in group.resources
        } | {
            (c.person_id, c.resource): (c.name, c.capability)
            for c in connections(trust)
            if c.active
        }
        for group in shared:
            self._held |= {
                (OWNER_PLACE, r): (group.name, group.capability) for r in group.resources
            }

    def phrase(self, key: str, **names: str) -> str:
        return self._texts[f"component.{DOMAIN}.selector.restore_change.options.{key}"].format(
            **names
        )

    def person(self, person_id: str) -> str:
        return self._people.get(person_id) or self.phrase("nobody")

    def role(self, role_id: str) -> str:
        role = self._roles.get(role_id)
        return (role.name if role is not None else None) or SEED_NAMES.get(role_id, role_id)

    def capability(self, capability: str) -> str:
        return (
            self._texts.get(f"component.{DOMAIN}.selector.capability.options.{capability}")
            or self._derived.get(capability)
            or capability
        )

    def permission(self, key: AuthorizationKey) -> str:
        """What one authorization permits."""
        record, purpose, source = key
        if (grant := self._grants.get(record)) is not None:
            return self.phrase(
                "caretaker",
                caretaker=self.person(grant.grantee_id),
                person=self.person(grant.subject_id),
            )
        if (held := self._connections.get(record)) is not None:
            return self.phrase(
                "connection",
                person=self.person(held.person_id),
                name=held.name,
                capability=self.capability(held.capability),
            )
        return self.phrase(
            f"role_{purpose}",
            role=self.role(source),
            capability=self.capability(record.removeprefix(FUNCTION_RECORD_PREFIX)),
        )

    def owner(self, owner: str) -> str:
        """Whose a level is: the Home's, a Room's, Guest's or one Person's."""
        if owner in (OWNER_HOME, OWNER_PLACE, OWNER_GUEST):
            return self.phrase(f"owner_{owner}")
        return self.person(owner)

    def level(self, owner: str, resource: str, operation: str) -> str:
        """What confirms who asks again: for a capability, or for one device or service."""
        if owner == OWNER_CAPABILITY and (whole := keyed_capability(resource)) is not None:
            state = "on" if confirms(self._trust, whole, operation) else "off"
            return self.phrase(f"confirm_{operation}_{state}", capability=self.capability(whole))
        own = own_capability(resource)
        held = (self.capability(own), own) if own else self._held.get((owner, resource))
        if held is None:
            return self.phrase("level_gone")
        name, capability = held
        sure, approval = split_level(
            chosen_level(self._trust, owner, capability, resource, operation)
        )
        level = self.phrase(f"security_{sure}")
        return self.phrase(
            f"level_{operation}",
            name=name or self.capability(capability),
            owner=self.owner(owner),
            level=self.phrase("with_approval", level=level) if approval else level,
        )

    def change(self, item: Mapping[str, str]) -> str:
        """One line for one thing the restore changed."""
        if item["kind"] == KIND_SECURITY_LEVEL:
            return self.level(item["owner"], item["resource"], item["operation"])
        if item["kind"] == KIND_REVOCATION:
            key = (item["record"], item["purpose"], item["source"])
            return self.phrase("removed", permission=self.permission(key))
        if item["kind"] == KIND_NARROWING:
            voice = item["setting"] == NARROWED_VOICE_IDENTITY
            return self.phrase("voice_identity_off" if voice else "recordings_off")
        setup = self._setups.get(item["person"], NO_SETUP)
        person = self.person(item["person"])
        if item["setting"] == SETTING_ROLE:
            return self.phrase("role", person=person, role=self.role(setup.effective_role))
        return self.phrase("minor_on" if setup.minor else "minor_off", person=person)


async def _async_words(
    hass: HomeAssistant,
    household: Mapping[str, Any],
    trust: Mapping[str, Any],
    records: Iterable[str],
    shared: Iterable[NamedResources] = (),
) -> _Words:
    # Imported here: people imports modules that import this one.
    from .people import person_names  # noqa: PLC0415

    named = {
        *(r.removeprefix(FUNCTION_RECORD_PREFIX) for r in records),
        *(c.capability for c in connections(trust)),
        *(c for key in security_levels(trust) if (c := keyed_capability(key)) is not None),
    }
    return _Words(
        await translation.async_get_translations(hass, hass.config.language, "selector", [DOMAIN]),
        await async_capability_names(hass, sorted(c for c in named if is_derived_id(c))),
        person_names(hass),
        household,
        trust,
        shared,
    )


async def async_describe_changes(
    hass: HomeAssistant,
    household: Mapping[str, Any],
    trust: Mapping[str, Any],
    changes: Iterable[Mapping[str, str]],
    shared: Iterable[NamedResources] = (),
) -> str:
    """What the restore changed, one Markdown list line each; nothing unchanged is named.

    ``shared`` is what Rooms have, to name a device whose level changed.
    """
    items = list(changes)
    words = await _async_words(hass, household, trust, (i.get("record", "") for i in items), shared)
    # A caretaker's operations are one permission to the household, so one line.
    lines = dict.fromkeys(_plain(words.change(item)) for item in items)
    return "\n".join(f"- {line}" for line in lines)


async def async_paused_choices(
    hass: HomeAssistant,
    household: Mapping[str, Any],
    trust: Mapping[str, Any],
    keys: Iterable[AuthorizationKey],
) -> list[PausedChoice]:
    """One choice for each paused permission; a caretaker's operations are decided together."""
    groups: dict[str, set[AuthorizationKey]] = {}
    for key in keys:
        whole = key[0].startswith((GRANT_ID_PREFIX, CONNECTION_ID_PREFIX))
        groups.setdefault(key[0] if whole else "|".join(key), set()).add(key)
    words = await _async_words(hass, household, trust, (k[0] for g in groups.values() for k in g))
    choices = [
        PausedChoice(value, words.permission(min(group)), frozenset(group))
        for value, group in groups.items()
    ]
    return sorted(choices, key=lambda choice: choice.label.casefold())
