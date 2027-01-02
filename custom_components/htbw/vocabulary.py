"""Household vocabulary commissioning (Issue #226, Slice 2; DL-163).

The household defines what it calls things; Home Assistant establishes which
capabilities and resources exist. A vocabulary group is a household name, one
recognized capability, and at least one explicitly assigned native entity. Room
Configuration persists the mapping (contextual-vocabulary.md, *Ownership*): the group
list lives in the Place (or Merged Place) record's data in ``htbw.household`` under
``vocabulary``, beside the Room's assignments, and nowhere else.

Capability eligibility comes only from Home Assistant: an entity's domain and, where a
capability needs one, its device class or providing integration (the registry
``platform``). A friendly name is never consulted, and the vocabulary word never
implies a capability. Each capability below maps one of the Room capabilities DL-161
enumerates, or a DL-60 Environmental Purpose, onto the native metadata that already
expresses it. AI capabilities follow the Person and are never a Room's (DL-240, DL-242).

Only an integration's **primary** entities are eligible. An entity its integration
marks with an ``entity_category`` (``config`` or ``diagnostic``) is a setting or a
reading about the device itself, such as a speaker's Loudness switch, a voice
satellite's Mute or LED Ring, or a chip temperature. Home Assistant's own targeting
excludes these entities from Area and device targets for the same reason.

Supporting on/off never makes something a light (DL-164, as corrected 2026-12-08).
Lighting admits primary ``light`` entities only. A switch that powers a lamp becomes
eligible through Home Assistant's own classification: the entity's *Show as: Light*
setting (Core's ``switch_as_x``) creates a light entity, which qualifies, and hides
the switch, so the switch is offered once, as the light. No ``switch`` entity is
Lighting merely because it turns on and off.

Room Interaction functions keep their governed classification (DL-88); a household
name for one (``function_names``) is a label beside it, never a replacement.

Three interaction-surface families (DL-169) let Devices & Capabilities commission
the resources Room Interaction draws on, each with a governed native rule:
**Voice assistant** admits primary ``assist_satellite`` entities; **Remote** admits
primary ``remote`` entities only (``event`` and ``button`` are too broad to imply a
remote); **Interface** is a device family admitting only devices provided by Home
Assistant's Companion app (``mobile_app``) or the Core Fully Kiosk Browser integration
(``fully_kiosk``), the native integrations that represent a device running a Home
Assistant dashboard. Arbitrary devices are never classified as interfaces or remotes.
Membership in a family is commissioning; eligibility for a Room Interaction role is
decided separately (``interaction.py``).

**One capability catalog** (DL-237). ``CATALOG`` is the single authoritative definition of
the household's capabilities: each one's stable identifier, its native eligibility rules
and its metadata (category, whether it can be viewed, whether it can be operated, and the
native entity feature an operation needs). Room Vocabulary uses the capabilities marked
``room_vocabulary`` (``CAPABILITIES``: every Place capability, DL-242); Function
Permissions uses the same identifiers for every capability that can be viewed or operated
(``capability_catalog.py``). Different presentations, one catalog. View and operation
support come from Home Assistant's own entity domains and features, never from an
entity's existence alone: a capability whose operation depends on an entity feature (a
calendar that can create events) supports operation only where an available entity
reports that feature.

**The catalog is what Home Assistant has** (DL-242). ``CATALOG`` names and describes the
capabilities BehavesWell knows well; it is not a list of what the household may use. Every
other primary entity an installed integration provides is a **derived** capability, named by
Home Assistant's own classification: its entity domain, and for a sensor or binary sensor its
device class (``sensor.wind_speed``), or the domain alone when it has none. Only Home
Assistant's own machinery is left out (``NOT_HOUSEHOLD``, ``EXCLUDED_PLATFORMS``). A button,
number, select or text entity on a device that already offers a capability is part of that
device's capability, never a capability of its own. Each capability has a **scope**: a
Person capability (mail, calendars, lists, information sources, AI, phone notifications)
follows the Person and is set up in Person Setup; a Place capability lives in a Room and is
offered by Room Vocabulary. A derived capability belongs wherever its entities do: the Room
whose Area holds them, else what Home Assistant's integration category suggests
(``placement.py``, DL-246). Weather is the **Home's** (DL-243):
it is set up in Entire Home > Setup (``home_resources.py``), as the Home's calendars, lists and
mailbox are beside a Person's own.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.components.light import ATTR_SUPPORTED_COLOR_MODES, brightness_supported
from homeassistant.const import ATTR_DEVICE_CLASS, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, valid_entity_id
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import CONF_FUNCTION_NAMES, CONF_VOCABULARY, DOMAIN, InteractionFunction

NAME_MAX_LENGTH = 100
# Other names for the same devices or services (DL-288), and how many one entry may have.
CONF_ALSO_CALLED = "also_called"
ALSO_CALLED_MAX = 10

SCOPE_PLACE = "place"
SCOPE_PERSON = "person"
SCOPE_HOME = "home"

# Home Assistant machinery rather than a household capability (DL-242): never in the catalog.
NOT_HOUSEHOLD = frozenset({"automation", "script", "person", "zone", "update", "device_tracker"})
# Integrations whose entities describe Home Assistant itself, and BehavesWell's own entities.
EXCLUDED_PLATFORMS = frozenset({"backup", "hassio", "htbw"})
# Entities that adjust a device rather than being a capability of their own (DL-242).
AUXILIARY_DOMAINS = frozenset({"button", "number", "select", "text"})
# What BehavesWell itself offers the home to use, rather than tells it.
_OWN_SERVICES = frozenset({"conversation", "stt"})
# Domains a derived capability splits by device class.
_CLASSED_DOMAINS = frozenset({"sensor", "binary_sensor"})

# Native entity feature bits an operation needs (DL-237). Home Assistant's own values,
# named here so the catalog loads without importing those integrations; a test checks each
# against Home Assistant's enum (AssistSatelliteEntityFeature.ANNOUNCE,
# CalendarEntityFeature.CREATE_EVENT, CameraEntityFeature.ON_OFF,
# TodoListEntityFeature.CREATE_TODO_ITEM).
FEATURE_SATELLITE_ANNOUNCE = 1
FEATURE_CALENDAR_CREATE_EVENT = 1
FEATURE_CAMERA_ON_OFF = 1
FEATURE_TODO_CREATE_ITEM = 1

# Supported operations reported for an assigned resource (DL-164). Only Lighting's are
# modelled; other capabilities report none rather than guess.
OPERATION_ON_OFF = "on_off"
OPERATION_BRIGHTNESS = "brightness"


@dataclass(frozen=True, slots=True)
class CapabilityRule:
    """Native eligibility for an entity.

    An entity matches when it has the rule's domain and, where set:
    - ``device_class``: its effective device class;
    - ``exclude_device_classes``: none of these device classes;
    - ``platform``: its providing integration (registry ``platform``);
    - ``translation_key``: its integration's translation key, the registry's stable,
      language-independent name for what the entity measures;
    - ``exclude_translation_keys``: none of these translation keys;
    - ``requires_device``: it belongs to a native device.

    The translation key is used only where Home Assistant has no device class for the
    measurement, or one device class covers two measurements, such as dew point
    reported as ``temperature`` (DL-170). A friendly name is never consulted.
    """

    domain: str
    device_class: str | None = None
    platform: str | None = None
    translation_key: str | None = None
    exclude_translation_keys: tuple[str, ...] = ()
    exclude_device_classes: tuple[str, ...] = ()
    requires_device: bool = False


# The Action-Risk Class of a capability (DL-76): what happens if this is wrong?
RISK_CONVENIENCE = "convenience"
RISK_DISCLOSURE = "disclosure"
RISK_FINANCIAL = "financial"
RISK_SAFETY = "safety"
RISK_SECURITY = "security"
RISK_GOVERNANCE = "governance"


@dataclass(frozen=True, slots=True)
class Capability:
    """The rules admitting an entity or, for a device family, a device.

    Every capability is filtered the same way (DL-170): a Place's default scope is its
    own Area(s), and **Show all** adds every other Area and resources with no Area. No
    capability or integration has a geographic exception.
    """

    rules: tuple[CapabilityRule, ...]
    # A device family admits native devices, not entities (DL-169): a device whose
    # config entries include one of these integrations.
    device_integrations: tuple[str, ...] = ()
    # Only its devices with an identifier of the integration's that starts like this.
    device_identifier: str = ""
    # Catalog metadata (DL-237). ``category`` groups the capability for presentation.
    category: str = "devices"
    # Whether its state can be viewed, and whether it can be operated at all.
    view: bool = True
    control: bool = False
    # Operation needs this native entity feature (``supported_features`` bit), when set.
    control_feature: int | None = None
    # Offered for Room Vocabulary (Devices & Capabilities); False for a capability only
    # Function Permissions presents.
    room_vocabulary: bool = True
    # A capability no entity rule describes: its own contract says when it is available
    # (Room Posture, DL-236; household energy, DL-252).
    behaveswell: bool = False
    # Where it belongs (DL-242, DL-243): a Place (Room Vocabulary), a Person (Person Setup)
    # or the Home (Entire Home > Setup).
    scope: str = SCOPE_PLACE
    # A Person capability the Home may have its own of too: calendars, lists, mail (DL-243).
    home_too: bool = False
    # Derived from Home Assistant's classification, not described in ``CATALOG``.
    derived: bool = False
    # Its Action-Risk Class (DL-76). One that declares none is treated as Disclosure, never as
    # one that needs no identity (``security_levels``).
    risk: str = RISK_DISCLOSURE
    # Operating it starts at ``moderate``, not ``very_high`` as its class does
    # (Owner, DL-257: water and gas are not as strict as security).
    evidence_enough: bool = False

    @property
    def is_device_family(self) -> bool:
        """True when the family's members are native devices."""
        return bool(self.device_integrations)


