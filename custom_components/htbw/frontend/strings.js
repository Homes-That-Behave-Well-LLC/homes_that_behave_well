// English strings for the BehavesWell Core panel, kept in one module so the panel can
// be localized later (Issue #226). Product name per DL-153: BehavesWell Core.

// The vocabulary editor's words where a Person's differ from a Place's (DL-247).
const PERSONAL_WORDS = Object.freeze({
  vocabularyTitle: "Personal vocabulary",
  noCapabilities: "Nothing can be chosen yet.",
  noSource: "Nothing else with this capability can be chosen.",
  noneHere: "Nothing with this capability can be chosen.",
  noMoreHere: "Nothing else with this capability can be chosen.",
  noneWithLabels: "Nothing else has a chosen Label. Clear a Label to see more.",
  notChoosable:
    "Something that already belongs to the home or to another Person isn't listed. What everyone shares belongs to the home, in Entire Home > Setup.",
});

import { dayText } from "./days.js";

export const STRINGS = Object.freeze({
  // Before a change removes access somebody has now (DL-239 clause 8).
  accessReview: Object.freeze({
    title: "Remove access?",
    message: "This change takes away access to something that's set up now. You can give it back later under Capability settings and permissions or in Person Setup.",
    where: (name, places) => `${name} is set up ${places.join(", ")}.`,
    whereHome: "for the entire home",
    wherePlace: (name) => `in ${name}`,
    wherePerson: (name) => `for ${name}`,
    guest: "Anyone not identified (Guest)",
    noAccess: (names) => `No longer able to view or control ${names.join(", ")}.`,
    noView: (names) => `No longer able to view ${names.join(", ")}.`,
    noControl: (names) => `No longer able to control ${names.join(", ")}.`,
    connections: (names) => `What they set up of their own for ${names.join(", ")} is kept but isn't used.`,
    agent: "Their conversation agent is removed; the Persona is kept.",
    caretaker: (names) => `No longer able to act as caretaker for ${names.join(", ")}.`,
    cancel: "Keep access",
    confirm: "Remove access",
    // Moving a capability that is set up elsewhere (DL-276).
    moveTitle: (name, where) => `${name} is set up ${where}`,
    moveMessage: (to, from) =>
      `${{ home: "To use it for the entire home", place: "To use it in a Place", person: "To make it a Person's own" }[to] ?? "To use it where it's suggested"}, ` +
      `it must first be removed from ${from}, along with its Confirm who is asking levels there. Nothing is deleted from Home Assistant.`,
    movesTitle: "These are set up elsewhere",
    movesMessage:
      "To use them where they now belong, they must first be removed from where they are, along with their " +
      "Confirm who is asking levels there. Nothing is deleted from Home Assistant.",
    fromHome: "the entire home",
    moveCancel: "Cancel",
    moveConfirm: "Remove and change",
  }),
  appName: "BehavesWell Core",
  primaryNavigation: "BehavesWell Core sections",
  perspectiveNavigation: "Framework perspectives",
  breadcrumb: "Breadcrumb",
  openHomeAssistantSidebar: "Open the Home Assistant sidebar",
  assist: "Assist",
  openAssist: "Open Assist",
  sections: "Sections",
  // Unsaved Changes Protection (CAP-115, DL-223): the one dialog every explicit-save
  // surface uses when the household would leave input that is not saved.
  unsaved: Object.freeze({
    title: "Unsaved changes",
    message: "You have changes that haven't been saved. Would you like to save them before leaving?",
    saveAndLeave: "Save and leave",
    discard: "Discard changes",
    keepEditing: "Keep editing",
    saving: "Saving…",
  }),
  destinations: Object.freeze({
    framework: "Framework",
    people: "People",
    places: "Places",
    assets: "Assets",
    "entire-home": "Entire Home",
    readiness: "Review & Readiness",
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
  // The question each layer answers: DL-153 §1 and framework.md, verbatim (title case), except
  // Foundation's, which Core asks about Home Assistant, the platform it runs on (DL-273).
  layerQuestions: Object.freeze({
    foundation: "What Devices and Native Capabilities Are Provided by Home Assistant?",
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
  // What a section holds on a Place, a Person or the Home, where that says more than the
  // Framework's own purpose does (DL-273).
  sectionPurposes: Object.freeze({
    foundation: "Capabilities and devices provided by Home Assistant and its integrations, assigned to your vocabulary.",
  }),
  layerZero: "Layer 0",
  // The +/- control of a Framework section on a Place or Person page (DL-239).
  frameworkSection: Object.freeze({
    expand: (name) => `Expand ${name}`,
    collapse: (name) => `Collapse ${name}`,
  }),
  stagePrefix: "Stage",
  selectedSubject: Object.freeze({
    people: "Selected person",
    places: "Selected place",
    assets: "Selected asset",
  }),
  // On the main page, for administrators (DL-272).
  capabilitiesToReview: (n) => `${n} new ${n === 1 ? "capability" : "capabilities"} to review.`,
  reviewCapabilities: "Review in Entire Home Setup",
  mainIntro: "Choose People, Places, Assets or Entire Home to work with a part of your home.",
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
  goToFramework: "Go to Framework",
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
    emptyAdmin: "Add a Place to create your first Area in Home Assistant.",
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
      "These Rooms' configuration is kept. Settings > System > Repairs lets you reattach " +
      "each one to an existing Area or remove it permanently.",
    // Native Area management (DL-173): the Create/Update Area modal writes Home
    // Assistant's own Area registry; BehavesWell keeps no Area record of its own.
    addPlace: "Add Place",
    addPlaceLabel: "Add Place: create a Home Assistant area",
    editPlaceLabel: (name) => `Edit area ${name}`,
    cancel: "Cancel",
    setupTitle: "Room Setup",
    setupIntro:
      "Configure how this Place participates in BehavesWell Core, including its interaction " +
      "devices, environmental sources, and commissioned capabilities.",
    interactionTitle: "Room Interaction",
    // A Merged Place's speakers as one (DL-301), or a Room's (DL-308).
    together: Object.freeze({
      all: "All speakers together",
      some: (names) => `${names} together`,
      noRoomGroup: (name) => `Their speaker group isn't ready yet. BehavesWell keeps trying, and uses ${name} until then.`,
      needsMusicAssistant: "To use these speakers together, set up Music Assistant.",
      notInMusicAssistant: (names, one) => `To use these speakers together, add ${names} to Music Assistant. ${one ? "It isn't" : "They aren't"} available there.`,
      cantTell: (names, one) => `BehavesWell can't tell right now whether these speakers can play in sync, because ${names} ${one ? "is" : "are"} off, or grouped with another speaker. Turn ${one ? "it" : "them"} on and ungroup ${one ? "it" : "them"}, then open this page again.`,
      allApart: (names) => `${names} can't play in sync with each other, so choose one. Music Assistant decides this from how each speaker streams music.`,
      someApart: (names, one) => `${names} can't play in sync with the other speakers, so choose one. To use the others together, take ${one ? "it" : "them"} out of this Place's vocabulary.`,
      grouped: (names) => `${names} play together, as one speaker group BehavesWell made in Music Assistant.`,
      apart: (names) => `${names} are used together.`,
      noGroup: "Their speaker group isn't ready yet. BehavesWell keeps trying, and links them when you ask for music.",
      noMusicAssistant: "To play music on them together, set up Music Assistant.",
      leftOut: (names, one) => `${names} ${one ? "isn't" : "aren't"} available in Music Assistant, so music you ask for doesn't play there.`,
      and: " and ",
      chosenIn: "Each Room's own choice is used.",
      echo: "If you hear an echo, choose one of the speakers instead.",
    }),
    interactionIntro:
      "Choose which commissioned devices BehavesWell uses to listen, speak, and interact in " +
      "this Place.",
    notConfigured: "Not configured",
    configured: "Configured",
    notSavedTag: "not saved yet",
    unavailableTag: "unavailable",
    chooseResource: "Choose…",
    saveSelections: "Save selections",
    refreshFailed: "Saved, but this page could not be refreshed.",
    roleUnavailable: (name) => `${name} is unavailable in Home Assistant. Choose a replacement.`,
    roleChooseDefault: "Needs attention: choose one.",
    roleSame: "Same as Spoken response output",
    roleFollows: "Music plays on the Spoken response output speaker until you choose one here.",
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
    vocabularyRemoved: (name) => `${name} was removed.`,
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
    whatCalledHelp: "Use the name you'd say out loud. One or several both work: shade or shades.",
    alsoCalled: "Also called",
    alsoCalledHelp: "Optional. Other names for the same thing, with a comma between them: blinds, curtains.",
    alsoCalledNames: (names) => `Also called ${names.join(", ")}`,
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
    save: "Save",
    delete: "Delete",
    assigned: "Assigned devices/entities",
    addGroup: "Add vocabulary",
    deleteGroupLabel: (name) => `Delete vocabulary ${name}`,
    capabilityFrom: (name, providers) =>
      `${name} (${providers.length > 2 ? `${providers.slice(0, 2).join(", ")} and ${providers.length - 2} more` : providers.join(", ")})`,
    unusedGroup: (name, place) =>
      place === "ignore"
        ? `Not used: ${name} is ignored.`
        : place && place !== "new"
          ? `Not used: ${name} now belongs to ${{ home: "Entire Home", person: "Person", place: "Place" }[place]}.`
          : `Not used: ${name} isn't available here now.`,
    onlyElsewhere: (name, people) =>
      `${name} isn't listed: every source of it is set up for ${people.join(", ")}. Delete it there to use it for the entire home.`,
    clearTarget: (name) => `Clear ${name}`,
    replaceTarget: (name) => `Replace ${name}`,
    newGroup: "New vocabulary",
    goneFromHomeAssistant: "No longer in Home Assistant",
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
      "General questions to AI follow the Person, not the Room, so AI isn't chosen here. The " +
      "Home's AI source is in Entire Home > Setup, and each Person's Persona is on their Setup page.",
    unavailableTag: "unavailable",
    attentionTag: "needs attention: no longer eligible",
    addTargetLabel: (group) => `Add to ${group}`,
    unreadableRoom:
      "This Room's stored configuration cannot be read. It has not been changed. Check " +
      "Settings > System > Repairs and the Home Assistant log.",
    staleArea:
      "This Area no longer exists in Home Assistant. Its BehavesWell Room configuration is kept " +
      "unchanged.",
    placeGone: "This Place does not exist in Home Assistant.",
    backToPlaces: "Back to Places",
  }),
  // A selected Place's two tabs (DL-214, WP-19): Overview, the default, then Setup.
  tabs: Object.freeze({
    navigation: "Place views",
    overview: "Overview",
    setup: "Setup",
  }),
  // Entire Home (DL-273): the page for what belongs to the home. Its Setup's words are under settings.
  nowPlaying: Object.freeze({
    title: "Now playing",
    homeTitle: "Music in the home",
    music: "Music",
    source: "From",
    speaker: "Speaker",
    speakers: "Speakers",
    volume: "Volume now",
    by: (title, artist) => `${title} by ${artist}`,
    paused: (song) => `${song} (paused)`,
    unknown: "Something is playing, but the speaker doesn't say what",
  }),
  entireHome: Object.freeze({
    named: (name) => `Entire Home: ${name}`,
    title: "Entire Home",
    tabsNavigation: "Entire Home views",
    empty: "Nothing here for you to view yet.",
    today: (amount) => `${amount} so far today`,
    noUse: "Nothing recorded today",
    useNote: "From Home Assistant's own statistics, which it updates every hour.",
    posturesIntro: "The postures a Place can be in. Each Place's Overview shows its own.",
    // Whether BehavesWell answers in Assist (DL-286).
    assist: Object.freeze({
      title: "Assist",
      ai: "AI service",
      web: "Searches the web",
      on: "On",
      off: "Off",
      fallback: "Passed to when BehavesWell doesn't know",
      nobody: "No one",
      core: "BehavesWell Core",
      preferred: "Your preferred assistant",
      added: "Added, but not your preferred assistant",
      missing: "Not in Assist yet",
      voice: "Voice recognition",
      voiceStands: Object.freeze({
        not_chosen: "Off",
        chosen: "Not connected yet",
        connected: "On",
      }),
      chooseSpeech: "To recognize voices, choose a speech-to-text service under Voice recognition in Setup.",
      connectSpeech: "In Home Assistant's Voice assistants settings, open BehavesWell Core and set Speech-to-text to BehavesWell Core. Voices are compared after that.",
      steps: "What's left to do",
      add: "Add BehavesWell to Assist",
      adding: "Adding…",
      voiceAssistants: "Open Voice assistants",
      makePreferred: "In Home Assistant's Voice assistants settings, open the menu beside BehavesWell Core and choose Set as preferred.",
      localFirst: "In Home Assistant's Voice assistants settings, open BehavesWell Core and turn off \"Prefer handling commands locally\". While it's on, Home Assistant answers first, without your BehavesWell permissions.",
      devices: (names) => `These voice devices use another assistant: ${names.join(", ")}. On each device's page in Home Assistant, set Assistant to Preferred.`,
      window: "A browser or tablet remembers the assistant it used last. If Assist opens with another one, choose BehavesWell Core at the top of its window once.",
      errors: Object.freeze({
        assist_already_added: "BehavesWell Core is already in Assist. Reload this page.",
        assist_add_by_hand:
          "Home Assistant couldn't add it by itself. In Voice assistants, choose Add assistant, name it BehavesWell Core, and choose BehavesWell Core as its conversation agent.",
        assist_unavailable: "Home Assistant has no assistant to copy the voice settings from. Add one in Voice assistants first.",
        unknown: "BehavesWell Core couldn't be added. Nothing changed.",
      }),
    }),
  }),
  // The Place Overview (WP-19). It presents what Room Setup already holds and what Home
  // Assistant already reports; it never invents a state, a reading or an event.
  // What is set up, with its current details (DL-273).
  liveOverview: Object.freeze({
    reading: "Reading…",
    cannotRead: "What's set up here can't be read right now.",
    unavailable: "Unavailable",
    private: "Private",
    notPermitted: "Your role can't view this",
    noValue: "No current value",
    openAsset: "Open",
    openAssetLabel: (name) => `Open ${name} in Assets`,
    columns: Object.freeze({
      category: "Category",
      name: "What you call it",
      resource: "Device or entity",
      value: "Current value",
    }),
    events: (n) => (n === 1 ? "1 event in the next 7 days" : `${n} events in the next 7 days`),
    next: (title, when) => `Next: ${title}, ${when}`,
    untitled: "Untitled event",
    noEvents: "No events in the next 7 days",
    eventsUnavailable: "Events can't be read right now",
    tasks: (n) => `${n} to do`,
    messages: (n) => (n === 1 ? "1 message" : `${n} messages`),
    mailNote: "The number of messages is what the mail integration reports. Some count only unread mail, or only the latest messages.",
    latest: (title) => `Latest: ${title}`,
    volume: (level) => `volume ${level}`,
    setTo: (temperature) => `set to ${temperature}`,
    now: (temperature) => `now ${temperature}`,
    open: (level) => `${level} open`,
  }),
  // What was changed (DL-278). Each kind gets what it is called and the capabilities it is about.
  activity: Object.freeze({
    title: "Activity & Evidence",
    intro: "What was changed in BehavesWell, and music it was asked to start, stop, move or have follow somebody, newest first. Select one for its details.",
    assetIntro: "What was changed about this asset, newest first. Select one for its details.",
    cannotRead: "What was changed can't be read right now.",
    older: (n) => (n === 1 ? "Show 1 older change" : `Show ${n} older changes`),
    more: (n) => `Only the latest ${n} are shown.`,
    unknownKind: "Something was changed",
    filter: Object.freeze({ label: "What to show", all: "All", requests: "Requests", changes: "Setup and settings" }),
    // Music asked for (DL-307). Kept for ten days.
    requests: Object.freeze({
      kinds: Object.freeze({
        music_started: (name, place) => `Started ${name ?? "music"} in ${place}`,
        music_stopped: (_name, place) => `Stopped the music in ${place}`,
        music_paused: (_name, place) => `Paused the music in ${place}`,
        music_resumed: (_name, place) => `Resumed the music in ${place}`,
        music_moved: (_name, place, to) => `Moved the music from ${place} to ${to}`,
        music_follow: (_name, place) => `Asked for the music in ${place} to follow`,
        music_stay: (_name, place) => `Asked for the music to stay in ${place}`,
        music_followed: (_name, place, to) => `The music followed from ${place} to ${to}`,
      }),
      subjects: Object.freeze({
        you: "You",
        guest: "Guest, or someone who wasn't identified,",
        someone: "Somebody",
        unknown: "Somebody who is no longer in Home Assistant",
      }),
      typed: (used) => `asked for this in Assist${used}.`,
      spoken: (device) => `asked for this by voice${device ? `, on ${device}` : ""}.`,
      spokenIn: (place, device) => `asked for this by voice in ${place}${device ? `, on ${device}` : ""}.`,
      shared: (account) => `The screen was signed in as ${account}.`,
      followed: "The request was for the music to follow from room to room.",
      notSaid: "Who is shown only to people in the household.",
      music: "Music",
      howTitle: "How it knew who asked",
      how: Object.freeze({ signed_in: "Signed in to Home Assistant.", pin: "A PIN was entered." }),
      whyTitle: "Why it didn't know who asked",
      why: Object.freeze({
        no_pin: "No PIN was entered on a shared screen.",
        not_sure: "It wasn't sure enough.",
        no_comparison: "The voice couldn't be compared, and no one person's device was found in the room.",
        nobody_enrolled: "Nobody has a voiceprint yet, and no one person's device was found in the room.",
        too_little_speech: "Too little was said to compare the voice, and no one person's device was found in the room.",
        no_match: "The voice didn't match anybody's voiceprint.",
        two_voices: "More than one voice was heard.",
        two_people: "It could have been more than one person.",
        other: "The reason wasn't recorded.",
      }),
      match: (level) => `Voice match: ${level}.`,
      devices: Object.freeze({
        you: "One of your devices was in the room.",
        guest: "A device of whoever it sounded most like was in the room.",
        other: "One of their devices was in the room.",
      }),
      reached: (level) => `Together that made it ${level}.`,
      count: (n, all) => `${n} of ${all} music ${all === 1 ? "request" : "requests"} in the last 10 days ${n === 1 ? "wasn't" : "weren't"} identified.`,
    }),
    by: (name) => `by ${name}`,
    who: Object.freeze({
      you: "by you",
      guest: "by Guest, or someone who wasn't identified",
      automatic: "automatically",
      someone: "by somebody else",
      repairs: "in Home Assistant's Repairs",
      unknown: "by an account that is no longer in Home Assistant",
    }),
    byAccount: (name) => `by someone using ${name}`,
    // The details popup (DL-279): what started it, in words.
    subjects: Object.freeze({
      you: "You",
      account: (name) => `Someone using ${name}`,
      someone: "Somebody else",
      unknown: "An account that is no longer in Home Assistant",
    }),
    acts: Object.freeze({
      saved: "saved this in Setup",
      posture: "chose this on the Overview",
      volume: "set this on the Overview",
      other: "made this change in BehavesWell",
    }),
    with: Object.freeze({
      browser: ", in a web browser",
      apple_app: ", in the Home Assistant app on an Apple device",
      android_app: ", in the Home Assistant app on an Android device",
      access_token: ", through a program using an access token",
    }),
    started: (subject, act, used) => `${subject} ${act}${used}.`,
    accountOnly: "That account isn't linked to a person, so BehavesWell doesn't know who it was.",
    notSaid: "Who isn't shown, because it would tell where they were.",
    automatic: "BehavesWell or Home Assistant did this automatically.",
    repairs: "Somebody chose this in Home Assistant's Repairs, which doesn't say who.",
    notRecorded: "What it was before wasn't recorded.",
    saved: (things) => (!things.length ? "Setup changed" : things.length > 3 ? `Setup changed: ${things.slice(0, 2).join(", ")} and ${things.length - 2} more` : `Setup changed: ${things.join(", ")}`),
    named: (name, item) => `${name} (${item})`,
    fieldFor: (about, field) => `${about}: ${field}`,
    fields: Object.freeze({
      vocabulary: "Devices and services",
      vocabulary_name: "What you call it",
      vocabulary_also: "Also called",
      function_name: "What you call it",
      interaction: "Devices used",
      interaction_default: "Default device",
      environment_source: "Where the reading comes from",
      room_postures: "Uses Room Postures",
      place_setup: "BehavesWell setup",
      merged_name: "Merged Place name",
      merged_areas: "Merged Areas",
      ai_source: "AI source",
      asset_name: "Name",
      asset_type: "Asset type",
      asset_icon: "Icon",
      asset_area: "Place",
      asset_placement: "Placement",
      asset_matters: "How much it matters",
      asset_detail: "About it",
      asset_description: "Description",
      asset_limit: "Environment limits",
      asset_danger: "Danger limits",
      asset_why: "Care profile",
      asset_advice: "Under advisement",
      asset_worth: "Purchase",
      asset_value: "Value",
      asset_duty: "Care planned",
      asset_visit: "Care",
      asset_document: "Document",
      asset_custody: "Checked out",
      asset_weight: "How much it affects it",
      asset_hours: "Hours it can take",
      asset_care_settle: "Minutes before a reading counts",
      asset_care_clear: "Minutes back inside before red ends",
      asset_device: "Attached device",
      asset_tracker: "Attached tracker",
      asset_caretakers: "Looked after by",
      asset_kept: "Kept in Assets",
      asset_labels: "Labels for new assets",
      learning: "Learned behavior",
      learning_minutes: "Minutes before a level is remembered",
      my_playlist: "My playlist",
      house_playlist: "House playlist",
      music_say: "Says what it's doing when asked for music",
      music_music: "Names the music",
      music_room: "Names the room",
      music_place: "Room",
      music_first: "Starts the music after the announcement",
      follow_high: "Follow Timing when the level is High",
      follow_moderate: "Follow Timing when the level is Moderate",
      follow_low: "Follow Timing when the level is Low",
      follow_several: "Follow Timing with two or more devices",
      follow_one: "Follow Timing with one device",
      volume_resume: "Resume volume",
      volume_duck: "Duck",
      volume_announce: "Announce volume",
      light_level: "Resume level",
      light_color: "Resume color",
      web_search: "Searches the web",
      by_name: "Called by name",
      share_taste: "What I like is used when the home picks music",
      preferred_name: "Preferred name",
      assist_fallback: "Passed to when BehavesWell doesn't know",
      speech_to_text: "Speech-to-text service for voice recognition",
      belongs_to: "Belongs to",
      role: "Role",
      role_caretaker: "Can be a caretaker",
      posture_name: "Room Posture",
      asset_type_name: "Asset type",
      person_role: "Role",
      minor: "Minor",
      requires_caretaker: "Needs a caretaker",
      persona: "Persona",
      minor_instructions: "Instructions for a minor",
      voice: "Preferred voice",
      permissions_view: "Can view",
      permissions_control: "Can control",
      confirm_view: "Confirm who is asking, to view",
      confirm_control: "Confirm who is asking, to control",
      levels_view: "How sure to be, to view",
      levels_control: "How sure to be, to control",
      connection: "Connected",
      posture: "Room Posture",
    }),
    nothing: Object.freeze({
      permissions_view: "No role",
      permissions_control: "No role",
      confirm_view: "Not chosen",
      confirm_control: "Not chosen",
      levels_view: "Not chosen",
      levels_control: "Not chosen",
      posture: "Not established",
      volume_resume: "Not set",
      light_level: "Not set",
      light_color: "Not set",
      belongs_to: "Suggested",
      asset_area: "Entire Home",
      other: "Nothing",
    }),
    switches: Object.freeze({
      room_postures: ["On", "Off"],
      place_setup: ["Set up", "Not set up"],
      web_search: ["On", "Off"],
      learning: ["On", "Off"],
      other: ["Yes", "No"],
    }),
    // A Persona's own words are never shown here (DL-279).
    values: Object.freeze({ suggested: "Suggested words", own: "Own words", own_changed: "Own words, changed" }),
    basis: Object.freeze({
      caretaker: "A caretaker did this.",
      administrator: "An administrator removed the BehavesWell setup.",
      setup_reset: "The BehavesWell setup was removed.",
      person_removed: "The person was removed from Home Assistant.",
      restore_check: "Ended again after a backup was restored.",
      not_enrolled: "There was no voiceprint and no unfinished enrollment left.",
      volume_held: "The volume stayed at this level while something played, so it was learned.",
      light_held: "The light stayed like this, so it was learned.",
      capability_moved: "It now belongs somewhere else.",
      tracker_removed: "It is no longer on the person in Home Assistant.",
    }),
    kinds: Object.freeze({
      consent_granted: () => "Voice consent given",
      consent_confirmed: () => "Voice consent confirmed after a restore",
      consent_declined: () => "Voice consent declined",
      consent_withdrawn: () => "Voice consent ended",
      learning_on: () => "Learning from everyday requests turned on",
      learning_off: () => "Learning from everyday requests turned off",
      voice_deleted: () => "Voice data deleted",
      connected: (name, [kind]) => `${name} connected (${kind})`,
      disconnected: (name, [kind]) => `${name} disconnected (${kind})`,
      tracker_allowed: (name) => `${name ?? "A device tracker"} allowed to help with recognition`,
      tracker_withdrawn: (name) => `${name ?? "A device tracker"} no longer helps with recognition`,
      caretaker_assigned: (name) => `${name ?? "Somebody no longer in Home Assistant"} became a caretaker`,
      caretaker_removed: (name) => `${name ?? "Somebody no longer in Home Assistant"} is no longer a caretaker`,
      person_setup: () => "Role or Minor last changed",
      levels: (name, [kind]) => `How sure to be who is asking changed for ${name ?? kind}`,
      permissions: (_name, kinds) => (kinds.length > 3 ? `Permissions set for ${kinds.length} capabilities` : `Permissions changed for ${kinds.join(", ")}`),
      confirm: (_name, kinds) => (kinds.length > 3 ? `Confirm who is asking changed for ${kinds.length} capabilities` : `Confirm who is asking changed for ${kinds.join(", ")}`),
      home_setup: () => "Home vocabulary or AI source last changed",
      role_created: (name) => `Role ${name} added`,
      role_changed: (name) => `Role ${name} last changed`,
      role_retired: (name) => `Role ${name} removed`,
      posture_created: (name) => `Room Posture ${name} added`,
      posture_changed: (name) => `Room Posture ${name} last changed`,
      posture_retired: (name) => `Room Posture ${name} removed`,
      volume: (name) => `${{ resume: "Resume volume", duck: "Duck", announce: "Announce volume" }[name] ?? "Volume"} changed`,
      light: (name) => `What ${name ?? "a light"} comes back to changed`,
      posture: (name) => `Room Posture set to ${name ?? "one that no longer exists"}`,
    }),
  }),
  // Choosing Home Assistant labels (DL-322).
  labels: Object.freeze({
    none: "No labels.",
    gone: "A label no longer in Home Assistant",
    add: "Add a label",
    choose: "Choose a label",
    newLabel: "New label",
    make: "Create label",
    remove: (name) => `Remove the label ${name}`,
    errors: Object.freeze({
      name: "Give the label a name.",
      invalid_info: "Home Assistant already has a label with that name. Choose it from the list.",
      unknown: "The label couldn't be created. Try again.",
    }),
  }),
  // The Assets pages (DL-322).
  assets: Object.freeze({
    tabsNavigation: "Asset views",
    intro: "What matters in your home: what each thing is, where it belongs and who looks after it.",
    toolbar: "Assets actions",
    add: "Add Asset",
    search: "Find an asset",
    filters: "Show only",
    columns: Object.freeze({ name: "Name", floor: "Floor", place: "Place", type: "Asset type", status: "Status", care: "Next care", documents: "Documents", custody: "Checked out", limits: "Environment limits" }),
    all: Object.freeze({ status: "All", care: "All", documents: "All", custody: "All", floor: "All floors", place: "All places", type: "All types", limits: "All" }),
    limitsSet: Object.freeze({ some: "Set", none: "Not set" }),
    noFloor: "No floor",
    sortBy: "Sort by",
    clearFilters: "Clear filters",
    shown: (n, all) => (n === all ? `${n} ${n === 1 ? "asset" : "assets"}` : `${n} of ${all} ${all === 1 ? "asset" : "assets"}`),
    noMatch: "No asset matches.",
    empty: "No assets yet.",
    emptyAdd: "Choose Add Asset to add the first one.",
    notPermitted: "Your role isn't permitted to see the home's assets.",
    cannotRead: "Assets can't be read right now. Home Assistant's Repairs may say why.",
    cannotAdd: "Your role isn't permitted to add assets.",
    cannotChange: "Your role isn't permitted to change this asset.",
    gone: "There's nothing here, or it isn't available to you.",
    back: "Back to Assets",
    entireHome: "Entire Home",
    areaGone: "A room no longer in Home Assistant",
    personGone: "Somebody no longer in Home Assistant",
    deviceGone: "A device no longer in Home Assistant",
    newIntro: "Start with its name and where it belongs. You can add the rest next.",
    create: "Add and continue",
    name: "Name",
    type: "Asset type",
    belongsTo: "Place",
    belongsHelp: "The room it's kept in, or Entire Home for something that serves the whole home.",
    labels: "Labels",
    labelsHelp: "Home Assistant's labels. Use them to find assets when you set up a room's vocabulary, and in Home Assistant's own lists.",
    called: "What you call it",
    calledIn: (name, where) => `${name} (${where})`,
    notCalled: "Not in any room's vocabulary yet",
    device: "Attached device",
    devicePlaceholder: "Search devices",
    noDevice: "No device found",
    clearDevice: "Remove the device",
    deviceHelp: "Only if this asset is also a device in Home Assistant, such as a washing machine. The device itself isn't changed.",
    tracker: "Attached tracker",
    trackerPlaceholder: "Search trackers",
    noTracker: "No free tracker found",
    clearTracker: "Remove the tracker",
    trackerGone: "A tracker no longer in Home Assistant",
    trackerUnusable: "A tracker that can't be used now",
    trackerHelp: "A tag on this asset that shows which room it's in. Each asset has its own. A tracker on a person, or already on another asset, isn't listed.",
    whereNow: "Where it is now",
    byTracker: "By its tracker",
    where: Object.freeze({
      home: "At home, but its tracker can't tell which room right now.",
      unknown: "Its tracker can't be found right now.",
      unusable: "Its tracker can't be used. Choose another in Setup.",
    }),
    offered: (values) => `Its Home Assistant device says: ${values}.`,
    fill: "Use these",
    level: "How much it matters",
    levelNone: "Not said",
    reason: "Why",
    chooseReason: "Choose why",
    reasonNeeded: "Choose why before you save.",
    caretakers: "Looked after by",
    caretakersHelp: "The people responsible for it. This doesn't change what they're permitted to do.",
    pictureAlt: (name) => `Picture of ${name}`,
    noDescription: "Nothing has been written about it yet.",
    descriptions: Object.freeze({ guest: "Guest", owner: "Owner", insurance: "Insurance" }),
    descriptionsHelp: Object.freeze({
      guest: "For anybody who may see assets.",
      owner: "For the Household role and anyone who can change assets. Left empty, they're told what Guest is told.",
      insurance: "Only shown here, to people who can change assets. It's never said aloud or in Assist.",
    }),
    detailsIntro: "What is known about it. Leave empty what you don't know. The serial number is only shown to people who can change assets.",
    research: Object.freeze({
      title: "Research this",
      intro: "Your home's AI source suggests what is still empty, such as its maker, year or materials. What you write here, your answers and your photos are sent with the details listed below. Its name, room, descriptions and what you paid never are. Your AI service may charge for it.",
      newIntro: "Your home's AI source can suggest what it is from photos and what you already know. The name you typed, what you write here, the photos, the details you've used and your list of asset types are sent. Nothing is kept until you choose Add and continue. Your AI service may charge for it.",
      known: "What you know about it",
      knownHelp: "Anything that helps, such as the maker, the model, a serial number or where it came from.",
      sent: (names) => `Sent from its record: ${names}.`,
      questions: "It would like to know",
      questionsHelp: "Answer what you can and leave the rest. Your answers are sent when you ask again. They aren't kept unless you use a suggestion made from them.",
      sendAnswers: "Research with my answers",
      told: "What you told it",
      useInstead: "Use instead",
      replaces: "This would replace what's filled in now.",
      newNeeds: "Type a name or what you know about it first.",
      newNeedsPhoto: "Add a photo, or type a name or what you know about it first.",
      needsPhoto: "Add a photo, or add its maker, model or materials first and save.",
      photos: Object.freeze({
        add: "Photos",
        title: "Photos",
        keep: "Keep the photos",
        help: "Up to 4. A label or signature helps most. Everything in a photo is sent, so keep people and private papers out of it. Details your camera adds, such as where it was taken, are not sent.",
        kept: "The original photos are saved under Documents, only for people who can change assets.",
        notKept: "The photos aren't kept, because your home's Connected Storage isn't connected.",
        chosen: (name) => `Chosen: ${name}`,
        count: (n) => (n === 1 ? "1 photo" : `${n} photos`),
        dropLabel: (name) => `Remove ${name}`,
        titled: (n) => (n === 1 ? "Photo" : `Photo ${n}`),
      }),
      estimate: "Estimated value",
      about: (money) => `about ${money}`,
      discard: "Discard",
      discardLabel: (name) => `Discard the suggestion for ${name}`,
      usedAbove: "Filled in above. You can change it there.",
      allDone: "You've gone through every suggestion.",
      start: "Research this",
      again: "Research again",
      working: "Researching… This can take a minute or two.",
      needs: "Add its maker, model or materials first, and save.",
      unsaved: "Save or cancel your changes to About it first.",
      check: "An AI can be wrong, so check each one. An estimated value is not an appraisal. Nothing is kept until you choose Use and then save.",
      none: "It had nothing to suggest.",
      found: (n) => `${n} ${n === 1 ? "suggestion" : "suggestions"}`,
      source: (host) => `Source it gave: ${host}`,
      noSource: "It gave no source.",
      use: "Use",
      useLabel: (name) => `Use the suggestion for ${name}`,
      used: (card) => `Filled in under ${card}. Choose Save there to keep it.`,
      description: (name) => `${name} description`,
    }),
    mattersIntro: "Your household decides this. It's never worked out from what something costs.",
    statuses: Object.freeze({ green: "Green", yellow: "Yellow", red: "Red", unknown: "Not known" }),
    status: Object.freeze({
      intro: "How its room's readings are for it now, and how they have been.",
      good: "Every reading is within its limits.",
      noLimits: "No environment limits are set for it.",
      noStatus: "Its status can't be read right now.",
      why: Object.freeze({
        outside: (reading) => `${reading} is outside its limits.`,
        danger: (reading) => `${reading} is past its danger limit.`,
        worn: (reading) => `${reading} has been outside its limits for too long.`,
        recovering: (reading) => `${reading} is good again, and the asset is recovering.`,
        missing: (reading) => `There is no reading for ${reading}.`,
        water: () => "Water was detected in its room.",
      }),
      strain: (percent) => `Strain ${percent} %`,
      strainHelp: "Strain builds while a reading is outside its limits, and drains slowly once it's good again. At 100 % the asset is at risk.",
      checked: "I've checked it",
      checkHelp: "It stays red until someone has checked the asset.",
      water: "Water detected",
      waterChecked: (at, name) => `Checked ${at}${name ? ` by ${name}` : ""}`,
      waterWaiting: "Not checked yet",
    }),
    advice: Object.freeze({
      intro: "What research recommends measuring for this asset where nothing measures it yet. BehavesWell keeps the advice and can't watch it until there's a sensor.",
      none: "Nothing yet. Suggest a care profile to get recommendations.",
      keep: "Keep under advisement",
      keepLabel: (name) => `Keep the recommendation to measure ${name} under advisement`,
      kept: "Kept under advisement.",
      others: "It also recommends measuring:",
      unknown: "BehavesWell can't watch this yet, but it can keep the advice.",
      missing: (place, name) => `Nothing in ${place} measures this. Consider adding a sensor for ${name} and its integration, then add it to that place's Vocabulary.`,
      hereNow: (place) => `${place} measures this now. Use the recommended limits to have BehavesWell watch it.`,
      hereToo: (place) => `${place} has a sensor for this now.`,
      declined: "Your household chose not to add a sensor for this.",
      use: "Use these limits",
      since: (day) => `Kept ${day}`,
      dropLabel: (name) => `Remove the recommendation to measure ${name}`,
      confirmDrop: Object.freeze({ title: "Remove this recommendation?", message: "It's removed from this asset only.", cancel: "Keep it", confirm: "Remove" }),
      notMeasured: (names) => `Recommended, but not measured here: ${names}.`,
      home: (count) => `Recommended sensors (${count})`,
      homeIntro: "What research recommends measuring for your assets, where nothing measures it. The one that helps the most assets is first.",
      helps: (count) => (count === 1 ? "helps 1 asset" : `helps ${count} assets`),
      inPlace: (place, count) => `${place} (${count})`,
      nowhere: "No place in BehavesWell measures this. Consider adding a sensor and its integration, then add it to the place's Vocabulary.",
      elsewhere: "Another place in your home measures this. You could move a sensor, or add one for these places.",
      decline: "Not for us",
      declineLabel: (name) => `${name}: not for us`,
      want: "Recommend it again",
      wantLabel: (name) => `Recommend ${name} again`,
      declinedTitle: "Not for us",
    }),
    profile: Object.freeze({
      intro: "What doing well means for this asset, what can harm it, and why. Your home's AI source can propose it. You decide line by line, and BehavesWell watches what you save.",
      well: "What doing well means for it",
      wellHelp: "Anyone who may hear about this asset can ask how to care for it, and is told this.",
      propose: "Suggest a care profile",
      proposeAgain: "Suggest it again",
      sent: "Only its asset type, maker, model, year and materials are sent, and what you write when you challenge a line. Your AI service may charge for it.",
      review: "An AI can be wrong. Use the lines you agree with, change them, or challenge the ones you doubt. Nothing counts until you choose Save on the card it was filled in on.",
      use: "Use",
      useLabel: (name) => `Use what is proposed for ${name}`,
      used: (card) => `Filled in under ${card}. Change it there if you like, then choose Save.`,
      challenge: "Challenge",
      challengeLabel: (name) => `Challenge what is proposed for ${name}`,
      objection: "What do you doubt, or know better?",
      objectionHelp: "For example what a conservator or the maker told you. This is sent to your AI source.",
      askAgain: "Ask again",
      thinking: "Asking again… This can take a minute or two.",
      nothingNew: "It had nothing else to propose. What it said before stays.",
      noMatter: "Doesn't matter for it.",
      noneMatter: (count) => (count === 1 ? "1 measure doesn't matter for it and is marked N/A" : `${count} measures don't matter for it and are marked N/A`),
      rest: (names) => `Nothing was recommended for ${names}. Marked N/A under Environment limits; change any of them there, then choose Save.`,
      unsure: (names) => `It gave no usable limit for ${names}. Nothing was filled in. Set those yourself, or suggest the profile again.`,
      keeps: (names) => `Nothing was recommended for ${names}. Your own limits stay.`,
      dangerBelow: (value, unit) => `Dangerous below ${value} ${unit}.`,
      dangerAbove: (value, unit) => `Dangerous above ${value} ${unit}.`,
      hours: (hours) => `It can take about ${hours} ${hours === 1 ? "hour" : "hours"} just outside that.`,
      why: "Why it matters",
      since: Object.freeze({ moved: "It stands somewhere else since this was reviewed.", changed: "What is known about it changed since this was reviewed." }),
      lookAgain: "Check that the profile still fits.",
      stillRight: "It still fits",
      reviewed: (at, name) => `Reviewed ${at}${name ? ` by ${name}` : ""}`,
    }),
    drop: "Remove",
    duties: Object.freeze({
      intro: "Care it needs regularly, such as tuning, cleaning or an inspection, and each time it was done. What is due is also in Home Assistant's Asset care to-do list.",
      every: (count, unit) => (count === 1 ? `Every ${unit.slice(0, -1)}` : `Every ${count} ${unit}`),
      once: "Once",
      stands: Object.freeze({
        met: (day) => `Next on ${day}`,
        due: (day) => `Due on ${day}`,
        overdue: (day) => `Overdue since ${day}`,
        unknown: () => "No date yet",
        finished: () => "Done",
      }),
      filter: Object.freeze({ overdue: "Overdue", due: "Due soon", met: "Not due yet", unknown: "No date yet", none: "Nothing planned" }),
      noneShort: "Nothing planned",
      none: "No regular care yet.",
      skipped: "Skipped",
      times: (count) => (count === 1 ? "Recorded once" : `Recorded ${count} times`),
      doneToday: "Done today",
      doneLabel: (name) => `${name}: done today`,
      skip: "Skip this time",
      skipLabel: (name) => `${name}: skip this time`,
      edit: "Edit",
      editLabel: (name) => `Edit ${name}`,
      dropLabel: (name) => `Remove ${name}`,
      dropVisitLabel: (name, day) => `Remove ${name} on ${day}`,
      confirmDrop: Object.freeze({ title: "Remove this care?", message: "It's removed with each time it was recorded as done. What was recorded in Activity & Evidence stays.", cancel: "Keep care", confirm: "Remove care" }),
      confirmDropVisit: Object.freeze({ title: "Remove this record?", message: "Use this for a mistake. When the care is due next is worked out again.", cancel: "Keep record", confirm: "Remove record" }),
      add: "Add care",
      addSave: "Add care",
      editing: "Change care",
      stopEdit: "Stop changing it",
      fields: Object.freeze({ name: "What is done", count: "Repeat every", unit: "Days, weeks, months or years", first: "First due on", who: "Who does it", notes: "Notes" }),
      units: Object.freeze({ days: "Days", weeks: "Weeks", months: "Months", years: "Years" }),
      noRepeat: "Doesn't repeat",
      repeatHelp: "For once a year, choose 1 and Years. Leave both empty for something that is done once.",
      firstHelp: "After the first time, the next date counts from the day it was last done. Without a first date, record the last time it was done below.",
      record: "Record care that was done",
      recordHelp: "For a visit that was on another day, or to keep who did it, its condition and the cost. Only people who can change assets see those.",
      another: "Something else",
      anotherHelp: "With Repeat every, it's also added as regular care, and its next date counts from the last time it was done.",
      counts: (every) => `${every}. Its next date counts from the last time it was done.`,
      recordSave: "Record care",
      visit: Object.freeze({ duty: "Which care", name: "What was done", date: "Done on", by: "Done by", condition: "Condition found", cost: "Cost", notes: "Notes on the visit" }),
      lastDone: (day) => `Last done on ${day}`,
      neverDone: "Never recorded as done",
      on: (name, day) => `${name}, ${day}`,
      ideas: "Suggestions",
      suggest: "Suggest care duties",
      suggestAgain: "Suggest again",
      review: "Suggested by your home's AI. Check each one before you add it.",
      use: "Use",
      useLabel: (name) => `Use ${name}`,
      sent: "Sends the maker, model, year, materials and asset type to your home's AI, never the serial number, price or who you are. Nothing is saved until you add it.",
    }),
    custody: Object.freeze({
      intro: "Who answers for it while it's away, such as a borrower, a museum, a repair shop or a carrier. It doesn't say where it is, and doesn't change whose it is or where it belongs.",
      states: Object.freeze({ here: "Not checked out", out: "Checked out", late: "Late" }),
      here: "Nobody has it on a check-out.",
      since: (day) => `Checked out since ${day}.`,
      back: (day) => `Due back on ${day}.`,
      late: (day) => `It was due back on ${day}.`,
      noReturn: "No day to be back.",
      from: (day) => `from ${day}`,
      brief: (away) => (!away ? "Not checked out" : away.late ? `Late since ${dayText(away.expected)}` : away.expected ? `Back on ${dayText(away.expected)}` : "Checked out"),
      filter: Object.freeze({ late: "Late", out: "Checked out", none: "Not checked out" }),
      now: "Now",
      checkOut: "Check out",
      checkIn: "Check in",
      editing: "Change this check-out",
      stopEdit: "Stop changing it",
      fields: Object.freeze({ holder: "Who has it", begin: "From", expected: "Due back on", purpose: "Why", location: "Where they keep it", insured_by: "Who insures it meanwhile", agreement: "Agreement", condition: "Condition when it left", notes: "Notes" }),
      checkin: Object.freeze({ end: "Ended on", outcome: "What happened", condition: "Condition when it came back", notes: "Notes on its return" }),
      outcomes: Object.freeze({ returned: "It came back", lost: "It was lost", stolen: "It was stolen", kept: "It doesn't come back, such as sold or given away" }),
      ended: Object.freeze({
        returned: (day) => `back on ${day}`,
        lost: (day) => `lost, said on ${day}`,
        stolen: (day) => `stolen, said on ${day}`,
        kept: (day) => `not coming back, since ${day}`,
      }),
      history: "Check-outs",
      to: (holder, day) => `${holder}, ${day}`,
      edit: "Edit",
      editLabel: (holder, day) => `Edit the check-out to ${holder} from ${day}`,
      dropLabel: (holder, day) => `Remove the check-out to ${holder} from ${day}`,
      confirmDrop: Object.freeze({ title: "Remove this check-out?", message: "Use this for a mistake. To say that it came back, use Check in instead.", cancel: "Keep check-out", confirm: "Remove check-out" }),
      statusNote: "It's checked out, so the readings of its room may say nothing about it now.",
    }),
    documents: Object.freeze({
      intro: "Papers that belong to it, such as its manual, receipt, warranty or appraisal. A file is kept on your home's Connected Storage. Nothing is sent to an AI.",
      none: "No documents yet.",
      filter: Object.freeze({ some: "Has documents", none: "No documents" }),
      types: Object.freeze({ manual: "Manual", receipt: "Receipt or invoice", warranty: "Warranty", appraisal: "Appraisal", certificate: "Certificate or provenance", insurance: "Insurance", agreement: "Agreement", condition: "Condition report", service: "Service record", photo: "Picture", other: "Other" }),
      fields: Object.freeze({ file: "File", link: "Or a link", title: "Title", type: "What it is", date: "Date on it", notes: "Notes on it", visit: "Belongs to", shared: "Show it to everyone who can see this asset" }),
      fileHelp: "A PDF, picture, text or office file of up to 25 MB.",
      linkHelp: "A link is only kept as an address. What it leads to stays where it is.",
      noStorage: "Files need your home's Connected Storage, and it isn't connected. An administrator sets it up in BehavesWell Core's options. You can add links without it.",
      keepsFile: (name) => `Its file is ${name}. To use another file, add it as a new document.`,
      chosen: (name, size) => `Chosen: ${name} (${size})`,
      sharedHelp: "Otherwise only people who can change assets see it.",
      isShared: "Shown to everyone who can see this asset",
      isPrivate: "Only for people who can change assets",
      isLink: "Link",
      away: "Its storage isn't connected right now, so it can't be opened.",
      papers: "Papers",
      paperForms: Object.freeze({
        visit: Object.freeze({
          add: "Papers from this visit",
          help: "Such as the invoice or service report, up to 10 files of 25 MB each. They're kept with this visit and listed under Documents.",
          noStorage: "To add papers from this visit, connect your home's Connected Storage.",
        }),
        custody: Object.freeze({
          add: "Add the agreement",
          help: "The signed agreement, and papers such as an insurance certificate or condition report. Up to 10 files of 25 MB each. They're kept with this check-out and listed under Documents.",
          noStorage: "To add the agreement as a file, connect your home's Connected Storage.",
        }),
        checkin: Object.freeze({
          add: "Papers from its return",
          help: "Such as a condition report or pictures, up to 10 files of 25 MB each. They're kept with this check-out and listed under Documents.",
          noStorage: "To add papers from its return, connect your home's Connected Storage.",
        }),
      }),
      checkedOut: (holder, day) => `Check-out to ${holder}, ${day}`,
      paperType: (name) => `What ${name} is`,
      noVisit: "No visit or check-out",
      add: "Add document",
      editing: "Change document",
      stopEdit: "Stop changing it",
      edit: "Edit",
      editLabel: (title) => `Edit ${title}`,
      openLabel: (title) => `Open ${title}`,
      dropLabel: (title) => `Remove ${title}`,
      confirmDrop: Object.freeze({ title: "Remove this document?", message: "Its file is deleted from your home's storage. This can't be undone. What was recorded in Activity & Evidence stays.", cancel: "Keep document", confirm: "Remove document" }),
      kilobytes: (size) => `${size} KB`,
      megabytes: (size) => `${size} MB`,
    }),
    worth: Object.freeze({
      intro: "What was paid for it and what it has been worth. Only people who can change assets see this. It's never said aloud or in Assist, and never sent to an AI.",
      about: Object.freeze({ date: "Date of purchase", price: "Price", from: "Bought from", policy: "Insurance policy", notes: "Notes" }),
      value: Object.freeze({ date: "Date of the value", amount: "Value", method: "How it was decided", by: "By whom", notes: "Notes on the value" }),
      methods: Object.freeze({ appraisal: "Appraisal", insurer: "Insurer", market: "Market price", own: "Our own estimate", ai: "AI estimate", other: "Another way" }),
      inCurrency: (label, currency) => `${label} (${currency})`,
      values: "Values",
      noValues: "No value yet.",
      add: "Add value",
      dropLabel: (day) => `Remove the value of ${day}`,
      confirmDrop: Object.freeze({ title: "Remove this value?", message: "It's removed from this asset. What was recorded in Activity & Evidence stays.", cancel: "Keep value", confirm: "Remove value" }),
      now: "Worth",
      before: "Earlier values",
      bought: "Bought",
      on: (day) => `Value on ${day}`,
      list: "Insurance list",
      listHelp: "Downloads a file for Excel with every asset shown here: what it is, where it is, and its insurance description, price and latest value.",
      listFailed: "The list couldn't be made. Try again.",
      fileName: (day) => `insurance-list-${day}.csv`,
      columns: Object.freeze({
        name: "Name", type: "Asset type", floor: "Floor", place: "Place", maker: "Maker or artist", model: "Model", serial_number: "Serial number", year: "Year", materials: "Materials",
        insurance: "Insurance description", purchased: "Date of purchase", from: "Bought from", price: "Price", price_currency: "Price currency", valued: "Date of value", value: "Value", value_currency: "Value currency", method: "How the value was decided", by: "Valued by", policy: "Insurance policy",
      }),
    }),
    limitsIntro: "The conditions it should be kept in. Leave a reading empty if you don't know, and choose N/A if it doesn't matter for this asset.",
    placeIntro: "Where it stands and what it's kept in. Light, heat and damp depend on it.",
    placement: Object.freeze({
      near_window: "Near a window",
      faces: "Faces",
      light: "Light it gets",
      location: "Location detail",
      enclosure: "Kept in",
      sealed: "Sealed",
    }),
    placementHelp: Object.freeze({ faces: "The direction the window or side it stands at looks to.", enclosure: "Such as a glass case, a cabinet or a frame. Leave it empty if it stands open." }),
    placementValues: Object.freeze({
      yes: "Yes", no: "No",
      north: "North", northeast: "Northeast", east: "East", southeast: "Southeast", south: "South", southwest: "Southwest", west: "West", northwest: "Northwest",
      direct: "Direct sun", bright: "Bright, no direct sun", shaded: "Shaded",
    }),
    notSaid: "Not said",
    sealedNote: "It's kept in something sealed, so the air inside can differ from these room readings.",
    limits: Object.freeze({
      low: "Low",
      high: "High",
      na: "N/A",
      notApplicable: "Doesn't apply",
      more: "Danger and timing",
      danger_low: "Danger below",
      danger_high: "Danger above",
      dangerHelp: "Past a danger value, the asset turns red within minutes.",
      weight: "How much it affects this asset",
      hours: "Hours it can take at a limit",
      follows: (value) => `The home's (${value})`,
      water: "Water in its room",
      waterHelp: "The asset turns red as soon as a leak sensor in its room detects water. Choose N/A if water can't reach it.",
      field: (reading, end) => `${reading}: ${end}`,
      range: (low, high, unit) => `${low === null ? `up to ${high}` : high === null ? `at least ${low}` : `${low} to ${high}`} ${unit}`,
      unit: "Unit",
      otherUnit: (value, unit) => `Its sensor reads ${value} ${unit}, another unit`,
      now: (value, unit) => `Now ${value} ${unit ?? ""}`.trim(),
      standing: Object.freeze({
        inside: "Within its range",
        near_low: "Close to its low",
        near_high: "Close to its high",
        below: "Below its low",
        above: "Above its high",
        unknown: "No reading in its room",
      }),
    }),
    toldIntro: "What the home says about it, and what an insurer needs to know.",
    remove: "Remove asset",
    removeIntro: "Removes what BehavesWell knows about it. An attached Home Assistant device stays as it is.",
    confirmRemove: (name) =>
      Object.freeze({
        title: `Remove ${name}?`,
        message: "Everything kept about it here is removed, with the files of its documents. This can't be undone. If a room's vocabulary still includes it, take it out there too.",
        cancel: "Keep it",
        confirm: "Remove",
      }),
    save: "Save",
    cancel: "Cancel",
    saved: "Saved.",
    working: "Saving…",
    saveLabel: (title) => `Save ${title}`,
    cancelLabel: (title) => `Cancel changes to ${title}`,
    cards: Object.freeze({
      advice: "Under advisement",
      about: "Asset",
      place: "Placement",
      details: "About it",
      matters: "Care and importance",
      status: "Status",
      worth: "Purchase and value",
      duty: "Care and maintenance",
      document: "Documents",
      custody: "Check-out and check-in",
      profile: "Care profile",
      limits: "Environment limits",
      told: "Descriptions",
      remove: "Remove asset",
    }),
    weights: Object.freeze({ low: "Low", moderate: "Moderate", high: "High", very_high: "Very High" }),
    types: Object.freeze({
      artwork: "Artwork",
      rare_book: "Rare book",
      collectable: "Collectable",
      instrument: "Musical instrument",
      furniture: "Furniture",
      electronics: "Electronics",
      appliance: "Appliance",
      home_system: "Home system",
      infrastructure: "Part of the house",
      vehicle: "Vehicle",
      other: "Something else",
    }),
    details: Object.freeze({
      maker: "Maker or artist",
      maker_about: "About the maker",
      model: "Model",
      serial_number: "Serial number",
      year: "Year",
      materials: "Materials",
      placement: "Where in the room",
      installer: "Installed by",
      service_company: "Serviced by",
      expected_life: "Expected life",
    }),
    levels: Object.freeze({ routine: "Routine", important: "Important", significant: "Significant", critical: "Critical" }),
    reasons: Object.freeze({
      household: "It means a lot to the household",
      value: "It's valuable",
      preservation: "It needs to be preserved",
      safety: "Safety",
      health: "Health",
      security: "Security",
      cost_of_deferral: "Waiting would cost more",
    }),
    errors: Object.freeze({
      reason: "Choose why it matters.",
      incomplete: "Something here isn't filled in yet. Finish it or cancel it.",
      asset_date_order: "These dates can't follow each other. It can't come back before it was checked out.",
      asset_link_invalid: "Give a whole web address that starts with https:// or http://, without a password in it.",
      asset_storage_unavailable: "The storage for this file isn't connected, so nothing was changed. Check the home's Connected Storage and try again.",
      asset_file_type: "That kind of file isn't accepted, or the file isn't what its name says. Use a PDF, picture, text, Word, Excel, PowerPoint or OpenDocument file.",
      asset_file_large: "That file is too large. It can be up to 25 MB.",
      asset_file_gone: "The file didn't arrive. Choose it again.",
      asset_file_failed: "The file couldn't be sent. Check the connection and try again.",
      asset_open_failed: "This document couldn't be opened. Try again.",
      asset_name_required: "Give it a name.",
      asset_name_too_long: "That name is too long.",
      asset_name_taken: "Another asset already has that name.",
      asset_text_too_long: "Something written here is too long.",
      invalid_asset: "Something chosen here isn't available any more. Check it and try again.",
      no_such_asset: "This asset was removed.",
      asset_not_allowed: "You're no longer permitted to change assets.",
      research_unavailable: "Your home's AI source can't do this right now. Check AI source in Entire Home's Setup.",
      research_too_little: "Add a photo or something you know about it first.",
      asset_photo: "One of the photos can't be used. Try a JPEG or PNG picture.",
      asset_limit_order: "A low value can't be above its high value.",
      asset_date_invalid: "Give a real date.",
      asset_date_future: "Give a day that isn't in the future.",
      asset_amount_invalid: "Give an amount above or equal to zero, in digits.",
      asset_danger_order: "A danger value has to lie beyond the low or high it belongs to.",
      asset_still_wet: "A leak sensor in its room still detects water.",
      research_failed: "The AI source gave no usable answer. Try again.",
      not_saved: "This couldn't be saved. Try again.",
      unknown: "This couldn't be saved. Try again.",
    }),
  }),
  // The shared details popup (DL-279): the same parts, in the same order, for every record.
  details: Object.freeze({
    started: "What started it",
    why: "Why",
    changed: "What changed",
    what: "What",
    before: "Before",
    after: "After",
    close: "Close",
  }),
  overview: Object.freeze({
    statusTitle: "Room Status",
    area: "Home Assistant Area",
    areaPresent: "Present",
    areaRemoved: "Removed from Home Assistant",
    members: "Merged Areas",
    setup: "BehavesWell Setup",
    setupDone: "Set up",
    commissioned: "Commissioned",
    interactionIntro: "The devices BehavesWell uses to listen, speak and interact in this Place.",
    environmentIntro: "The readings in this Place, by what you call them.",
    // What Home Assistant calls Bluetooth proxies (Owner, DL-284).
    proxies: "Device Detectors",
    proxiesNone: "None in this Place",
    proxyStatus: Object.freeze({
      listening: "Working",
      not_connected: "Not connected",
      turned_off: "Turned off in Home Assistant",
    }),
    proxiesNote:
      "Device Detectors notice watches and phones nearby, to help work out who is in the room. They pick up " +
      "Bluetooth signals, not sound. Home Assistant calls them Bluetooth proxies.",
    presenceNote: "Presence and motion sensors show that somebody is here, never who.",
    vocabularyTitle: "Vocabulary",
    vocabularyIntro: "What your household calls things in this Place, and how they are now.",
    vocabularyEmpty: "Nothing here for you to view yet.",
    changeInSetup: "Change in Setup",
    unsavedSetup: "Setup has changes that are not saved yet. This Overview shows what is saved.",
    backToSetup: "Return to Setup",
    changeInSetupLabel: (section) => `Change ${section} in Setup`,
    // Room Posture (DL-236): the current posture, and changing it for permitted roles.
    posture: "Room Posture",
    postureNotEstablished: "Not established",
    postureNotEstablishedNote: "No posture has been chosen for this Place yet.",
    postureNotRestored:
      "The posture saved for this Place is no longer available, so none is assumed. Choose one.",
    postureMembersDiffer: "The Areas of this Merged Place hold different postures. Choose one for all of them.",
    postureUnavailable: "The current posture can't be read right now. Check Repairs in Home Assistant.",
    postureHidden: "Your role isn't permitted to see this Place's Room Posture.",
    postureHiddenAdmin: "Choose the roles that may see and change it in Entire Home > Setup, under Capability settings and permissions.",
    // GAP-54 (DL-240): seen, but no choice offered, and why.
    postureControlBlocked: Object.freeze({
      not_permitted: "Your role can see this posture but isn't permitted to change it.",
      unavailable:
        "The posture can't be changed right now because its records can't be saved. Home " +
        "Assistant's Repairs says why.",
    }),
    postureControlAdmin:
      "To let a role change it, tick that role for Room Posture under Can control in " +
      "Entire Home > Setup, Capability settings and permissions.",
    postureChange: "Change Room Posture",
    postureChanging: "Changing…",
    postureChanged: (name) => `Room Posture is now ${name}.`,
    postureNoOptions: "This home has no Room Postures to choose from. An administrator can add them in Entire Home > Setup.",
    postureErrors: Object.freeze({
      not_authorized: "Your role isn't permitted to change this Place's Room Posture. Nothing changed.",
      posture_not_participating: "This Place no longer uses Room Postures. Nothing changed.",
      no_such_posture: "That posture is no longer available. Nothing changed.",
      posture_merged_member: "This Area is part of a Merged Place. Change its posture there. Nothing changed.",
      posture_unavailable: "The current posture can't be saved right now. Check Repairs in Home Assistant. Nothing changed.",
      not_saved: "The posture couldn't be saved. Nothing changed. Try again.",
      unknown: "The Room Posture couldn't be changed. Try again.",
    }),
    // The speaker's three volumes (DL-300).
    volumes: Object.freeze({
      title: "Volumes for this speaker",
      row: "Volume",
      each: "Resume volume for each speaker",
      eachHint: "The volume music starts at. Set each one so the speakers sound equally loud.",
      resumeOf: (name) => `Resume volume for ${name}`,
      headings: Object.freeze({ resume: "Resume", duck: "Duck", announce: "Announce" }),
      headingRest: " volume",
      names: Object.freeze({ resume: "Resume volume", duck: "Duck", announce: "Announce volume" }),
      hints: Object.freeze({
        resume: "The volume music starts at when you ask for it here.",
        duck: "How far every speaker here drops while you speak to the home.",
        announce: "How loud answers are.",
      }),
      percent: (n) => `${n}%`,
      notSet: "Not set",
      saving: "Saving…",
      saved: (name, n) => `${name} is now ${n}%.`,
      unavailable: "The volumes can't be read right now. Check Repairs in Home Assistant.",
      errors: Object.freeze({
        invalid_volume: "Enter a whole number from 0 to 100. Nothing changed.",
        not_authorized: "Your role isn't permitted to change this speaker's volumes. Nothing changed.",
        no_speaker: "This Place no longer has a speaker for spoken responses. Nothing changed.",
        volumes_unavailable: "The volumes can't be saved right now. Check Repairs in Home Assistant. Nothing changed.",
        not_saved: "The volume couldn't be saved. Nothing changed. Try again.",
        unknown: "The volume couldn't be changed. Try again.",
      }),
    }),
    // What each light comes back to (DL-305).
    lights: Object.freeze({
      title: "Light levels",
      intro: "What each light comes back to when you ask BehavesWell to turn it on. A wall switch or another app turns it on as it always did.",
      level: "Resume level",
      color: "Resume color",
      percent: (n) => `${n}%`,
      notSet: "Not set",
      noColor: "Not set",
      plainWhite: "White",
      white: (kelvin) => `${kelvin < 3300 ? "Warm white" : kelvin < 5300 ? "White" : "Cool white"}, ${kelvin} K`,
      // Each by its hue; the closest one names a color.
      colors: Object.freeze([[0, "Red"], [30, "Orange"], [55, "Yellow"], [120, "Green"], [180, "Turquoise"], [240, "Blue"], [277, "Purple"], [330, "Pink"], [360, "Red"]]),
      saving: "Saving…",
      saved: (name, level, color) => `${name} now comes back to ${level}${color ? `, ${color.toLowerCase().replace(/ k$/, " K")}` : ""}.`,
      unavailable: "The light levels can't be read right now. Check Repairs in Home Assistant.",
      errors: Object.freeze({
        invalid_level: "Enter a whole number from 1 to 100. Nothing changed.",
        not_authorized: "Your role isn't permitted to change these lights. Nothing changed.",
        no_light: "This light is no longer set up here. Nothing changed.",
        levels_unavailable: "The light levels can't be saved right now. Check Repairs in Home Assistant. Nothing changed.",
        not_saved: "The light's level couldn't be saved. Nothing changed. Try again.",
        unknown: "The light's level couldn't be changed. Try again.",
      }),
    }),
    openSettings: "Open Entire Home Setup",
  }),
  capabilities: Object.freeze({
    lighting: "Lighting",
    covers: "Shades and covers",
    door_access: "Doors, garage doors and gates",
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
    assets: "Assets",
    // Named in the catalog by DL-242; every other capability Home Assistant has is listed by
    // Home Assistant's own name.
    mail: "Mail",
    ai_conversation: "AI Conversation",
    ai_tasks: "AI Tasks",
    notifications: "Phone notifications",
    speech_to_text: "Speech-to-text",
    text_to_speech: "Text-to-speech",
    scenes: "Scenes",
    // Home Assistant domains Function Permissions presents (DL-237), by Home Assistant's
    // own names, and BehavesWell's own capabilities (DL-236).
    alarm_control_panel: "Alarm control panel",
    camera: "Camera",
    fan: "Fan",
    humidifier: "Humidifier",
    lawn_mower: "Lawn mower",
    lock: "Lock",
    siren: "Siren",
    switch: "Switch",
    vacuum: "Vacuum",
    valve: "Valve",
    water_heater: "Water heater",
    household_energy: "Energy, water and gas use",
    shared_trackers: "Things with a tracker",
    music: "Music & Audio",
    room_posture: "Room Posture",
  }),
  functions: Object.freeze({
    voice_input: "Voice input",
    spoken_response_output: "Spoken response output",
    music: "Play Media",
    interface: "Interface",
    physical_remote: "Physical remote",
  }),
  // Room Environment (DL-62, DL-157, DL-217).
  environment: Object.freeze({
    title: "Room Environment",
    intro:
      "Choose the authoritative sources BehavesWell uses to understand environmental " +
      "conditions in this Place.",
    temperature: "Temperature",
    humidity: "Humidity",
    nativeNote:
      "Sources come only from Devices & Capabilities. With several Temperature or Humidity " +
      "sources, the one you choose is saved as this Area's own Home Assistant setting; " +
      "BehavesWell keeps no copy.",
    nativeNoteUser:
      "Temperature and Humidity are this Area's own Home Assistant settings. Only a Home " +
      "Assistant administrator can change them.",
    openArea: "Open Area settings",
    chooseSource: "Needs attention: choose one.",
    nativeDiffers: (name) => `This Area's Home Assistant setting is ${name}; it is not changed.`,
    nativeUnset: "This Area's Home Assistant setting is not set; it is not changed.",
    noValue: "No current value",
    severalSources: (count) => `${count} sources; none is chosen yet.`,
    mergedDecision:
      "Sources come only from Devices & Capabilities. With several sources for a reading, " +
      "the one you choose is saved for this Merged Place; each Area keeps its own settings.",
    recordNote:
      "With several sources for a reading, the one you choose is saved and kept until you " +
      "choose another: a new source never replaces it, and an unavailable one is shown as " +
      "unavailable. Nothing is averaged.",
    noLongerCommissioned:
      "No longer in Devices & Capabilities. It stays the chosen source until you choose another.",
    moldMeaning: "Mold-free index from air-Q: higher is better, shown as air-Q reports it.",
    moldNote:
      "Mold: a provider's mold-free index (higher is better, such as air-Q's) and Asset " +
      "Intelligence's calculated mold risk (higher is worse) are different scales, kept " +
      "separate and never combined.",
  }),
  // The Create/Update Area modal (DL-173), worded as Home Assistant's own Area dialog.
  areaDialog: Object.freeze({
    createTitle: "Create area",
    updateTitle: "Update area",
    close: "Close",
    cancel: "Cancel",
    create: "Create",
    save: "Save",
    creating: "Creating…",
    saving: "Saving…",
    loading: "Loading…",
    loadFailed: "Home Assistant's Areas, Floors or Labels could not be read. Close this and try again.",
    notFound: "This area no longer exists in Home Assistant. Nothing was changed.",
    areaId: "Area ID",
    name: "Name",
    icon: "Icon",
    iconSearch: "Search icons",
    iconClear: "Clear icon",
    iconOther: (icon) => `${icon} (kept as it is)`,
    iconNone: "No icon matches. Try another word, such as bed, sofa or kitchen.",
    floor: "Floor",
    noFloor: "No floor",
    labels: "Labels",
    labelSearch: "Search labels",
    labelRemove: (name) => `Remove label ${name}`,
    labelNone: "No labels match.",
    addLabel: "Add new label…",
    picture: "Picture",
    pictureAlt: (name) => `Picture of ${name}`,
    pictureUpload: "Upload picture",
    pictureReplace: "Replace picture",
    pictureClear: "Clear picture",
    pictureUploading: "Uploading…",
    pictureHint: "PNG, JPEG or GIF, up to 10 MB. Stored by Home Assistant's image upload.",
    aliases: "Aliases",
    aliasesHint: "Other names for this area, used by voice assistants.",
    alias: (n) => `Alias ${n}`,
    aliasRemove: (n) => `Remove alias ${n}`,
    addAlias: "Add alias",
    created: (name) => `Created ${name}.`,
    saved: (name) => `Saved ${name}.`,
    labelTitle: "Create label",
    labelName: "Name",
    labelIcon: "Icon",
    labelColor: "Color",
    labelNoColor: "No color",
    labelDescription: "Description",
    labelCreate: "Create",
    labelBack: "Back to area",
    problems: Object.freeze({
      name_required: "Enter a name.",
      name_duplicate: "Another area already has this name.",
      floor_missing: "That floor no longer exists. Choose another.",
      label_missing: "A chosen label no longer exists. Remove it.",
      label_name_required: "Enter a name.",
      label_name_duplicate: "Another label already has this name.",
      picture_type: "Choose a PNG, JPEG or GIF picture.",
      picture_too_large: "That picture is larger than 10 MB.",
      picture_failed: "The picture could not be uploaded. Try again.",
    }),
    errors: Object.freeze({
      unauthorized: "Only a Home Assistant administrator can do this. Nothing was changed.",
      invalid: "Home Assistant did not accept this. Nothing was changed.",
      network: "The connection to Home Assistant was lost. Your changes are kept; try again.",
      failed: "Home Assistant could not save this. Your changes are kept; try again.",
      picture_type: "Choose a PNG, JPEG or GIF picture.",
      picture_too_large: "That picture is larger than 10 MB.",
      picture_failed: "The picture could not be uploaded. Try again.",
    }),
  }),
  // People (WP-20, CAP-020): Home Assistant's own People, read live (DL-31, DL-166), laid
  // out as Places are (DL-227), and the household's Guest setting.
  // Entire Home > Setup (DL-235): the household's roles and, function by function, which roles may
  // view and control each function Home Assistant has. Administrators only.
  // How sure to be who asks by voice, where something is set up (DL-39, DL-248, DL-259, DL-260).
  securityLevels: Object.freeze({
    title: "Confirm who is asking",
    intro: "How sure BehavesWell must be who is asking by voice before it uses each of these. The role's permission still applies.",
    help:
      "When the evidence in the room, such as a watch, a phone and a voiceprint, is enough, nothing more is asked. When " +
      "it isn't, the person approves in the Home Assistant app on their own phone or tablet. With 2nd approval, they always do. Someone signed in to " +
      "the app is already known, so none of this applies to them.",
    levelsHelp:
      "None accepts anyone whose role allows it. From Low to Very high, the evidence of who is asking must be stronger, " +
      "so the higher the level, the more often the person is asked to approve in the app.",
    later:
      "For voice requests, a person's allowed devices or their voice alone can reach Moderate. Both together can reach High or " +
      "Very high. A 2nd approval can't be given by voice yet.",
    // The most a voice request can reach for this person, with what they have set up now (DL-295).
    reach: Object.freeze({
      title: (level) => (level ? `By voice, the most this can reach now is ${level}.` : "A voice assistant can't tell who this is yet."),
      why: Object.freeze({
        nothing: "To be recognized by voice, turn on a device under Device Trackers or use Voice Enrollment.",
        devices: "Devices show who is in the room, not who is speaking. To reach High, use Voice Enrollment.",
        off: "Devices show who is in the room, not who is speaking. To reach High, an administrator turns on voice recognition in Entire Home.",
        voiceOff: "The voice is enrolled, but an administrator has to turn on voice recognition in Entire Home.",
        voice: "A voice alone could be a recording. To reach High, turn on a device under Device Trackers.",
        both: "How far it goes depends on how closely the voice matches and on how reliable the device in the room is rated.",
      }),
      where: "How the home knows who is asking",
      whereColumn: "Where they ask",
      knowsColumn: "What it goes by",
      levelsColumn: "Levels it reaches",
      app: "In the app or a browser, signed in",
      login: "Their login",
      kiosk: "On a shared tablet or kiosk",
      pin: "Their PIN",
      voice: "On a voice assistant",
      evidence: "Their devices in the room, their voice, or both",
      every: "Every level",
      upTo: (level) => (level ? `Up to ${level}, with what is set up now` : "Only what is set to None"),
      heading: "On a voice assistant: what each level takes",
      sureColumn: "To be this sure",
      needsColumn: "It must find one of these",
      inRoom: (names) => `${names.join(" and ")} in the room`,
      voiceMatch: (level) => (level === "Very high" ? "a Very high voice match" : `a ${level} or better voice match`),
      and: " and ",
      notEnrolled: " (no voiceprint yet)",
      notCompared: " (voice recognition is off in Entire Home)",
      // No device they turned on is rated high enough for this level (DL-296).
      needsDevice: Object.freeze({
        high: "Needs a device rated Moderate or better under Device Trackers.",
        very_high: "Needs a device rated Very High under Device Trackers.",
      }),
      signedIn: "None of this applies when signed in or with a PIN.",
      elsewhere:
        "Only the most reliable device in the room counts. A device of theirs in a different room lowers the level only when " +
        "it is rated at least as reliable, and not when that room's presence sensor detects nobody.",
      over: "Higher than a voice request can reach now, so a voice assistant won't answer this. A login in the app or a PIN on a shared tablet still will.",
    }),
    administrators: "You can see these, but not change them.",
    unavailable: "These can't be read right now.",
    view: "To view",
    control: "To control",
    sure: "How sure",
    levelFor: (operation, name) => `How sure. ${operation}, ${name}`,
    levels: Object.freeze({ none: "None", low: "Low", moderate: "Moderate", high: "High", very_high: "Very high" }),
    approval: "2nd approval in the Home Assistant app",
    approvalFor: (operation, name) => `2nd approval in the Home Assistant app. ${operation}, ${name}`,
    withApproval: (level) => `${level}, with 2nd approval`,
    suggested: (level) => `Suggested: ${level}.`,
    lower: (level) => `Less strict than suggested. Suggested: ${level}.`,
    save: "Save",
    cancel: "Cancel",
    cancelLabel: "Cancel changes to how sure BehavesWell must be",
    saved: "Saved.",
    working: "Saving…",
    errors: Object.freeze({
      not_authorized: "You can't change these settings. Nothing changed.",
      unauthorized: "You can't change these settings. Nothing changed.",
      invalid_security_level: "What's set up here has changed since this page was opened. Nothing changed. Open the page again.",
      security_levels_unavailable: "Permissions can't be read right now, so nothing was changed. Home Assistant's Repairs says why.",
      security_levels_not_saved: "The change couldn't be saved. Nothing changed.",
      unknown: "The change couldn't be saved. Try again.",
    }),
  }),
  settings: Object.freeze({
    title: "Entire Home Setup",
    intro: "What's allowed in this home, and what belongs to everyone in it. Integration setup stays in Home Assistant.",
    adminOnly: "Only a Home Assistant administrator can change these settings.",
    unavailable: "These settings can't be read right now.",
    rolesTitle: "Roles",
    rolesIntro:
      "Your household's own roles. Person Setup gives each Person one. Renaming a role keeps " +
      "every Person and permission that uses it.",
    roleName: "Role name",
    roleNameFor: (name) => `Name of the ${name} role`,
    newRoleName: "New role name",
    usedBy: (names) => `Assigned to ${names.join(", ")}`,
    notAssigned: "Not assigned to anyone",
    guestRole: "Used when the home hasn't recognized who's there, and for anyone without another role",
    // Caretaker eligibility is the role's (DL-237).
    eligible: "Eligible as caretaker",
    eligibleFor: (name) => `People with the ${name} role can be chosen as a caretaker`,
    cancel: "Cancel",
    cancelLabel: (card) => `Discard unsaved changes to ${card}`,
    cantRemoveAssigned: "Can't be removed while it's assigned",
    removeRole: "Remove",
    removeRoleLabel: (name) => `Remove the ${name} role`,
    removing: "Will be removed when saved",
    keepRole: "Keep",
    keepRoleLabel: (name) => `Keep the ${name} role`,
    newRole: "Not saved yet",
    discardNew: "Discard",
    discardNewLabel: (name) => `Discard the new role ${name}`,
    addRole: "Add role",
    unnamed: "New role",
    home: Object.freeze({
      title: "Shared devices and services",
      intro: "What belongs to the entire home rather than to one Person or Place, such as the weather, shared calendars and lists, and the home's mailbox. Choosing something here gives nobody access: the roles chosen under Capability settings and permissions decide who may view or use it.",
      // The vocabulary editor's words where the Home's differ from a Place's.
      words: Object.freeze({
        vocabularyTitle: "Home vocabulary",
        vocabularyIntro: "Choose a capability, say what your household calls it, then choose the devices or services that answer to that name.",
        noCapabilities: "Home Assistant has nothing that belongs to the entire home yet.",
        noneHere: "Nothing with this capability can be chosen for the home.",
        noMoreHere: "Nothing else with this capability can be chosen for the home.",
        noneWithLabels: "Nothing else has a chosen Label. Clear a Label to see more.",
        notChoosable: "Only what belongs to Entire Home is listed, whichever Area its device is in. What a Person connected as their own isn't. To move a capability here, choose Entire Home under Belongs to in Capability settings and permissions.",
      }),
    }),
    // The household's meters, only read from Home Assistant (DL-252).
    energy: Object.freeze({
      title: "Energy, water and gas",
      intro: "The meters your household chose for Home Assistant's Energy dashboard. BehavesWell only reads them and never changes them.",
      kinds: Object.freeze({
        grid: "Electricity from the grid",
        returned: "Electricity returned to the grid",
        solar: "Solar",
        home: "Whole home electricity",
        battery: "Battery",
        gas: "Gas",
        water: "Water",
        other: "Another kind of meter",
      }),
      meterUnavailable: "(unavailable)",
      notSetUp: "The Energy dashboard has no meters yet. Add them in Home Assistant and they appear here.",
      unavailable: "Home Assistant's Energy dashboard settings can't be read right now, so the home's energy use isn't available. Nothing else is affected.",
      notEnabled: "Energy isn't turned on in Home Assistant, so there is nothing to show. To use it, add energy: to Home Assistant's configuration.yaml and restart Home Assistant.",
      open: "Open Energy settings in Home Assistant",
    }),
    assetLabels: Object.freeze({
      title: "Labels for new assets",
      intro: "Every new asset starts with these Home Assistant labels. Changing them doesn't change assets you already have.",
      label: "Labels",
      save: "Save labels for new assets",
    }),
    assetCare: Object.freeze({
      title: "Asset status",
      intro: "When a reading turns an asset yellow or red. Every asset follows these until its own Setup says otherwise.",
      settle: "Minutes outside before it counts",
      clear: "Minutes back inside before red can end",
      readings: "How quickly each reading does harm",
      reading: "Reading",
      weight: "How much it affects assets",
      hours: "Hours at a limit",
      help: "The hours are how long an asset can take a reading at its limit with Moderate. High is twice as fast, Very High four times, and Low half as fast. A reading further out counts up to four times as fast as it nears its danger limit.",
      never: "Carbon dioxide, pressure and noise never turn an asset red.",
      save: "Save asset status",
    }),
    aiSource: Object.freeze({
      title: "AI source",
      intro:
        "The AI service BehavesWell uses to understand requests and answer general questions. Assistants are set up " +
        "separately, in Home Assistant's Voice assistants settings.",
      label: "AI service",
      save: "Save AI source",
      notChosen: "Not chosen",
      unavailable: (name) => `${name} (unavailable)`,
      none: "Home Assistant has no AI service that supports conversation agents yet.",
      web: "Let it search the web",
      webHelp:
        "For questions about current events and more about a news story. The AI service searches the web itself, and may " +
        "charge extra for it. Each person can turn it off for themselves. It starts off for minors and for Guest.",
      noWeb: "This AI service can't search the web for BehavesWell.",
    }),
    // Who gets what BehavesWell doesn't recognize (DL-286).
    fallback: Object.freeze({
      title: "Assist",
      intro:
        "BehavesWell answers first and always keeps to your permissions. What it doesn't recognize can go to another of " +
        "your assistants. A request BehavesWell refuses never does.",
      label: "When BehavesWell doesn't know what to do, pass it to",
      nobody: "No one",
      suggested: (name) => `${name} (suggested)`,
      note:
        "That assistant follows Home Assistant's own rules, not BehavesWell's. So a request is passed on only for someone " +
        "whose role permits everything that assistant can reach.",
      none: "Home Assistant has no other assistant yet.",
      save: "Save Assist",
    }),
    // Comparing the voice of everyday requests (DL-293).
    speech: Object.freeze({
      title: "Voice recognition",
      intro:
        "BehavesWell can compare the voice of each spoken request with your household's voiceprints, to tell who is " +
        "asking. The comparison stays on your own system, and the sound isn't kept.",
      label: "Speech-to-text service",
      nobody: "Not chosen: voices aren't compared",
      suggested: (name) => `${name} (suggested)`,
      note:
        "This service still turns what you say into words, as it does today. After saving, choose BehavesWell Core as " +
        "Speech-to-text in Home Assistant's Voice assistants settings.",
      none: "Home Assistant has no speech-to-text service yet.",
      save: "Save voice recognition",
    }),
    functionsTitle: "Capability settings and permissions",
    functionsIntro:
      "For each capability this home's Home Assistant has, choose the roles that may view it " +
      "and the roles that may control it. A capability no role is chosen for can't be used. " +
      "These choices never skip the identity checks and confirmations a capability needs, and never reach " +
      "another Person's private calendar, lists or messages.",
    // Where a capability belongs (DL-247).
    place: Object.freeze({
      label: "Belongs to",
      labelFor: (fn) => `Where ${fn} belongs`,
      names: Object.freeze({ home: "Entire Home", person: "Person", place: "Place", ignore: "Ignore", new: "New" }),
      suggested: (places) => (places.length ? `Suggested (${places.join(", ")})` : "Suggested"),
      ignored: "Ignored: BehavesWell doesn't use this capability. Your permissions are kept in case you change your mind.",
      stillSetUp: (names) =>
        `Still set up in ${names.join(", ")}, not used. It's kept: delete it there, or choose where it was to use it again.`,
    }),
    // The capability list, folded to one line (DL-276).
    fold: Object.freeze({
      show: "Show capabilities",
      hide: "Hide capabilities",
      count: (all, fresh) => `${all === 1 ? "1 capability" : `${all} capabilities`}, ${fresh} new`,
    }),
    // Whether who asks by voice is confirmed (DL-259).
    confirm: Object.freeze({
      label: "Confirm who is asking",
      view: "To view",
      control: "To control",
      labelFor: (operation, fn) => `Confirm who is asking. ${operation}, ${fn}`,
      suggested: (on) => (on ? "Suggested: on. Anyone whose role allows it can ask, however unsure BehavesWell is." : "Suggested: off."),
    }),
    // Learned behavior (DL-248, DL-300).
    learning: Object.freeze({
      label: "Learned behavior",
      labelFor: (fn) => `Learned behavior, ${fn}`,
      after: "Remember a level after",
      afterFor: (fn) => `How long a level must stay before it's remembered, ${fn}`,
      minutes: (n) => (n === 1 ? "1 minute" : `${n} minutes`),
    }),
    // What is new and its review (DL-272).
    review: Object.freeze({
      found: (n) => `${n} ${n === 1 ? "capability" : "capabilities"} found`,
      added: (n) => `${n} new ${n === 1 ? "capability" : "capabilities"} to review`,
      explain:
        "BehavesWell has suggested where each one belongs and who can use it. Nothing new is used until you accept " +
        "that or choose for yourself. You can change any of it later.",
      accept: "Accept all suggestions",
      reviewFirst: "Review first",
      reviewNew: "Show the new ones",
      accepted: "Suggestions accepted.",
      hint: "New: not used until you choose where it belongs and save. The roles ticked are suggestions.",
      ownHint: "New: not used until you save who can use it, or accept all suggestions. The roles ticked are suggestions.",
    }),
    filter: Object.freeze({
      label: "Show capabilities",
      all: "All",
      new: "New",
      used: "In use",
      ignored: "Ignored",
      none: "No capabilities to show here.",
    }),
    noFunctions: "No capabilities are recorded yet. BehavesWell adds them shortly after Home Assistant starts.",
    permissionsUnavailable: "Capability permissions can't be read right now, so none are in effect.",
    // Information popover for each function (DL-240): what it is, when it is available, what
    // each operation permits and doesn't, what provides it now and where it is set up.
    help: Object.freeze({
      summary: "About",
      summaryFor: (fn) => `About ${fn}`,
      what: "What it is",
      provided: "Provided by",
      providedBy: (names) => `Provided by ${names}`,
      behavesWell: "BehavesWell",
      unavailable: (names) => (names ? `Not available now. Previously provided by ${names}.` : "Not available now."),
      view: "Can view",
      control: "Can control",
      notAuthorized: "What it doesn't authorize",
      where: "Where to change it",
      descriptions: Object.freeze({
        lighting: "Turns lights on and off and sets their brightness and colour.",

        covers: "Opens, closes and positions shades, blinds, curtains and other covers.",

        door_access: "Shows whether motorized doors, garage doors and gates are open, and opens and closes them.",

        climate: "Shows and sets heating and cooling: thermostats and HVAC modes.",

        media: "Shows what is playing and controls media players.",

        voice_assistant: "Voice satellites people speak to; controlling one includes making announcements through it.",

        remote: "Sends commands through remotes, such as an infrared or TV remote.",

        interface: "Screens and apps used to interact with a Place. Commissioned for Room Interaction only.",

        temperature: "Temperature readings.",

        humidity: "Relative humidity readings.",

        dew_point: "Dew point readings.",

        illuminance: "Light level readings.",

        carbon_dioxide: "Carbon dioxide (CO₂) readings.",

        carbon_monoxide: "Carbon monoxide (CO) readings.",

        voc: "Volatile organic compound (VOC) readings.",

        formaldehyde: "Formaldehyde readings.",

        ozone: "Ozone readings.",

        nitrogen_dioxide: "Nitrogen dioxide readings.",

        pm1: "PM1 particulate readings.",

        pm25: "PM2.5 particulate readings.",

        pm10: "PM10 particulate readings.",

        noise: "Sound level readings.",

        pressure: "Air pressure readings.",

        leak: "Water leak sensors.",

        vibration: "Vibration sensors.",

        occupancy: "Occupancy and presence sensors.",

        airq_mold_index: "The air-Q mold-free index.",

        weather: "Weather conditions and forecasts.",

        news: "News feeds.",

        calendar: "Calendars and their events.",

        todo: "To-do and shopping lists.",

        assets: "The home's assets, kept on the Assets page.",

        alarm_control_panel: "Shows and changes the state of alarm control panels.",

        camera: "Shows cameras and, where supported, turns them on and off.",

        fan: "Shows and controls fans.",

        humidifier: "Shows and controls humidifiers and dehumidifiers.",

        lawn_mower: "Shows and controls lawn mowers.",

        lock: "Shows and operates locks.",

        siren: "Shows and operates sirens.",

        switch: "Shows and operates switches.",

        vacuum: "Shows and controls robot vacuums.",

        valve: "Shows and operates valves.",

        water_heater: "Shows and sets water heaters.",

        household_energy: "The electricity, solar, battery, gas and water use the home's meters record. It can only be viewed.",

        shared_trackers: "Finds things that have a tracker and are on no Person, such as a bag or a pet's collar: \"Where's the camera bag?\" It can only be viewed. These settings never apply to a Person's own phone or watch: those are only for them and their caretaker, and by voice the home must be Moderately sure it's them.",
        music: "The music itself, from Music Assistant: artists, albums, songs, playlists, genres, radio stations, podcasts and audiobooks, by voice or in Assist. Can view is asking what's playing. Can control is choosing what to play and moving it to another room. Using a room's speaker also needs Media.",

        room_posture: "A Place's current Room Posture, such as Night, which the home can follow later.",

      }),
      belongsTo: "Choose where to make this capability available.",
      places: Object.freeze([
        Object.freeze(["Entire Home", "Available anywhere in the home, and shared by everyone in it."]),
        Object.freeze(["Place", "Available in a specific place, such as a room or the garden."]),
        Object.freeze(["Person", "For one person, anywhere in the home."]),
        Object.freeze([
          "Ignore",
          "The integration is installed in Home Assistant, but you don't want BehavesWell to use this capability. " +
            "Your permissions are kept in case you change your mind.",
        ]),
        Object.freeze(["Suggested", "Where BehavesWell Core recommends it be made available."]),
      ]),
      learning:
        "On, a level somebody sets by hand is remembered once it has stayed that long. What BehavesWell changes for a moment never is. Off, nothing new is remembered. It gives nobody access.",
      confirm:
        "Lets you set how certain BehavesWell must be that a person is who they claim to be. Typically used for a " +
        "person's own services, or critical actions such as disarming an alarm. You can also require a 2nd approval. " +
        "When it's off, the role's permission is enough. This applies to voice requests; someone signed in to the app " +
        "is already known.",
      viewPermits: "Allows the integration's information to be shared.",
      controlPermits: "Allows people to interact with the integration.",
      notApplicable: "Not applicable",
      notAuthorizedText:
        "No access to another Person's private information, and no change to Home Assistant's " +
        "own permissions. It doesn't put the capability in any Place or Person: their Setup does that. " +
        "Operational Trust checks every request, and identity checks and confirmations still apply.",
      whereScopes: Object.freeze({
        home: "Entire Home: Setup, on this page",
        place: "Places: each Place's Setup",
        person: "People: each Person's Setup",
      }),
      whereNative: Object.freeze({
        household_energy: "Home Assistant's Energy dashboard settings. BehavesWell never changes the meters.",
        shared_trackers: "In Home Assistant, where each tracker is set up and named.",
        music: "In Music Assistant, where your music services are set up.",
      }),
      wherePosture: "Places: each Place's Setup decides whether it uses Room Postures. The postures are on this page.",
      whereIgnored: "Nowhere while it's ignored. Choose another place on this card to use it.",
    }),
    notApplicable: "Not applicable",
    notApplicableFor: (op, fn) => `${op} doesn't apply to ${fn}`,
    view: "Can view",
    control: "Can control",
    permissionFor: (op, fn, role) => `${op}: ${fn}, ${role}`,
    // How functions are grouped (the catalog's categories, DL-237).
    categories: Object.freeze({
      devices: "Devices",
      interaction: "Interaction",
      environment: "Environment",
      information: "Information",
      behaveswell: "BehavesWell",
    }),
    // Refresh Capabilities (DL-237): an administrator's intentional reconciliation.
    refresh: "Refresh Capabilities",
    refreshLabel: "Refresh Capabilities from Home Assistant",
    refreshing: "Refreshing…",
    refreshedAt: (when) => `Last updated ${when}.`,
    refreshAutomatic: "BehavesWell keeps this list up to date with Home Assistant.",
    neverRefreshed: "It hasn't been updated yet.",
    refreshSuggested: "Home Assistant has changed. The list updates in a moment, or choose Refresh Capabilities.",
    refreshResult: (r) => {
      const parts = [];
      if (r.new.length) parts.push(`${r.new.length} new`);
      if (r.returned.length) parts.push(`${r.returned.length} available again`);
      if (r.unavailable.length) parts.push(`${r.unavailable.length} no longer available`);
      if (r.changed.length) parts.push(`${r.changed.length} changed`);
      return parts.length ? `Refreshed: ${parts.join(", ")}.` : "Refreshed: nothing changed.";
    },
    refreshResultNames: (label, names) => `${label}: ${names.join(", ")}`,
    refreshNew: "New, waiting for your review",
    refreshStarted: (role) => `Now permitted for ${role} (locks, alarm panels, doors and gates: view only)`,
    refreshReturned: "Available again, with the roles it had",
    refreshUnavailable: "No longer available: kept, not in effect",
    refreshChanged: "Changed",
    save: "Save",
    saveLabel: "Save roles and capability permissions",
    saveRolesLabel: "Save roles",
    savePermissionsLabel: "Save capability permissions",
    savePosturesLabel: "Save Room Postures",
    working: "Saving…",
    saved: "Saved.",
    permissionsRolesNote: "Roles added or removed in Roles appear here once they're saved.",
    // Room Postures (DL-236): the household's vocabulary. Places choose to use it in Setup.
    posturesTitle: "Room Postures",
    posturesIntro:
      "The postures a Room can be in, such as awake or night. Each Place chooses in its Setup " +
      "whether it uses them. Adding or renaming a posture doesn't create any automatic behavior.",
    postureNames: Object.freeze({ awake: "Awake", night: "Night", disrupted: "Disrupted" }),
    postureNameFor: (name) => `Name of the ${name} posture`,
    newPostureName: "New posture name",
    newPosture: "Not saved yet",
    unnamedPosture: "New posture",
    addPosture: "Add posture",
    currentIn: (names) => `Current posture in ${names.join(", ")}`,
    notCurrent: "Not the current posture of any Place",
    cantRemoveCurrent: "Can't be removed while it's a Place's current posture",
    removePostureLabel: (name) => `Remove the ${name} posture`,
    keepPostureLabel: (name) => `Keep the ${name} posture`,
    discardNewPostureLabel: (name) => `Discard the new posture ${name}`,
    posturePlaces: (names) => `Used by ${names.join(", ")}.`,
    noPosturePlaces: "No Place uses Room Postures yet. Turn them on in a Place's Setup.",
    // What an Asset can be (DL-329).
    assetTypes: Object.freeze({
      title: "Asset types",
      intro: "What an asset in your home can be. Renaming a type changes it on every asset of that type.",
      nameFor: (name) => `Name of the ${name} type`,
      newName: "New asset type name",
      unnamed: "New type",
      add: "Add type",
      used: (n) => (n ? `${n} ${n === 1 ? "asset" : "assets"}` : "No assets"),
      inUse: "Can't be removed while an asset has it",
      required: "Can't be removed: new assets start with it",
      removeLabel: (name) => `Remove the ${name} type`,
      keepLabel: (name) => `Keep the ${name} type`,
      discardLabel: (name) => `Discard the new type ${name}`,
      save: "Save asset types",
      confirmRemove: (names) =>
        Object.freeze({
          title: names.length === 1 ? `Remove the ${names[0]} type?` : `Remove ${names.length} types?`,
          message: `${names.join(", ")} will no longer be offered for assets.`,
          cancel: names.length === 1 ? "Keep type" : "Keep types",
          confirm: names.length === 1 ? "Remove type" : "Remove types",
        }),
    }),
    // A new AI source moves the conversation agents BehavesWell created (DL-243 clause 7).
    confirmMoveAgents: Object.freeze({
      title: "Change the home's AI source?",
      message:
        "BehavesWell's conversation agents will be removed from the current AI source. If you " +
        "chose another one, they are created there. Every Persona is kept.",
      cancel: "Keep current source",
      confirm: "Change source",
    }),
    confirmRemovePosture: (names) =>
      Object.freeze({
        title: names.length === 1 ? `Remove the ${names[0]} posture?` : `Remove ${names.length} postures?`,
        message:
          `${names.join(", ")} will no longer be offered in any Place. The record of each ` +
          "posture is kept.",
        cancel: names.length === 1 ? "Keep posture" : "Keep postures",
        confirm: names.length === 1 ? "Remove posture" : "Remove postures",
      }),
    confirmRemove: (names) =>
      Object.freeze({
        title: names.length === 1 ? `Remove the ${names[0]} role?` : `Remove ${names.length} roles?`,
        message:
          `${names.join(", ")} will no longer be offered in Person Setup or listed under any ` +
          "capability. The record of each role is kept.",
        cancel: names.length === 1 ? "Keep role" : "Keep roles",
        confirm: names.length === 1 ? "Remove role" : "Remove roles",
      }),
    errors: Object.freeze({
      not_authorized: "Only an administrator can change these settings.",
      unauthorized: "Only an administrator can change these settings.",
      role_name_taken: "Two roles can't have the same name.",
      role_in_use: "A role that's assigned to someone can't be removed.",
      role_required: "This role can't be removed.",
      no_such_role: "That role no longer exists. The settings were read again.",
      invalid_settings: "Every role needs a name of up to 64 characters.",
      invalid_format: "Every role needs a name of up to 64 characters.",
      settings_unavailable: "These settings can't be read right now. Nothing changed.",
      permissions_not_saved: "The capability permissions couldn't be saved. Nothing changed.",
      learning_not_saved: "Learned behavior couldn't be saved. Any permissions you changed were. Save again to finish.",
      placements_not_saved: "Where the capabilities belong couldn't be saved. Any permissions you changed were. Save again to finish.",
      move_incomplete:
        "Where the capability belongs was saved, but not everything set up elsewhere could be removed. What's left " +
        "isn't used: delete it on its page.",
      catalog_not_saved: "The capabilities couldn't be refreshed. Nothing changed.",
      start_not_saved: "Refreshed, but the starting permissions couldn't be saved, so no role gained anything. Refresh again to finish.",
      roles_not_saved:
        "The capability permissions were saved, but the role changes weren't. A new role has " +
        "no permissions in effect until it's saved. Save again to finish.",
      posture_name_taken: "Two postures can't have the same name.",
      posture_in_use:
        "A posture that's the current posture of a Place can't be removed. Change that Place's " +
        "posture first.",
      no_such_posture: "That posture no longer exists. The settings were read again.",
      invalid_asset_types: "Every asset type needs a name of up to 64 characters.",
      asset_type_name_taken: "Two asset types can't have the same name.",
      asset_type_in_use: "A type that an asset has can't be removed. Give those assets another type first.",
      asset_type_required: "This type can't be removed.",
      no_such_asset_type: "That type no longer exists. The settings were read again.",
      asset_types_not_saved: "The asset types couldn't be saved. Nothing changed.",
      postures_not_saved: "The Room Postures couldn't be saved. Nothing changed.",
      home_not_saved: "The home's resources couldn't be saved. Nothing changed.",
      agents_move_unconfirmed: "The AI source wasn't changed.",
      home_resource_not_offered: "Home Assistant no longer has something you chose. Nothing changed. Choose again.",
      unknown: "The settings couldn't be saved. Try again.",
    }),
  }),
  people: Object.freeze({
    intro:
      "Everyone Home Assistant knows as a Person, and how the home treats a guest. Names, " +
      "pictures, device trackers and sign-ins stay in Home Assistant.",
    empty: "Home Assistant has no People yet.",
    emptyAdmin: "Use Add Person to add the first one.",
    you: "You",
    toolbar: "People actions",
    addPerson: "Add Person",
    addPersonLabel: "Add a Person to Home Assistant",
    editPersonLabel: (name) => `Edit ${name}`,
    created: (name) => `${name} was added to Home Assistant's People.`,
    createdNoSignIn: (name) =>
      `${name} was added to Home Assistant's People, but the sign-in was not created. Edit ` +
      `${name} to try again.`,
    saved: (name) => `Saved ${name}.`,
    personGone: "This Person does not exist in Home Assistant.",
    backToPeople: "Back to People",
    card: Object.freeze({
      notSetUp: "No BehavesWell Setup Yet",
      setUp: "BehavesWell Setup done",
      trackers: (count) => (count === 1 ? "1 device tracker" : `${count} device trackers`),
      noTracker: "No device tracker",
      canSignIn: "Can sign in",
      cannotSignIn: "No sign-in",
      configured: "Defined in Home Assistant's configuration",
    }),
    tabsNavigation: "Person views",
    presence: Object.freeze({
      home: "Home",
      not_home: "Away",
      unknown: "Unknown",
      unavailable: "Unknown",
    }),
    overview: Object.freeze({
      statusTitle: "Person Status",
      person: "Home Assistant Person",
      present: "Present",
      presence: "Presence",
      trackers: "Device trackers",
      noTrackers: "None",
      setup: "BehavesWell Setup",
      identityTitle: "Identity & Evidence",
      evidenceTrackers: "Trackers",
      noEvidenceTrackers: "Home Assistant has no device tracker for this Person.",
      trackersAvailable: (names, other) =>
        `${names.join(", ")} ${names.length === 1 ? "is" : "are"} available. Not turned on to help recognize ${other ?? "you"}.`,
      trackersUnusable: (names, other) => `${names.join(", ")} can't be used to help recognize ${other ?? "you"} yet.`,
      chooseTrackers: "Choose in Setup",
      whyTrackers: "See why in Setup",
      confirmConsent: "BehavesWell was restored from a backup. Confirm your consent in Setup before your voice is used again.",
      confirmConsentOther: (name) => `BehavesWell was restored from a backup. Confirm consent for ${name} in Setup before their voice is used again.`,
      persona: "Persona",
      minorInstructions: "Instructions for a minor",
      isSet: "Set up",
      voice: "Preferred voice",
      calledBy: "Called",
      webSearch: "Searches the web",
      on: "On",
      off: "Off",
    }),
    setup: Object.freeze({
      nativeTitle: "Home Assistant Person",
      nativeIntro:
        "Name, picture, device trackers and sign-in belong to Home Assistant; changes made here " +
        "are saved in Home Assistant.",
      name: "Name",
      picture: "Picture",
      pictureSet: "Set",
      pictureNone: "None",
      trackers: "Device trackers",
      noTrackers: "None",
      signIn: "Sign-in",
      signInAccount: (username, administrator, localOnly) =>
        [
          username ? `Can sign in as ${username}` : "Can sign in",
          administrator ? "administrator" : null,
          localOnly ? "local network only" : null,
        ]
          .filter(Boolean)
          .join(", ") + ".",
      signInMissing: "Linked to a Home Assistant user that no longer exists.",
      signInNone: "Cannot sign in.",
      edit: "Edit",
      editSelf: "Edit your name and picture",
      configured:
        "This Person is defined in Home Assistant's configuration files, so it can't be changed " +
        "here.",
    }),
    // Care and responsibility (WP-21, DL-231 to DL-235): three direct controls, Role, Minor
    // and Caretaker, set by an administrator and saved together. Choosing a caretaker makes
    // them responsible for the Person's Voice Identity consent, and gives nothing else.
    care: Object.freeze({
      title: "Care and responsibility",
      intro:
        "This Person's role, whether they're a minor, and who their caretakers are. Only an " +
        "administrator changes the role and minor. These are settings for the home, not legal determinations.",
      ownIntro:
        "Your role, whether you're set up as a minor, and who your caretakers are. Only an " +
        "administrator changes the role and minor.",
      // The Person's own page while a caretaker or administrator looks after it (DL-262).
      managed:
        "A caretaker or an administrator looks after this page for you.",
      // A Minor nobody looks after (DL-264).
      minorAlone:
        "You look after this page yourself, except your role, minor and caretakers, which an " +
        "administrator sets.",
      // Before the Person chooses their first caretaker (DL-262).
      choosingFirst:
        "Once you have a caretaker, they or an administrator look after this page for you, and only " +
        "they can remove a caretaker.",
      unavailable: "Care and responsibility can't be read right now.",
      role: "Role",
      // Default names of the two seeded roles (DL-235); the household may rename them.
      roles: Object.freeze({ household: "Household", guest: "Guest" }),
      minor: "Minor",
      yes: "Yes",
      no: "No",
      caretaker: "Caretaker",
      caretakerChoices: (name) => `Caretakers for ${name}`,
      noCaretakers: "No caretakers are assigned.",
      lostAll:
        "No one can enroll this Person's voice until a caretaker is assigned. A voice profile " +
        "they already have stays.",
      // The earlier Needs a caretaker mark (DL-234): kept until an administrator clears it.
      legacyMark:
        "This Person was marked earlier as needing a caretaker, so they don't give or decline " +
        "consent alone. Choosing a caretaker now says this by itself.",
      clearMark: "Clear the earlier mark",
      scope: Object.freeze({ voice_identity: "Voice Identity" }),
      standing: "Caretaker",
      inactive: Object.freeze({
        person_missing: "No longer a Person in Home Assistant",
        care_not_required: "Not needed: this Person no longer needs a caretaker",
        caretaker_role_not_eligible: "Not in effect: their role isn't eligible as caretaker",
        caretaker_minor: "Not in effect: a minor can't be a caretaker of a Person",
      }),
      revokedOn: (when) => `Removed ${when}`,
      earlier: "Earlier caretakers",
      // Caretaker permissions (DL-233): explicit, per caretaker, Voice Identity only.
      operations: Object.freeze({
        provide_consent: "Give or decline Voice Identity consent",
        withdraw_consent: "Withdraw Voice Identity consent",
        manage_enrollment: "Manage voice enrollment",
        request_voiceprint_removal: "Ask to remove the Voiceprint",
      }),
      permissionsFor: (name) => `What ${name} can do`,
      noPermissions: "No permissions given",
      canAct: "Manages Voice Identity consent",
      cannotAct: "Doesn't manage consent yet",
      newSelection: "Will manage Voice Identity consent once saved",
      giveResponsibility: "Give consent responsibility",
      giveLabel: (name) => `Give ${name} responsibility for Voice Identity consent`,
      responsibilityPending: "Will manage Voice Identity consent once saved",
      permissionsUnavailable: "Permissions can't be read right now.",
      assignmentNote:
        "A caretaker you choose manages this Person's Voice Identity consent: giving, " +
        "declining and withdrawing it. They can also see and change everything on this page except " +
        "the role and minor.",
      noCandidates:
        "No one else can be chosen. A caretaker is another Person whose role is eligible as " +
        "caretaker in Entire Home > Setup, and who isn't a minor.",
      save: "Save",
      saveLabel: (name) => `Save care and responsibility for ${name}`,
      caretakerOf: "Caretaker of",
      // Caretaker is a relationship, not a setting (DL-232): shown from active assignments.
      kinds: Object.freeze({ animal: "Animal", asset: "Asset" }),
      working: "Saving…",
      confirmRemove: (names, person) =>
        Object.freeze({
          title:
            names.length === 1
              ? `Remove ${names[0]} as a caretaker?`
              : `Remove ${names.length} caretakers?`,
          message:
            `${names.join(", ")} will no longer be ${names.length === 1 ? "a caretaker" : "caretakers"} ` +
            `for ${person}, and can't act for them. Other caretakers and ${person}'s consent ` +
            "aren't affected, and the record of each relationship is kept.",
          cancel: "Keep caretakers",
          confirm: names.length === 1 ? "Remove caretaker" : "Remove caretakers",
        }),
      errors: Object.freeze({
        not_authorized: "You can't change this. Nothing changed.",
        unauthorized: "Only an administrator can change this.",
        no_such_person: "That Person no longer exists in Home Assistant.",
        self_assignment: "A Person can't be their own caretaker.",
        care_not_required: "This Person doesn't need a caretaker.",
        caretaker_role_not_eligible: "A caretaker needs a role that's eligible as caretaker.",
        caretaker_minor: "A minor can't be a caretaker of a Person.",
        already_assigned: "That Person is already a caretaker here.",
        no_relationship: "That caretaker was already removed.",
        invalid_setup: "That change isn't valid.",
        invalid_format: "That change isn't valid.",
        caretaker_not_eligible:
          "This caretaker can't be given consent responsibility now. Their role needs to be " +
          "eligible as caretaker, and they can't be a minor.",
        permissions_not_saved:
          "The caretaker's consent responsibility wasn't saved, so they can't manage consent. " +
          "What's shown is what's in effect. Try again.",
        permissions_revocation_pending:
          "The caretaker was removed and can no longer act. The record of their permissions " +
          "will be updated automatically.",
        not_saved: "The change couldn't be saved. Nothing changed.",
        unknown: "The change couldn't be saved. Try again.",
      }),
    }),
    // The Concierge card of Person Setup and Guest Setup (DL-240, DL-243).
    concierge: Object.freeze({
      title: "Personal Concierge",
      intro: "How the home's AI talks with this Person. The AI source itself is chosen once for the home, in Entire Home > Setup.",
      guestIntro:
        "How the home's AI talks with someone it hasn't identified. The AI source itself is chosen once for the home, in Entire Home > Setup.",
      unavailable: "These settings can't be read right now.",
      fields: Object.freeze({
        persona: Object.freeze({
          label: "Persona",
          tip: "Think of this as your personal Concierge's job description.",
        }),
        minor_instructions: Object.freeze({
          label: "Instructions for a Minor",
          tip: "Added after the Persona because this Person is marked as a Minor.",
          locked: "Added after the Persona because you're set up as a minor. An administrator or a caretaker changes it.",
        }),
      }),
      name: Object.freeze({
        label: "Refer to me by name",
        help: "The home uses the name now and then when it's sure enough who is asking. The name is sent to your AI provider with each question.",
        preferred: "My preferred name",
      }),
      web: Object.freeze({
        label: "Search the web for my questions",
        help: "For current events and more about a news story. The answer says when it came from the web.",
        guestHelp: "For anyone the home hasn't identified. The answer says when it came from the web.",
        locked: "An administrator or a caretaker changes this, because you're set up as a minor.",
      }),
      voice: Object.freeze({
        label: "Preferred voice",
        help: "The voice the home answers in. Not used yet.",
        none: "No preference",
        only: "Its only voice",
        missing: (name) => (name ? `${name} (no longer available)` : "The chosen voice is no longer available"),
      }),
      restore: "Restore Suggested Default",
      restoreLabel: (field) => `Restore Suggested Default: ${field}`,
      disclosure:
        "The text above is sent to your AI provider with each question, and Home Assistant " +
        "administrators can read it. It guides how the AI talks; it doesn't give anyone access " +
        "to anything.",
      save: "Save Concierge",
      cancel: "Cancel",
      saved: "Saved.",
      working: "Saving…",
      agentTitle: "Conversation agent",
      apply: "Apply again",
      status: Object.freeze({
        ready: (source) => `Ready in ${source}, with these instructions and no control of Home Assistant.`,
        not_permitted:
          "None: the role used here isn't allowed to control AI Conversation. An administrator " +
          "chooses that under Capability settings and permissions in Entire Home > Setup. This text is kept.",
        no_source: "None yet: choose the home's AI source in Entire Home > Setup.",
        source_unavailable: "The home's AI source isn't available in Home Assistant right now. Everything here is kept.",
        not_created: "Not created yet.",
        out_of_date: "The conversation agent doesn't have these settings yet.",
        changed_in_home_assistant:
          "This conversation agent was changed in Home Assistant, and that change was left alone. " +
          "Apply again replaces it with the settings here.",
        removed_in_home_assistant:
          "This conversation agent was removed in Home Assistant. Apply again creates a new one.",
        unknown: "The conversation agent can't be checked right now.",
      }),
      problems: Object.freeze({
        provider_unavailable: "The AI source couldn't be reached, so the conversation agent wasn't updated.",
        provider_unsupported:
          "BehavesWell can't set up a conversation agent with this AI source: its setup form isn't " +
          "one BehavesWell recognizes. Nothing was guessed.",
        provider_failed: "The AI source didn't accept the conversation agent.",
        control_access_refused:
          "The AI source gave the conversation agent control of Home Assistant, so BehavesWell removed it.",
        agent_not_recorded: "The conversation agent couldn't be recorded.",
        web_search_refused: "The AI source didn't accept web search, so the conversation agent wasn't updated. Turn web search off to use it without.",
      }),
      errors: Object.freeze({
        not_authorized: "You can't change these settings. Nothing changed.",
        unauthorized: "You can't change these settings. Nothing changed.",
        no_such_person: "This Person is no longer in Home Assistant.",
        invalid_concierge: "The text can't be empty or longer than 4,000 characters. Nothing changed.",
        persona_template: "The text can't contain {{, {% or {#. Nothing changed.",
        preferred_name_invalid: "A name can have letters, spaces, hyphens and apostrophes, up to 40 characters. Nothing changed.",
        voice_not_offered: "That voice is no longer available in Home Assistant. Choose another. Nothing changed.",
        concierge_not_saved: "The change couldn't be saved. Nothing changed.",
        unknown: "The change couldn't be saved. Try again.",
      }),
    }),
    // The Connections card of Person Setup (WP-25; DL-139, DL-242).
    // Remove BehavesWell Setup (DL-228 clause 8: the Owner's exact confirmation wording).
    reset: Object.freeze({
      title: "BehavesWell Setup",
      intro: "Start again with nothing set up in BehavesWell. The Home Assistant Person stays as it is.",
      action: "Remove BehavesWell Setup",
      working: "Resetting…",
      done: "BehavesWell Setup was reset.",
      incomplete:
        "BehavesWell Setup was reset, except that deleting the voice data hasn't been confirmed yet. " +
        "BehavesWell Core keeps trying, and Home Assistant's Repairs shows it until it's done.",
      confirm: (name) =>
        Object.freeze({
          title: `Reset BehavesWell Setup for ${name}?`,
          message:
            "This returns the Person's BehavesWell configuration to its initial, unconfigured state, " +
            "including preferences, permissions, Voice Identity settings and connected services. Their " +
            "Home Assistant Person, User account, picture and device trackers will remain unchanged. " +
            "Associated evidence and external information will be handled according to the applicable " +
            "removal and retention rules. This action cannot be undone.",
          cancel: "Keep Setup",
          confirm: "Reset Setup",
        }),
      errors: Object.freeze({
        reset_not_authorized: "You can't reset this Person's setup.",
        nothing_to_reset: "There's nothing left to reset.",
        reset_unavailable: "Setup can't be read right now, so nothing was changed. Home Assistant's Repairs says why.",
        unknown: "The reset didn't finish. What's shown is what's still set up. Try again.",
      }),
    }),
    connections: Object.freeze({
      title: "Personal devices and services",
      // Worded for the Person themselves, or for whoever sets them up for them (DL-244, DL-262).
      self: Object.freeze({
        intro:
          "What is yours rather than the home's, such as your calendars, lists and mailboxes. Only " +
          "you, a caretaker of yours and an administrator can see or change it.",
        noneOffered:
          "There is nothing you can set up yet. Your role has to be allowed to use a capability that " +
          "belongs to a Person: an administrator chooses that under Capability settings and permissions in Entire Home > Setup.",
        words: Object.freeze({
          ...PERSONAL_WORDS,
          vocabularyIntro: "Choose a capability, say what you call it, then choose the devices or services that answer to that name.",
        }),
      }),
      other: (name) =>
        Object.freeze({
          intro:
            `What is ${name}'s own rather than the home's, such as calendars, lists and mailboxes. Only ` +
            `${name}, their caretakers and an administrator can see or change it.`,
          noneOffered:
            `There is nothing to set up yet. ${name}'s role has to be allowed to use a capability that belongs to ` +
            "a Person: an administrator chooses that under Capability settings and permissions in Entire Home > Setup.",
          words: Object.freeze({
            ...PERSONAL_WORDS,
            vocabularyIntro: `Choose a capability, say what ${name} calls it, then choose the devices or services that answer to that name.`,
          }),
        }),
      loading: "Loading…",
      cannotRead: "These settings can't be read right now.",
      noAccess: (name) => `${name}'s own devices and services are private. Only ${name}, their caretakers and an administrator can see or change them.`,
      managed:
        "A caretaker or an administrator sets these up for you.",
      disclosure:
        "Removing something here deletes nothing from the device or from the account with the provider. " +
        "Assist and voice assistants answer about calendars and mail set up here.",
    }),
    // Guest (DL-33, DL-227): a household setting, never a Person, a user or an identity.
    guest: Object.freeze({
      name: "Guest",
      cardMeta: "A setting for the home, not a Person",
      // Owner-approved wording (DL-228).
      intro:
        "Guest is a setting for the home, not a Person. It describes how the home treats someone " +
        "who hasn't been identified as a known Person. It doesn't create a Home Assistant " +
        "Person or User, and it never assumes a named Person's permissions.",
      statusTitle: "Guest Status",
      kind: "Kind",
      kindValue: "A setting for the home",
      treatment: "Guest treatment",
      treatmentValue: "Uses the Guest role",
      treatmentNote:
        "What the Guest role may use is chosen in Entire Home > Setup, capability by capability. A capability " +
        "nobody chose for it can't be used, and identity checks and confirmations still apply.",
      openSettings: "Open Entire Home Setup",
      setupTitle: "Guest Configuration",
      setupIntro: "Guest uses the Guest role.",
    }),
    // Where somebody probably is, and who it probably was there (DL-280).
    roomPresence: Object.freeze({
      title: "Where you probably are",
      titleFor: (person) => `Where ${person} probably is`,
      intro: "Worked out from the devices allowed in Setup and the room's own sensors.",
      note:
        "This is a likelihood, not proof. The devices also help tell whose voice request it is. " +
        "People without an allowed tracker can't be counted.",
      unavailable: "This can't be worked out right now.",
      room: "Room",
      evidence: "Devices",
      sensors: "Presence sensors",
      levels: Object.freeze({ low: "Low", moderate: "Moderate", high: "High", very_high: "Very High" }),
      answer: (room, level) => `Probably ${room} (${level})`,
      unclear: (rooms) => `Can't tell between ${rooms.join(" and ")}`,
      notKnown: "Not known",
      noRoom: "No room reported right now",
      justLeft: (room) => `${room}, until a moment ago`,
      elsewhere: "This disagrees, so it lowers the level",
      switching: "It keeps switching rooms, so it counts for less",
      detected: Object.freeze({
        someone: "Somebody is detected there",
        nobody: "Nobody is detected there, so a device may have been left behind",
        unknown: "Nothing certain right now",
        none: "None set up for this room",
      }),
      who: (room) => `If something happened in ${room} now`,
      whoHere: "Who is probably here",
      youHere: "You",
      from: (source) => `from ${source}`,
      // ``person`` is null for the reader.
      deviceOnly: (devices, person, rooms) =>
        `${devices.join(" and ")} ${devices.length > 1 ? "are" : "is"} here, but ${person ? `${person} is` : "you're"} probably in ${rooms.join(" or ")}`,
      hereOr: (person, rooms, level) => `${person ?? "You"} may be here or in ${rooms.join(" or ")} (${level})`,
      somebodyMayBeHere: "Somebody else may be here",
      nobodyKnown: "Nobody known right now",
      placeNote:
        "A likelihood, not proof. It names only people who allowed a tracker and whose trackers you may see.",
      you: "you",
      somebodyElse: "somebody else",
      probably: (who, level) => `It was probably ${who} (${level})`,
      oneOf: (names) => `It could have been ${names.slice(0, -1).join(", ")} or ${names.at(-1)}. The evidence can't tell which`,
    }),
    following: Object.freeze({
      title: "Follow me",
      label: "Music",
      on: "Following you",
      playing: (room) => `Following you. It's playing in ${room} now.`,
      paused: (room) => `Following you. It's paused in ${room}.`,
      move: "Follow-me pending",
      noMove: "Not moving",
      moves: Object.freeze({
        pending: (room) => `The music will move to ${room} once you've settled there.`,
        paused: (room) => `The music will move to ${room} when it plays again.`,
        busy: (room) => `Music is already playing in ${room}, so yours stays where it is.`,
        stays: (room) => `The music can't move to ${room} right now, so it stays where it is.`,
      }),
      stop: "Stop following",
      stopping: "Stopping…",
      stopped: "The music no longer follows you.",
      stays: (room) => `The music no longer follows you. It stays in ${room}.`,
      failed: "It couldn't be stopped. The music still follows you. Try again.",
    }),
    playlist: Object.freeze({
      title: "My Music",
      overviewTitle: "Music",
      intro: "Your playlist, what the home says when you ask for music by voice, and how soon music follows you.",
      follow: Object.freeze({
        title: "Follow Timing",
        high: "High",
        moderate: "Moderate",
        low: "Low",
        seconds: (n) => (n < 60 ? `${n} seconds` : n === 60 ? "1 minute" : `${n / 60} minutes`),
        help:
          "How long you must be in another room before your music comes along, by how sure the home is that you're there. " +
          "It's the same level as Where you probably are. High: two or more of your devices are there. Moderate: only one " +
          "is. Low: your devices are in different rooms, or one keeps switching. Say \"Have the music follow me\" to start. " +
          "A shorter time moves it sooner, but a device can be placed in the wrong room for a moment.",
      }),
      label: "My playlist",
      notChosen: "Not chosen",
      help: "Say \"Play my playlist\" and the home plays this one in the room you're in. The list comes from Music Assistant. By voice, the home first makes sure it's you.",
      talk: Object.freeze({
        title: "What the home says",
        say: Object.freeze({
          label: "Say what it's doing when I ask for music",
          help: "Turn this off to hear only the music. Problems and questions are always said, and you can always ask \"What's playing?\"",
        }),
        music: Object.freeze({ label: "Name the music" }),
        room: Object.freeze({ label: "Name the room" }),
        first: Object.freeze({
          label: "Don't start the music until the announcement has finished",
          help: "The music starts a few seconds later, and nothing is said over it.",
        }),
      }),
      taste: Object.freeze({
        label: "Use what I like when the home picks music for me",
        help:
          "Say \"Pick something for me to listen to\". Your favorite songs, your playlist's name and what you asked for in the " +
          "last 10 days are sent to the home's AI service with that request. Without this, it picks without knowing what you " +
          "like. The favorites are your own only if your Home Assistant account is linked to your own Music Assistant user.",
      }),
      guest: Object.freeze({
        title: "Music",
        intro:
          "What the home plays when somebody only says \"Play music\", and what it says to a guest, or to anyone it " +
          "isn't sure about, who asks for music by voice.",
        label: "House playlist",
        help:
          "Say \"Play music\" and the home plays this one in that room. Someone the home knows hears their own playlist, " +
          "if they chose one. Paused music continues instead. The list comes from Music Assistant.",
        talk: Object.freeze({
          say: Object.freeze({
            label: "Say what it's doing when asked for music",
            help: "Turn this off to hear only the music. Problems and questions are always said, and anyone who may can ask \"What's playing?\"",
          }),
        }),
      }),
      missing: (name) => `${name} (not in the list right now)`,
      unavailable: "Music Assistant isn't answering, so its playlists can't be shown right now.",
      none: "Music Assistant has no playlists yet.",
      save: "Save",
      cancel: "Cancel",
      working: "Saving…",
      saved: "Saved.",
      errors: Object.freeze({
        playlist_not_offered: "That playlist isn't in Music Assistant any more. Nothing changed.",
        not_admin: "You can't change this. Nothing changed.",
        not_saved: "It couldn't be saved. Nothing changed. Try again.",
        unknown: "It couldn't be saved. Try again.",
      }),
    }),
    assistPin: Object.freeze({
      title: "PIN for shared screens",
      intro:
        "A tablet on the wall doesn't know who is using it. When it matters, Assist asks for a PIN there and then knows " +
        "it's you, until its window is closed. You don't need one on your own phone or computer.",
      pin: "PIN",
      newPin: "New PIN",
      again: "Enter it again",
      help: "4 to 8 digits. Your PIN shows on the screen while you type it in Assist. Type it, never say it out loud.",
      isSet: "A PIN is set.",
      notSet: "No PIN is set.",
      theirs: (person) => `Only ${person}, or the caretaker who looks after them, can set a PIN.`,
      save: "Save PIN",
      remove: "Remove PIN",
      saved: "PIN saved.",
      removed: "PIN removed.",
      working: "Saving…",
      unavailable: "The PIN settings can't be read right now.",
      errors: Object.freeze({
        pin_length: "Use 4 to 8 digits. Nothing was changed.",
        pin_easy: "That PIN is too easy to guess. Nothing was changed.",
        pin_taken: "Please choose a different PIN. Nothing was changed.",
        pin_not_authorized: "You can't change this PIN. Nothing was changed.",
        not_saved: "The PIN could not be saved. Nothing was changed.",
        unknown: "This change is not available. Nothing was changed.",
      }),
    }),
    trackerEvidence: Object.freeze({
      title: "Device Trackers",
      intro:
        "A watch or phone is evidence of who is in a room. BehavesWell needs evidence like this whenever it must know " +
        "who somebody is without them being signed in, such as before it reads out a calendar, and to explain who " +
        "probably did something. A device never decides alone.",
      help:
        "The devices are the ones on the Person in Home Assistant. To find one by voice, as in \"Where is my phone?\", the home " +
        "must be Moderately sure who is asking. They also tell where your music goes, after you ask for it to follow you.",
      save: "Save Device Trackers",
      cancel: "Cancel",
      manage: "Add or remove devices",
      manageLabel: (person) => `Add or remove the devices of ${person}`,
      manageByAdmin: "An administrator can add or remove devices.",
      allow: "Use this to help recognize me and explain what happened",
      allowFor: (person) => `Use this to help recognize ${person} and explain what happened`,
      called: "What do you call it?",
      calledHelp: "The name you use when you ask Assist where it is, such as \"Watch\". You can then ask for \"my watch\".",
      reliability: "How reliably does it show where you are?",
      reliabilityFor: (person) => `How reliably does it show where ${person} is?`,
      reliabilityHelp:
        "This is your own judgment, not a measurement. For example, Very High for a watch that is always worn, or " +
        "High for a phone that is nearly always carried. Keep Very High for something that is never lent or left behind: " +
        "with a Very high voice match, it lets a voice request reach Very high.",
      reliabilityLater: "You can set this once the device is turned on above.",
      levels: Object.freeze({
        low: "Low: often left somewhere else",
        moderate: "Moderate: usually carried",
        high: "High: nearly always carried",
        very_high: "Very High: always worn or carried",
      }),
      room: (area) => `Now in: ${area}`,
      noRoomNow: "No room reported right now",
      on: "On",
      off: "Off",
      none: "This Person has no device trackers yet.",
      private: "Only the Person or their caretaker can see and choose this.",
      unavailable: "Your choices can't be read right now, so no tracker is used.",
      caretaker: "Your caretaker chooses this for you. You can always turn one off.",
      paused: "A backup was restored, so this is paused. Confirm it, or turn it off.",
      confirm: "Confirm",
      restoredOff: "A backup was restored. You had turned this off, so it is still off.",
      reasons: Object.freeze({
        no_room: "Not available: Home Assistant has no sensor saying which room this device is in. Home or Away isn't enough.",
        shared: "Not available: this tracker is also on another Person in Home Assistant.",
        not_registered: "Not available: Home Assistant can't identify this tracker reliably.",
      }),
      later: "For now it shows who is probably where, on the Overview of a Person and a Place, and lets Assist tell you where your device is. It also tells who is asking a voice assistant in that room, surer when your voice matches too. Explanations will use it in later updates.",
      saved: "Saved.",
      working: "Saving…",
      errors: Object.freeze({
        tracker_not_on_person: "That tracker is no longer on this Person in Home Assistant. Nothing was changed.",
        tracker_name_taken: "Another of these devices already has that name. Nothing was changed.",
        name_too_long: "That name is too long. Nothing was changed.",
        pin_not_authorized: "You can't change this name. Nothing was changed.",
        tracker_not_available: "That tracker can't be used right now. Nothing was changed.",
        not_saved: "Your changes could not be saved. Nothing was changed.",
        unknown: "This change is not available. Nothing was changed.",
      }),
    }),
    voiceIdentity: Object.freeze({
      title: "Voice Identity",
      intro: "Lets the home recognize this Person's voice, as one piece of evidence of who is speaking.",
      ready: "Everything Voice Enrollment needs is ready.",
      enroll: "Voice Enrollment",
      resume: "Continue Voice Enrollment",
      // An unfinished enrollment (DL-264).
      savedPhrases: (n) => `${n} of 10 phrases recorded.`,
      savedUntil: (date) => `If this isn't finished by ${date}, the recordings are deleted and the consent ends.`,
      delete: "Delete",
      // The household accuracy test (DL-270).
      test: "Train your voiceprint",
      testBlockers: Object.freeze({
        no_assistant: "Training a voiceprint needs a voice assistant that is connected and that you can control.",
        app_update_needed: "Training a voiceprint needs a newer version of the Voice Evidence app.",
      }),
      // Learning from everyday requests (DL-297).
      learning: Object.freeze({
        title: "Learn from everyday requests",
        self: Object.freeze({
          allow: () => "Keep improving my voiceprint from what I ask voice assistants",
          when: () =>
            "A request is added only when your voice is a High or better match, a device of yours is in the room " +
            "and nobody else's device is.",
        }),
        delegated: Object.freeze({
          allow: (name) => `Keep improving ${name}'s voiceprint from what they ask voice assistants`,
          when: (name) =>
            `A request is added only when ${name}'s voice is a High or better match, a device of theirs is in the ` +
            "room and nobody else's device is.",
        }),
        kept:
          "The 10 enrollment phrases always stay, and the latest 30 added phrases join them. No sound is kept. " +
          "To undo it, open Train your voiceprint and select Take out added phrases.",
        save: "Save",
        cancel: "Cancel",
        cancelLabel: "Cancel the change to learning from everyday requests",
        working: "Saving…",
        saved: "Saved.",
        caretaker: "A caretaker chooses this.",
        errors: Object.freeze({
          not_saved: "The change couldn't be saved. Nothing changed.",
          learning_unavailable: "The Voice Evidence app can't do this right now. Nothing changed.",
          caretaker_required: "A caretaker has to turn this on. Nothing changed.",
          unknown: "The change couldn't be saved. Try again.",
        }),
      }),
      profile: "Voice profile",
      // What the phrases were recorded with (DL-144), and by whom when a caretaker did it.
      recordedWith: "Recorded with",
      capture: ({ microphone, by_caretaker: byCaretaker, caretaker, phrases }, several) =>
        `${microphone ?? "A browser that didn't name its microphone"}` +
        (several ? ` (${phrases === 1 ? "1 phrase" : `${phrases} phrases`})` : "") +
        (byCaretaker ? `, with ${caretaker ?? "a former Person"} as caretaker` : ""),
      status: Object.freeze({
        enrolled: "Enrolled.",
        not_enrolled: "Not enrolled.",
        unfinished: "Voice Enrollment was started but not finished.",
        unknown: "Can't be checked right now.",
      }),
      blockers: Object.freeze({
        external_storage_not_configured:
          "Not available yet: the home's Connected Storage, where voice data is kept, is not " +
          "set up. An administrator sets it up under Connected Storage in BehavesWell Core's options.",
        external_storage_unhealthy:
          "Not available right now: the home's Connected Storage can't be reached. Home " +
          "Assistant's Repairs says what to check.",
        voice_identity_disabled: "Not available: Voice Identity is turned off for this home.",
        app_not_installed: "Not available yet: the Voice Evidence app is not installed.",
        app_unreachable: "Not available right now: the Voice Evidence app can't be reached.",
        app_authentication_failed:
          "Not available right now: the Voice Evidence app did not accept BehavesWell Core's " +
          "connection.",
        app_incompatible: "Not available: the installed Voice Evidence app is not a compatible version.",
        app_external_storage_unavailable:
          "Not available right now: the Voice Evidence app can't reach the home's Connected " +
          "Storage.",
        app_not_ready: "Not available yet: the Voice Evidence app is still starting.",
        model_unavailable: "Not available right now: the Voice Evidence app's voice model is not ready.",
        encoder_unavailable: "Not available right now: the Voice Evidence app's voice model is not ready.",
        caretaker_required:
          "This Person is a minor or has a caretaker, so their caretaker does Voice Enrollment with them.",
        consent_not_granted: "Not enrolled. Voice Enrollment starts with this Person's own consent.",
        app_update_needed:
          "Not available yet: the Voice Evidence app needs an update before it can enroll a voice. " +
          "An administrator updates it in Home Assistant's Apps.",
        retention_pending:
          "Not available yet: the Voice Evidence app hasn't confirmed this home's choice about " +
          "keeping the ten recordings.",
        consent_unconfirmed:
          "Not available yet: BehavesWell was restored from a backup, so consent has to be " +
          "confirmed again first.",
        deletion_pending:
          "Not available yet: removing this Person's voice data hasn't been confirmed by the " +
          "Voice Evidence app.",
        voiceprint_exists: "This Person's voice is already enrolled.",
        not_permitted: "You don't have permission to do Voice Enrollment for this Person.",
        private:
          "The rest of this Person's Voice Identity steps are shown only to them.",
        unknown: "Voice Identity's status could not be determined.",
      }),
      // The Person's own consent (WP-21, DL-56). Shown only to them; nobody, an
      // administrator included, decides it for someone else (DL-187).
      consent: Object.freeze({
        label: "Your consent",
        states: Object.freeze({
          not_given: "You haven't decided yet.",
          declined: "You declined.",
          granted: "You gave consent.",
          withdrawn: "You withdrew your consent.",
          unknown: "Your consent can't be read right now, so Voice Identity stays off for you.",
        }),
        decidedAt: (when) => `Recorded ${when}.`,
        // Who recorded the current state, when a caretaker did (DL-232): never shown as
        // the Person's own choice.
        decidedByCaretaker: (name, when) =>
          `Recorded by ${name ?? "a former Person"}, as caretaker${when ? `, ${when}` : ""}.`,
        // An administrator removed BehavesWell Setup (DL-244): not the Person's own choice.
        decidedByAdministrator: (when) =>
          `Withdrawn when an administrator removed BehavesWell Setup${when ? `, ${when}` : ""}.`,
        // Nothing was left to consent to, so enrolling starts over (DL-265).
        ended: "Ended.",
        endedUnused: (when) =>
          "There's no voiceprint and no unfinished enrollment, so the consent ended. Voice " +
          `Enrollment asks for it again${when ? `. Recorded ${when}` : ""}.`,
        // Withdrawn again after a restore, because it was withdrawn after the backup (DL-190).
        decidedByRestoreCheck: (when) =>
          "A backup was restored. Your withdrawal still stands, so there's nothing you need to " +
          `do${when ? `. Recorded ${when}` : ""}.`,
        // Withdrawn after the backup, then given again: paused, with the voice profile kept (DL-254).
        confirmPaused:
          "A backup was restored. After it was made, you withdrew your consent and then gave it " +
          "again, so Voice Identity is paused for you until you confirm. Your voice profile " +
          "hasn't been deleted.",
        confirmNeeded:
          "BehavesWell was restored from a backup. Please confirm your consent before a new voice " +
          "profile is made, or select Delete.",
        restoreCheck:
          "BehavesWell is checking a restored backup, so Voice Identity is paused. Home " +
          "Assistant's Repairs says what it's waiting for.",
        confirmAgain: "Confirm consent",
        // A currently authorized caretaker managing another Person's consent (DL-232).
        delegated: Object.freeze({
          label: (name) => `${name}'s consent`,
          states: Object.freeze({
            not_given: "Not decided yet.",
            declined: "Declined.",
            granted: "Consent given.",
            withdrawn: "Consent withdrawn.",
          }),
          decidedByRestoreCheck: (when) =>
            "A backup was restored. The withdrawal still stands, so there's nothing you need to " +
            `do${when ? `. Recorded ${when}` : ""}.`,
          confirmPaused: (name) =>
            `A backup was restored. After it was made, consent for ${name} was withdrawn and then ` +
            `given again, so Voice Identity is paused for ${name} until you confirm. Their voice ` +
            "profile hasn't been deleted.",
          confirmNeeded: (name) =>
            `BehavesWell was restored from a backup. Please confirm consent for ${name} before a ` +
            "new voice profile is made, or select Delete.",
          confirmWithdraw: (name) =>
            Object.freeze({
              title: `Delete ${name}'s voice profile?`,
              message:
                `${name}'s voiceprint and any enrollment recordings will be deleted, and their ` +
                "voice consent will be revoked. Are you sure you want to do that?",
              cancel: "Cancel",
              confirm: "Delete",
            }),
        }),
        caretakerRequired:
          "A caretaker does Voice Enrollment with you. If you're already enrolled, you " +
          "can still delete your voice profile.",
        retry: "Try again",
        working: "Saving…",
        deletion: Object.freeze({
          pending: "Deleting your voice data…",
          deleted: "Your voice data was deleted.",
          failed:
            "Your voice data hasn't been deleted yet. BehavesWell Core keeps trying, and Home " +
            "Assistant's Repairs shows it until it's done.",
          not_required: "There was no voice data to delete: the Voice Evidence app isn't set up.",
        }),
        confirmWithdraw: Object.freeze({
          title: "Delete your voice profile?",
          message:
            "Your voiceprint and any enrollment recordings will be deleted, and your voice consent " +
            "will be revoked. Are you sure you want to do that?",
          cancel: "Cancel",
          confirm: "Delete",
        }),
        confirmWithdrawNeedsCaretaker: Object.freeze({
          title: "Delete your voice profile?",
          message:
            "Your voiceprint and any enrollment recordings will be deleted, and your voice consent " +
            "will be revoked. You'll need a caretaker to enroll your voice again. Are you sure you " +
            "want to do that?",
          cancel: "Cancel",
          confirm: "Delete",
        }),
        errors: Object.freeze({
          proxy_not_established: "You can't make this choice for this Person now.",
          trust_unavailable: "Your consent can't be saved right now. Home Assistant's Repairs says why.",
          restore_check_in_progress:
            "BehavesWell is still checking a restored backup. Home Assistant's Repairs says what " +
            "it's waiting for.",
          nothing_to_confirm: "There's nothing to confirm now.",
          deletion_outstanding: "Wait until deleting your voice data has been confirmed.",
          caretaker_required: "An assigned caretaker makes this choice for you.",
          not_saved: "Your choice couldn't be saved. Nothing changed.",
          unknown: "Your choice couldn't be saved. Try again.",
        }),
      }),
    }),
  }),
  // Voice Enrollment (WP-22, DL-263): the consent screen, the phrases, then the voice profile.
  voiceEnrollment: Object.freeze({
    title: "Voice Enrollment",
    cancel: "Cancel",
    continue: "Continue",
    close: "Close",
    // The Owner-approved phrases, in their approved order (DL-255, ADR section 33.2).
    phrases: Object.freeze([
      "Good morning. What is the weather going to be like this afternoon, and should I bring a jacket?",
      "Turn on the kitchen lights, and set the dining room to about forty percent.",
      "I usually have toast and orange juice before I go outside to water the garden.",
      "Could you play some quiet music in the living room while we finish cooking?",
      "My brother is driving over with the children, so they should be here by five or six.",
      "Is the garage door still open, or was that noise just somebody closing it?",
      "Remind me on Thursday to measure the bathroom shelf and choose a new mirror.",
      "Nothing beats a long evening on the porch, enjoying the voices of our friends.",
      "Lower the bedroom shades halfway, then make it two degrees cooler upstairs.",
      "Thank you, that is enough for now. We are both going to bed, so good night.",
    ]),
    // DL-240: what is recorded, what is kept, how it is used, and how to undo it, shown
    // before the choice is made. The recordings choice is the household's, made in
    // Integration Settings (DL-145); shown, never set here.
    self: Object.freeze({
      records: () =>
        "You'll read ten short phrases aloud. The Voice Evidence app creates a voice profile " +
        "(voiceprint) from them and keeps it for as long as your consent stands. BehavesWell Core " +
        "never keeps it.",
      use: () =>
        "After that, your voice when you speak to the home may be compared with it, as one piece " +
        "of evidence that it's you. Your voiceprint doesn't learn from what you ask unless you turn that on afterward.",
      recordings: Object.freeze({
        retain: () =>
          "This home keeps your ten recordings, so your voice profile can be rebuilt when " +
          "that is authorized, for example after an update. They are deleted with your voice profile.",
        delete: () => "This home deletes your ten recordings as soon as your voice profile is created.",
      }),
      remove: () => "You can delete your voice profile at any time, which also revokes your consent.",
      consent: () => "By selecting Continue, you give your consent to this.",
      instruction: () => "Select Record phrase, then read the phrase aloud in your normal voice.",
      assistantInstruction: () =>
        "Select Record phrase. When the voice assistant asks, read the phrase aloud in your normal " +
        "voice, without a long pause.",
      stopMessage: () =>
        "The phrases you've recorded will be deleted and your voice consent will be revoked. You " +
        "can start again at any time.",
      done: () => "Your voice profile has been created.",
    }),
    delegated: Object.freeze({
      records: (name) =>
        `${name} will read ten short phrases aloud while you work the buttons. The Voice Evidence ` +
        "app creates a voice profile (voiceprint) from them and keeps it for as long as consent " +
        "stands. BehavesWell Core never keeps it.",
      use: (name) =>
        `After that, ${name}'s voice when they speak to the home may be compared with it, as one ` +
        "piece of evidence of who is speaking. The voiceprint doesn't learn from what they ask unless you turn that on afterward.",
      recordings: Object.freeze({
        retain: (name) =>
          `This home keeps ${name}'s ten recordings, so the voice profile can be rebuilt when ` +
          "that is authorized, for example after an update. They are deleted with the voice profile.",
        delete: (name) => `This home deletes ${name}'s ten recordings as soon as the voice profile is created.`,
      }),
      remove: () => "The voice profile can be deleted at any time, which also revokes consent.",
      consent: (name) =>
        `By selecting Continue, you give consent for ${name}, as their caretaker. It's recorded as ` +
        "your choice, not theirs.",
      instruction: (name) => `Select Record phrase, then have ${name} read the phrase aloud in their normal voice.`,
      assistantInstruction: (name) =>
        `Select Record phrase. When the voice assistant asks, have ${name} read the phrase aloud in ` +
        "their normal voice, without a long pause.",
      stopMessage: (name) =>
        `The phrases ${name} has recorded will be deleted and their voice consent will be revoked. ` +
        "You can start again at any time.",
      done: (name) => `${name}'s voice profile has been created.`,
    }),
    resumable:
      "You don't have to record all ten at once. Each phrase is saved when you select Next, and " +
      "Finish later keeps your place. If the ten aren't finished within 30 days of the first one, " +
      "the recordings are deleted and the consent ends.",
    oneSitting: "Record all ten in one sitting: nothing is saved until the voice profile is created.",
    finishLater: "Finish later",
    // Recording with a household voice assistant (DL-267).
    assistant: Object.freeze({
      label: "Record with",
      choose: "Choose a voice assistant",
      thisDevice: "This device",
      instead: (problem) => `You can record with a voice assistant instead of this device. ${problem}`,
      inRoom: (name, area) => `${name} (${area})`,
      advice: "Recording with the voice assistant you usually talk to can help it recognize the voice.",
      disclosure:
        "The voice assistant asks for each phrase and records it. Home Assistant also sends the " +
        "phrase to that assistant's speech-to-text service, which may be outside your home. It's " +
        "never treated as a command.",
      listening: "Wait for the voice assistant to ask, then read the phrase.",
      errors: Object.freeze({
        assistant_unavailable: "That voice assistant can't be used right now. Choose another one, or try again.",
        assistant_busy: "That voice assistant is busy. Wait until it's finished, then try again.",
        assistant_not_heard: "The voice assistant didn't hear the phrase. Try again.",
        assistant_cut_short:
          "The voice assistant stopped listening too early. Read the whole phrase without a long pause.",
        assistant_interrupted: "Something else started using that voice assistant. Try again.",
        assistant_failed: "The voice assistant couldn't record the phrase. Try again.",
      }),
    }),
    saving: "Saving the phrase…",
    phraseTitle: (n, total) => `Phrase ${n} of ${total}`,
    progress: "Phrases recorded",
    record: "Record phrase",
    recordAgain: "Record again",
    stop: "Stop recording",
    starting: "Turning on the microphone…",
    recording: "Recording. Read the phrase, then select Stop recording.",
    captured: "Phrase recorded. Select Next to continue, or record it again.",
    notSaved: "The phrase was recorded but not saved.",
    next: "Next",
    finish: "Next: create voice profile",
    stopTitle: "Cancel Voice Enrollment?",
    keepGoing: "Keep going",
    stopEnrolling: "Cancel and delete",
    buildingTitle: "Creating the voice profile",
    building: "The Voice Evidence app is creating the voice profile. This can take a minute or two. Keep this page open.",
    doneTitle: "Voice Enrollment is complete",
    failedTitle: "The voice profile wasn't created",
    tryAgain: "Try again",
    startAgain: "Record the phrases again",
    microphone: Object.freeze({
      insecure:
        "The microphone only works on a secure page. Open Home Assistant with an https address, " +
        "then start Voice Enrollment again.",
      unsupported: "This browser can't record audio. Try another browser or device.",
      permission_denied:
        "This page isn't allowed to use the microphone. Allow it in your browser or device settings, " +
        "then try again.",
      not_found: "No microphone was found. Connect one, then try again.",
      in_use: "The microphone is being used by something else. Close it, then try again.",
      too_short: "That recording was too short. Record the whole phrase again.",
      silent: "No sound was recorded. Check that the microphone isn't muted, then try again.",
      failed: "The phrase couldn't be recorded. Try again.",
    }),
    errors: Object.freeze({
      invalid_recordings: "The recordings couldn't be used. Record the phrases again.",
      not_loaded: "BehavesWell Core isn't running right now. Try again in a moment.",
      enrollment_failed_unsupported_audio: "The recordings couldn't be used. Record the phrases again.",
      enrollment_failed_invalid_recording_count: "The recordings couldn't be used. Record the phrases again.",
      enrollment_failed_encoder_failed:
        "The Voice Evidence app couldn't create a voice profile from these recordings. Try again.",
      enrollment_failed_storage_error:
        "The Voice Evidence app couldn't write to the home's Connected Storage. Check that it's connected, then try again.",
      enrollment_failed_voice_data_deleted:
        "Voice Identity was turned off and its voice data deleted, so nothing can be saved. An administrator can turn " +
        "it off and on again in BehavesWell Core's integration settings.",
      enrollment_failed_recordings_not_kept:
        "This home no longer keeps recordings, so the phrases can't be saved for later. Cancel, " +
        "then start Voice Enrollment again.",
      enrollment_failed_connection_failed: "The Voice Evidence app couldn't be reached. Try again.",
      enrollment_failed_timeout: "The Voice Evidence app took too long to answer. Try again.",
      enrollment_failed_unknown: "The Voice Evidence app couldn't create the voice profile. Try again.",
    }),
  }),
  // The household voice accuracy test (WP-91, DL-270).
  voiceAccuracy: Object.freeze({
    title: "Train your voiceprint",
    // Ten short commands, then ten longer ones: the results are told apart by it.
    commands: Object.freeze([
      "Turn on the lights.",
      "Stop the music.",
      "What time is it?",
      "Turn it down.",
      "Lock the front door.",
      "Open the shades.",
      "Play some music.",
      "Turn off the fan.",
      "What's the weather?",
      "Unlock the back door.",
      "Turn off all the lights in the living room.",
      "What's on my calendar for tomorrow morning?",
      "Set the bedroom thermostat to sixty-eight degrees.",
      "Add milk, eggs and coffee to the shopping list.",
      "Remind me to call the dentist at three o'clock.",
      "Is the garage door closed, and is the front door locked?",
      "Play my dinner playlist in the kitchen and the dining room.",
      "How long will it take to drive to work this morning?",
      "Lower the office shades when the sun comes in.",
      "What's the temperature outside, and will it rain tonight?",
    ]),
    never: "The commands are only for training. None of them is carried out.",
    levels: Object.freeze({ no_match: "No match", low: "Low", moderate: "Moderate", high: "High", very_high: "Very high" }),
    where: Object.freeze({ near: "close by", far: "across the room" }),
    lastMatch: (command) => `How “${command}” matched:`,
    match: "Match",
    original: "Original voiceprint",
    withAdded: "With phrases added",
    eachCommand: "Show each command",
    keep: "Keep these phrases",
    added: (n) => (n === 1 ? "The voiceprint has 1 phrase added to it." : `The voiceprint has ${n} phrases added to it.`),
    reset: "Take out added phrases",
    speechToText:
      "Home Assistant also sends each command to that voice assistant's speech-to-text service, " +
      "which may be outside your home.",
    self: Object.freeze({
      what: () =>
        "You'll read 20 everyday commands close to a voice assistant, then the same 20 from across " +
        "the room. After each one you see how well it matched your voiceprint, and whether the phrases " +
        "added so far help. Your voiceprint changes only if you keep them at the end.",
      kept: () =>
        "The Voice Evidence app keeps the results and a voiceprint of each command, never the sound. You can " +
        "delete them at any time, and they are deleted with your voice profile.",
      levels: () => "How many commands reached each match level. Each was matched before it was added.",
      keep: () =>
        "If more commands reach a higher level with phrases added, keep them. Your 10 enrollment phrases always " +
        "stay, and the latest 30 commands join them.",
      agree: () => "By selecting Agree and start, you agree to take part.",
      instruction: () => "Select Read command. When the voice assistant asks, read it aloud in your normal voice.",
      where: Object.freeze({
        near: () => "Stand close to the voice assistant, about 3 feet (1 meter) away.",
        far: () => "Now stand across the room, about 10 feet (3 meters) away.",
      }),
      meaning: () => "How often your voice profile was the closest match to your voice.",
    }),
    delegated: Object.freeze({
      what: (name) =>
        `${name} will read 20 everyday commands close to a voice assistant, then the same 20 from ` +
        `across the room. After each one you see how well it matched ${name}'s voiceprint, and whether the phrases ` +
        "added so far help. The voiceprint changes only if you keep them at the end.",
      kept: () =>
        "The Voice Evidence app keeps the results and a voiceprint of each command, never the sound. You can " +
        "delete them at any time, and they are deleted with the voice profile.",
      levels: () => "How many commands reached each match level. Each was matched before it was added.",
      keep: (name) =>
        `If more commands reach a higher level with phrases added, keep them. ${name}'s 10 enrollment phrases always ` +
        "stay, and the latest 30 commands join them.",
      agree: (name) => `By selecting Agree and start, you agree for ${name} to take part, as their caretaker.`,
      instruction: (name) =>
        `Select Read command. When the voice assistant asks, have ${name} read it aloud in their normal voice.`,
      where: Object.freeze({
        near: (name) => `${name} stands close to the voice assistant, about 3 feet (1 meter) away.`,
        far: (name) => `Now ${name} stands across the room, about 10 feet (3 meters) away.`,
      }),
      meaning: (name) => `How often ${name}'s voice profile was the closest match to their voice.`,
    }),
    assistant: "Voice assistant",
    start: "Agree and start",
    cancel: "Cancel",
    close: "Close",
    commandTitle: (n, total) => `Command ${n} of ${total}`,
    progress: "Commands read",
    read: "Read command",
    pause: "Pause",
    skip: "Skip",
    finishLater: "Stop and see results",
    listening: "Wait for the voice assistant to ask, then read the command. The next one follows by itself.",
    pausing: "Pausing after this command.",
    resultsTitle: "How well your voice matched",
    working: "Working…",
    commandsRead: "Commands",
    recognized: "Recognized",
    group: (distance, length) =>
      `${length === "short" ? "Short" : "Longer"}, ${distance === "near" ? "close to the voice assistant" : "across the room"}`,
    outOf: (right, compared) => `${right} of ${compared}`,
    noOneElse: "No one to compare with",
    notRead: "Not read yet",
    left: (n) => (n === 1 ? "1 command hasn't been read yet." : `${n} commands haven't been read yet.`),
    resume: "Read the rest",
    tryAgain: "Try again",
    delete: "Delete results",
    deleteTitle: "Delete these results?",
    deleteMessage: "The results will be deleted. The voice profile stays, with any phrases already added to it.",
    errors: Object.freeze({
      not_loaded: "BehavesWell Core isn't running right now. Try again in a moment.",
      assistant_not_heard: "The voice assistant didn't hear the command. Try again.",
      assistant_cut_short: "The voice assistant stopped listening too early. Try again.",
      accuracy_not_agreed: "The training was stopped. Close it, then start again.",
      accuracy_not_enrolled: "There's no voice profile to test. Finish Voice Enrollment first.",
      accuracy_failed_no_current_voiceprint: "There's no voice profile to test. Finish Voice Enrollment first.",
      accuracy_failed_nothing_to_keep: "There are no commands to add. Read some first.",
      accuracy_failed_unsupported_audio: "The recording couldn't be used. Read the command again.",
      accuracy_failed_storage_error:
        "The Voice Evidence app couldn't use its storage. Check the home's Connected Storage.",
      accuracy_failed_connection_failed: "The Voice Evidence app couldn't be reached. Try again.",
      accuracy_failed_timeout: "The Voice Evidence app took too long to answer. Try again.",
      unknown: "That didn't work. Try again.",
    }),
  }),
  // The Add Person and Edit Person dialog (WP-20, DL-227), worded as Home Assistant's own
  // Person and Add user dialogs.
  personDialog: Object.freeze({
    createTitle: "Add person",
    updateTitle: "Edit person",
    close: "Close",
    cancel: "Cancel",
    create: "Create",
    creating: "Creating…",
    save: "Save",
    saving: "Saving…",
    loading: "Loading…",
    loadFailed: "Home Assistant's People could not be read. Close this and try again.",
    notFound:
      "This Person no longer exists in Home Assistant, or is defined in its configuration " +
      "files. Nothing was changed.",
    name: "Name",
    sameName: (name) => `A Person named ${name} already exists.`,
    sameNameConfirm: "Add another Person with this name",
    picture: "Picture",
    pictureAlt: (name) => `Picture of ${name}`,
    pictureUpload: "Upload picture",
    pictureReplace: "Replace picture",
    pictureClear: "Clear picture",
    pictureUploading: "Uploading…",
    pictureHint: "PNG, JPEG or GIF, up to 10 MB. Stored by Home Assistant's image upload.",
    trackers: "Track device",
    trackersHint:
      "Choose the devices whose location shows where this Person is. With several, the most " +
      "recent one counts.",
    trackersNone: "Home Assistant has no device trackers yet.",
    trackerFrom: (integration) => `From ${integration}`,
    trackersAllHint: "Also lists tags, routers and other trackers that may not be somebody's own phone, watch or tablet.",
    login: "Sign-in",
    allowLogin: "Allow login",
    allowLoginHint: "Creates a Home Assistant user so this Person can sign in.",
    loginIntro: "Home Assistant keeps the username and password; BehavesWell never stores them.",
    username: "Username",
    password: "Password",
    confirmPassword: "Confirm password",
    localOnly: "Can only log in from the local network",
    localOnlyHint: "Signing in from outside the home network is refused.",
    administrator: "Administrator",
    administratorHint: "Can change Home Assistant's settings, users and People.",
    accountSummary: (username, administrator, localOnly) =>
      [
        username ? `Can sign in as ${username}` : "Can sign in",
        administrator ? "administrator" : null,
        localOnly ? "local network only" : null,
      ]
        .filter(Boolean)
        .join(", ") + ".",
    accountMissing: "Linked to a Home Assistant user that no longer exists.",
    accountHandoff:
      "To change the password, administrator or local network setting, or to remove the " +
      "sign-in, use Settings > People > Users in Home Assistant.",
    selfNote:
      "You can change your own name and picture. An administrator manages device trackers and " +
      "sign-in.",
    // Home Assistant owns the Person record; BehavesWell never deletes it (DL-228).
    deleteHandoff:
      "To delete this Person, use Settings > People in Home Assistant. Home Assistant owns " +
      "the Person record; BehavesWell Core doesn't delete it.",
    problems: Object.freeze({
      name_required: "Enter a name.",
      same_name: "Confirm that you want another Person with this name, or change the name.",
      username_required: "Enter a username.",
      password_required: "Enter a password.",
      password_mismatch: "The passwords don't match.",
      picture_type: "Choose a PNG, JPEG or GIF picture.",
      picture_too_large: "That picture is larger than 10 MB.",
      picture_failed: "The picture could not be uploaded. Try again.",
      picture_missing: "The picture could not be uploaded. Try again.",
    }),
    errors: Object.freeze({
      unauthorized: "Only a Home Assistant administrator can do this. Nothing was changed.",
      invalid: "Home Assistant did not accept this. Your entries are kept.",
      network: "The connection to Home Assistant was lost. Your entries are kept; try again.",
      failed: "Home Assistant could not save this. Your entries are kept; try again.",
      credentials_exist: "That username is already in use. Choose another; the Person was saved.",
      signin_failed:
        "The Person was saved, but Home Assistant did not create the sign-in. Your entries are " +
        "kept; correct them and select Save.",
      picture_type: "Choose a PNG, JPEG or GIF picture.",
      picture_too_large: "That picture is larger than 10 MB.",
      picture_failed: "The picture could not be uploaded. Try again.",
      picture_missing: "The picture could not be uploaded. Try again.",
    }),
  }),
  writeErrors: Object.freeze({
    unauthorized: "Only a Home Assistant administrator can do this. Nothing was changed.",
    duplicate: "An Area with this name already exists. Nothing was created.",
    already_configured: "This Place is already a BehavesWell Room. Nothing was changed.",
    not_found: "This Place no longer exists in Home Assistant. Nothing was changed.",
    invalid: "One of the selections is not valid. Nothing was changed.",
    unsupported:
      "This Room has an assignment this form cannot edit. Nothing was changed.",
    unreadable:
      "This Room's stored configuration cannot be read. Nothing was changed. Check " +
      "Settings > System > Repairs and the Home Assistant log.",
    not_saved:
      "BehavesWell Core could not confirm the save, so nothing was changed. Your changes are " +
      "kept here; try again.",
    changed: "This Place was changed elsewhere in the meantime. Nothing was changed; reopen it.",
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
    vocabulary_too_many_names: "That's too many other names. Use 10 or fewer. Nothing was changed.",
    vocabulary_ineligible:
      "A chosen device or entity doesn't have that capability. Nothing was changed.",
    connection_not_authorized: "Only the Person, their caretakers or an administrator can change these. Nothing was changed.",
    connection_caretaker_required:
      "A caretaker or an administrator changes these for you. Nothing was changed.",
    connection_not_permitted: "This Person's role isn't allowed to use this capability. Nothing was changed.",
    connection_not_offered:
      "Something chosen can't be used for this Person any more. Open this page again to see what can. Nothing was changed.",
    connections_unavailable: "These settings can't be read right now. Nothing was changed.",
    home_not_offered:
      "Something chosen can't be used for the home. It may have been removed, moved to a Room, or " +
      "connected by a Person. Nothing was changed.",
    interaction_not_in_sync: "These speakers can't play in sync right now. Nothing was saved.",
    interaction_not_commissioned:
      "A Room Interaction choice isn't commissioned under Devices & Capabilities. Nothing was " +
      "changed.",
    environment_invalid:
      "Home Assistant did not accept that source for this Area. Nothing was changed.",
    vocabulary_conflict:
      "A Place already uses one of these names for a different capability. Rename it, then try " +
      "again. Nothing was changed.",
    posture_not_supported: "Room Postures aren't available for this Place. Nothing was changed.",
    posture_merged_member:
      "This Area is part of a Merged Place. Room Postures are set there. Nothing was changed.",
    posture_choice_required:
      "The Areas hold different postures. Choose the one they share, then save. Nothing was changed.",
    posture_unavailable:
      "The current postures can't be saved right now. Check Repairs in Home Assistant. Nothing was changed.",
    no_such_posture: "That posture is no longer available. Nothing was changed.",
    posture_not_authorized:
      "Your role isn't permitted to change Room Postures, so the shared posture can't be chosen. " +
      "Nothing was changed.",
  }),
  // Place Setup: whether this Place uses the household's Room Postures (DL-236).
  postureSetup: Object.freeze({
    title: "Room Postures",
    intro:
      "Whether this Place uses the home's Room Postures. When it does, its current posture " +
      "is shown and changed on the Overview. The postures themselves are set in Entire Home > Setup.",
    use: "Use Room Postures",
    enabled: "Enabled",
    unreadable: "This Place's Room Posture choice can't be read.",
    mergedIntro:
      "Whether this Merged Place uses the home's Room Postures. It decides for all of its " +
      "Areas, which then share one posture, changed here on the Overview. When the Areas are " +
      "unmerged, each keeps the posture it has.",
    membersNow: "Each Area's posture now:",
    memberNone: "Not established",
    choiceNeeded: "The Areas hold different postures. Choose the one they will share.",
    choiceLabel: "Shared posture",
    choose: "Choose a posture",
  }),
});
