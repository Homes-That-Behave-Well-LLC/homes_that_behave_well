"""Assets on their page: who may see and change them, and their Home Assistant device (DL-322).

**Who.** The **Assets** capability decides, as every capability does (Entire Home > Setup): a
role that can view sees an Asset with the Owner's or Guest's description; one that can control
adds and changes them. Administrators always do both. Somebody who isn't known, such as at a wall
tablet, is Guest, and only where viewing doesn't confirm who asks. What only whoever changes an
Asset may see, such as its serial number and its insurance description, is in no other answer.

**Its device** (DL-158). Each Asset has one native device of BehavesWell Core's own, made from its
permanent identifier, in the Area it belongs to. That device is what Vocabulary offers, so an Asset
is chosen in a Room as any other integration's device is. The record is the authority: the device
is brought in line with it on every save and at every start, and only a device made here is ever
changed or removed. The serial number is not given to it, because anybody may read a device.

**Its labels** are the ones the household chose for new Assets (Entire Home > Setup), put on once,
when the device is made. Home Assistant has no kind of device for an Asset, so a label is how they
are found in its lists and used in automations. A new installation starts with one called
**Asset**, the home's own if it has one by that name. After that an Asset's labels change only when
somebody changes them, here or in Home Assistant, which keeps them: they are on the device and
never in the record, and a label never says what is an Asset.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from homeassistant.auth.models import User
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr
from homeassistant.util import dt as dt_util

from .activity import async_activity_view
from .asset_advice import advice_view
from .asset_care import care_view
from .asset_custody import custody_view
from .asset_documents import PAPERS_MAX, belongings, documents_seen, documents_view
from .asset_duty import Condition, duties_view
from .asset_duty import standing as standing_duties
from .asset_files import async_delete_files, async_keep_file, storage_root
from .asset_limits import (
    NOT_APPLICABLE,
    OTHER_UNIT,
    PURPOSES,
    WATER,
    compared,
    default_unit,
    number,
    standing,
)
from .asset_measures import home_advice, measured
from .asset_profile import basis_of, since_review
from .asset_status import AssetWatch, status_view
from .asset_trackers import free_trackers, tracker_choices, tracker_view
from .asset_types import asset_types, types_view
from .asset_worth import worth_view
from .assets import (
    ASSET_ID_PREFIX,
    CAPABILITY_ASSETS,
    DETAILS,
    ERR_INVALID,
    ERR_NO_ASSET,
    INSURANCE,
    LEVELS,
    PHOTOS,
    PLACEMENT,
    PRIVATE_DETAILS,
    REASONS,
    SECTION_ASSETS,
    Asset,
    AssetError,
    apply_asset,
    apply_declined,
    apply_removal,
    asset_caretakers,
    assets,
    new_asset_id,
)
from .authorization import is_household_user, linked_person_id, user_name
from .change_history import HISTORY_ASSET, SavedBy
from .const import DOMAIN
from .function_permissions import (
    OPERATION_CONTROL,
    OPERATION_VIEW,
    OPERATIONS,
    FunctionOutcome,
    evaluate_function,
)
from .home_resources import KEY_ASSET_LABELS, SECTION_HOME_RESOURCES, home_resources
from .household_roles import GUEST_ROLE, HOUSEHOLD_ROLE
from .models import HTBWConfigEntry
from .people import person_names
from .person_access import is_administrator
from .person_lifecycle import ACTOR_BEHAVESWELL, async_commit_household, trust_content
from .person_setup import PersonSetupError, household_content, people_setup
from .security_levels import BAND_NONE, OWNER_HOME, required_level, split_level
from .subjects import get_place, places_calling

ERR_NOT_ALLOWED = "asset_not_allowed"
ERR_NOT_SAVED = "not_saved"
# What an Asset is tagged with until the household chooses otherwise.
SEED_LABEL, SEED_LABEL_ICON = "Asset", "mdi:archive"
_LOGGER = logging.getLogger(__name__)


def _permits(
    hass: HomeAssistant,
    user: User,
    household: Mapping[str, Any],
    trust: Mapping[str, Any] | None,
    operation: str,
) -> bool:
    """Whether the user's role may do this with Assets; ``ValueError`` if that can't be read."""
    if not is_household_user(user):
        return False
    if is_administrator(user):
        return True
    viewer = linked_person_id(hass, user)
    decision = evaluate_function(
        household,
        trust,
        {CAPABILITY_ASSETS: OPERATIONS},
        resolved_person_id=viewer,
        function=CAPABILITY_ASSETS,
        operation=operation,
    )
    if decision.outcome is not FunctionOutcome.ROLE_PERMITS:
        return False
    if viewer is not None:
        return True
    # Nobody known: never a change, and only what asks nobody to be known.
    return operation == OPERATION_VIEW and (
        split_level(
            required_level(
                trust or {},
                owner=OWNER_HOME,
                capability=CAPABILITY_ASSETS,
                resource=CAPABILITY_ASSETS,
                operation=operation,
            )
        )[0]
        == BAND_NONE
    )


def may_change_assets(hass: HomeAssistant, entry: HTBWConfigEntry, user: User) -> bool:
    """Whether this user may change Assets now; not while that can't be read."""
    household = household_content(entry)
    try:
        return household is not None and _permits(
            hass, user, household, trust_content(entry.runtime_data.stores), OPERATION_CONTROL
        )
    except ValueError:
        return False