def _sensor(*device_classes: str) -> tuple[CapabilityRule, ...]:
    return tuple(CapabilityRule("sensor", device_class) for device_class in device_classes)


def _comfort(*rules: CapabilityRule) -> Capability:
    """An everyday reading, such as temperature, air quality or light level: nobody need be
    recognized to hear it (Owner, DL-257, DL-261)."""
    return Capability(rules, category=_ENV, risk=RISK_CONVENIENCE)


# Ordered as the panel lists them. Environmental capabilities (DL-60 Environmental
# Purposes, DL-170) use Home Assistant's sensor device classes. Two bounded,
# integration-specific rules cover air-Q measurements Home Assistant has no device class
# for (carbon monoxide in mg/m³ and formaldehyde), identified by the integration's
# translation key. The air-Q mold index is a Provider-Derived Environmental Indicator and
# keeps its provider-qualified name (DL-62); it is never relabelled as a risk score
# (review §43). Assets are BehavesWell Core's own records, each with its own native device
# (DL-158, DL-322); only those devices are offered, never another integration's.
_ENV = "environment"
_INFO = "information"
_PERSON: dict[str, Any] = {"scope": SCOPE_PERSON, "room_vocabulary": False}
_PERSON_INFO: dict[str, Any] = {"category": _INFO, **_PERSON}


