"""What each Save changed in ``htbw.household``: only the difference (WP-30B; DL-279; #234).

foundation-contract.md, *Change-audit contract*: one record per originating operation, never a
snapshot. Both commit paths (``household.async_commit`` and
``person_lifecycle.async_commit_household``) compare the content before and after the change,
inside the same verified write, so a Save that fails is never recorded and one that is made is
never missed. As in Asset Intelligence, a change is a field with its value before and after, and
the latest ``HISTORY_LIMIT`` Saves are kept for each subject:

.. code-block:: text

    {"change_history": {"home" | "place:<area or merged id>" | "person:<person id>"
                        | "asset:<asset id>": [
        {"at", "actor", "basis": null | "<why>", "via": null | "place:<merged id>",
         "changes": [{"field": "<code>", "name": null | "<what it is called>",
                      "item": null | "<capability, function or purpose>",
                      "before": null | bool | "<text>" | ["<text>"], "after": ...}]}]}}

- **Names are kept as they were then**: a device renamed or removed later still reads true.
- **A Persona's words are never copied here**, only that they changed.
- What already keeps its own history (consent, connections, trackers, levels, permissions,
  caretakers and the current Room Posture) isn't recorded twice, nor are the conversation agents
  and the catalog's Refresh, which nobody chose.
- ``via`` is the Merged Place a Save was made on, when it changed one of its Areas.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr

from .asset_advice import advice_texts
from .asset_care import MINUTES, care_view
from .asset_custody import custody_texts
from .asset_documents import document_texts
from .asset_duty import duty_texts, visit_texts
from .asset_limits import danger_text, limit_text
from .asset_types import asset_types
from .asset_worth import about_texts, value_texts
from .assets import asset_caretakers, assets
from .authorization import linked_name
from .concierge_profiles import KEY_GUEST, NO_PROFILE, person_key, person_of, profiles
from .const import (
    CONF_AREA_IDS,
    CONF_ASSIGNMENTS,
    CONF_FUNCTION_NAMES,
    CONF_VOCABULARY,
    ParticipationState,
)
from .home_resources import home_resources
from .household_roles import SEED_NAMES as ROLE_NAMES
from .household_roles import role_registry
from .learned_behavior import learned_behavior
from .person_setup import NO_SETUP, people_setup
from .placement import PLACE_NEW, placements
from .room_postures import CONF_ROOM_POSTURES, posture_registry
from .vocabulary import CONF_ALSO_CALLED

SECTION_HISTORY = "change_history"
HISTORY_LIMIT = 200

HISTORY_HOME = "home"
HISTORY_PLACE = "place:"
HISTORY_PERSON = "person:"
HISTORY_ASSET = "asset:"

# Put back, moved or removed in Home Assistant's Repairs, which doesn't say who by.
ACTOR_REPAIRS = "home_assistant_repairs"

_CONF_AUTHORITY = "environment_authority"
_ENTRY_FIELDS = {"at", "actor", "basis", "via", "changes"}
_CHANGE_FIELDS = {"field", "name", "item", "before", "after"}

type Value = None | bool | int | str | list[str]
type Label = Callable[[str], str]
type Changes = dict[str, list[dict[str, Any]]]


@dataclass(frozen=True, slots=True)
class SavedBy:
    """Who made a Save, when, why if they didn't make it themselves, and on which page."""

    actor: str
    at: str
    basis: str | None = None
    via: str | None = None


def change(
    field: str, before: Value, after: Value, *, name: str | None = None, item: str | None = None
) -> dict[str, Any]:
    """One field that is different."""
    return {"field": field, "name": name, "item": item, "before": before, "after": after}


def _text(value: Any) -> bool:
    return value is None or isinstance(value, str)


def _value(value: Any) -> bool:
    return (
        value is None
        or isinstance(value, (bool, int, str))
        or (isinstance(value, list) and all(isinstance(v, str) for v in value))
    )