def _role(hass: HomeAssistant, household: Mapping[str, Any], user: User) -> str:
    person_id = linked_person_id(hass, user)
    setup = people_setup(household).get(person_id) if person_id is not None else None
    return setup.effective_role if setup is not None else GUEST_ROLE


def _summary(hass: HomeAssistant, household: Mapping[str, Any], asset: Asset) -> dict[str, Any]:
    area = ar.async_get(hass).async_get_area(asset.area_id) if asset.area_id else None
    return {
        "asset_id": asset.asset_id,
        "name": asset.name,
        "type": asset.type,
        "type_name": asset_types(household)[asset.type].name,
        "icon": asset.icon,
        "area_id": asset.area_id,
        "area": area.name if area else None,
        "area_missing": asset.area_id is not None and area is None,
        "limits": sum(limit != NOT_APPLICABLE for limit in asset.limits.values()),
    }


def assets_view(hass: HomeAssistant, entry: HTBWConfigEntry, user: User) -> dict[str, Any]:
    """Every Asset this user may see, by name, and the Areas and Floors they are shown under."""
    household, trust = household_content(entry), trust_content(entry.runtime_data.stores)
    try:
        if household is None:
            raise ValueError("Not loaded")
        held = assets(household)
        can_view = _permits(hass, user, household, trust, OPERATION_VIEW)
        can_change = _permits(hass, user, household, trust, OPERATION_CONTROL)
    except ValueError:
        return {"available": False, "can_view": False, "can_change": False, "assets": []}
    return {
        "available": True,
        "can_view": can_view or can_change,
        "can_change": can_change,
        "types": types_view(household),
        "areas": _areas(hass),
        "floors": [
            {"floor_id": floor.floor_id, "name": floor.name}
            for floor in fr.async_get(hass).async_list_floors()
        ],
        "assets": sorted(
            (
                {
                    **_summary(hass, household, a),
                    "status": status_view(entry, a.asset_id),
                    "care": _next(a),
                    "away": custody_view(a.custody, dt_util.now().date(), full=False)["away"],
                    "documents": len(documents_seen(a.documents, full=can_change)),
                }
                for a in held.values()
            ),
            key=lambda a: (a["name"].casefold(), a["asset_id"]),
        )
        if can_view or can_change
        else [],
        "advice": home_advice(hass, entry, held) if can_change else [],
    }