def _operated(domain: str, risk: str, *, evidence_enough: bool = False) -> Capability:
    """A Home Assistant domain a household operates: a device of its Place, viewed and
    controlled, and offered by Room Vocabulary like any other (DL-242)."""
    return Capability(
        (CapabilityRule(domain),), control=True, risk=risk, evidence_enough=evidence_enough
    )


# The covers that let somebody in, as Home Assistant's own Google Assistant integration
# protects them (``OpenCloseTrait.COVER_2FA``). Every other cover, one without a device class
# included, is a shade or like one.
DOOR_ACCESS_CLASSES = ("door", "garage", "gate")

CATALOG: dict[str, Capability] = {
    "lighting": Capability((CapabilityRule("light"),), control=True, risk=RISK_CONVENIENCE),
    # Shades and thermostats are comfort, never safety (Owner, DL-256): Convenience.
    "covers": Capability(
        (CapabilityRule("cover", exclude_device_classes=DOOR_ACCESS_CLASSES),),
        control=True,
        risk=RISK_CONVENIENCE,
    ),
    "climate": Capability((CapabilityRule("climate"),), control=True, risk=RISK_CONVENIENCE),
    "media": Capability((CapabilityRule("media_player"),), control=True, risk=RISK_CONVENIENCE),
    "voice_assistant": Capability(
        (CapabilityRule("assist_satellite"),),
        category="interaction",
        control=True,
        control_feature=FEATURE_SATELLITE_ANNOUNCE,
    ),
    "remote": Capability((CapabilityRule("remote"),), control=True, risk=RISK_CONVENIENCE),
    # Commissioning for Room Interaction only: nothing to view or operate (DL-169).
    "interface": Capability(
        (),
        device_integrations=("mobile_app", "fully_kiosk"),
        category="interaction",
        view=False,
    ),
    "temperature": _comfort(
        CapabilityRule("sensor", "temperature", exclude_translation_keys=("dew_point",))
    ),
    "humidity": _comfort(*_sensor("humidity")),
    "dew_point": _comfort(CapabilityRule("sensor", "temperature", translation_key="dew_point")),
    "illuminance": _comfort(*_sensor("illuminance")),
    "carbon_dioxide": _comfort(*_sensor("carbon_dioxide")),
    "carbon_monoxide": _comfort(
        *_sensor("carbon_monoxide"),
        CapabilityRule("sensor", platform="airq", translation_key="carbon_monoxide"),
    ),
    "voc": _comfort(*_sensor("volatile_organic_compounds", "volatile_organic_compounds_parts")),
    "formaldehyde": _comfort(
        CapabilityRule("sensor", platform="airq", translation_key="formaldehyde")
    ),
    "ozone": _comfort(*_sensor("ozone")),
    "nitrogen_dioxide": _comfort(*_sensor("nitrogen_dioxide")),
    "pm1": _comfort(*_sensor("pm1")),
    "pm25": _comfort(*_sensor("pm25")),
    "pm10": _comfort(*_sensor("pm10")),
    "noise": _comfort(*_sensor("sound_pressure")),
    "pressure": _comfort(*_sensor("pressure", "atmospheric_pressure")),
    "leak": Capability((CapabilityRule("binary_sensor", "moisture"),), category=_ENV),
    "vibration": Capability((CapabilityRule("binary_sensor", "vibration"),), category=_ENV),
    # Somebody is there, never who: comfort (Owner, DL-258). Naming who is home is not a capability.
    "occupancy": Capability(
        (CapabilityRule("binary_sensor", "occupancy"), CapabilityRule("binary_sensor", "presence")),
        category=_ENV,
        risk=RISK_CONVENIENCE,
    ),
    "airq_mold_index": _comfort(CapabilityRule("sensor", platform="airq", translation_key="mold")),
    # Person capabilities (DL-242): they follow the Person, not a Room, and are set up in
    # Person Setup. Person-private calendars, lists and mailboxes stay governed by their own
    # associations: a permission never reaches another Person's private information (DL-237).
    # Weather describes where the Home is: a Home resource, set up in Entire Home > Setup (DL-243).
    "weather": Capability(
        (CapabilityRule("weather"),),
        category=_INFO,
        scope=SCOPE_HOME,
        room_vocabulary=False,
        risk=RISK_CONVENIENCE,
    ),
    "news": Capability(
        (CapabilityRule("event", platform="feedreader"),), risk=RISK_CONVENIENCE, **_PERSON_INFO
    ),
    "calendar": Capability(
        (CapabilityRule("calendar"),),
        control=True,
        control_feature=FEATURE_CALENDAR_CREATE_EVENT,
        home_too=True,
        **_PERSON_INFO,
    ),
    "todo": Capability(
        (CapabilityRule("todo"),),
        control=True,
        control_feature=FEATURE_TODO_CREATE_ITEM,
        home_too=True,
        **_PERSON_INFO,
    ),
    # Mail has no native mail domain: the mail integrations' own sensors (unread counts and
    # similar), identified by their providing integration. Reading only; nothing is sent.
    "mail": Capability(
        (
            CapabilityRule("sensor", platform="ms365_mail"),
            CapabilityRule("sensor", platform="imap"),
        ),
        home_too=True,
        **_PERSON_INFO,
    ),
    # AI, whichever provider Home Assistant has (no vendor identity, DL-240 clause 1).
    # General knowledge says nothing about anybody, so nobody need be sure who asks (DL-259).
    "ai_conversation": Capability(
        (CapabilityRule("conversation"),),
        control=True,
        category="ai",
        risk=RISK_CONVENIENCE,
        **_PERSON,
    ),
    "ai_tasks": Capability((CapabilityRule("ai_task"),), control=True, category="ai", **_PERSON),
    "notifications": Capability(
        (CapabilityRule("notify"),), control=True, category="interaction", **_PERSON
    ),
    # Place capabilities Home Assistant provides as services or scenes.
    "speech_to_text": Capability((CapabilityRule("stt"),), category="interaction"),
    "text_to_speech": Capability((CapabilityRule("tts"),), category="interaction", control=True),
    "scenes": Capability((CapabilityRule("scene"),), control=True, risk=RISK_CONVENIENCE),
    "assets": Capability(
        (),
        device_integrations=(DOMAIN,),
        device_identifier="asset~",
        category=_INFO,
        control=True,
        home_too=True,
        behaveswell=True,
    ),
    # Home Assistant domains a household operates: devices of their Place (DL-242).
    # Operating one never skips Operational Trust: arming or disarming an alarm, unlocking
    # a lock and every other consequential action keep their identity and confirmation
    # requirements (DL-76).
    "alarm_control_panel": _operated("alarm_control_panel", RISK_SECURITY),
    "door_access": Capability(
        tuple(CapabilityRule("cover", device_class) for device_class in DOOR_ACCESS_CLASSES),
        control=True,
        risk=RISK_SECURITY,
    ),
    "camera": Capability(
        (CapabilityRule("camera"),),
        control=True,
        control_feature=FEATURE_CAMERA_ON_OFF,
    ),
    "fan": _operated("fan", RISK_CONVENIENCE),
    "humidifier": _operated("humidifier", RISK_CONVENIENCE),
    "lawn_mower": _operated("lawn_mower", RISK_SAFETY),
    "lock": _operated("lock", RISK_SECURITY),
    "siren": _operated("siren", RISK_SAFETY),
    "switch": _operated("switch", RISK_CONVENIENCE),
    "vacuum": _operated("vacuum", RISK_CONVENIENCE),
    "valve": _operated("valve", RISK_SAFETY, evidence_enough=True),
    "water_heater": _operated("water_heater", RISK_SAFETY, evidence_enough=True),
    # The meters chosen for Home Assistant's Energy dashboard (DL-252): never operated, and
    # available while the household has chosen one (``household_energy``).
    "household_energy": Capability(
        (), category=_INFO, scope=SCOPE_HOME, room_vocabulary=False, behaveswell=True
    ),
    # Finding things that have a tracker and are on no Person (DL-287): only ever viewed.
    "shared_trackers": Capability(
        (), category=_INFO, scope=SCOPE_HOME, room_vocabulary=False, behaveswell=True
    ),
    # The home's music by request (DL-301): what may be chosen and played, never on which speaker.
    "music": Capability(
        (),
        control=True,
        scope=SCOPE_HOME,
        room_vocabulary=False,
        risk=RISK_CONVENIENCE,
    ),
    # BehavesWell's own (DL-236): available while a Place uses Room Postures.
    "room_posture": Capability(
        (),
        category="behaveswell",
        control=True,
        room_vocabulary=False,
        behaveswell=True,
        risk=RISK_CONVENIENCE,
    ),
}

