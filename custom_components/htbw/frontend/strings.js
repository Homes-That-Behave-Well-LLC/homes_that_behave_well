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
    unknown:
      "Something went wrong. Try again; if it keeps happening, check the Home Assistant log.",
  }),
  versionLabel: "Version",
});