def insurance_rows(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, asset_ids: list[str]
) -> list[dict[str, Any]]:
    """What an insurer needs to know of the chosen Assets, for whoever may change them (DL-333).

    Nothing is written in Home Assistant: the page makes the file where it was asked for.
    """
    household = household_content(entry)
    if household is None:
        raise AssetError(ERR_NOT_SAVED)
    _require(hass, entry, user, household)
    held = assets(household)
    floors = {floor.floor_id: floor.name for floor in fr.async_get(hass).async_list_floors()}
    rows = []
    for asset in (held[one] for one in asset_ids if one in held):
        area = ar.async_get(hass).async_get_area(asset.area_id) if asset.area_id else None
        worth = worth_view(asset.worth)
        about = worth["about"]
        value: dict[str, Any] = next(iter(worth["values"]), {})
        details = ("maker", "model", "serial_number", "year", "materials")
        rows.append(
            {
                "name": asset.name,
                "type": asset.type,
                "type_name": asset_types(household)[asset.type].name,
                "floor": floors.get(area.floor_id or "") if area else None,
                "place": area.name if area else None,
                **{key: asset.details.get(key) for key in details},
                "insurance": asset.descriptions.get(INSURANCE),
                "purchased": about.get("date"),
                "from": about.get("from"),
                "price": about.get("price"),
                "price_currency": about.get("currency"),
                "valued": value.get("date"),
                "value": value.get("amount"),
                "value_currency": value.get("currency"),
                "method": value.get("method"),
                "by": value.get("by"),
                "policy": about.get("policy"),
            }
        )
    return rows


def _next(asset: Asset) -> dict[str, Any] | None:
    """Its most pressing care duty; None without any that is still to be done."""
    duties = [
        one
        for one in standing_duties(asset.duties, dt_util.now().date())
        if one.condition is not Condition.FINISHED
    ]
    if not duties:
        return None
    return {
        "condition": duties[0].condition.value,
        "due": duties[0].due.isoformat() if duties[0].due else None,
    }


def _areas(hass: HomeAssistant) -> list[dict[str, Any]]:
    return sorted(
        (
            {"area_id": a.id, "name": a.name, "floor_id": a.floor_id}
            for a in ar.async_get(hass).async_list_areas()
        ),
        key=lambda a: str(a["name"]).casefold(),
    )


def _device_name(device: dr.DeviceEntry | dr.ChildDeviceEntry) -> str:
    return device.name_by_user or device.name or device.id


def _attachable(hass: HomeAssistant) -> dict[str, dr.DeviceEntry]:
    """The devices an Asset may be: another integration's, enabled, and no service."""
    return {
        d.id: d
        for d in dr.async_get(hass).devices
        if d.disabled_by is None
        and d.entry_type is not dr.DeviceEntryType.SERVICE
        and asset_of(d) is None
    }