# Room Vocabulary's presentation of the catalog (DL-161, DL-170): Devices & Capabilities,
# discovery, the inventory and save validation use these.
CAPABILITIES: dict[str, Capability] = {
    capability: definition
    for capability, definition in CATALOG.items()
    if definition.room_vocabulary
}


class VocabularyError(ValueError):
    """A vocabulary write the household must correct; ``code`` names the problem."""

    def __init__(self, code: str, detail: str = "") -> None:
        """Keep the problem code; the detail is for logs only, never shown."""
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code


def also_called_field(names: Iterable[str]) -> dict[str, list[str]]:
    """Other names as they are stored and sent: left out when there are none."""
    return {CONF_ALSO_CALLED: list(names)} if names else {}


def stored_also_called(raw: Mapping[str, Any]) -> tuple[str, ...]:
    """The other names of one stored group; ``TypeError`` if malformed."""
    names = raw.get(CONF_ALSO_CALLED, [])
    if not isinstance(names, list) or not all(isinstance(n, str) and n for n in names):
        raise TypeError("Other names must be a list of text")
    return tuple(names)


def checked_also_called(raw: Any, name: str, taken: set[str]) -> tuple[str, ...]:
    """The other names submitted for ``name``; adds them to ``taken`` (case-insensitive).

    One name means one thing to an owner, so a name or other name used there already is
    refused; repeating one, or the name itself, is only tidied away. ``VocabularyError``.
    """
    if raw is None:
        return ()
    if not isinstance(raw, list) or not all(isinstance(n, str) for n in raw):
        raise VocabularyError("invalid")
    names: dict[str, str] = {}
    for value in raw:
        other = normalize_name(value)
        if len(other) > NAME_MAX_LENGTH:
            raise VocabularyError("name_too_long", other[:20])
        if other and other.casefold() != name.casefold():
            names.setdefault(other.casefold(), other)
    if len(names) > ALSO_CALLED_MAX:
        raise VocabularyError("too_many_names", name)
    if taken & set(names):
        raise VocabularyError("duplicate_name", name)
    taken |= set(names)
    return tuple(names.values())


