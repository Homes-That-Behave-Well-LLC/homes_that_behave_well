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