async def async_asset_view(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, asset_id: str
) -> dict[str, Any] | None:
    """One Asset as this user may see it; None if there is none, or not for them."""
    household, trust = household_content(entry), trust_content(entry.runtime_data.stores)
    try:
        if household is None or (asset := assets(household).get(asset_id)) is None:
            return None
        can_change = _permits(hass, user, household, trust, OPERATION_CONTROL)
        if not can_change and not _permits(hass, user, household, trust, OPERATION_VIEW):
            return None
        caretakers = asset_caretakers(household, asset_id)
        role = _role(hass, household, user)
        called = _called(hass, entry, household, asset_id)
        readings = _readings(hass, entry, user, household, trust, asset.area_id)
        here = measured(hass, entry, asset.area_id)
    except ValueError:
        return None
    names = person_names(hass)
    device = dr.async_get(hass).async_get(asset.device_id) if asset.device_id else None
    view = _summary(hass, household, asset) | {
        "description": asset.description_for(owner=can_change or role == HOUSEHOLD_ROLE),
        "details": {
            k: asset.details[k]
            for k in DETAILS
            if k in asset.details and (can_change or k not in PRIVATE_DETAILS)
        },
        "device": None
        if asset.device_id is None
        else {
            "device_id": asset.device_id,
            "name": _device_name(device) if device else None,
            "missing": device is None,
        },
        "tracker": tracker_view(hass, asset),
        "placement": dict(asset.placement),
        "limits": _limits(asset, readings),
        "status": status_view(entry, asset_id),
        "profile": _profile(hass, household, asset_id, can_change=can_change),
        "advice": advice_view(asset.advice, here),
        "duties": duties_view(asset.duties, dt_util.now().date(), full=can_change),
        "custody": custody_view(asset.custody, dt_util.now().date(), full=can_change),
        "documents": documents_view(
            asset.documents,
            belongings({"duties": asset.duties, "custody": asset.custody}),
            root=storage_root(entry),
            full=can_change,
        ),
        "water": _water(hass, entry, asset_id),
        # It can tell what is worth most, so a Guest isn't told.
        "matters": dict(asset.matters)
        if asset.matters and (can_change or role != GUEST_ROLE)
        else None,
        "caretakers": [{"person_id": p, "name": names.get(p)} for p in caretakers],
        "called": called,
        "labels": _labels(hass, entry, asset_id),
        "can_change": can_change,
    }
    if can_change:
        view["worth"] = worth_view(asset.worth) | {"currency": hass.config.currency}
        view["edit"] = {
            "types": types_view(household),
            "storage": storage_root(entry) is not None,
            "currency": hass.config.currency,
            "areas": _areas(hass),
            "labels": [
                {"label_id": one.label_id, "name": one.name, "icon": one.icon, "color": one.color}
                for one in sorted(
                    lr.async_get(hass).async_list_labels(), key=lambda one: one.name.casefold()
                )
            ],
            "levels": list(LEVELS),
            "placement": {k: list(v) for k, v in PLACEMENT.items() if v is not None},
            "reasons": list(REASONS),
            "descriptions": dict(asset.descriptions),
            "water_applies": WATER not in asset.limits,
            # What a reading counts for where its limit doesn't say (DL-331).
            "care": care_view(home_resources(household).asset_care),
            "trackers": tracker_choices(hass, household, asset_id),
            # What its place has a source for: the rest can only be taken under advisement.
            "here": sorted(here),
            # Every reading there can be a limit for, in the unit to write it in.
            "readings": [
                {
                    "purpose": purpose,
                    "unit": (asset.limits.get(purpose) or {}).get("unit")
                    or readings.get(purpose, (None, None))[1]
                    or default_unit(hass, purpose),
                    "now": None if now is None else round(now, 2),
                    "now_unit": readings.get(purpose, (None, None))[1],
                    "sensor_unit": _other_unit(
                        asset, purpose, *readings.get(purpose, (None, None))
                    ),
                }
                for purpose in PURPOSES
                for now in (readings.get(purpose, (None, None))[0],)
            ],
            "people": sorted(
                ({"person_id": p, "name": n} for p, n in names.items()),
                key=lambda p: p["name"].casefold(),
            ),
            "devices": sorted(
                (
                    {
                        "device_id": d.id,
                        "name": _device_name(d),
                        "area_id": d.area_id,
                        # Offered for the details that are still empty; never filled in alone.
                        "maker": d.manufacturer,
                        "model": d.model,
                        "serial_number": d.serial_number,
                    }
                    for d in _attachable(hass).values()
                ),
                key=lambda d: str(d["name"]).casefold(),
            ),
        }
        view["activity"] = await async_activity_view(
            hass, entry, user, f"{HISTORY_ASSET}{asset_id}", changes_assets=True
        )
    return view


def _profile(
    hass: HomeAssistant, household: Mapping[str, Any], asset_id: str, *, can_change: bool
) -> dict[str, Any] | None:
    """Its care profile, and for whoever may change it who reviewed it and what changed since."""
    record = household[SECTION_ASSETS][asset_id]
    if (profile := record.get("profile")) is None:
        return None
    reviewed = profile["reviewed"]
    return {
        "says": profile["says"],
        "reviewed": {
            "at": reviewed["at"],
            "name": user_name(hass, reviewed["actor"]) if can_change else None,
        },
        "since": since_review(profile, basis_of(record)) if can_change else [],
    }