@dataclass(frozen=True, slots=True)
class VocabularyGroup:
    """One saved group: household name, capability, explicit native resources.

    ``device_ids`` holds a device family's members (DL-169). An entity group keeps its
    exact existing shape (``entity_ids`` only); a device group stores ``device_ids``
    only. ``also_called`` holds other names for the same devices (DL-288); a group without
    any keeps its exact earlier shape.
    """

    name: str
    capability: str
    entity_ids: tuple[str, ...]
    device_ids: tuple[str, ...] = ()
    also_called: tuple[str, ...] = ()

    @property
    def key(self) -> tuple[str, str]:
        """Identity within one Place: the household name (case-insensitive) and capability."""
        return (self.name.casefold(), self.capability)

    @property
    def targets(self) -> tuple[str, ...]:
        """Every member, entities then devices."""
        return self.entity_ids + self.device_ids

    def to_dict(self) -> dict[str, Any]:
        """The stored shape."""
        data: dict[str, Any] = {"name": self.name, "capability": self.capability}
        if self.entity_ids or not self.device_ids:
            data["entity_ids"] = list(self.entity_ids)
        if self.device_ids:
            data["device_ids"] = list(self.device_ids)
        return data | also_called_field(self.also_called)

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> VocabularyGroup:
        """Parse a stored group; raises ``KeyError``, ``TypeError`` or ``ValueError``."""
        name, capability = raw["name"], raw["capability"]
        entity_ids = raw["entity_ids"] if "device_ids" not in raw else raw.get("entity_ids", [])
        if not isinstance(name, str) or not isinstance(capability, str):
            raise TypeError("Vocabulary group name and capability must be text")
        if not isinstance(entity_ids, list) or not all(isinstance(e, str) for e in entity_ids):
            raise TypeError("Vocabulary group entity_ids must be a list of text")
        device_ids = raw.get("device_ids", [])
        if not isinstance(device_ids, list) or not all(isinstance(d, str) for d in device_ids):
            raise TypeError("Vocabulary group device_ids must be a list of text")
        return cls(
            name=name,
            capability=capability,
            entity_ids=tuple(entity_ids),
            device_ids=tuple(device_ids),
            also_called=stored_also_called(raw),
        )