def change_history(content: Mapping[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Every recorded Save by subject, oldest first; ``ValueError`` if malformed."""
    raw = content.get(SECTION_HISTORY, {})
    if not isinstance(raw, dict):
        raise ValueError("Malformed change history")
    for subject, saves in raw.items():
        if not isinstance(subject, str) or not isinstance(saves, list):
            raise ValueError("Malformed change history")
        for save in saves:
            if (
                not isinstance(save, dict)
                or set(save) != _ENTRY_FIELDS
                or not all(isinstance(save[f], str) and save[f] for f in ("at", "actor"))
                or not _text(save["basis"])
                or not _text(save["via"])
                or not isinstance(save["changes"], list)
                or not save["changes"]
                or not all(
                    isinstance(c, dict)
                    and set(c) == _CHANGE_FIELDS
                    and isinstance(c["field"], str)
                    and _text(c["name"])
                    and _text(c["item"])
                    and _value(c["before"])
                    and _value(c["after"])
                    for c in save["changes"]
                )
            ):
                raise ValueError("Malformed recorded Save")
    return raw


def native_label(hass: HomeAssistant) -> Label:
    """What Home Assistant calls an entity, device, Area or provider now; else its identifier."""

    # Imported here: assist_setup imports the modules that save through this one.
    from .assist_setup import assistants  # noqa: PLC0415

    def _label(reference: str) -> str:
        entities = er.async_get(hass)
        entity = entities.async_get(reference)
        state = hass.states.get(entity.entity_id if entity is not None else reference)
        if state is not None and state.name:
            return state.name
        if entity is not None:
            return entity.name or entity.original_name or entity.entity_id
        if (device := dr.async_get(hass).async_get(reference)) is not None:
            return device.name_by_user or device.name or reference
        if (area := ar.async_get(hass).async_get_area(reference)) is not None:
            return area.name
        if (provider := hass.config_entries.async_get_entry(reference)) is not None:
            return provider.title
        if (person := linked_name(hass, reference)) is not None:
            return person
        if (tag := lr.async_get(hass).async_get_label(reference)) is not None:
            return tag.name
        return next((p.name for p in assistants(hass) if p.id == reference), reference)

    return _label


# Comparing ------------------------------------------------------------------------------------
type _Groups = dict[tuple[str, str], tuple[str, list[str], list[str]]]


def _vocabulary(before: _Groups, after: _Groups) -> list[dict[str, Any]]:
    """Names added, removed, renamed, or whose devices and services changed."""
    result: list[dict[str, Any]] = []
    gone = {key: before[key] for key in before if key not in after}
    for key, (name, members, others) in after.items():
        item = key[1]

        def _also(old: list[str], name: str = name, new: list[str] = others) -> None:
            if old != new:
                result.append(change("vocabulary_also", old or None, new or None, name=name))

        if key in before:
            old_name, old_members, old_others = before[key]
            if old_name != name:
                result.append(change("vocabulary_name", old_name, name, name=name, item=item))
            if sorted(old_members) != sorted(members):
                result.append(change("vocabulary", old_members, members, name=name, item=item))
            _also(old_others)
            continue
        # The same devices or services under another name: renamed, not removed and added.
        renamed = next(
            (
                old
                for old, (_, held, _) in gone.items()
                if old[1] == item and sorted(held) == sorted(members)
            ),
            None,
        )
        if renamed is not None:
            old_name, _, old_others = gone.pop(renamed)
            result.append(change("vocabulary_name", old_name, name, name=name, item=item))
            _also(old_others)
        else:
            result.append(change("vocabulary", None, members, name=name, item=item))
            _also([])
    result += [
        change("vocabulary", members, None, name=name, item=key[1])
        for key, (name, members, _) in gone.items()
    ]
    return result


def _place_groups(data: Mapping[str, Any], label: Label) -> _Groups:
    return {
        (g["name"].casefold(), g["capability"]): (
            g["name"],
            [label(r) for r in [*g.get("entity_ids", []), *g.get("device_ids", [])]],
            list(g.get(CONF_ALSO_CALLED, [])),
        )
        for g in data.get(CONF_VOCABULARY, [])
    }


def _mapped(
    field: str, before: Mapping[str, Value], after: Mapping[str, Value]
) -> list[dict[str, Any]]:
    """One change for each key whose value differs; a missing key is None."""
    return [
        change(field, before.get(key), after.get(key), item=key)
        for key in sorted({*before, *after})
        if before.get(key) != after.get(key)
    ]


def _interaction(
    data: Mapping[str, Any], label: Label
) -> tuple[dict[str, Value], dict[str, Value]]:
    """The devices that take part in each function, and the default among them."""
    used: dict[str, list[str]] = {}
    default: dict[str, Value] = {}
    marked: dict[str, list[str]] = {}
    for raw in data.get(CONF_ASSIGNMENTS, []):
        if raw["participation_state"] == ParticipationState.PARTICIPATING.value:
            used.setdefault(raw["function"], []).append(label(raw["reference_id"]))
            if raw.get("is_default"):
                marked.setdefault(raw["function"], []).append(label(raw["reference_id"]))
    for function, names in marked.items():
        default[function] = names[0] if len(names) == 1 else sorted(names)
    return {function: sorted(names) for function, names in used.items()}, default


def _place(
    before: Mapping[str, Any] | None, after: Mapping[str, Any] | None, label: Label, *, merged: bool
) -> list[dict[str, Any]]:
    """What is different in one Place's, or Merged Place's, record."""
    old: Mapping[str, Any] = before["data"] if before else {}
    new: Mapping[str, Any] = after["data"] if after else {}
    result: list[dict[str, Any]] = []
    if (before is None) != (after is None):
        result.append(change("place_setup", before is not None, after is not None))
    if merged:
        # An Area's own name is Home Assistant's; a Merged Place's is the household's.
        names = [r["title"] if r else None for r in (before, after)]
        if names[0] != names[1]:
            result.append(change("merged_name", *names))
        areas = [[label(a) for a in d.get(CONF_AREA_IDS, [])] or None for d in (old, new)]
        if areas[0] != areas[1]:
            result.append(change("merged_areas", *areas))
    result += _vocabulary(_place_groups(old, label), _place_groups(new, label))
    result += _mapped(
        "function_name", old.get(CONF_FUNCTION_NAMES, {}), new.get(CONF_FUNCTION_NAMES, {})
    )
    (old_used, old_default), (new_used, new_default) = (
        _interaction(old, label),
        _interaction(new, label),
    )
    result += _mapped("interaction", old_used, new_used)
    result += _mapped("interaction_default", old_default, new_default)
    sources = [
        {purpose: label(source) for purpose, source in d.get(_CONF_AUTHORITY, {}).items()}
        for d in (old, new)
    ]
    result += _mapped("environment_source", *sources)
    uses = [d.get(CONF_ROOM_POSTURES) is True for d in (old, new)]
    if uses[0] != uses[1]:
        result.append(change("room_postures", *uses))
    return result


def _home(
    before: Mapping[str, Any], after: Mapping[str, Any], label: Label
) -> list[dict[str, Any]]:
    old, new = home_resources(before), home_resources(after)
    groups: list[_Groups] = [
        {
            (g.name.casefold(), g.capability): (
                g.name,
                [label(r) for r in g.resources],
                list(g.also_called),
            )
            for g in held.vocabulary
        }
        for held in (old, new)
    ]
    result = _vocabulary(*groups)
    if old.ai_source != new.ai_source:
        result.append(
            change(
                "ai_source",
                [label(s) for s in old.ai_source] or None,
                [label(s) for s in new.ai_source] or None,
            )
        )
    if old.assist_fallback != new.assist_fallback:
        result.append(
            change(
                "assist_fallback",
                [label(s) for s in old.assist_fallback] or None,
                [label(s) for s in new.assist_fallback] or None,
            )
        )
    if old.speech_to_text != new.speech_to_text:
        result.append(
            change(
                "speech_to_text",
                [label(s) for s in old.speech_to_text] or None,
                [label(s) for s in new.speech_to_text] or None,
            )
        )
    if old.asset_labels != new.asset_labels:
        result.append(
            change(
                "asset_labels",
                [label(s) for s in old.asset_labels] or None,
                [label(s) for s in new.asset_labels] or None,
            )
        )
    care = [care_view(one.asset_care) for one in (old, new)]
    for field in MINUTES:
        if care[0][field] != care[1][field]:
            result.append(change(f"asset_care_{field}", care[0][field], care[1][field]))
    for field in ("weight", "hours"):
        shown = ({r["purpose"]: f"{r[field]}" for r in one["readings"]} for one in care)
        result += _mapped(f"asset_{field}", *shown)
    if old.web_search != new.web_search:
        result.append(change("web_search", old.web_search, new.web_search))
    learning = [learned_behavior(c) for c in (before, after)]
    for capability, choice in learning[1].items():
        held = learning[0][capability]
        if held.on != choice.on:
            result.append(change("learning", held.on, choice.on, item=capability))
        if held.minutes != choice.minutes:
            result.append(change("learning_minutes", held.minutes, choice.minutes, item=capability))
    # One marked new was found, not chosen: it is listed once somebody decides.
    result += [
        c
        for c in _mapped("belongs_to", placements(before), placements(after))
        if c["after"] != PLACE_NEW
    ]
    roles = [
        {r.role_id: (r.name or ROLE_NAMES[r.role_id], r) for r in role_registry(c).values()}
        for c in (before, after)
    ]
    for role_id, (name, role) in roles[1].items():
        old_name, was = roles[0].get(role_id, (None, None))
        result += _named("role", old_name if was and was.active else None, name, role.active)
        if role.active and role.caretaker_eligible != (was.caretaker_eligible if was else False):
            result.append(
                change(
                    "role_caretaker",
                    was.caretaker_eligible if was else None,
                    role.caretaker_eligible,
                    name=name,
                )
            )
    held_postures = [posture_registry(c) for c in (before, after)]
    for posture_id, posture in held_postures[1].items():
        earlier = held_postures[0].get(posture_id)
        result += _named(
            "posture_name",
            earlier.shown_name if earlier and earlier.active else None,
            posture.shown_name,
            posture.active,
        )
    kinds = [asset_types(c) for c in (before, after)]
    for type_id, kind in kinds[1].items():
        was_kind = kinds[0].get(type_id)
        result += _named(
            "asset_type_name",
            was_kind.shown_name if was_kind and not was_kind.removed else None,
            kind.shown_name,
            not kind.removed,
        )
    return result + _concierge(before, after, KEY_GUEST, name="Guest")


def _named(field: str, before: str | None, name: str, active: bool) -> list[dict[str, Any]]:
    """A role, posture or asset type added (from None), renamed, or removed (to None)."""
    after = name if active else None
    return [] if before == after else [change(field, before, after, name=name)]


def _concierge(
    before: Mapping[str, Any], after: Mapping[str, Any], key: str, *, name: str | None = None
) -> list[dict[str, Any]]:
    """Whose words are used, never the words; and the voice."""
    old, new = (profiles(c).get(key, NO_PROFILE) for c in (before, after))
    result: list[dict[str, Any]] = []
    for field in ("persona", "minor_instructions"):
        was, now = getattr(old, field), getattr(new, field)
        if was != now:
            both = was is not None and now is not None
            result.append(
                change(
                    field,
                    "own" if was is not None else "suggested",
                    "own_changed" if both else "own" if now is not None else "suggested",
                    name=name,
                )
            )
    person_id = person_of(key)
    searched = [
        profile.may_search(
            key,
            minor=person_id is not None and people_setup(c).get(person_id, NO_SETUP).minor,
        )
        for profile, c in ((old, before), (new, after))
    ]
    if searched[0] != searched[1] and home_resources(after).web_search:
        result.append(change("web_search", *searched, name=name))
    if old.by_name != new.by_name:
        result.append(change("by_name", old.by_name, new.by_name))
    if old.share_taste != new.share_taste:
        result.append(change("share_taste", old.share_taste, new.share_taste))
    if old.preferred_name != new.preferred_name:
        result.append(change("preferred_name", old.preferred_name, new.preferred_name))
    if old.playlist != new.playlist:
        result.append(
            change(
                "my_playlist" if person_id is not None else "house_playlist",
                old.playlist["name"] if old.playlist else None,
                new.playlist["name"] if new.playlist else None,
            )
        )
    waits = asdict(new.follow)
    result.extend(
        change(f"follow_{field}", was, waits[field])
        for field, was in asdict(old.follow).items()
        if was != waits[field]
    )
    talked = asdict(new.talk)
    result.extend(
        change(f"music_{field}", said, talked[field], name=name)
        for field, said in asdict(old.talk).items()
        if said != talked[field]
    )
    if old.voice != new.voice:
        result.append(
            change(
                "voice",
                old.voice["voice"] if old.voice else None,
                new.voice["voice"] if new.voice else None,
                name=name,
            )
        )
    return result


def _person(
    before: Mapping[str, Any], after: Mapping[str, Any], person_id: str
) -> list[dict[str, Any]]:
    old, new = (people_setup(c).get(person_id, NO_SETUP) for c in (before, after))
    names = {r.role_id: r.name or ROLE_NAMES[r.role_id] for r in role_registry(after).values()}
    result: list[dict[str, Any]] = []
    if old.household_role != new.household_role:
        result.append(
            change(
                "person_role",
                names.get(old.household_role) if old.household_role else None,
                names.get(new.household_role) if new.household_role else None,
            )
        )
    for field in ("minor", "requires_caretaker"):
        if getattr(old, field) != getattr(new, field):
            result.append(change(field, getattr(old, field), getattr(new, field)))
    return result + _concierge(before, after, person_key(person_id))


def _asset(
    before: Mapping[str, Any], after: Mapping[str, Any], asset_id: str, label: Label
) -> list[dict[str, Any]]:
    """What is different in one Asset; its removal is in the home's history."""
    old, new = assets(before).get(asset_id), assets(after).get(asset_id)
    if new is None:
        return []
    result: list[dict[str, Any]] = []
    kinds = [asset_types(c)[a.type].label if a else None for c, a in ((before, old), (after, new))]
    if (old.type if old else None) != new.type:
        result.append(change("asset_type", *kinds))
    for field in ("name", "icon"):
        values = [getattr(a, field) if a else None for a in (old, new)]
        if values[0] != values[1]:
            result.append(change(f"asset_{field}", *values))
    if old is None or old.area_id != new.area_id:
        result.append(
            change(
                "asset_area",
                label(old.area_id) if old and old.area_id else None,
                label(new.area_id) if new.area_id else None,
            )
        )
    result += _mapped("asset_matters", *((a.matters or {}) if a else {} for a in (old, new)))
    result += _mapped("asset_detail", old.details if old else {}, new.details)
    result += _mapped("asset_placement", old.placement if old else {}, new.placement)
    limits = [{k: limit_text(v) for k, v in (a.limits if a else {}).items()} for a in (old, new)]
    result += _mapped("asset_limit", *limits)
    held = [a.limits if a else {} for a in (old, new)]
    for field, text in (
        ("asset_danger", danger_text),
        ("asset_weight", lambda one: one.get("weight")),
        ("asset_hours", lambda one: f"{one['hours']:g}" if "hours" in one else None),
    ):
        result += _mapped(field, *({k: text(v) for k, v in one.items()} for one in held))
    says: list[Mapping[str, Any]] = [
        (a.profile or {"says": {}})["says"] if a else {} for a in (old, new)
    ]
    result += _mapped("asset_why", *({k: v["text"] for k, v in one.items()} for one in says))
    advice: list[Mapping[str, Any]] = [a.advice if a else {} for a in (old, new)]
    result += _mapped("asset_advice", *map(advice_texts, advice))
    worth: list[Mapping[str, Any] | None] = [a.worth if a else None for a in (old, new)]
    result += _mapped("asset_worth", *map(about_texts, worth))
    result += _mapped("asset_value", *map(value_texts, worth))
    duties: list[Mapping[str, Any]] = [a.duties if a else {} for a in (old, new)]
    result += _mapped("asset_duty", *map(duty_texts, duties))
    result += _mapped("asset_visit", *map(visit_texts, duties))
    papers: list[Mapping[str, Any]] = [a.documents if a else {} for a in (old, new)]
    result += _mapped("asset_document", *map(document_texts, papers))
    periods: list[Mapping[str, Any]] = [a.custody if a else {} for a in (old, new)]
    result += _mapped("asset_custody", *map(custody_texts, periods))
    result += _mapped("asset_description", old.descriptions if old else {}, new.descriptions)
    if (old.device_id if old else None) != new.device_id:
        result.append(
            change(
                "asset_device",
                label(old.device_id) if old and old.device_id else None,
                label(new.device_id) if new.device_id else None,
            )
        )
    if (old.tracker_id if old else None) != new.tracker_id:
        result.append(
            change(
                "asset_tracker",
                label(old.tracker_id) if old and old.tracker_id else None,
                label(new.tracker_id) if new.tracker_id else None,
            )
        )
    caretakers = [
        sorted(label(p) for p in asset_caretakers(c, asset_id)) or None for c in (before, after)
    ]
    if caretakers[0] != caretakers[1]:
        result.append(change("asset_caretakers", *caretakers))
    return result


def compare(before: Mapping[str, Any], after: Mapping[str, Any], label: Label) -> Changes:
    """What is different, by whose it is; a subject with nothing different is absent."""
    result: Changes = {HISTORY_HOME: _home(before, after, label)}
    for section, merged in (("places", False), ("merged", True)):
        old, new = before.get(section, {}), after.get(section, {})
        for key in sorted({*old, *new}):
            if old.get(key) != new.get(key):
                result[f"{HISTORY_PLACE}{key}"] = _place(
                    old.get(key), new.get(key), label, merged=merged
                )
    people = {
        person_id
        for content in (before, after)
        for person_id in (
            *people_setup(content),
            *(k.removeprefix(HISTORY_PERSON) for k in profiles(content) if k != KEY_GUEST),
        )
    }
    for person_id in sorted(people):
        result[f"{HISTORY_PERSON}{person_id}"] = _person(before, after, person_id)
    held = [assets(c) for c in (before, after)]
    for asset_id in sorted({*held[0], *held[1]}):
        result[f"{HISTORY_ASSET}{asset_id}"] = _asset(before, after, asset_id, label)
        if (asset_id in held[0]) != (asset_id in held[1]):
            result[HISTORY_HOME].append(
                change(
                    "asset_kept",
                    asset_id in held[0],
                    asset_id in held[1],
                    name=(held[1].get(asset_id) or held[0][asset_id]).name,
                )
            )
    return {subject: changes for subject, changes in result.items() if changes}


def recorded[T](
    apply: Callable[[dict[str, Any]], T], by: SavedBy | None, label: Label
) -> Callable[[dict[str, Any]], T]:
    """``apply``, which also records what it changed; with no ``by`` there is nobody to name."""
    if by is None:
        return apply

    def _apply(content: dict[str, Any]) -> T:
        before = copy.deepcopy(content)
        outcome = apply(content)
        if changed := compare(before, content, label):
            history = dict(change_history(content))
            for subject, changes in changed.items():
                save = {
                    "at": by.at,
                    "actor": by.actor,
                    "basis": by.basis,
                    "via": by.via if by.via != subject else None,
                    "changes": changes,
                }
                history[subject] = [*history.get(subject, []), save][-HISTORY_LIMIT:]
            content[SECTION_HISTORY] = history
        return outcome

    return _apply