def _readings(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    household: Mapping[str, Any],
    trust: Mapping[str, Any] | None,
    area_id: str | None,
) -> dict[str, tuple[float | None, str | None]]:
    """What the sources its room uses say now, of those this user may see (DL-62).

    Value and unit for each; a source that says nothing has no value. Nothing is averaged and no
    other room stands in.
    """
    place = get_place(hass, entry, area_id, is_admin=False) if area_id is not None else None
    found = (place or {}).get("environment") or {"purposes": {}, "others": {}}
    viewer = linked_person_id(hass, user)
    result = {}
    for purpose, detail in {**found["purposes"], **found["others"]}.items():
        source = detail["selected"]
        if source is None or purpose not in PURPOSES:
            continue
        if not user.permissions.check_entity(source["id"], POLICY_READ):
            continue
        if not is_administrator(user) and (
            evaluate_function(
                household,
                trust,
                {purpose: OPERATIONS},
                resolved_person_id=viewer,
                function=purpose,
                operation=OPERATION_VIEW,
            ).outcome
            is not FunctionOutcome.ROLE_PERMITS
        ):
            continue
        result[purpose] = (number(source["value"]), source["unit"])
    return result


def _other_unit(asset: Asset, purpose: str, value: float | None, unit: str | None) -> str | None:
    """The unit of the room's sensor, where the limit's own can't be compared with it."""
    limit = asset.limits.get(purpose)
    if limit is None or limit == NOT_APPLICABLE or not unit:
        return None
    return unit if standing(purpose, limit, value, unit) == OTHER_UNIT else None


def _limits(
    asset: Asset, readings: Mapping[str, tuple[float | None, str | None]]
) -> list[dict[str, Any]]:
    """What it should be kept in, each with the room's reading now."""
    shown: list[dict[str, Any]] = []
    for purpose in PURPOSES:
        if (limit := asset.limits.get(purpose)) is None:
            continue
        if limit == NOT_APPLICABLE:
            shown.append({"purpose": purpose, **limit})
            continue
        value, unit = readings.get(purpose, (None, None))
        shown.append(
            {
                "purpose": purpose,
                **limit,
                "now": None if value is None else round(value, 2),
                "now_unit": unit,
                "compared": compared(purpose, limit, value, unit),
                "standing": standing(purpose, limit, value, unit),
            }
        )
    return shown


def _water(hass: HomeAssistant, entry: HTBWConfigEntry, asset_id: str) -> dict[str, Any] | None:
    """The last water at it, and who checked it since."""
    watch: AssetWatch | None = entry.runtime_data.asset_watch
    if watch is None or (held := watch.water(asset_id)) is None:
        return None
    checked = held["checked"]
    return {
        "at": held["at"],
        "checked": checked and {"at": checked["at"], "name": user_name(hass, checked["user"])},
    }


async def async_asset_checked(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, asset_id: str
) -> None:
    """Somebody who may change Assets says that they checked this one after water (DL-331)."""
    watch: AssetWatch | None = entry.runtime_data.asset_watch
    if not may_change_assets(hass, entry, user):
        raise AssetError(ERR_NOT_ALLOWED)
    if watch is None:
        raise AssetError(ERR_NOT_SAVED)
    await watch.async_checked(asset_id, user.id)


def _labels(hass: HomeAssistant, entry: HTBWConfigEntry, asset_id: str) -> list[dict[str, Any]]:
    """The labels on its device now, by name."""
    device = _own_device(hass, entry, asset_id)
    known = lr.async_get(hass)
    found = [known.async_get_label(one) for one in (device.labels if device else ())]
    return sorted(
        (
            {"label_id": one.label_id, "name": one.name, "icon": one.icon, "color": one.color}
            for one in found
            if one is not None
        ),
        key=lambda one: str(one["name"]).casefold(),
    )


