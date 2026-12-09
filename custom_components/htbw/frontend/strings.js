// English strings for the BehavesWell Core panel, kept in one module so the panel can
// be localized later (Issue #226). Product name per DL-153: BehavesWell Core.

export const STRINGS = Object.freeze({
  appName: "BehavesWell Core",
  primaryNavigation: "BehavesWell Core sections",
  perspectiveNavigation: "Framework perspectives",
  breadcrumb: "Breadcrumb",
  openHomeAssistantSidebar: "Open the Home Assistant sidebar",
  sections: "Sections",
  destinations: Object.freeze({
    home: "Home",
    people: "People",
    places: "Places",
    assets: "Assets",
    readiness: "Review & Readiness",
    settings: "Settings",
    help: "Help / About",
  }),
  layers: Object.freeze({
    foundation: "Foundation",
    truth: "Truth",
    identity: "Identity",
    "operational-trust": "Operational Trust",
    stewardship: "Stewardship",
    continuity: "Continuity",
    concierge: "Concierge",
  }),
  // The question each layer answers: DL-153 §1 and framework.md, verbatim (title case).
  layerQuestions: Object.freeze({
    foundation: "What Platform Model and Native Capabilities Provide the Substrate?",
    truth: "What Is Actually True Now?",
    identity: "Who Do We Believe This Is?",
    "operational-trust": "What Is Allowed?",
    stewardship: "What Matters, and What Must Be Cared For?",
    continuity: "What Should Be Remembered, Restored, Resumed, or Transferred?",
    concierge: "What Should Happen Now?",
  }),
  // Household-facing purposes (Owner direction on #226, 2026-12-08).
  layerPurposes: Object.freeze({
    foundation:
      "Provides the underlying platform, capabilities, and relationships on which the six " +
      "Framework stages operate.",
    truth:
      "Interprets evidence about people, places, devices, environmental conditions, and " +
      "current state.",
    identity:
      "Brings together available evidence to form a belief, with a stated confidence, about " +
      "who is engaging with the home.",
    "operational-trust":
      "Protects boundaries through authorization, privacy, permissions, consent, and verification.",
    stewardship:
      "Represents what the household says matters, such as people, pets, cherished items, " +
      "comfort, health, and experiences, and helps care for it.",
    continuity:
      "Preserves preferences, experiences, and context across time, so they can be resumed or " +
      "carried from room to room.",
    concierge: "Orchestrates experiences, actions, recommendations, and responses.",
  }),
  layerZero: "Layer 0",
  stagePrefix: "Stage",
  selectedSubject: Object.freeze({
    people: "Selected person",
    places: "Selected place",
    assets: "Selected asset",
  }),
  homeIntro: "Choose People, Places or Assets to work with a part of your home.",
  frameworkTitle: "The BehavesWell Framework",
  frameworkIntro:
    "Foundation is Layer 0: the platform the six Framework stages operate on. " +
    "In this edition, that is Home Assistant.",
  notAvailable:
    "This section is not available yet. It arrives in a later update of BehavesWell Core.",
  subjectNotAvailable:
    "This page is not available yet. It arrives in a later update of BehavesWell Core.",
  notFoundTitle: "Page not found",
  notFound: "This BehavesWell Core page does not exist.",
  goHome: "Go to Home",
  loading: "Loading…",
  errorTitle: "BehavesWell Core could not load",
  retry: "Try again",
  errors: Object.freeze({
    unauthorized: "Your Home Assistant account cannot use BehavesWell Core.",
    connection: "The connection to Home Assistant was lost. Check the connection, then try again.",
    not_found: "This page's subject no longer exists in Home Assistant.",
    unknown:
      "Something went wrong. Try again; if it keeps happening, check the Home Assistant log.",
  }),
  versionLabel: "Version",
  places: Object.freeze({
    intro:
      "Places are your Home Assistant Areas, and any you have merged. Choose one to see how " +
      "it takes part in BehavesWell Core.",
    empty: "There are no Areas in Home Assistant yet.",
    emptyAdmin: "Add a Place to create your first Area.",
    roomConfigured: "BehavesWell Room",
    // Owner-approved commissioning status (#226, 2026-12-08); not an error.
    noRoom: "No BehavesWell Setup Yet",
    vocabularyCount: (count) => `Vocabulary: ${count}`,
    resourceCount: (count) => `Devices/Entities: ${count}`,
    attention: (count) => `${count} need${count === 1 ? "s" : ""} attention`,
    mergedTag: "Merged Place",
    memberList: (names) => names.join(", "),
    references: (count) => (count === 1 ? "1 assignment" : `${count} assignments`),
    missing: (count) => `${count} missing`,
    unreadable: "Room configuration cannot be read",
    staleTitle: "Rooms whose Area was removed",
    staleIntro:
      "These Rooms' configuration is kept. Restore the Area in Home Assistant, or remove " +
      "the Room from the BehavesWell Core integration page.",
    addPlace: "Add Place",
    addPlaceName: "Name of the new Area",
    create: "Create",
    creating: "Creating…",
    cancel: "Cancel",
    nameRequired: "Enter a name for the Area.",
    openExisting: (name) => `Open ${name}`,
    setupTitle: "Room Setup",
    setupIntro:
      "Configure how this Place participates in BehavesWell Core, including its interaction " +
      "devices, environmental sources, and commissioned capabilities.",
    interactionTitle: "Room Interaction",
    interactionIntro:
      "Choose which commissioned devices BehavesWell uses to listen, speak, and interact in " +
      "this Place.",
    notConfigured: "Not configured",
    configured: "Configured",
    proposedTag: "proposed, not saved",
    notSavedTag: "not saved yet",
    unavailableTag: "unavailable",
    useThis: "Use this device",
    useThisSource: "Use this source",
    chooseResource: "Choose…",
    saveSelections: "Save selections",
    refreshFailed: "Saved, but this page could not be refreshed.",
    roleUnavailable: (name) => `${name} is unavailable in Home Assistant. Choose a replacement.`,
    roleChooseDefault: "Needs attention: choose one.",
    roleRemoved: "Needs attention: the default was removed. Choose a replacement.",
    searchTargets: "Search devices and entities",
    searchLabels: "Search Labels",
    noMatches: "No matches.",
    removeLabelFilter: (name) => `Remove Label filter ${name}`,
    notRoom: "No BehavesWell Setup Yet.",
    notRoomUser: "An administrator can set it up.",
    notRoomAdmin: "Saving Devices & Capabilities makes this Place a BehavesWell Room.",
    rename: "Rename",
    saving: "Saving…",
    saved: "Saved.",
    noneAssigned: "None assigned",
    missingTag: "missing",
    formScope:
      "Each search lists only items with the right capability, from this Place's Area. Show " +
      "all beside a search adds items from every Area, for that search only. Current " +
      "assignments are always kept, wherever they are.",
    formScopeMerged:
      "Each search lists only items with the right capability, from the merged Areas. Show " +
      "all beside a search adds items from every Area, for that search only. Items in a " +
      "merged Area are saved with that Area, so unmerging keeps them there.",
    mergedName: "Name of this Merged Place",
    showAll: "Show all",
    addAnother: "Add another…",
    remove: "Remove",
    removeLabel: (fn, item, n) => `Remove ${fn.toLowerCase()} ${item} ${n}`,
    noAssignments: "No assignments yet",
    unassigned: "Unassigned",
    toolbar: "Places actions",
    mergePlaces: "Merge Places",
    unmergePlace: "Unmerge Place",
    mergeIntro:
      "Select at least two Places on the same Floor. The first one you select sets the Floor. " +
      "Places without a Floor, and Places already merged, cannot be selected. Home Assistant's " +
      "Areas are not changed.",
    mergeSelected: (count) => (count === 1 ? "1 Place selected" : `${count} Places selected`),
    mergeName: "Name the Merged Place",
    createMerged: "Create Merged Place",
    creatingMerged: "Creating…",
    selectPlace: (name) => `Select ${name}`,
    mergeTooFew: "Select at least two Places.",
    mergeNameRequired: "Enter a name for the Merged Place.",
    merged: (name) => `${name} was created. Its Places now appear as one card.`,
    unmergeIntro: "Select the Merged Place to dissolve.",
    unmergeMembers: "These Places return as separate cards:",
    unmergeKeeps:
      "Everything saved with each Place stays with it. Home Assistant's Areas, devices and " +
      "entities are not changed.",
    unmergeNames: (fn, name) => `${fn}: “${name}” is copied to each Place that has no name of its own.`,
    unmergeKeepsOwn: (place, name) => `${place} keeps its own name “${name}”.`,
    unmergeChoose:
      "These were added to the Merged Place but don't belong to one of its Areas. Choose where " +
      "each one goes:",
    unmergeEveryPlace: "Every Place",
    unmergeChooseOne: "Choose…",
    unmergeNothing: "Nothing needs a decision.",
    unmergeConfirm: "Unmerge",
    unmerging: "Unmerging…",
    unmerged: (name) => `${name} was dissolved. Its Places are separate again.`,
    unmergeMissing: "Choose where each item goes before unmerging.",
    unmergeItem: (item) => item,
    partOf: (name) => `This Place is part of the Merged Place ${name}. Set it up there.`,
    openMerged: (name) => `Open ${name}`,
    membersLabel: "Merged Places",
    mergedAttention: Object.freeze({
      member_missing: "A merged Area no longer exists in Home Assistant.",
      floors_differ: "The merged Areas are now on different Floors in Home Assistant.",
      too_few_members: "Fewer than two merged Areas remain.",
    }),
    vocabularyTitle: "Devices & Capabilities",
    vocabularyIntro:
      "Name what your household calls things, then choose the Home Assistant devices and " +
      "entities that answer to that name.",
    vocabularyNone: "No vocabulary yet.",
    capability: "Capability",
    chooseCapability: "Choose…",
    whatCalledThis: "What do you call this?",
    noCapabilities: "No configured Home Assistant integration offers a capability yet.",
    labelFilter: "Filter by Labels",
    labelFilterHint:
      "Optional. Shows devices and entities with any chosen Label. It only narrows the list " +
      "below; it is not saved and never changes what is already assigned.",
    noneWithLabels: "Nothing else here has a chosen Label. Clear a Label or turn on Show all.",
    onOffTag: "on/off only",
    onOffDisclosure:
      "Some of these turn only on and off. Asked for a level, they turn on (or off at 0%); " +
      "dimmable lights take the level.",
    saveVocabulary: "Save Vocabulary",
    assigned: "Assigned devices/entities",
    addGroup: "Add vocabulary",
    removeGroup: "Remove vocabulary",
    removeGroupLabel: (name) => `Remove ${name}`,
    newGroup: "New vocabulary",
    noSource: "No compatible source is configured in Home Assistant.",
    noneHere: "Nothing with this capability here. Turn on Show all to list others.",
    noMoreHere: "Nothing else with this capability here. Turn on Show all to list others.",
    noMoreSources: "Nothing else with this capability.",
    chooseCapabilityFirst: "Choose a capability to list its devices and entities.",
    groupProblem: Object.freeze({
      name: (n) => `Vocabulary ${n}: enter what you call it.`,
      capability: (n) => `Vocabulary ${n}: choose a capability.`,
      targets: (n) => `Vocabulary ${n}: choose at least one device or entity, or remove it.`,
      duplicate: (n) => `Vocabulary ${n}: another entry already uses this name.`,
    }),
    notChoosable:
      "General Reasoning providers can't be chosen here yet; that needs a decision that is " +
      "still open.",
    unavailableTag: "unavailable",
    needsCommissioning: "Needs commissioning",
    needsCommissioningTag: "needs commissioning",
    adoptionIntro:
      "BehavesWell already uses these, but no vocabulary includes them yet. Add each one to " +
      "vocabulary and save it; what uses it now keeps working and is not changed.",
    adoptInteraction: (fn) => `Room Interaction: ${fn}`,
    adoptEnvironment: (purpose) => `Room Environment: ${purpose}`,
    adoptInto: (name) => `Add to ${name}`,
    adoptNew: "Add as new vocabulary",
    attentionTag: "needs attention: no longer eligible",
    addTargetLabel: (group) => `Add to ${group}`,
    unreadableRoom:
      "This Room's stored configuration cannot be read. It has not been changed. Check the " +
      "BehavesWell Core integration page.",
    staleArea:
      "This Area no longer exists in Home Assistant. Its BehavesWell Room configuration is kept " +
      "unchanged.",
    placeGone: "This Place does not exist in Home Assistant.",
    backToPlaces: "Back to Places",
  }),
  capabilities: Object.freeze({
    lighting: "Lighting",
    covers: "Shades and covers",
    climate: "Climate (HVAC)",
    media: "Media",
    temperature: "Temperature",
    humidity: "Humidity",
    weather: "Weather",
    news: "News",
    calendar: "Calendar",
    voice_assistant: "Voice Assistant",
    remote: "Remote",
    interface: "Interface",
    dew_point: "Dew Point",
    illuminance: "Illuminance",
    carbon_dioxide: "Carbon Dioxide (CO₂)",
    carbon_monoxide: "Carbon Monoxide (CO)",
    voc: "Volatile Organic Compounds (VOC)",
    formaldehyde: "Formaldehyde",
    ozone: "Ozone",
    nitrogen_dioxide: "Nitrogen Dioxide",
    pm1: "PM1",
    pm25: "PM2.5",
    pm10: "PM10",
    noise: "Noise",
    pressure: "Pressure",
    leak: "Leak",
    vibration: "Vibration",
    occupancy: "Occupancy",
    airq_mold_index: "air-Q Mold-Free Index",
    todo: "To-do lists",
    assets: "Assets (Asset Intelligence)",
  }),
  functions: Object.freeze({
    voice_input: "Voice input",
    spoken_response_output: "Spoken response output",
    interface: "Interface",
    physical_remote: "Physical remote",
  }),
  // Room Environment (DL-62, DL-157).
  environment: Object.freeze({
    title: "Room Environment",
    intro:
      "Choose the authoritative sources BehavesWell uses to understand environmental " +
      "conditions in this Place.",
    temperature: "Temperature",
    humidity: "Humidity",
    nativeNote:
      "Temperature and Humidity are this Area's own Home Assistant settings; BehavesWell " +
      "reads them and keeps no copy. Changing one updates the Area in Home Assistant.",
    nativeNoteUser:
      "Temperature and Humidity are this Area's own Home Assistant settings. Only a Home " +
      "Assistant administrator can change them.",
    openArea: "Open Area settings",
    mergedUnset: "Each merged Area's own source:",
    mergedDecision:
      "A Merged Place's Primary Authority needs a decision before one can be chosen. No merged " +
      "Area's sensor is picked on its behalf.",
    pendingTitle: (count) => `Categories awaiting a decision (${count})`,
    pendingReason:
      "Those Home Assistant offers can be commissioned under Devices & Capabilities, but there " +
      "is no place to record a Primary Authority for them yet, so none can be chosen here. " +
      "Nothing is averaged or chosen automatically.",
    pending: Object.freeze({
      dew_point: "Dew Point",
      illuminance: "Illuminance",
      uv: "UV",
      voc: "VOC",
      formaldehyde: "Formaldehyde",
      ozone: "Ozone",
      nitrogen_dioxide: "Nitrogen Dioxide",
      co2: "CO₂",
      pm25: "PM2.5",
      pm10: "PM10",
      mold: "Mold",
      leak: "Leak",
      pressure: "Pressure",
      vibration: "Vibration",
      noise: "Noise",
    }),
    moldNote:
      "Mold: a provider's mold-free index (higher is better, such as air-Q's) and Asset " +
      "Intelligence's calculated mold risk (higher is worse) are different scales, kept " +
      "separate and never combined.",
  }),
  writeErrors: Object.freeze({
    unauthorized: "Only a Home Assistant administrator can do this. Nothing was changed.",
    duplicate: "An Area with this name already exists. Nothing was created.",
    already_configured: "This Place is already a BehavesWell Room. Nothing was changed.",
    not_found: "This Place no longer exists in Home Assistant. Nothing was changed.",
    invalid: "One of the selections is not valid. Nothing was changed.",
    unsupported:
      "This Room has an assignment this form cannot edit. Nothing was changed. Use the " +
      "BehavesWell Core integration page.",
    unreadable:
      "This Room's stored configuration cannot be read. Nothing was changed. Check the " +
      "BehavesWell Core integration page.",
    not_loaded: "BehavesWell Core is not running. Nothing was changed.",
    connection: "The connection to Home Assistant was lost. Check the connection, then try again.",
    unknown: "Something went wrong and nothing was changed. Try again.",
    too_few: "Select at least two Places. Nothing was changed.",
    floor_mismatch: "All Places must be on the same Floor. Nothing was changed.",
    no_floor: "A Place without a Floor cannot be merged. Nothing was changed.",
    already_merged: "One of these Places is already merged. Nothing was changed.",
    name_required: "Enter a name. Nothing was changed.",
    name_too_long: "That name is too long. Nothing was changed.",
    name_taken: "Another Merged Place already has this name. Nothing was changed.",
    destination_required: "Choose where each item goes. Nothing was changed.",
    vocabulary_name: "Each vocabulary entry needs a name. Nothing was changed.",
    vocabulary_empty_group:
      "Each vocabulary entry needs at least one device or entity. Nothing was changed.",
    vocabulary_capability: "Each vocabulary entry needs a capability. Nothing was changed.",
    vocabulary_duplicate: "Two vocabulary entries have the same name. Nothing was changed.",
    vocabulary_ineligible:
      "A chosen device or entity doesn't have that capability. Nothing was changed.",
    interaction_not_commissioned:
      "A Room Interaction choice isn't commissioned under Devices & Capabilities. Nothing was " +
      "changed.",
    environment_invalid:
      "Home Assistant did not accept that source for this Area. Nothing was changed.",
    vocabulary_in_use:
      "Something removed here is this Room's Room Interaction default or Room Environment " +
      "source. Choose another there first, or keep it here. Nothing was changed.",
    vocabulary_conflict:
      "A Place already uses one of these names for a different capability. Rename it, then try " +
      "again. Nothing was changed.",
  }),
});