def load_groups(data: Mapping[str, Any]) -> list[VocabularyGroup]:
    """The saved groups in stored order; raises on malformed data."""
    raw = data.get(CONF_VOCABULARY, [])
    if not isinstance(raw, list):
        raise TypeError("Vocabulary must be a list")
    return [VocabularyGroup.from_dict(item) for item in raw]


def load_function_names(data: Mapping[str, Any]) -> dict[str, str]:
    """Household names for Room Interaction functions; raises on malformed data."""
    raw = data.get(CONF_FUNCTION_NAMES, {})
    if not isinstance(raw, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in raw.items()
    ):
        raise TypeError("Function names must map text to text")
    return dict(raw)


def normalize_name(value: Any) -> str:
    """A household name with surrounding and repeated whitespace removed."""
    return " ".join(value.split()) if isinstance(value, str) else ""


def entity_device_class(hass: HomeAssistant, entity_id: str) -> str | None:
    """The entity's device class: the registry's (user, then integration), else its state's."""
    entry = er.async_get(hass).async_get(entity_id)
    if entry is not None and (entry.device_class or entry.original_device_class):
        return entry.device_class or entry.original_device_class
    state = hass.states.get(entity_id)
    value = state.attributes.get(ATTR_DEVICE_CLASS) if state is not None else None
    return value if isinstance(value, str) else None


def entity_exists(hass: HomeAssistant, entity_id: str) -> bool:
    """True when Home Assistant knows the entity (registry or state machine)."""
    return er.async_get(hass).async_get(entity_id) is not None or (
        hass.states.get(entity_id) is not None
    )


def entity_available(hass: HomeAssistant, entity_id: str) -> bool:
    """True when the entity has a current state other than unavailable."""
    state = hass.states.get(entity_id)
    return state is not None and state.state != STATE_UNAVAILABLE


def _rule_matches(hass: HomeAssistant, entity_id: str, rule: CapabilityRule) -> bool:
    if entity_id.split(".", 1)[0] != rule.domain:
        return False
    if rule.device_class is not None and entity_device_class(hass, entity_id) != rule.device_class:
        return False
    if (
        rule.exclude_device_classes
        and entity_device_class(hass, entity_id) in rule.exclude_device_classes
    ):
        return False
    needs_entry = (
        rule.platform is not None
        or rule.translation_key is not None
        or bool(rule.exclude_translation_keys)
        or rule.requires_device
    )
    if not needs_entry:
        return True
    entry = er.async_get(hass).async_get(entity_id)
    if entry is None:
        # Without a registry entry only a rule that needs nothing from it can match.
        return not (rule.platform or rule.translation_key or rule.requires_device)
    if rule.platform is not None and entry.platform != rule.platform:
        return False
    if rule.translation_key is not None and entry.translation_key != rule.translation_key:
        return False
    if entry.translation_key is not None and entry.translation_key in rule.exclude_translation_keys:
        return False
    return not (rule.requires_device and entry.device_id is None)


def entity_primary(hass: HomeAssistant, entity_id: str) -> bool:
    """False for an entity its integration categorizes as configuration or diagnostic."""
    entry = er.async_get(hass).async_get(entity_id)
    return entry is None or entry.entity_category is None


def entity_capable(hass: HomeAssistant, entity_id: str, capability: str) -> bool:
    """True when Home Assistant reports the entity has the capability.

    The one eligibility rule: discovery, the capability list, supported operations and
    save validation all call it, so the panel never offers what a save would refuse,
    and a save never accepts what the panel would not offer. What BehavesWell tells
    with entities of its own, such as its to-do list of care for Assets, is never something the
    home has; its agent and its speech recognition are.
    """
    own = er.async_get(hass).async_get(entity_id)
    if own is not None and own.platform == DOMAIN and own.domain not in _OWN_SERVICES:
        return False
    if capability not in CATALOG:
        if not is_derived_id(capability):
            return False
        entry = er.async_get(hass).async_get(entity_id)
        return entry is not None and derived_capability(hass, entry) == capability
    definition = CATALOG[capability]
    if not entity_exists(hass, entity_id):
        return False
    if not entity_primary(hass, entity_id):
        return False
    return any(_rule_matches(hass, entity_id, rule) for rule in definition.rules)