def _own_device(
    hass: HomeAssistant, entry: HTBWConfigEntry, asset_id: str
) -> dr.DeviceEntry | None:
    return dr.async_get(hass).async_get_device_by_identifier((DOMAIN, asset_id), entry.entry_id)


def _called(
    hass: HomeAssistant, entry: HTBWConfigEntry, household: Mapping[str, Any], asset_id: str
) -> list[dict[str, Any]]:
    """What it is called, and where: each Place's words for it, then the home's (place None)."""
    device = _own_device(hass, entry, asset_id)
    if device is None:
        return []
    return [
        *({"place": place, "name": name} for place, name in places_calling(hass, entry, device.id)),
        *(
            {"place": None, "name": g.name}
            for g in home_resources(household).vocabulary
            if device.id in g.resources
        ),
    ]


async def async_save_asset(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    asset_id: str | None,
    changes: Mapping[str, Any],
) -> str:
    """Add or change an Asset in one verified write, then bring its device in line.

    ``labels`` in ``changes`` are Home Assistant's, put on its device and not recorded.
    """
    at = datetime.now(UTC).isoformat()
    changes = dict(changes)
    # Photos of an Asset that is being added are put in place first, under its identifier.
    target = asset_id or new_asset_id()
    stored = await _async_files(hass, entry, user, target, changes, new=asset_id is None)
    labels = changes.pop("labels", None)
    if labels is not None:
        known = lr.async_get(hass)
        if not isinstance(labels, list) or not all(
            isinstance(one, str) and known.async_get_label(one) for one in labels
        ):
            raise AssetError(ERR_INVALID)
        if not changes and asset_id is not None:
            content = household_content(entry)
            if content is None:
                raise AssetError(ERR_NOT_SAVED)
            _require(hass, entry, user, content)
            _tag(hass, entry, asset_id, labels)
            return asset_id

    def _change(content: dict[str, Any]) -> str:
        _require(hass, entry, user, content)
        return apply_asset(
            content,
            asset_id=asset_id,
            changes=changes,
            areas={a.id for a in ar.async_get(hass).async_list_areas()},
            devices=_attachable(hass),
            people=person_names(hass),
            trackers=free_trackers(hass, content, asset_id) if changes.get("tracker_id") else (),
            actor=user.id,
            at=at,
            currency=hass.config.currency,
            stored=stored,
            new_id=target,
        )

    try:
        saved: str = await _async_commit(hass, entry, _change, SavedBy(user.id, at))
    except AssetError:
        if stored:
            kept = {one["id"]: one for files in stored.values() for one in files}
            await async_delete_files(hass, entry, target, kept)
        raise
    if labels is not None:
        _tag(hass, entry, saved, labels)
    return saved


async def _async_files(
    hass: HomeAssistant,
    entry: HTBWConfigEntry,
    user: User,
    asset_id: str,
    changes: dict[str, Any],
    *,
    new: bool,
) -> dict[str, list[dict[str, Any]]]:
    """Put sent files in place, or delete the one of a document that is taken away (DL-335).

    A file is deleted before its record: one that can't be deleted keeps its record, and if
    only saving fails the page says that the file is gone and it can be taken away again.
    """
    document, dropped = changes.get("document"), changes.get("drop_document")
    upload = document.get("upload") if isinstance(document, Mapping) else None
    papers = changes.get("papers")
    if upload is None and dropped is None and papers is None:
        return {}
    if papers is not None and not _papers_fit(papers, changes):
        raise AssetError(ERR_INVALID)
    content = household_content(entry)
    if content is None:
        raise AssetError(ERR_NOT_SAVED)
    _require(hass, entry, user, content)
    asset = assets(content).get(asset_id)
    if asset is None and not (new and papers is not None and set(papers) == {PHOTOS}):
        raise AssetError(ERR_NO_ASSET)
    if dropped is not None:
        if (
            asset is None
            or set(changes) != {"drop_document"}
            or dropped not in list(asset.documents)
        ):
            raise AssetError(ERR_INVALID)
        await async_delete_files(hass, entry, asset.asset_id, {dropped: asset.documents[dropped]})
        return {}
    sent: dict[str, list[Any]] = {}
    if upload is not None:
        sent["document"] = [upload]
        changes["document"] = _without_upload(document)
    if papers is not None:
        sent |= {form: [one["upload"] for one in files] for form, files in papers.items()}
        changes["papers"] = {
            form: [_without_upload(one) for one in files] for form, files in papers.items()
        }
    return await _async_keep(hass, entry, asset_id, sent)


