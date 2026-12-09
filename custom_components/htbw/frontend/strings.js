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
      "Places are your Home Assistant Areas. Choose one to see how it takes part in " +
      "BehavesWell Core.",
    empty: "There are no Areas in Home Assistant yet.",
    emptyAdmin: "Add a Place to create your first Area.",
    roomConfigured: "BehavesWell Room",
    noRoom: "No BehavesWell Room yet",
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
    roomTitle: "Room interaction",
    roomIntro:
      "The Home Assistant entities and devices assigned to each interaction function in " +
      "this Place. Multiple selections are independent assignments, not a priority or " +
      "fallback order.",
    notRoom: "This Place is not set up as a BehavesWell Room yet.",
    notRoomUser: "An administrator can set it up.",
    setUpRoom: "Set up Room",
    editRoom: "Edit",
    save: "Save",
    saving: "Saving…",
    saved: "Saved.",
    noneAssigned: "None assigned",
    noneInArea: "Nothing with this capability in this Area. Turn on Show all to list others.",
    missingTag: "missing",
    entities: "Entities",
    devices: "Devices",
    formScope:
      "Each list shows only items with the right capability, from this Place's Area. Turn on " +
      "Show all to choose from every Area. Current assignments are always kept, wherever " +
      "they are.",
    interfaceNote:
      "Home Assistant reports no capability for interface hardware, so every device is listed.",
    showAll: "Show all",
    addAnother: "Add another…",
    remove: "Remove",
    singular: Object.freeze({ entities: "entity", devices: "device" }),
    pickLabel: (fn, item, n) => `${fn} ${item} ${n}`,
    removeLabel: (fn, item, n) => `Remove ${fn.toLowerCase()} ${item} ${n}`,
    addLabel: (fn, item) => `Add a ${fn.toLowerCase()} ${item}`,
    noneAnywhere: "Nothing with this capability in Home Assistant.",
    noMoreAnywhere: "Nothing else with this capability in Home Assistant.",
    noMoreInArea: "Nothing else with this capability in this Area. Turn on Show all to list others.",
    noAssignments: "No assignments yet",
    unassigned: "Unassigned",
    toolbar: "Places actions",
    unreadableRoom:
      "This Room's stored configuration cannot be read. It has not been changed. Check the " +
      "BehavesWell Core integration page.",
    staleArea:
      "This Area no longer exists in Home Assistant. Its BehavesWell Room configuration is kept " +
      "unchanged.",
    placeGone: "This Place does not exist in Home Assistant.",
    backToPlaces: "Back to Places",
  }),
  functions: Object.freeze({
    voice_input: "Voice input",
    spoken_response_output: "Spoken response output",
    interface: "Interface",
    physical_remote: "Physical remote",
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
  }),
});