def is_derived_id(capability: str) -> bool:
    """True for the shape of a derived capability identifier (DL-242).

    A Home Assistant entity domain, or ``sensor.<device class>`` / ``binary_sensor.<device
    class>``; never one ``CATALOG`` describes.
    """
    if capability in CATALOG:
        return False
    domain, _, device_class = capability.partition(".")
    if not _is_slug(domain) or domain in NOT_HOUSEHOLD:
        return False
    if device_class:
        return domain in _CLASSED_DOMAINS and _is_slug(device_class)
    return True


def _is_slug(value: str) -> bool:
    return bool(value) and all(c.islower() or c.isdigit() or c == "_" for c in value)


# Derived capabilities whose class is not the undeclared one: motion, like occupancy, says that
# somebody is there and not who (Owner, DL-258); a battery is an everyday reading (Owner, DL-261).
_DERIVED_RISKS = {
    "binary_sensor.motion": RISK_CONVENIENCE,
    "binary_sensor.battery": RISK_CONVENIENCE,
    "sensor.battery": RISK_CONVENIENCE,
}


def capability_definition(capability: str) -> Capability | None:
    """The definition of any capability identifier: described in ``CATALOG``, or derived."""
    if capability in CATALOG:
        return CATALOG[capability]
    if not is_derived_id(capability):
        return None
    domain, _, device_class = capability.partition(".")
    return Capability(
        (CapabilityRule(domain, device_class or None),),
        room_vocabulary=False,
        derived=True,
        risk=_DERIVED_RISKS.get(capability, RISK_DISCLOSURE),
    )


def _curated(hass: HomeAssistant, entity_id: str) -> bool:
    """True when a capability ``CATALOG`` describes claims the entity."""
    return any(
        _rule_matches(hass, entity_id, rule)
        for definition in CATALOG.values()
        for rule in definition.rules
    )


def _householdly(entry: er.RegistryEntry) -> bool:
    """An enabled, visible, primary entity that is not Home Assistant's own machinery."""
    return (
        entry.disabled_by is None
        and entry.hidden_by is None
        and entry.entity_category is None
        and entry.domain not in NOT_HOUSEHOLD
        and entry.platform not in EXCLUDED_PLATFORMS
    )


def derived_capability(hass: HomeAssistant, entry: er.RegistryEntry) -> str | None:
    """The derived capability an entity provides, or None (DL-242).

    None when the entity is not a household resource, when a capability ``CATALOG``
    describes claims it, or when it is a button, number, select or text entity on a device
    that already provides a capability.
    """
    if not _householdly(entry) or _curated(hass, entry.entity_id):
        return None
    if entry.domain in AUXILIARY_DOMAINS and entry.device_id is not None:
        for sibling in er.async_entries_for_device(er.async_get(hass), entry.device_id):
            if (
                sibling.entity_id != entry.entity_id
                and sibling.domain not in AUXILIARY_DOMAINS
                and _householdly(sibling)
            ):
                return None
    if entry.domain in _CLASSED_DOMAINS:
        device_class = entity_device_class(hass, entry.entity_id)
        if device_class:
            return f"{entry.domain}.{device_class}"
    return entry.domain


def service_device(hass: HomeAssistant, entry: er.RegistryEntry) -> bool:
    """True when the entity belongs to a device Home Assistant marks as a service."""
    if entry.device_id is None:
        return False
    device = dr.async_get(hass).async_get(entry.device_id)
    return getattr(device, "entry_type", None) is dr.DeviceEntryType.SERVICE


def device_exists(hass: HomeAssistant, device_id: str) -> bool:
    """True when Home Assistant's device registry knows the device."""
    return dr.async_get(hass).async_get(device_id) is not None


def device_capable(hass: HomeAssistant, device_id: str, capability: str) -> bool:
    """True when a device family admits the device (DL-169).

    The device must exist, be enabled, and be provided by one of the family's
    integrations (its config entries' domains). Nothing else qualifies a device.
    """
    definition = CAPABILITIES.get(capability)
    if definition is None or not definition.is_device_family:
        return False
    device = dr.async_get(hass).async_get(device_id)
    if device is None or device.disabled_by is not None:
        return False
    if definition.device_identifier and not any(
        domain in definition.device_integrations and value.startswith(definition.device_identifier)
        for domain, value in device.identifiers
    ):
        return False
    for entry_id in device.config_entries:
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is not None and entry.domain in definition.device_integrations:
            return True
    return False


def target_capable(hass: HomeAssistant, target_id: str, capability: str) -> bool:
    """The one eligibility rule for a group member, entity or device."""
    definition = CAPABILITIES.get(capability)
    if definition is not None and definition.is_device_family:
        return device_capable(hass, target_id, capability)
    return entity_capable(hass, target_id, capability)


def _color_modes(hass: HomeAssistant, entity_id: str) -> Any:
    """A light's supported color modes: its registry capabilities, else its state's."""
    entry = er.async_get(hass).async_get(entity_id)
    if entry is not None and entry.capabilities:
        modes = entry.capabilities.get(ATTR_SUPPORTED_COLOR_MODES)
        if modes:
            return modes
    state = hass.states.get(entity_id)
    return state.attributes.get(ATTR_SUPPORTED_COLOR_MODES) if state is not None else None