def _papers_fit(papers: Any, changes: Mapping[str, Any]) -> bool:
    """Files by the form they came with: a care visit, a check-out or a check-in (DL-337, DL-338).

    They only come with what they belong to, which is saved with them. Photos belong to the Asset.
    """
    return (
        isinstance(papers, dict)
        and bool(papers)
        and set(papers) <= ({"visit", "custody", "checkin"} & set(changes)) | {PHOTOS}
        and all(
            isinstance(files, list)
            and 0 < len(files) <= PAPERS_MAX
            and all(isinstance(one, Mapping) and one.get("upload") for one in files)
            for files in papers.values()
        )
    )


def _without_upload(said: Any) -> dict[str, Any]:
    return {key: value for key, value in dict(said or {}).items() if key != "upload"}


async def _async_keep(
    hass: HomeAssistant, entry: HTBWConfigEntry, asset_id: str, sent: Mapping[str, list[Any]]
) -> dict[str, list[dict[str, Any]]]:
    """Put every file that was sent in place, or none of them."""
    kept: dict[str, list[dict[str, Any]]] = {key: [] for key in sent}
    try:
        for key, uploads in sent.items():
            for upload in uploads:
                kept[key].append(await async_keep_file(hass, entry, asset_id, upload))
    except AssetError:
        files = {one["id"]: one for done in kept.values() for one in done}
        await async_delete_files(hass, entry, asset_id, files)
        raise
    return kept


def document_for(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, asset_id: str, document_id: str
) -> Mapping[str, Any] | None:
    """One document if this user may see it now; None for none and for one that isn't theirs."""
    household, trust = household_content(entry), trust_content(entry.runtime_data.stores)
    try:
        if household is None or (asset := assets(household).get(asset_id)) is None:
            return None
        full = _permits(hass, user, household, trust, OPERATION_CONTROL)
        if not full and not _permits(hass, user, household, trust, OPERATION_VIEW):
            return None
    except ValueError:
        return None
    return documents_seen(asset.documents, full=full).get(document_id)


def _tag(hass: HomeAssistant, entry: HTBWConfigEntry, asset_id: str, labels: list[str]) -> None:
    if (device := _own_device(hass, entry, asset_id)) is None:
        raise AssetError(ERR_NO_ASSET)
    dr.async_get(hass).async_update_device(device.id, labels=set(labels))


async def async_decline_advice(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, key: str, *, declined: bool
) -> None:
    """Whether the household wants a recommended measure, for every Asset it was kept for."""

    def _change(content: dict[str, Any]) -> None:
        _require(hass, entry, user, content)
        apply_declined(content, key=key, declined=declined)

    at = datetime.now(UTC).isoformat()
    await _async_commit(hass, entry, _change, SavedBy(user.id, at))


async def async_remove_asset(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, asset_id: str
) -> None:
    """Remove an Asset, its documents and its own device; its attached device is never touched."""
    at = datetime.now(UTC).isoformat()
    content = household_content(entry)
    if content is not None:
        _require(hass, entry, user, content)
        if asset := assets(content).get(asset_id):
            await async_delete_files(hass, entry, asset_id, asset.documents)

    def _change(content: dict[str, Any]) -> None:
        _require(hass, entry, user, content)
        apply_removal(content, asset_id=asset_id, actor=user.id, at=at)

    await _async_commit(hass, entry, _change, SavedBy(user.id, at))


