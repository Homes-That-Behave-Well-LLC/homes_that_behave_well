"""Room Environment: commissioned sources and their Primary Authority (#226; DL-62, DL-217).

Devices & Capabilities is the sole commissioning authority (DL-171). Room Environment
discovers nothing itself: each category's candidates are the Place's saved Devices &
Capabilities members of that capability. Zero: *Not configured*. One: that source, used
with no confirmation. Several: the household chooses where a Primary Authority can be
recorded; nothing is averaged and nothing is picked arbitrarily (DL-62).

- **Temperature and Humidity of a Physical Place** record the household's choice in the
  native Area settings ``temperature_entity_id`` and ``humidity_entity_id`` (DL-157). A
  native setting never populates the summary by itself, and BehavesWell never writes,
  clears, or rewrites it: a change goes through Home Assistant's own
  ``config/area_registry/update`` command, which requires an Administrator. Where the
  source in use differs from the native setting, both are reported and nothing changes.
- **Other environmental categories** of a Physical Place, and **every category of a Merged
  Place** (Temperature and Humidity included), record the household's choice in the Place's
  own record in ``htbw.household``: the ``environment_authority`` field, ``{purpose:
  entity_id}`` (DEC-13 59.1(a) and 59.2(a), DL-217). An administrator chooses it in Places
  Setup. No new Store, config entry or authority: it is Room Configuration (DL-62) held
  with the rest of the Place's configuration, restored and tracked with it (DEC-03).

**Primary Authority record rules** (room-configuration-contract.md, *Primary Authority
record*):

- **Sole candidate.** When a Place is saved and a purpose has no recorded authority, the one
  eligible source is recorded: the source in use before the save if it was the only one and
  is still commissioned, otherwise the only one after it. Several, and none is recorded.
- **No silent replacement.** A recorded source stays recorded when other sources appear,
  when it becomes unavailable, after a restart, and when it stops being commissioned
  without the household removing it (for example a member Area removed through Repairs).
  It is then reported (unavailable, or no longer commissioned) and the purpose's fact is
  unavailable; nothing is substituted. An administrator may choose a replacement.
- **Decommissioning clears it.** A save in which the household removes the recorded source
  from every Devices & Capabilities group of its capability clears the record, as every
  selection is cleared when its commissioning is removed (DL-171).
- **Explicit choice.** A new choice must be a commissioned, eligible and available source of
  that purpose; Temperature and Humidity of a Physical Place are refused (they stay the
  native Area settings, DL-157).
- The air-Q Mold-Free Index (``airq_mold_index``) is a Provider-Derived Environmental
  Indicator: higher is better, its value is shown as the provider reports it (DEC-13 59.3(a)).
  Asset Intelligence's mold heuristic is not a Core capability and is never shown here.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from homeassistant.const import ATTR_DEVICE_CLASS, ATTR_UNIT_OF_MEASUREMENT, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar

from .vocabulary import VocabularyGroup, entity_capable

# Purpose -> the native Area field that holds its Primary Authority (DL-157). The
# purpose name is also the Devices & Capabilities capability and the sensor device class.
NATIVE_PURPOSES: dict[str, str] = {
    "temperature": "temperature_entity_id",
    "humidity": "humidity_entity_id",
}


def native_eligible(hass: HomeAssistant, purpose: str, entity_id: str) -> bool:
    """Whether Home Assistant would accept the entity for the purpose's Area setting now.

    Core checks the state's domain and device class; an unavailable source is never
    offered as a new choice.
    """
    state = hass.states.get(entity_id)
    return (
        state is not None
        and state.domain == "sensor"
        and state.attributes.get(ATTR_DEVICE_CLASS) == purpose
        and state.state != STATE_UNAVAILABLE
    )


def _source(hass: HomeAssistant, entity_id: str, label: Callable[[str], str]) -> dict[str, Any]:
    state = hass.states.get(entity_id)
    return {
        "id": entity_id,
        "label": label(entity_id),
        "exists": state is not None,
        "available": state is not None and state.state != STATE_UNAVAILABLE,
        "value": state.state if state is not None else None,
        "unit": state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) if state is not None else None,
    }


def _authority(area: ar.AreaEntry, purpose: str) -> str | None:
    value = getattr(area, NATIVE_PURPOSES[purpose], None)
    return value if isinstance(value, str) and value else None


# Environmental capabilities whose Primary Authority is recorded in the Place record
# (DEC-13 59.1(a)); a Merged Place records Temperature and Humidity as well (59.2(a)).
OTHER_PURPOSES: tuple[str, ...] = (
    "dew_point",
    "illuminance",
    "carbon_dioxide",
    "carbon_monoxide",
    "voc",
    "formaldehyde",
    "ozone",
    "nitrogen_dioxide",
    "pm1",
    "pm25",
    "pm10",
    "noise",
    "pressure",
    "leak",
    "vibration",
    "occupancy",
    "airq_mold_index",
)


# Every purpose a Merged Place records; a Physical Place records OTHER_PURPOSES only.
MERGED_PURPOSES: tuple[str, ...] = (*NATIVE_PURPOSES, *OTHER_PURPOSES)

# The Place record field holding the Primary Authority record (DL-217).
CONF_ENVIRONMENT_AUTHORITY = "environment_authority"


def recordable_purposes(*, merged: bool) -> tuple[str, ...]:
    """The purposes whose Primary Authority a Place (or Merged Place) record holds."""
    return MERGED_PURPOSES if merged else OTHER_PURPOSES


def load_authority(data: Mapping[str, Any], *, merged: bool) -> dict[str, str]:
    """The stored Primary Authority record; raises ``ValueError`` if malformed.

    A Physical Place never records Temperature or Humidity (DL-157), so a stored entry for
    them, or for anything else unknown, makes the record unreadable (fail closed).
    """
    raw = data.get(CONF_ENVIRONMENT_AUTHORITY, {})
    allowed = recordable_purposes(merged=merged)
    if not isinstance(raw, dict) or not all(
        isinstance(k, str) and k in allowed and isinstance(v, str) and v for k, v in raw.items()
    ):
        raise ValueError("Malformed environment_authority")
    return dict(raw)


def _members(groups: Iterable[VocabularyGroup], purpose: str) -> set[str]:
    """Every entity the groups commission for the purpose, eligible or not."""
    return {e for g in groups if g.capability == purpose for e in g.entity_ids}


def plan_authority(
    hass: HomeAssistant,
    current: Mapping[str, str],
    before: Iterable[VocabularyGroup],
    after: Iterable[VocabularyGroup],
    *,
    merged: bool,
) -> dict[str, str]:
    """The Primary Authority record after a Place save (sole candidate, no replacement)."""
    before, after = list(before), list(after)
    result: dict[str, str] = {}
    for purpose in recordable_purposes(merged=merged):
        recorded = current.get(purpose)
        if (
            recorded is not None
            and recorded in _members(before, purpose)
            and recorded not in _members(after, purpose)
        ):
            recorded = None  # The household decommissioned it in this save (DL-171).
        if recorded is None:
            was = commissioned_sources(hass, before, purpose)
            now = commissioned_sources(hass, after, purpose)
            if len(was) == 1 and was[0] in now:
                recorded = was[0]
            elif len(now) == 1:
                recorded = now[0]
        if recorded is not None:
            result[purpose] = recorded
    return result


def choice_eligible(
    hass: HomeAssistant, groups: Iterable[VocabularyGroup], purpose: str, entity_id: str
) -> bool:
    """Whether an administrator may record this source now: commissioned and available."""
    return entity_id in commissioned_sources(hass, groups, purpose) and choice_eligible_state(
        hass, entity_id
    )


def commissioned_sources(
    hass: HomeAssistant, groups: Iterable[VocabularyGroup], purpose: str
) -> list[str]:
    """The Place's saved members of the purpose's capability that still qualify."""
    found: list[str] = []
    for group in groups:
        if group.capability != purpose:
            continue
        for entity_id in group.entity_ids:
            if entity_id not in found and entity_capable(hass, entity_id, purpose):
                found.append(entity_id)
    return found


def _recorded_detail(
    hass: HomeAssistant,
    sources: list[str],
    recorded: str | None,
    label: Callable[[str], str],
) -> dict[str, Any]:
    """One recordable purpose: its candidates and the source in use, with its standing.

    ``selected`` is the recorded source, else the sole candidate (used before it is
    recorded, DL-171), else None. ``recorded`` says whether the record holds it;
    ``commissioned`` is False when a recorded source is no longer among the candidates, in
    which case it is reported and never replaced.
    """
    selected = recorded if recorded is not None else sources[0] if len(sources) == 1 else None
    return {
        "candidates": [
            {**_source(hass, e, label), "settable": choice_eligible_state(hass, e)} for e in sources
        ],
        "count": len(sources),
        "selected": _source(hass, selected, label) if selected else None,
        "recorded": recorded is not None,
        "commissioned": selected is None or selected in sources,
    }


def choice_eligible_state(hass: HomeAssistant, entity_id: str) -> bool:
    """A commissioned candidate may be chosen only while Home Assistant reports it."""
    state = hass.states.get(entity_id)
    return state is not None and state.state != STATE_UNAVAILABLE


def _others(
    hass: HomeAssistant,
    groups: list[VocabularyGroup],
    authority: Mapping[str, str],
    label: Callable[[str], str],
) -> dict[str, Any]:
    """Each other category with a commissioned or recorded source, and its authority."""
    result: dict[str, Any] = {}
    for purpose in OTHER_PURPOSES:
        sources = commissioned_sources(hass, groups, purpose)
        recorded = authority.get(purpose)
        if sources or recorded:
            result[purpose] = _recorded_detail(hass, sources, recorded, label)
    return result


def area_environment(
    hass: HomeAssistant,
    area: ar.AreaEntry,
    groups: Iterable[VocabularyGroup],
    *,
    is_admin: bool,
    label: Callable[[str], str],
    authority: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """A Physical Place's Room Environment, derived from its commissioned sources.

    Everyone sees the source in use; administrators also receive every candidate and
    the native setting (Owner decision O3: minimized results).
    """
    groups = list(groups)
    purposes: dict[str, Any] = {}
    for purpose in NATIVE_PURPOSES:
        sources = commissioned_sources(hass, groups, purpose)
        native = _authority(area, purpose)
        if len(sources) == 1:
            selected: str | None = sources[0]
        else:
            selected = native if native in sources else None
        detail: dict[str, Any] = {
            "selected": _source(hass, selected, label) if selected else None,
            "count": len(sources),
        }
        if is_admin:
            detail["candidates"] = [
                {**_source(hass, e, label), "settable": native_eligible(hass, purpose, e)}
                for e in sources
            ]
            # The native setting is reported, never used to fill the summary by itself.
            detail["native"] = _source(hass, native, label) if native else None
        purposes[purpose] = detail
    return {
        "mode": "native",
        "can_change": is_admin,
        "purposes": purposes,
        "others": _others(hass, groups, authority or {}, label),
    }


def merged_environment(
    hass: HomeAssistant,
    groups: Iterable[VocabularyGroup],
    *,
    is_admin: bool,
    label: Callable[[str], str],
    authority: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """A Merged Place: its constituents' commissioned sources and its recorded authority.

    Each purpose, Temperature and Humidity included, has one recorded constituent source
    (DEC-13 59.2(a)); the member Places' own records are never read or changed here.
    """
    groups = list(groups)
    authority = authority or {}
    purposes: dict[str, Any] = {}
    for purpose in NATIVE_PURPOSES:
        sources = commissioned_sources(hass, groups, purpose)
        detail = _recorded_detail(hass, sources, authority.get(purpose), label)
        if not is_admin:
            detail.pop("candidates")
        purposes[purpose] = detail
    return {
        "mode": "merged",
        "can_change": is_admin,
        "purposes": purposes,
        "others": _others(hass, groups, authority, label),
    }