def entity_operations(hass: HomeAssistant, entity_id: str, capability: str) -> list[str]:
    """The operations Home Assistant reports the resource supports for the capability.

    Lighting only (DL-164): an eligible light turns on and off; one whose supported
    color modes include a brightness mode (Core's ``brightness_supported``) also takes
    a level. A resource Home Assistant no longer has, one no longer eligible, or another
    capability reports none, so nothing is ever claimed that Home Assistant has not
    reported.
    """
    if capability != "lighting" or not entity_capable(hass, entity_id, capability):
        return []
    operations = [OPERATION_ON_OFF]
    if entity_id.startswith("light.") and brightness_supported(_color_modes(hass, entity_id)):
        operations.append(OPERATION_BRIGHTNESS)
    return operations


def _id_list(raw: Any) -> list[str]:
    """A submitted list of identifiers, deduplicated in order; raises if malformed."""
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(e, str) for e in raw):
        raise VocabularyError("invalid")
    return list(dict.fromkeys(raw))


def validate_groups(
    hass: HomeAssistant,
    raw_groups: Any,
    previous: Iterable[VocabularyGroup],
    place_capabilities: Iterable[str] = (),
    elsewhere: Iterable[str] = (),
) -> list[VocabularyGroup]:
    """Validate a complete submitted group list; raises ``VocabularyError``.

    Every group needs a household name, a recognized capability, and at least one
    member: entities for an entity family, devices for a device family (DL-169),
    never the other kind. A newly added member must have the capability now. A
    member the group already held with the same capability is kept even when it is
    missing or unavailable, so a saved assignment is never silently removed.

    ``place_capabilities`` are the capabilities a Room is offered besides those of
    ``CAPABILITIES`` (DL-242, DL-247); ``elsewhere``, those the household placed with the Home
    or People, or ignores (DL-247). A group the Place already held keeps its capability even
    when that is no longer a Room capability: it is kept, inactive, never removed by a save.
    """
    if not isinstance(raw_groups, list):
        raise VocabularyError("invalid")
    previous = list(previous)
    offered = (set(CAPABILITIES) | set(place_capabilities)) - set(elsewhere)
    previous_capabilities = {group.capability for group in previous}
    kept: set[tuple[str, str]] = {
        (group.capability, target) for group in previous for target in group.targets
    }
    groups: list[VocabularyGroup] = []
    names: set[str] = set()
    for raw in raw_groups:
        if not isinstance(raw, dict):
            raise VocabularyError("invalid")
        name = normalize_name(raw.get("name"))
        capability = raw.get("capability")
        if not name:
            raise VocabularyError("empty_name")
        if len(name) > NAME_MAX_LENGTH:
            raise VocabularyError("name_too_long", name[:20])
        if not isinstance(capability, str) or not (
            capability in offered or capability in previous_capabilities
        ):
            raise VocabularyError("unknown_capability", str(capability))
        if "entity_ids" not in raw and "device_ids" not in raw:
            raise VocabularyError("invalid")
        entity_ids = _id_list(raw.get("entity_ids"))
        device_ids = _id_list(raw.get("device_ids"))
        definition = capability_definition(capability)
        device_family = definition is not None and definition.is_device_family
        if entity_ids if device_family else device_ids:
            raise VocabularyError("ineligible", capability)
        members = device_ids if device_family else entity_ids
        if not members:
            raise VocabularyError("empty_group", name)
        for target in members:
            if not device_family and not valid_entity_id(target):
                raise VocabularyError("invalid", target)
            if (capability, target) not in kept and not target_capable(hass, target, capability):
                raise VocabularyError("ineligible", target)
        if name.casefold() in names:
            raise VocabularyError("duplicate_name", name)
        names.add(name.casefold())
        groups.append(
            VocabularyGroup(
                name=name,
                capability=capability,
                entity_ids=tuple(entity_ids),
                device_ids=tuple(device_ids),
                also_called=checked_also_called(raw.get(CONF_ALSO_CALLED), name, names),
            )
        )
    return groups


def validate_function_names(raw: Any) -> dict[str, str]:
    """Household names for the governed functions; an empty name removes it."""
    if not isinstance(raw, dict):
        raise VocabularyError("invalid")
    known = {function.value for function in InteractionFunction}
    names: dict[str, str] = {}
    for function, value in raw.items():
        if function not in known:
            raise VocabularyError("invalid", str(function))
        name = normalize_name(value)
        if len(name) > NAME_MAX_LENGTH:
            raise VocabularyError("name_too_long", name[:20])
        if name:
            names[function] = name
    return names