def _require(
    hass: HomeAssistant, entry: HTBWConfigEntry, user: User, content: Mapping[str, Any]
) -> None:
    """Asked inside the write, so access lost while it waited is never used."""
    if not _permits(
        hass, user, content, trust_content(entry.runtime_data.stores), OPERATION_CONTROL
    ):
        raise AssetError(ERR_NOT_ALLOWED)


async def _async_commit(
    hass: HomeAssistant, entry: HTBWConfigEntry, change: Any, by: SavedBy
) -> Any:
    try:
        outcome = await async_commit_household(hass, entry, change, by=by)
    except (PersonSetupError, ValueError) as err:
        raise AssetError(ERR_NOT_SAVED) from err
    async_sync_asset_devices(hass, entry)
    return outcome


# Its own device -------------------------------------------------------------------------------


def asset_of(device: dr.DeviceEntry | dr.ChildDeviceEntry) -> str | None:
    """The Asset this device stands for, if BehavesWell made it for one."""
    return next(
        (
            identifier[1]
            for identifier in device.identifiers
            if identifier[0] == DOMAIN and identifier[1].startswith(ASSET_ID_PREFIX)
        ),
        None,
    )


@callback
def async_sync_asset_devices(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Give every Asset its device, in its Area, and remove those of Assets no longer kept.

    Nothing changes while the Assets can't be read.
    """
    content = household_content(entry)
    if content is None:
        return
    try:
        held = assets(content)
        labels = home_resources(content).asset_labels
    except ValueError:
        return
    registry = dr.async_get(hass)
    areas = ar.async_get(hass)
    known = lr.async_get(hass)
    for asset in held.values():
        identifier = (DOMAIN, asset.asset_id)
        made = registry.async_get_device_by_identifier(identifier, entry.entry_id) is None
        device = registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={identifier},
            name=asset.name,
            manufacturer=asset.details.get("maker"),
            model=asset.details.get("model"),
        )
        area_id = asset.area_id if areas.async_get_area(asset.area_id or "") else None
        if device.area_id != area_id:
            registry.async_update_device(device.id, area_id=area_id)
        if made and (tags := {one for one in labels if known.async_get_label(one)}):
            registry.async_update_device(device.id, labels=device.labels | tags)
    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        if (asset_id := asset_of(device)) is not None and asset_id not in held:
            registry.async_remove_device(device.id)
    # A new Asset, a new room or a new limit counts at once.
    watch: AssetWatch | None = entry.runtime_data.asset_watch
    if watch is not None:
        watch.async_look()


async def async_seed_asset_label(hass: HomeAssistant, entry: HTBWConfigEntry) -> None:
    """Start the labels for new Assets with one called Asset, once; a later choice is kept.

    The home's own label by that name is used as it is. Without one, it is made. Nothing else
    that has the label is looked at or changed.
    """
    content = household_content(entry)
    if content is None or KEY_ASSET_LABELS in (content.get(SECTION_HOME_RESOURCES) or {}):
        return
    known = lr.async_get(hass)
    label = known.async_get_label_by_name(SEED_LABEL) or known.async_create(
        SEED_LABEL, icon=SEED_LABEL_ICON
    )
    evidence = {"at": datetime.now(UTC).isoformat(), "actor": ACTOR_BEHAVESWELL}

    def _change(held: dict[str, Any]) -> None:
        section = held.get(SECTION_HOME_RESOURCES) or {"changed": evidence}
        held[SECTION_HOME_RESOURCES] = {KEY_ASSET_LABELS: [label.label_id], **section}

    try:
        await async_commit_household(hass, entry, _change)
    except PersonSetupError, ValueError:
        # Tried again at the next start; until then new Assets have no label.
        _LOGGER.debug("The label for new Assets could not be saved")
