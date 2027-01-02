// BehavesWell Core application panel (Issue #226).
//
// A native Home Assistant custom panel (panel_custom). Home Assistant's own sidebar
// stays visible and unchanged; this element owns only the main content area: a
// compact header with the BehavesWell Core wordmark and horizontal primary
// navigation, and the subject-first workspace beneath it (Owner navigation decision,
// 2026-12-08). Logic lives in the plain modules it imports, which are tested with
// Node's built-in test runner (tests/frontend/).

import { openAssist } from "./assist.js";
import {
  assignCaretaker,
  createMergedPlace,
  addToAssist,
  createLabel,
  getAsset,
  listAssets,
  removeAsset,
  checkedAsset,
  insuranceRows,
  suggestDuties,
  proposeProfile,
  researchAsset,
  saveAsset,
  uploadFile,
  declineAdvice,
  documentAddress,
  documentPicture,
  savePin,
  decideVoiceConsent,
  getConcierge,
  getPlaylist,
  getConnections,
  getPerson,
  getPlace,
  getSettings,
  getUnmergePlan,
  listPeople,
  listPlaces,
  retryVoiceDeletion,
  revokeCaretaker,
  saveConcierge,
  resetPersonSetup,
  saveConnections,
  getOperationalTrust,
  followHomePlaying,
  followPlacePresence,
  followRoomPresence,
  getOverview,
  saveOperationalTrust,
  saveMergedPlace,
  saveRoom,
  saveHomeResources,
  saveAssetTypes,
  savePostureSettings,
  refreshCapabilities,
  saveSettings,
  saveTrackers,
  saveVoiceLearning,
  savePlaylist,
  setCaretakerPermissions,
  setPlacePosture,
  setPlaceLight, setPlaceVolume, stopFollowing,
  setPostureParticipation,
  unmergePlace,
  updateAreaEnvironment,
  updateEnvironmentAuthority,
  updatePersonSetup,
} from "./api.js";
import { NATIVE_ICON_STYLE, watchNativeRenderer } from "./area-icon.js";
import { ENTITY_ICON_STYLE, hydrateEntityIcons, watchEntityIconRenderer, whenEntityIconRenderer } from "./entity-icon.js";
import { AREA_DIALOG_TAG, defineAreaDialog } from "./area-dialog.js";
import { domConfirm } from "./confirm-dialog.js";
import { activityDetails } from "./activity.js";
import { domDetails } from "./details-dialog.js";
import { PERSON_DIALOG_TAG, definePersonDialog } from "./person-dialog.js";
import { VOICE_ACCURACY_TAG, defineVoiceAccuracyDialog } from "./voice-accuracy-dialog.js";
import { VOICE_ENROLLMENT_TAG, defineVoiceEnrollmentDialog } from "./voice-enrollment-dialog.js";
import { mergeDirty, mergeEligible, mergeProblem, toggleSelection, unmergeReady } from "./merge.js";
import { nextActive, normalize } from "./combobox.js";
import { changedDraft, levelsDirty, levelsPayload } from "./security-levels.js";
import { pinReady } from "./assist-pin.js";
import { proposalDraft, proposalMarks, proposalText } from "./asset-profile.js";
import { custodyDraft } from "./asset-custody.js";
import { FILE_MAX, PAPER_FORMS, documentDraft, fileTitle, papersWith } from "./asset-docs.js";
import { dutyDraft, visitSent } from "./asset-duty.js";
import { adviceOf } from "./asset-advice.js";
import { answersOf, hasReplies, photosOf, releasePreviews, researchSaid, researchable, smallCopy, suggestionsWith } from "./asset-photo.js";
import { insuranceCsv } from "./asset-worth.js";
import {
  assetRows,
  ASSET_CARDS,
  assetChanges,
  assetDirty,
  assetPath,
  assetReady,
  assetsKey,
  domId,
  draftWithout,
  ASSET_COLUMNS,
  ASSET_LIST,
  assetListWith,
  renderAssetResults,
  NEW_ASSET,
  newAssetChanges,
  offeredDetails,
  pictureOf,
  shownValue,
  assetResearchable,
  newAssetDirty,
  suggestionDraft,
} from "./assets.js";
import { playlistChanges, playlistDirty } from "./my-playlist.js";
import { SUGGESTED_RELIABILITY, trackerChanges } from "./tracker-evidence.js";
import { conciergeDirty, conciergePayload, conciergeText } from "./concierge.js";
import { REVIEW_DECLINED, withAccessReview } from "./access-review.js";
import { personPlace } from "./connections.js";
import {
  describeWriteError,
  authorityChanges,
  environmentBaseline,
  environmentChanges,
  TOGETHER,
  interactionChanges,
  mergedNameDirty,
  mergedNameState,
  placeEditable,
  sameAsSaved,
  storedSelections,
  postureChanged,
  postureChoiceNeeded,
  workspaceDirty,
} from "./places.js";
import {
  addGroup,
  afterGroupSaved,
  groupDirty,
  groupSaveReady,
  removeGroup,
  removeGroupTarget,
  savedKey,
  setGroupCapability,
  toggleGroupLabel,
  setGroupAlso,
  setGroupName,
  setGroupTarget,
  startGroups,
  vocabularyPayload,
  vocabularyWith,
  vocabularyWithout,
  resourcesPayload,
} from "./vocabulary.js";
import { applySectionState } from "./framework-section.js";
import { currentPerspective, resolvePerspective } from "./navigation.js";
import { meterStatistics, readUsage } from "./entire-home.js";
import { calendarEntities, hydrateLive, readEvents } from "./overview.js";
import { GUEST_ID, careDirty, draftOperations, emptyCareDraft, personPath, setupChanges } from "./people.js";
import { SETTINGS_CARDS, isChoice, addItem, capabilityListOpen, homePlace, cardDirty, cardPayload, emptyCardDraft, emptySettingsDraft, newCapabilities, removingNames, shownEligible, shownLabels, withPermission } from "./settings.js";
import { buildPath, parseRoute } from "./routes.js";
import { STRINGS } from "./strings.js";
import { UnsavedChangesGuard, domDialog, saveActionClass } from "./unsaved-changes.js";
import { INITIAL, loadAppInfo, loadWith, transition } from "./view-state.js";
import { hsOf } from "./light-levels.js";
import { renderShell } from "./views.js";

const STYLE = `
:host {
  display: block;
  min-height: 100%;
  background: var(--primary-background-color);
  color: var(--primary-text-color);
  font-family: var(--ha-font-family-body, Roboto, Noto, sans-serif);
}
.shell { display: flex; flex-direction: column; min-height: 100%; }
.app-header {
  display: flex; flex-wrap: wrap; align-items: center; column-gap: 24px;
  padding: 4px 16px 0;
  background: var(--app-header-background-color, var(--primary-background-color));
  color: var(--app-header-text-color, var(--primary-text-color));
  border-bottom: 1px solid var(--divider-color);
}
.brand { display: flex; align-items: center; min-height: 48px; min-width: 0; }
/* DEC-15 (DL-218, WP-11): the wide header's navigation may shrink below its tab row, so
   its own tab scroller scrolls inside the header instead of the page scrolling. When it
   does not fit beside the wordmark it wraps to its own full-width line. */
.app-header:not(.narrow) nav.primary { flex: 1 1 auto; min-width: 0; }
.wordmark { display: block; height: 32px; width: auto; max-width: 100%; }
nav.primary ul, nav.perspectives ul {
  display: flex; gap: 4px; margin: 0; padding: 0; list-style: none;
  overflow-x: auto; scrollbar-width: thin;
}
nav.primary a, nav.perspectives a {
  display: flex; align-items: center; gap: 8px; box-sizing: border-box;
  min-height: 48px; padding: 12px 12px 10px; white-space: nowrap;
  color: inherit; text-decoration: none; font-size: 14px; font-weight: 500;
  border-bottom: 2px solid transparent;
}
nav.primary a:hover, nav.perspectives a:hover { background: var(--secondary-background-color); }
nav.primary a[aria-current="page"], nav.perspectives a[aria-current="page"] {
  color: var(--primary-color); border-bottom-color: var(--primary-color);
}
/* A link in text is Home Assistant's link colour, never the browser's own (DL-277). */
:where(a) { color: var(--primary-color); }
a:focus-visible, button:focus-visible, summary:focus-visible, h1:focus-visible {
  outline: 2px solid var(--primary-color); outline-offset: 2px;
}
.icon { flex: none; }
/* Assist (DL-286) keeps the top corner, also when the tabs take a line of their own. */
.assist-button {
  flex: none; display: grid; place-items: center; width: 48px; height: 48px; padding: 0;
  color: inherit; background: none; border: none; border-radius: 50%; cursor: pointer;
}
.assist-button:hover { background: var(--secondary-background-color); }
.app-header.with-assist { position: relative; padding-inline-end: 72px; }
.app-header.with-assist .assist-button { position: absolute; top: 4px; inset-inline-end: 12px; }
.app-header.narrow { flex-direction: column; align-items: stretch; padding: 0 8px; }
.top-row { display: flex; align-items: center; gap: 4px; min-height: 56px; }
.top-row .brand { flex: 1; }
.top-row .wordmark { height: auto; max-height: 32px; width: 100%; max-width: 333px; }
.menu-fallback, .menu-toggle {
  font: inherit; color: inherit; background: none; border: none; cursor: pointer;
}
.menu-fallback { width: 48px; height: 48px; display: grid; place-items: center; }
.menu-fallback svg { width: 24px; height: 24px; fill: currentColor; }
nav.primary.compact { position: relative; }
.menu-toggle {
  display: flex; align-items: center; gap: 6px; width: 100%; min-height: 48px;
  padding: 0 8px; font-size: 14px; font-weight: 500;
}
.menu-label { color: var(--secondary-text-color); font-weight: 400; }
.chevron { margin-left: auto; }
nav.primary.compact ul {
  position: absolute; left: 0; right: 0; top: 100%; z-index: 2; flex-direction: column;
  padding: 4px 0; overflow: visible;
  background: var(--card-background-color, var(--primary-background-color));
  border: 1px solid var(--divider-color); border-radius: 0 0 8px 8px;
  box-shadow: var(--ha-card-box-shadow, 0 2px 4px rgba(0, 0, 0, 0.2));
}
nav.primary.compact ul[hidden] { display: none; }
nav.primary.compact a { border-bottom: none; border-left: 3px solid transparent; }
nav.primary.compact a[aria-current="page"] { border-left-color: var(--primary-color); }
main { flex: 1; padding: 16px; box-sizing: border-box; width: 100%; }
h1 { font-size: 24px; font-weight: 400; margin: 8px 0 16px; }
h2 { font-size: 18px; font-weight: 500; margin: 24px 0 8px; }
.title-row { display: flex; align-items: center; gap: 12px; }
.title-row h1 { margin: 8px 0; }
.breadcrumbs ol { display: flex; flex-wrap: wrap; gap: 4px; margin: 0; padding: 0; list-style: none; font-size: 14px; }
.breadcrumbs li + li::before { content: "›"; margin-right: 4px; color: var(--secondary-text-color); }
.breadcrumbs a { color: var(--primary-color); }
nav.perspectives { margin: 8px 0 16px; border-bottom: 1px solid var(--divider-color); }
.layer-tag { font-size: 12px; color: var(--secondary-text-color); font-weight: 400; }
.stack { list-style: none; margin: 0; padding: 0; max-width: 640px; }
.stack li {
  display: flex; align-items: flex-start; gap: 12px; padding: 12px;
  border: 1px solid var(--divider-color); border-top: none;
}
.stack li:first-child { border-top: 1px solid var(--divider-color); border-radius: 8px 8px 0 0; }
.stack li.layer-zero { border-top: 2px solid var(--primary-text-color); border-radius: 0 0 8px 8px; }
.stack li > .icon { flex: none; }
.stack .layer-text { flex: 1; min-width: 0; overflow-wrap: break-word; }
.stack .layer-text p { margin: 0; }
.stack .layer-title { font-size: 16px; font-weight: 500; line-height: 24px; }
.stack .layer-tag { margin-left: 4px; }
.stack .layer-question { margin-top: 2px; font-weight: 500; line-height: 1.35; }
.stack .layer-purpose { margin-top: 4px; color: var(--secondary-text-color); line-height: 1.45; }
/* Framework sections of a Place or Person page (DL-239): the Home page's stage heading,
   question and description, with a +/- button; the cards they hold are unchanged. */
.framework-section { margin: 0 0 16px; }
.framework-section-head {
  display: flex; align-items: flex-start; gap: 12px; padding: 12px 0 8px;
  border-top: 1px solid var(--divider-color);
}
.framework-section.layer-zero .framework-section-head { border-top: 2px solid var(--primary-text-color); }
.framework-section-head > .icon { flex: none; margin-top: 2px; }
.framework-section-head .layer-text { flex: 1; min-width: 0; overflow-wrap: break-word; }
.framework-section-head .layer-text p { margin: 0; }
.framework-section-head .layer-title { margin: 0; font-size: 16px; font-weight: 500; line-height: 24px; }
.framework-section-head .layer-tag { margin-left: 4px; }
.framework-section-head .layer-question { margin-top: 2px; font-weight: 500; line-height: 1.35; }
.framework-section-head .layer-purpose { margin-top: 4px; color: var(--secondary-text-color); line-height: 1.45; }
.framework-toggle { width: 44px; height: 44px; }
.framework-section-body[hidden] { display: none; }
.notice, .version { color: var(--secondary-text-color); }
button:disabled, input:disabled { opacity: 0.6; cursor: default; }
.subject-list { list-style: none; margin: 16px 0; padding: 0; max-width: 640px; }
.subject-list li { border: 1px solid var(--divider-color); border-top: none; }
.subject-list li:first-child { border-top: 1px solid var(--divider-color); border-radius: 8px 8px 0 0; }
.subject-list li:last-child { border-radius: 0 0 8px 8px; }
.subject-list li:only-child { border-radius: 8px; }
.subject-list a {
  display: flex; align-items: flex-start; gap: 12px; padding: 12px;
  color: inherit; text-decoration: none;
}
.subject-list a:hover { background: var(--secondary-background-color); }
.subject-text { display: flex; flex-direction: column; gap: 2px; min-width: 0; overflow-wrap: break-word; }
.subject-name { font-size: 16px; font-weight: 500; line-height: 24px; }
.subject-meta, .status { color: var(--secondary-text-color); font-size: 14px; }
.warning { color: var(--warning-color, var(--primary-text-color)); font-weight: 500; }
.warning-box {
  padding: 8px 12px; border-left: 4px solid var(--warning-color, var(--divider-color));
  background: var(--secondary-background-color);
}
.success { color: var(--success-color, var(--primary-text-color)); font-weight: 500; }
.inline-form, .room-form { max-width: 640px; }
.inline-form { display: flex; flex-direction: column; gap: 8px; margin: 8px 0 16px; }
.inline-form input {
  font: inherit; padding: 8px; border-radius: 4px; max-width: 360px;
  color: var(--primary-text-color); background: var(--card-background-color, transparent);
  border: 1px solid var(--divider-color);
}
.form-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
.form-error { color: var(--error-color, var(--primary-text-color)); font-weight: 500; }
.room-form fieldset {
  min-width: 0; margin: 0 0 12px; padding: 8px 12px 4px; border: 1px solid var(--divider-color); border-radius: 8px;
}
.room-form legend { font-weight: 500; padding: 0 4px; }
.field-kind { margin: 4px 0; color: var(--secondary-text-color); font-size: 14px; }
dl.functions { max-width: 640px; margin: 8px 0; }
dl.functions > div { padding: 8px 0; border-bottom: 1px solid var(--divider-color); }
dl.functions dt { font-weight: 500; }
dl.functions dd { margin: 4px 0 0; overflow-wrap: anywhere; }
.references { margin: 0; padding-left: 18px; }
.references.plain { padding-left: 0; list-style: none; }
.title-row .toolbar { margin-left: auto; display: flex; flex-wrap: wrap; gap: 8px; }
.consent-actions { display: flex; flex-wrap: wrap; gap: 8px; margin: 8px 0 0; }
.care-actions { margin: 4px 0 0; }
.care-heading { font-size: 1em; font-weight: 500; margin: 16px 0 4px; }
.steps { margin: 0; padding-inline-start: 20px; }
.steps li { padding: 4px 0; }
.care-list { list-style: none; margin: 0; padding: 0; }
.care-list li { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 4px 0; }
.care-add { margin: 12px 0 0; }
.care-add p { margin: 4px 0; }
.care-permissions { border: 0; margin: 4px 0 0; padding: 0; flex-basis: 100%; }
.care-permissions legend { padding: 0; color: var(--secondary-text-color); }
.care-permission { display: flex; align-items: center; gap: 8px; min-height: 36px; }
.care-radios, .care-choices { border: 0; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 0 16px; }
.care-choices { display: block; }
.care-select { min-height: 36px; font: inherit; color: var(--primary-text-color); background: var(--card-background-color); border: 1px solid var(--divider-color); border-radius: 4px; padding: 0 8px; }
.settings-role { margin: 0 0 16px; }
.care-list li.settings-role { display: block; }
.settings-role-line { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.settings-role-note { margin: 4px 0 0; }
.care-list li.settings-role:has(.settings-used) { margin-bottom: 8px; }
.settings-used { margin: 0; }
.care-minutes { display: grid; grid-template-columns: minmax(0, max-content) 88px; gap: 8px 16px; align-items: center; margin: 0 0 12px; }
.care-number { width: 88px; box-sizing: border-box; }
.asset-status { display: inline-flex; align-items: center; gap: 8px; font-weight: 500; }
.asset-status::before { flex-shrink: 0; content: ""; width: 14px; height: 14px; border-radius: 50%; box-sizing: border-box; background: var(--disabled-color, #bdbdbd); }
.asset-status[data-asset-status="green"]::before, .asset-status[data-duty="met"]::before, .asset-status[data-duty="finished"]::before { background: var(--success-color, #43a047); }
.asset-status[data-asset-status="yellow"]::before, .asset-status[data-duty="due"]::before { background: var(--warning-color, #ffa600); }
.asset-status[data-asset-status="red"]::before, .asset-status[data-duty="overdue"]::before { background: var(--error-color, #db4437); }
.asset-status[data-duty="none"]::before { display: none; }
.asset-status[data-asset-status="unknown"]::before, .asset-status[data-duty="unknown"]::before { background: none; border: 2px solid var(--secondary-text-color); }
/* Capability settings and permissions (DL-249, DL-250): a card for each capability, as many across as fit, with Can
   view beside Can control; never wider than the page. */
.settings-capabilities { list-style: none; margin: 0 0 16px; padding: 0; display: grid; gap: 16px; align-items: start; grid-template-columns: repeat(auto-fill, minmax(min(100%, 320px), 1fr)); }
.settings-capability { min-width: 0; border: 1px solid var(--divider-color); border-radius: var(--ha-card-border-radius, 12px); padding: 12px 16px; overflow-wrap: anywhere; }
.settings-capability h4 { margin: 0 0 8px; }
/* Banners (DL-272): a tint of the theme's own colour behind a card's title, lighter behind a
   heading inside it. Text keeps the theme's text colour, so both themes stay readable. */
.banner, .card-head, .setup-card > .card-title {
  box-sizing: border-box; padding: 8px 12px; border-radius: 8px; color: var(--primary-text-color);
  background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.2);
}
.card-head, .setup-card > .card-title { margin: 0 0 8px; }
.banner.light, .setup-card section.vocabulary > h3 {
  box-sizing: border-box; padding: 4px 12px; border-radius: 8px; background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.09);
}
h4.banner { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 0 12px; margin: 0 0 8px; }
.banner-meta { color: var(--secondary-text-color); font-size: 14px; font-weight: 400; }
[data-state="new"] .function-help > .banner { background: rgba(var(--rgb-success-color, 67, 160, 71), 0.28); }
[data-state="ignored"] .function-help > .banner { background: rgba(127, 127, 127, 0.18); }
.settings-review { margin: 0 0 16px; padding: 12px 16px; border: 1px solid var(--success-color, #43a047); border-radius: var(--ha-card-border-radius, 12px); }
.settings-review p { margin: 0 0 8px; }
.settings-fold { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; margin: 0 0 16px; }
.settings-filter { display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 16px; }
.settings-confirms { margin: 0 0 12px; }
.settings-learning .settings-place { margin-top: 4px; }
.settings-place { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; margin: 0 0 12px; }
.settings-place select { max-width: 100%; }
.settings-operations { display: grid; gap: 8px 16px; grid-template-columns: repeat(2, minmax(0, 1fr)); }
.settings-operation { min-width: 0; }
.settings-operation-name { margin: 0; padding: 0; font-weight: 500; }
.settings-operation-name.banner { width: 100%; padding: 4px 12px; margin: 0 0 4px; }
.function-help { margin: 0 0 8px; }
.function-help > summary { cursor: pointer; display: flex; align-items: center; gap: 8px; min-height: 40px; list-style: none; position: relative; }
.function-help > summary::-webkit-details-marker { display: none; }
.function-help > summary h4 { margin: 0; min-width: 0; }
.function-help > summary svg { width: 20px; height: 20px; flex: none; fill: var(--primary-color); }
.function-help > summary:hover h4 { text-decoration: underline; }
.function-help > summary:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; border-radius: 4px; }
.function-help-list { margin: 8px 0 0; padding: 8px 12px; border-radius: 8px; background: var(--secondary-background-color); color: var(--primary-text-color); font-size: 0.875rem; }
.function-help-list dt { font-weight: 500; margin-top: 6px; }
.function-help-list dd { margin: 2px 0 0; color: var(--secondary-text-color); }
.function-help-list ul { margin: 0; padding-left: 18px; }
.settings-category { margin: 12px 0 4px; color: var(--secondary-text-color); }
.settings-eligible { display: inline-flex; margin-left: 8px; }
.settings-refresh { margin: 0 0 16px; }
section.floor h2 { margin-top: 16px; }
.place-grid {
  list-style: none; margin: 0 0 8px; padding: 0; display: grid; gap: 12px;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 240px), 1fr));
}
.place-card {
  display: flex; flex-direction: column; height: 100%; box-sizing: border-box;
  color: inherit; text-decoration: none; overflow: hidden;
  background: var(--card-background-color, var(--primary-background-color));
  border: 1px solid var(--divider-color); border-radius: var(--ha-card-border-radius, 12px);
}
.place-card:hover { background: var(--secondary-background-color); }
.guest-card { border-style: dashed; background: transparent; }
.photo-chosen { display: flex; align-items: center; gap: 12px; min-width: 0; overflow-wrap: anywhere; }
.photo-preview { width: 72px; height: 72px; flex: none; border-radius: 8px; object-fit: cover; }
.home-advice { margin: 0 0 16px; padding: 12px 16px; border: 1px solid var(--divider-color); border-radius: 12px; background: var(--card-background-color); }
.home-advice > summary { cursor: pointer; font-weight: 500; }
.asset-picture { margin: 0 0 12px; }
.asset-picture img { display: block; max-width: 100%; max-height: 360px; border-radius: 8px; object-fit: contain; }
.title-row .person-avatar { width: 32px; height: 32px; border-radius: 50%; object-fit: cover; flex: none; }
.card-media {
  display: grid; place-items: center; flex: none; height: 96px; overflow: hidden;
  background: var(--secondary-background-color); color: var(--secondary-text-color);
}
.card-media.has-picture { display: block; height: 128px; }
.card-media .native-icon, .title-row .native-icon { color: var(--state-icon-color, var(--secondary-text-color)); }
${NATIVE_ICON_STYLE}
${ENTITY_ICON_STYLE}
.combo .entity-icon, .setup-row dt .entity-icon { color: var(--state-icon-color, var(--secondary-text-color)); }
.card-media img { width: 100%; height: 128px; object-fit: cover; display: block; }
.card-body {
  display: flex; flex-direction: column; gap: 2px; padding: 12px; min-width: 0;
  overflow-wrap: break-word;
}
.show-all { display: inline-flex; align-items: center; gap: 6px; margin: 4px 0; font-size: 14px; cursor: pointer; }
.pick-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 0 0 8px; }
.place-grid li { position: relative; }
.card-pick {
  position: absolute; top: 8px; left: 8px; z-index: 1; display: grid; place-items: center;
  width: 40px; height: 40px; border-radius: 50%; cursor: pointer;
  background: var(--card-background-color, var(--primary-background-color));
  box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0, 0, 0, 0.3));
}
.card-pick input { width: 20px; height: 20px; margin: 0; cursor: pointer; }
.visually-hidden {
  position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden;
  clip: rect(0 0 0 0); white-space: nowrap; border: 0;
}
.merge-form {
  padding: 12px 16px; border: 1px solid var(--divider-color); border-radius: 8px;
  background: var(--card-background-color, transparent);
}
.merge-form h2 { margin: 0; }
.merge-form p { margin: 0; }
.unmerge-items { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
.unmerge-items li { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.unmerge-items span { flex: 1 1 200px; overflow-wrap: anywhere; }
.field-row { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; margin: 4px 0 8px; }
.field-row label { flex: 0 0 auto; font-size: 14px; }
.field-row.posture-control { flex: 1 1 100%; margin: 0; flex-wrap: wrap; }
.field-row.posture-control select { flex: 0 1 220px; }
.volumes { display: flex; flex-wrap: wrap; gap: 8px 16px; flex: 1 1 100%; margin: 8px 0 0; }
.volume { display: flex; flex-direction: column; flex: 1 1 130px; min-width: 0; gap: 2px; }
/* A speaker's three volumes: one row of boxes, each under its heading, after the word Volume. */
.speaker-volumes { display: grid; grid-template-columns: auto repeat(3, minmax(0, 1fr)); gap: 2px 12px; align-items: center; flex: 1 1 100%; margin: 8px 0 0; }
.speaker-volume { display: contents; }
.speaker-row { grid-row: 2; grid-column: 1; text-align: end; font-size: 14px; font-weight: 500; }
.speaker-volume > * { text-align: center; }
.speaker-volume > :nth-child(1) { grid-row: 1; }
.speaker-volume > :nth-child(2) { grid-row: 2; justify-self: center; }
.speaker-volume > :nth-child(3) { grid-row: 3; align-self: start; }
.speaker-volume:nth-child(2) > * { grid-column: 2; }
.speaker-volume:nth-child(3) > * { grid-column: 3; }
.speaker-volume:nth-child(4) > * { grid-column: 4; }
.speaker-box { position: relative; display: inline-block; }
.speaker-box input {
  width: 60px; min-height: 44px; box-sizing: border-box; font: inherit; padding: 6px 4px; border-radius: 4px; text-align: center;
  color: var(--primary-text-color); background: var(--card-background-color, transparent); border: 1px solid var(--divider-color);
  appearance: textfield; -moz-appearance: textfield;
}
.speaker-box input::-webkit-inner-spin-button, .speaker-box input::-webkit-outer-spin-button { -webkit-appearance: none; margin: 0; }
.speaker-each { flex: 1 1 100%; margin: 0; display: flex; flex-direction: column; gap: 2px; }
.speaker-own { align-self: flex-start; }
.speaker-percent { position: absolute; inset-inline-start: 100%; top: 50%; transform: translateY(-50%); margin-inline-start: 3px; }
.speaker-hint-name { display: none; }
@media (max-width: 600px) {
  .speaker-volumes { padding-inline-end: 14px; }
  .speaker-volume > .speaker-hint { grid-column: 1 / -1; text-align: start; }
  .speaker-volume:nth-child(3) > .speaker-hint { grid-row: 4; }
  .speaker-volume:nth-child(4) > .speaker-hint { grid-row: 5; }
  .speaker-hint-name { display: inline; font-weight: 500; }
}
.volume-name { font-size: 14px; font-weight: 500; }
.volume-input { display: flex; align-items: center; gap: 4px; }
.volume input {
  width: 88px; min-height: 44px; box-sizing: border-box; font: inherit; padding: 6px 8px; border-radius: 4px;
  color: var(--primary-text-color); background: var(--card-background-color, transparent); border: 1px solid var(--divider-color);
}
.volume input[type="color"] { width: 56px; padding: 4px; cursor: pointer; }
.field-row input, .field-row select, .unmerge-items select, .merge-form input {
  flex: 1 1 200px; min-width: 0; max-width: 360px; min-height: 40px; box-sizing: border-box;
  font: inherit; padding: 6px 8px; border-radius: 4px; color: var(--primary-text-color);
  background: var(--card-background-color, transparent); border: 1px solid var(--divider-color);
}
.merge-form input { flex: none; width: 100%; }
.field-row .pick-row { flex: 1 1 260px; margin: 0; }
.field-row .show-all input {
  flex: none; width: 18px; height: 18px; min-height: 0; margin: 0; padding: 0;
}
.label-filter {
  margin: 8px 0 12px; padding: 8px 12px; border: 1px solid var(--divider-color); border-radius: 8px;
  background: var(--secondary-background-color);
}
.label-filter .field-kind { margin-top: 0; }
.label-filter .subject-meta { margin: 8px 0 0; }
.label-chips { list-style: none; display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 8px; padding: 0; }
.label-chip {
  display: inline-flex; align-items: center; gap: 6px; min-height: 32px; padding: 0 4px 0 10px;
  border: 1px solid var(--primary-color); border-radius: 16px; font-size: 14px;
}
.chip-remove {
  display: grid; place-items: center; width: 28px; height: 28px; padding: 0; border: 0; border-radius: 50%;
  font: inherit; font-size: 18px; line-height: 1; cursor: pointer; color: var(--secondary-text-color); background: none;
}
.chip-remove:hover, .chip-remove:focus-visible { background: var(--divider-color); color: var(--primary-text-color); }
.label-picker { margin: 12px 0 4px; }
.asset-caretakers { border: 0; margin: 12px 0; padding: 0; min-width: 0; }
.asset-caretakers legend { padding: 0; }
@media (min-width: 601px) { .asset-field label { flex-basis: 140px; } }
.limit-row { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 16px; padding: 6px 0; border-top: 1px solid var(--divider-color); font-size: 14px; }
.limit-row:first-child { border-top: 0; }
.limit-name { flex: 1 1 180px; font-weight: 500; }
.limit-boxes { display: inline-flex; align-items: center; gap: 6px; }
.limit-boxes input { width: 84px; min-height: 40px; box-sizing: border-box; padding: 0 8px; border: 1px solid var(--divider-color); border-radius: 4px; background: var(--card-background-color); color: var(--primary-text-color); font: inherit; }
.limit-boxes input:disabled { opacity: 0.5; }
.limit-now:empty { display: none; }
.limit-boxes select { min-height: 40px; padding: 0 4px; border: 1px solid var(--divider-color); border-radius: 4px; background: var(--card-background-color); color: var(--primary-text-color); font: inherit; }
.setup-row:has(> dd > .range) { align-items: center; }
.range { flex: 3 1 200px; max-width: 400px; box-sizing: border-box; padding: 0 36px; }
.range-bar { position: relative; height: 6px; margin: 24px 0; border-radius: 3px; background: var(--divider-color); }
.range-within { position: absolute; top: 0; height: 100%; border-radius: 3px; background: var(--secondary-text-color); opacity: 0.45; }
.range-mark { position: absolute; top: -4px; width: 2px; height: 14px; margin-inline-start: -1px; background: var(--secondary-text-color); }
.range-end, .range-now { position: absolute; transform: translateX(-50%); font-size: 12px; line-height: 16px; white-space: nowrap; }
.range-end { bottom: 12px; color: var(--secondary-text-color); }
.range-now { top: 12px; color: var(--primary-text-color); font-weight: 500; }
.range-dot { position: absolute; top: -6px; width: 14px; height: 14px; margin-inline-start: -9px; border: 2px solid var(--card-background-color); border-radius: 50%; background: var(--success-color, #43a047); }
.range-dot[data-tone="close"] { background: var(--warning-color, #ffa600); }
.range-dot[data-tone="outside"] { background: var(--error-color, #db4437); }
.range-said { flex: 1 1 96px; font-size: 14px; }
@media (min-width: 601px) { .limit-now, .limit-now:empty { display: block; flex: 0 0 112px; } }
.limit-more { flex: 1 1 100%; }
.limit-more > summary { min-height: 32px; display: inline-flex; align-items: center; cursor: pointer; color: var(--primary-color); }
.limit-more > .limit-boxes { display: flex; flex-wrap: wrap; margin: 4px 0; }
.limit-unit { min-width: 52px; color: var(--secondary-text-color); }
.limit-more > textarea { margin-top: 4px; }
.limit-na { display: inline-flex; align-items: center; gap: 6px; min-height: 40px; }
.list-page { container-type: inline-size; }
.list-filters { display: flex; flex-wrap: wrap; align-items: end; gap: 8px 16px; margin: 0 0 8px; }
.list-filter { display: grid; gap: 4px; flex: 1 1 180px; max-width: 320px; font-size: 14px; }
.list-filter input, .list-filter select {
  width: 100%; min-height: 40px; box-sizing: border-box; padding: 0 8px; border: 1px solid var(--divider-color); border-radius: 4px;
  background: var(--card-background-color); color: var(--primary-text-color); font: inherit;
}
.list-filter.sort-by { display: none; }
@container (max-width: 600px) { .list-filter.sort-by { display: grid; } }
.list-count { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 16px; min-height: 48px; }
.list-count p { margin: 0; }
.sort-button {
  display: inline-flex; align-items: center; gap: 6px; min-height: 44px; padding: 0; border: 0; background: none;
  color: inherit; font: inherit; cursor: pointer;
}
.sort-button:hover, [aria-sort] .sort-button { color: var(--primary-text-color); }
.sort-mark { min-width: 12px; font-size: 10px; }
.button.document-open { padding-inline: 0; text-align: start; font-size: inherit; text-decoration: underline; overflow-wrap: anywhere; }
.document-head { display: flex; flex-wrap: wrap; align-items: center; margin: 0; min-height: 40px; }
.document-head > :first-child { flex: 1 1 200px; overflow-wrap: anywhere; }
.document-head .care-select { min-height: 40px; }
.suggestions > li { padding: 8px 0; border-top: 1px solid var(--divider-color, #e0e0e0); }
.suggestions .subject-meta { margin: 0; }
.answer { box-sizing: border-box; width: 100%; min-height: 40px; padding: 8px; font: inherit; color: var(--primary-text-color); background: var(--card-background-color); border: 1px solid var(--divider-color, #e0e0e0); border-radius: 4px; }
.asset-table thead th { padding-top: 0; padding-bottom: 0; }
.group-actions { display: flex; flex-wrap: wrap; gap: 8px; }
section.vocabulary { max-width: 720px; }
.room-form fieldset.group {
  margin: 0 0 16px; padding: 12px 16px 8px; border: 2px solid var(--divider-color);
  border-radius: var(--ha-card-border-radius, 12px); background: var(--card-background-color, transparent);
}
.room-form fieldset.group > legend { font-size: 16px; padding: 0 6px; }
.role-status { margin: 4px 0 0; font-size: 14px; }
.concierge-field { margin: 0 0 16px; }
.music-talk-parts { padding-inline-start: 32px; }
.concierge-voice { max-width: 100%; }
.security-levels { list-style: none; margin: 0; padding: 0; display: grid; gap: 16px; }
@media (max-width: 600px) { .security-levels .settings-operations { grid-template-columns: minmax(0, 1fr); } }
.concierge-text { width: 100%; box-sizing: border-box; min-height: 120px; resize: vertical; padding: 8px 12px; font: inherit; line-height: 1.5; color: var(--primary-text-color); background: var(--card-background-color); border: 1px solid var(--divider-color); border-radius: 4px; }
.concierge-text:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; }
/* Room Setup (#226): the page heading, then one card per part, each with its own heading,
   description and two-column rows that stack on narrow screens. */
.setup-title, .card-title {
  text-transform: uppercase; letter-spacing: 0.06em; font-weight: 500;
}
.setup-title { margin: 8px 0 4px; font-size: 18px; }
.setup-card .card-head .card-title { margin: 0; }
.card-intro { margin: 0 0 12px; color: var(--secondary-text-color); }
.setup-card {
  display: block; box-sizing: border-box; max-width: 720px; margin: 0 0 16px; padding: 12px 16px;
  border: 2px solid var(--divider-color); border-radius: var(--ha-card-border-radius, 12px);
  background: var(--card-background-color, transparent);
}
.setup-card .card-title, .setup-card section.vocabulary > h3 { margin: 0 0 4px; font-size: 16px; }
.setup-card section.vocabulary > h3 { text-transform: uppercase; letter-spacing: 0.06em; font-weight: 500; }
.setup-rows { margin: 0; }
.setup-row {
  display: grid; grid-template-columns: minmax(140px, 1fr) minmax(0, 2fr); gap: 4px 16px; align-items: start;
  padding: 10px 0; border-top: 1px solid var(--divider-color);
}
.setup-row dt { display: flex; align-items: center; gap: 10px; min-height: 44px; font-weight: 500; }
.setup-row dd { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; margin: 0; min-height: 44px; min-width: 0; overflow-wrap: anywhere; }
.setup-row dd > p, .setup-row dd > ul { flex: 1 0 100%; margin: 0; }
.setup-row dd .combo { flex: 1 1 100%; }
.card-actions { display: flex; justify-content: flex-end; gap: 8px; padding-top: 12px; border-top: 1px solid var(--divider-color); }
.pending-purposes { margin-top: 12px; }
.pending-purposes summary { cursor: pointer; min-height: 44px; display: flex; align-items: center; }
.combo-single .combo-field input { cursor: pointer; }
@media (max-width: 600px) {
  .setup-row { grid-template-columns: minmax(0, 1fr); }
  .setup-row dt { min-height: 0; }
}
/* Place Overview (DL-214, WP-19): about two-thirds operational content, about one-third
   Activity & Evidence, decided by the panel's own width (Home Assistant's sidebar takes
   part of the window), stacking below it with Overview content first. Asset Intelligence's
   Room view is the visual reference; nothing of its code or styles is copied. */
.overview { container-type: inline-size; max-width: 1280px; }
.overview-layout { display: grid; grid-template-columns: minmax(0, 1fr); gap: 16px; align-items: start; }
.overview-main, .overview-side { min-width: 0; }
@container (min-width: 880px) {
  .overview-layout:has(> .overview-side) { grid-template-columns: minmax(0, 2fr) minmax(280px, 1fr); }
}
.activity-list { list-style: none; margin: 0; padding: 0; }
.activity-item { padding: 10px 0; border-top: 1px solid var(--divider-color); overflow-wrap: anywhere; }
.activity-item > span:last-child { display: block; margin-top: 2px; }
.activity-open { display: block; width: 100%; min-height: 44px; padding: 0; border: 0; background: none; color: var(--primary-text-color); font: inherit; text-align: start; cursor: pointer; overflow-wrap: anywhere; }
.activity-open:hover { color: var(--primary-color); text-decoration: underline; }
.activity-open:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; border-radius: 4px; }
.activity-older summary { min-height: 44px; display: flex; align-items: center; cursor: pointer; color: var(--primary-color); }
.overview .setup-card { max-width: none; }
/* What is set up, on every Overview (DL-276): four columns, stacked on a narrow panel. */
.reach-table { width: 100%; border-collapse: collapse; }
.reach-table th, .reach-table td { padding: 8px; text-align: start; vertical-align: top; border-bottom: 1px solid var(--divider-color); overflow-wrap: anywhere; }
.reach-table tbody th { overflow-wrap: normal; }
.reach-table ul { margin: 0; padding-inline-start: 18px; }
.reach-table li + li { margin-top: 4px; }
.vocabulary-table { width: 100%; border-collapse: collapse; table-layout: fixed; }
.vocabulary-table th, .vocabulary-table td {
  padding: 10px 16px 10px 0; text-align: start; vertical-align: top; font-weight: 400; overflow-wrap: anywhere;
}
.vocabulary-table thead th { color: var(--secondary-text-color); font-size: 14px; font-weight: 500; }
.vocabulary-table tbody { border-top: 1px solid var(--divider-color); }
.vocabulary-table tbody th { font-weight: 500; }
@container (max-width: 600px) {
  .vocabulary-table, .vocabulary-table tbody, .vocabulary-table tr, .vocabulary-table tbody th, .vocabulary-table td { display: block; }
  .vocabulary-table thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  .vocabulary-table tbody { padding: 8px 0; }
  .vocabulary-table tbody th, .vocabulary-table td { padding: 4px 0; }
  .vocabulary-table [data-label]::before { content: attr(data-label) ": "; color: var(--secondary-text-color); font-weight: 400; }
}
.card-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 12px; }
.setup-link {
  display: inline-flex; align-items: center; min-height: 44px; padding: 0 8px; border-radius: 8px;
  color: var(--primary-color); text-decoration: none; font-weight: 500;
}
.setup-link:hover { background: var(--secondary-background-color); }
.vocabulary-terms .status { margin: 0; }
.framework-tag { display: flex; align-items: center; gap: 8px; margin: 0 0 4px; }
.mdi { flex: none; color: var(--state-icon-color, var(--secondary-text-color)); }
.assigned { list-style: none; margin: 0 0 8px; padding: 0; display: flex; flex-direction: column; gap: 4px; }
.assigned-row {
  display: flex; align-items: center; gap: 10px; min-height: 44px; padding: 2px 4px 2px 8px;
  border: 1px solid var(--divider-color); border-radius: 8px;
}
.assigned-text { flex: 1 1 auto; min-width: 0; overflow-wrap: anywhere; }
.combo { position: relative; flex: 1 1 220px; min-width: 0; max-width: 100%; }
.combo-field {
  display: flex; align-items: center; gap: 8px; min-height: 44px; padding: 0 10px; box-sizing: border-box;
  border: 1px solid var(--divider-color); border-radius: 4px; background: var(--card-background-color, transparent);
}
.combo-field:focus-within { border-color: var(--primary-color); box-shadow: 0 0 0 1px var(--primary-color); }
.combo-field input {
  flex: 1 1 auto; min-width: 0; border: 0; outline: 0; padding: 8px 0; font: inherit;
  color: var(--primary-text-color); background: transparent;
}
.combo-list {
  position: absolute; z-index: 5; top: calc(100% + 4px); left: 0; right: 0; max-height: 280px; overflow-y: auto;
  margin: 0; padding: 4px 0; list-style: none; border-radius: 8px;
  background: var(--card-background-color, var(--primary-background-color));
  border: 1px solid var(--divider-color); box-shadow: var(--ha-card-box-shadow, 0 4px 12px rgba(0, 0, 0, 0.25));
}
.combo-list [role="option"] { display: flex; align-items: center; gap: 12px; min-height: 48px; padding: 4px 12px; cursor: pointer; }
.combo-list [role="option"]:hover, .combo-list [role="option"].active { background: var(--secondary-background-color); }
.combo-list [role="option"].active { outline: 2px solid var(--primary-color); outline-offset: -2px; }
.combo-text { display: flex; flex-direction: column; min-width: 0; }
.combo-label { overflow-wrap: anywhere; }
.combo-secondary { color: var(--secondary-text-color); font-size: 12px; overflow-wrap: anywhere; }
.combo-empty { padding: 8px 12px; color: var(--secondary-text-color); font-size: 14px; }
.member-list { margin: 0 0 8px; }
.pick-row select {
  flex: 1 1 160px; min-width: 0; max-width: 100%; min-height: 40px; font: inherit; padding: 6px 8px;
  border-radius: 4px; color: var(--primary-text-color);
  background: var(--card-background-color, transparent); border: 1px solid var(--divider-color);
}
/* Home Assistant Design System conventions (DL-172; contributors.home-assistant.io/design):
   pill buttons (accent: loud fill; filled: soft fill; plain: no fill), the danger variant
   for destructive actions, 40px icon buttons, and Home Assistant's semantic color tokens
   with the long-standing theme variables as fallbacks, so light, dark and custom themes
   all apply. ha-* elements are not a supported public API for custom panels, so these
   are plain buttons styled to the documented specs. */
.button {
  display: inline-flex; align-items: center; justify-content: center; gap: var(--ha-space-1, 4px);
  box-sizing: border-box; min-height: 40px; padding: 0 var(--ha-space-4, 16px);
  border: 1px solid transparent; border-radius: var(--ha-border-radius-pill, 9999px);
  font: inherit; font-size: 14px; font-weight: 500; line-height: 1; text-decoration: none;
  cursor: pointer; transition: background-color 150ms ease-out, color 150ms ease-out;
}
.button .mdi { color: inherit; }
.button:has(.mdi) { padding-left: var(--ha-space-3, 12px); }
.button.accent {
  color: var(--ha-color-on-primary-loud, var(--text-primary-color, #fff));
  background: var(--ha-color-fill-primary-loud-resting, var(--primary-color));
}
.button.accent:hover:not(:disabled) { background: var(--ha-color-fill-primary-loud-hover, var(--dark-primary-color, var(--primary-color))); }
.button.filled {
  color: var(--ha-color-on-primary-normal, var(--primary-color));
  background: var(--ha-color-fill-primary-normal-resting, rgba(var(--rgb-primary-color, 3, 169, 244), 0.15));
}
.button.filled:hover:not(:disabled) { background: var(--ha-color-fill-primary-normal-hover, rgba(var(--rgb-primary-color, 3, 169, 244), 0.24)); }
.button.outlined {
  color: var(--ha-color-on-primary-normal, var(--primary-color)); background: none;
  border-color: var(--ha-color-border-neutral-quiet, var(--divider-color));
}
.button.outlined:hover:not(:disabled) { background: var(--ha-color-fill-primary-quiet-hover, rgba(var(--rgb-primary-color, 3, 169, 244), 0.08)); }
.button.plain { background: none; color: var(--ha-color-on-primary-quiet, var(--primary-color)); }
.button.plain:hover:not(:disabled) { background: var(--ha-color-fill-primary-quiet-hover, rgba(var(--rgb-primary-color, 3, 169, 244), 0.08)); }
.button.plain.danger { color: var(--ha-color-on-danger-quiet, var(--error-color, #db4437)); }
.button.plain.danger:hover:not(:disabled) { background: var(--ha-color-fill-danger-quiet-hover, rgba(219, 68, 55, 0.1)); }
.button:disabled {
  opacity: 1; cursor: default;
  color: var(--secondary-text-color); /* Readable while inactive (DL-272). */
  background: var(--ha-color-fill-disabled-loud-resting, var(--disabled-color, rgba(128, 128, 128, 0.2)));
}
.button.plain:disabled, .button.outlined:disabled { background: none; }
.button:focus-visible, .icon-button:focus-visible {
  outline: 2px solid var(--ha-color-focus, var(--primary-color)); outline-offset: 2px;
}
.icon-button {
  display: inline-grid; place-items: center; flex: none; box-sizing: border-box;
  width: 40px; height: 40px; padding: 0; border: 0; border-radius: 50%;
  color: var(--secondary-text-color); background: none; cursor: pointer; text-decoration: none;
}
.icon-button .mdi { color: inherit; }
.icon-button:hover:not(:disabled) { background: var(--ha-color-fill-neutral-quiet-hover, var(--secondary-background-color)); color: var(--primary-text-color); }
.title-row.subject .edit-place { margin-left: var(--ha-space-1, 4px); }
.app-root { display: contents; }
/* A vocabulary card: Home Assistant's card footer with Delete then Save at the right. */
.room-form form.group, .room-form section.group {
  margin: 0 0 16px; padding: 12px 16px 8px; border: 2px solid var(--divider-color);
  border-radius: var(--ha-card-border-radius, 12px); background: var(--card-background-color, transparent);
}
.group-title { margin: 0 0 8px; font-size: 16px; font-weight: 500; overflow-wrap: anywhere; }
.card-footer {
  display: flex; flex-wrap: wrap; justify-content: flex-end; align-items: center; gap: var(--ha-space-2, 8px);
  margin-top: 8px; padding-top: 8px; border-top: 1px solid var(--divider-color);
}
.card-hint { margin: 4px 0 0; }
.pill-add { margin-top: 4px; }
/* An assigned resource, as Home Assistant's pickers show it. */
.combo-picker .picker-field { gap: 12px; min-height: 56px; padding: 4px 4px 4px 12px; }
.picker-text { display: flex; flex-direction: column; flex: 1 1 auto; min-width: 0; padding: 6px 0; }
.picker-text input { padding: 0; }
.picker-context { color: var(--secondary-text-color); font-size: 12px; line-height: 16px; overflow-wrap: anywhere; }
.assigned-row { border: 0; padding: 0; display: block; min-height: 0; }
.assigned-row .combo { max-width: 100%; }
@media (max-width: 600px) {
  .title-row { flex-wrap: wrap; }
  .title-row .toolbar { margin-left: 0; width: 100%; }
}
`;

function normalizeQuery(query) {
  return normalize(query).split(/\s+/).filter(Boolean);
}

// Which data the current route needs: the Places list, one Place, or nothing.
// The Room Setup workspace for one Place: each card's unsaved input and save state.
// pending/saved name a card ("interaction", "environment", "vocabulary" for a deletion,
// "group-<n>" for one vocabulary card's Save, "name");
// groups is null until Devices & Capabilities is edited (then it is the draft).
function newWorkspace(place) {
  return {
    areaId: place.area_id,
    pending: null,
    error: null,
    saved: null,
    defaults: {},
    environment: {},
    // Whether this Place uses Room Postures, as chosen and not saved yet (DL-236).
    postures: undefined,
    // A Merged Place whose Areas differ: the posture they will share, once chosen (DL-238).
    postureChoice: undefined,
    groups: null,
    name: undefined,
    showAll: {},
  };
}

// Home Assistant's Area update reports a rejected source as invalid_info.
function describeEnvironmentError(error) {
  const code = error && typeof error === "object" ? error.code : error;
  return code === "invalid_info" || code === "environment_ineligible" || code === "environment_native"
    ? "environment_invalid"
    : describeWriteError(error);
}

function dataKeyFor(route) {
  if (!route.valid) {
    return null;
  }
  if (route.destination === "places") {
    return route.subjectId === null ? "places" : `place:${route.subjectId}`;
  }
  if (route.destination === "people") {
    // Guest is a household setting with nothing to read yet (DL-227): no request at all.
    if (route.subjectId === GUEST_ID) {
      return "guest";
    }
    return route.subjectId === null ? "people" : `person:${route.subjectId}`;
  }
  if (route.destination === "assets") {
    return assetsKey(route.subjectId);
  }
  if (route.destination === "entire-home") {
    // Setup is an administrator's, read whole; Overview is read for whoever is looking.
    const tab = currentPerspective(route)?.key;
    return route.perspective && resolvePerspective(route.destination, route.perspective) === null ? null : tab === "setup" ? "settings" : "home";
  }
  return null;
}

// mdiMenu, used only when Home Assistant's own ha-menu-button is not available.
const MENU_PATH = "M3,6H21V8H3V6M3,11H21V13H3V11M3,16H21V18H3V16Z";

// Native registry changes that a Places view shows: an Area's name, icon, picture or
// Floor, edited in the Create/Update Area modal (DL-173) or in Home Assistant itself. Both events are on Core's
// subscription allowlist, so any panel user may follow them; they carry no data.
const REGISTRY_EVENTS = Object.freeze(["area_registry_updated", "floor_registry_updated"]);
const REFRESH_DELAY_MS = 250;

function navigate(path) {
  // Home Assistant's navigation convention: push the URL, then announce the change.
  history.pushState(null, "", path);
  window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
}

// Today where the browser is, as a day without a time.
const isoDay = (now) => [now.getFullYear(), now.getMonth() + 1, now.getDate()].map((part) => String(part).padStart(2, "0")).join("-");

// Where the words are for taking away one record of an Asset.
const DROPPED = {
  value: STRINGS.assets.worth.confirmDrop,
  duty: STRINGS.assets.duties.confirmDrop,
  visit: STRINGS.assets.duties.confirmDropVisit,
  document: STRINGS.assets.documents.confirmDrop,
  custody: STRINGS.assets.custody.confirmDrop,
  advice: STRINGS.assets.advice.confirmDrop,
};

class HtbwPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._narrow = false;
    this._route = null;
    this._routeKey = null;
    this._state = INITIAL;
    this._rendered = false;
    this._entityIconsReady = null;
    // Data for the current view, and the forms on it. Nothing is kept between views.
    this._data = { key: null, state: INITIAL };
    this._form = null;
    this._merge = null;
    this._notice = null;
    this._unsubscribe = [];
    this._refreshTimer = null;
    // Where the open Person probably is, while their page is open (DL-280).
    this._presence = null;
    // The rendered view, and the Area modal beside it (never redrawn with the view).
    this._app = undefined;
    this._areaDialog = null;
    this._areaOpener = null;
    this._personDialog = null;
    this._voiceDialog = null;
    this._voiceTestDialog = null;
    this._personOpener = null;
    // The Person's own Voice Identity choice in progress, or its error (WP-21).
    this._voice = null;
    // The Device Trackers card: what isn't saved yet, or how saving ended (DL-271, DL-287).
    this._tracker = null;
    // A Person's or Guest's music choices (DL-301, DL-303), loaded beside the Concierge settings.
    this._playlist = null;
    // The learning choice on the Voice Identity card, until saved (DL-297).
    this._learning = null;
    // A PIN being typed or saved: held only while its Person's page is open (DL-287).
    this._pin = null;
    // Adding BehavesWell Core to Assist, or how it ended (DL-286).
    this._assist = null;
    // An Asset being added or changed, until saved (DL-322): { key, draft, pending, error, saved }.
    this._assetList = ASSET_LIST;
    this._asset = null;
    // What the home's AI suggests about an Asset (DL-324): { key, pending, error, found }.
    this._research = null;
    // The care profile it proposes (DL-332): { key, pending, error, lines, open, objection, none }.
    this._proposal = null;
    this._ideas = null;
    // A new Home Assistant label being made: { target, name, pending, error }.
    this._making = null;
    // A Care and responsibility change in progress, or its error (WP-21, DL-231).
    this._care = null;
    this._concierge = null;
    this._reset = null;
    this._connections = null;
    // How sure to be who asks, for what is set up on this page, and what is being chosen (DL-259).
    this._trust = null;
    this._levels = null;
    // What is set up on this page, for its Overview, and its calendars' events (DL-273).
    this._overview = null;
    // Framework sections collapsed on Place and Person pages (DL-239), by page kind and
    // layer. Held only while the panel is open: nothing is stored.
    this._collapsed = new Set();
    this._settingsFilter = null;
    this._settingsListOpen = null;
    // Entire Home > Setup input and its save state (DL-235).
    this._settings = null;
    // A Room Posture change in progress on the Overview, or its outcome (DL-236).
    this._postureChange = null;
    this._volumeChange = null;
    this._lightChange = null;
    this._following = null;
    this._confirm = domConfirm(this.shadowRoot);
    this._details = domDetails(this.shadowRoot);
    // Unsaved Changes Protection (CAP-115, DL-223): one shared guard for every
    // explicit-save surface of the panel. Each surface gives only its own save and discard.
    this._guard = new UnsavedChangesGuard({
      dialog: domDialog(this.shadowRoot),
      activeElement: () => this.shadowRoot.activeElement ?? null,
    });
    this._failureFocus = null;
    this._setupSource = {
      isDirty: () => workspaceDirty(this._formPlace(), this._form),
      save: () => this._saveWorkspace(),
      discard: () => this._discardWorkspace(),
      afterFailure: () => this._focusFailure(),
    };
    this._mergeSource = {
      isDirty: () => mergeDirty(this._merge),
      save: () => (this._merge?.mode === "merge" ? this._submitMerge(null) : this._submitUnmerge()),
      discard: () => {
        this._merge = null;
        this._render();
      },
      afterFailure: () => this._focus('.merge-form [role="alert"]') ?? this._focus(".merge-form h2"),
    };
    // Care and responsibility choices on a Person's Setup page (DL-233 to DL-235). Saving
    // when leaving takes the same path as the card's Save, asking first before removing a
    // caretaker (DL-235 clause 18).
    this._careSource = {
      isDirty: () => this._careDirty().length > 0,
      save: () => this._saveCareConfirmed(),
      discard: () => this._discardCareDraft(),
      afterFailure: () => this._focus("[data-care-error]") ?? this._focus("#person-care-title"),
    };
    // The Persona and a Minor's instructions, on a Person's or Guest's Setup page (DL-243).
    this._conciergeSource = {
      isDirty: () => this._conciergeDirty(),
      save: () => this._saveConcierge(),
      discard: () => this._discardConcierge(),
      afterFailure: () => this._focus("[data-concierge-error]") ?? this._focus("#concierge-title"),
    };
    // Device Trackers, on a Person's Setup page (DL-271, DL-287).
    this._trackerSource = {
      isDirty: () => this._trackerChanges().length > 0,
      save: () => this._saveTrackers(),
      discard: () => this._discardTrackers(),
      afterFailure: () => this._focus("[data-tracker-error]") ?? this._focus("#tracker-evidence-title"),
    };
    // Learning from everyday requests, on a Person's Voice Identity card (DL-297).
    this._learningSource = {
      isDirty: () => this._learningIsDirty(),
      save: () => this._saveLearning(),
      discard: () => this._discardLearning(),
      afterFailure: () => this._focus("[data-learning-error]") ?? this._focus("#voice-learning-title"),
    };
    // My Music, on a Person's Setup page, and Music on Guest's (DL-301, DL-303).
    this._playlistSource = {
      isDirty: () => this._playlist?.key === this._data.key && playlistDirty(this._playlist),
      save: () => this._savePlaylist(),
      discard: () => this._discardPlaylist(),
      afterFailure: () => this._focus("[data-playlist-error]") ?? this._focus("#my-playlist-title"),
    };
    // Operational Trust, on a Place's, a Person's or Guest's Setup tab or Settings (DL-259).
    this._levelsSource = {
      isDirty: () => this._levelsAreDirty(),
      save: () => this._saveLevels(),
      discard: () => this._discardLevels(),
      afterFailure: () => this._focus("[data-security-levels-error]") ?? this._focus("#security-levels-title"),
    };
    this._assetSource = {
      isDirty: () => this._assetIsDirty(),
      save: () => (this._data.key === "assets" ? this._createAsset({ open: false }) : this._saveAssetCards()),
      discard: () => {
        this._asset = null;
        this._render();
      },
      afterFailure: () => this._focus("[data-asset-error]") ?? this._focus("#main-heading"),
    };
    this._guard.register(this._assetSource);
    this._guard.register(this._levelsSource);
    this._guard.register(this._conciergeSource);
    this._guard.register(this._playlistSource);
    this._guard.register(this._trackerSource);
    this._guard.register(this._learningSource);
    this._guard.register(this._setupSource);
    this._guard.register(this._mergeSource);
    this._guard.register(this._careSource);
    // Entire Home > Setup (DL-235, DL-236): each card is its own source with its own save path,
    // asking first before removing a role or a posture, so leaving with several cards
    // changed saves or discards each of them, and never one through another.
    this._settingsSources = Object.fromEntries(
      SETTINGS_CARDS.map((card) => [
        card,
        {
          isDirty: () => this._settingsCardDirty(card),
          save: () => this._saveSettingsCard(card),
          discard: () => {
            this._setSettingsDraft(card, emptyCardDraft(card));
            this._render();
          },
          afterFailure: () => this._focus(`[data-settings-error="${card}"]`) ?? this._focus(`[data-action="settings-save"][data-card="${card}"]`),
        },
      ]),
    );
    for (const source of Object.values(this._settingsSources)) {
      this._guard.register(source);
    }
    this.shadowRoot.addEventListener("click", (event) => this._onClick(event));
    this.shadowRoot.addEventListener("keydown", (event) => this._onKeydown(event));
    this.shadowRoot.addEventListener("submit", (event) => this._onSubmit(event));
    this.shadowRoot.addEventListener("change", (event) => this._onChange(event));
    this.shadowRoot.addEventListener("input", (event) => this._onInput(event));
    this.shadowRoot.addEventListener("focusin", (event) => this._onFocusIn(event));
    this.shadowRoot.addEventListener("focusout", (event) => this._onFocusOut(event));
    // Keep focus in the search field while an option is pressed (mouse and touch).
    this.shadowRoot.addEventListener("pointerdown", (event) => {
      if (event.target instanceof Element && event.target.closest("[data-combo-option]")) {
        event.preventDefault();
      }
    });
  }

  set hass(hass) {
    const first = this._hass === null;
    this._hass = hass;
    this._syncMenuButton();
    this._syncEntityIcons();
    this._syncLive();
    if (first) {
      this._appInfoLoaded = this._load();
      this._syncData();
      this._subscribeRegistries();
    }
  }

  get hass() {
    return this._hass;
  }

  set narrow(narrow) {
    const value = Boolean(narrow);
    if (value !== this._narrow) {
      this._narrow = value;
      this._render();
    }
  }

  get narrow() {
    return this._narrow;
  }

  set route(route) {
    const key = route ? route.path : "";
    // A move that would leave unsaved input is held while the household chooses (DL-223);
    // the current route stays until then.
    if (key !== this._routeKey && this._holdRoute(route)) {
      return;
    }
    this._route = route;
    if (key !== this._routeKey) {
      const changed = this._routeKey !== null;
      this._routeKey = key;
      this._syncData({ render: false });
      this._render({ focusMain: changed });
    }
  }

  get route() {
    return this._route;
  }

  set panel(panel) {
    this._panel = panel;
  }

  get panel() {
    return this._panel;
  }

  connectedCallback() {
    // Shown again (for example after another Home Assistant page): read the current view
    // again, keeping any unsaved Room Setup input, and follow native registry changes.
    if (this._hass && this._data.state.status === "ready") {
      this._loadData();
    }
    this._subscribeRegistries();
    this._syncPresence();
    if (typeof document !== "undefined") {
      watchNativeRenderer();
      watchEntityIconRenderer();
      this._entityIconsReady ??= whenEntityIconRenderer(() => this._syncEntityIcons());
    }
    this._render();
    this._guard.sync();
  }

  disconnectedCallback() {
    for (const unsubscribe of this._unsubscribe) {
      Promise.resolve(unsubscribe)
        .then((stop) => (typeof stop === "function" ? stop() : undefined))
        .catch(() => {});
    }
    this._unsubscribe = [];
    clearTimeout(this._refreshTimer);
    this._stopPresence();
    this._dropPicture();
    this._guard.detach();
  }

  // Native Area and Floor changes refresh the Places list or the selected Place, so a
  // name, icon, picture or Floor edited in Home Assistant shows without a reload. The
  // native Area identifier is the key throughout; nothing is copied.
  _subscribeRegistries() {
    const connection = this._hass?.connection;
    if (this._unsubscribe.length || typeof connection?.subscribeEvents !== "function") {
      return;
    }
    this._unsubscribe = REGISTRY_EVENTS.map((type) =>
      connection.subscribeEvents(() => this._registryChanged(), type).catch(() => null),
    );
  }

  // Follows the open Person's probable room, who is probably in the open Place and what plays there,
  // or what plays in the home (DL-317), and stops as soon as another page is opened.
  _syncPresence() {
    const key = this._data.key;
    if (this._presence?.key === key) {
      return;
    }
    this._stopPresence();
    const [, kind, id] = key === "home" ? [key, "home", key] : (/^(person|place):(.+)$/.exec(key ?? "") ?? []);
    if (!kind || typeof this._hass?.connection?.subscribeMessage !== "function") {
      return;
    }
    const presence = { key, view: null, stop: null };
    this._presence = presence;
    const follow = { person: followRoomPresence, place: followPlacePresence, home: followHomePlaying }[kind];
    presence.stop = follow(this._hass, id, (view) => {
      if (this._presence !== presence) {
        return;
      }
      presence.view = view;
      if (view.follow && this._following?.done) {
        this._following = null;
      }
      this._followVolumes(view);
      this._followLights(view);
      if (this._currentRoute().perspective !== "setup") {
        this._renderKeepingFocus();
      }
    }).catch(() => null);
  }

  // A volume learned while the page is open (DL-300). One being changed here is left alone.
  _followVolumes(view) {
    const place = this._data.state.data;
    const typing = this.shadowRoot?.activeElement?.id?.startsWith("volume-");
    if (view.volumes === undefined || !place || !("volumes" in place) || typing || this._volumeChange?.pending) {
      return;
    }
    this._data = { ...this._data, state: { ...this._data.state, data: { ...place, volumes: view.volumes } } };
  }

  // As the volumes: a light's level learned while the page is open (DL-305).
  _followLights(view) {
    const place = this._data.state.data;
    const typing = this.shadowRoot?.activeElement?.id?.startsWith("light-");
    if (view.lights === undefined || !place || !("lights" in place) || typing || this._lightChange?.pending) {
      return;
    }
    this._data = { ...this._data, state: { ...this._data.state, data: { ...place, lights: view.lights } } };
  }

  _stopPresence() {
    this._presence?.stop?.then((stop) => stop?.()).catch(() => {});
    this._presence = null;
  }

  _registryChanged() {
    clearTimeout(this._refreshTimer);
    this._refreshTimer = setTimeout(() => {
      if (this._data.key !== null && this._data.state.status !== "loading") {
        this._loadData();
      }
    }, REFRESH_DELAY_MS);
  }

  _load() {
    return loadAppInfo(this._hass, (event) => this._update(event));
  }

  _update(event) {
    this._state = transition(this._state, event);
    this._render();
  }

  _currentRoute() {
    return parseRoute(this._route ? this._route.path : "");
  }

  // Starts loading when the route needs data it does not have. A different view
  // discards the previous view's data and forms, never the stored records.
  _syncData({ render = true } = {}) {
    const key = dataKeyFor(this._currentRoute());
    if (key !== this._data.key) {
      if (key !== "settings") {
        this._settings = null;
        this._settingsListOpen = null;
      }
      const keepForm = this._form && key === `place:${this._form.areaId}`;
      this._data = { key, state: INITIAL };
      this._concierge = null;
      this._playlist = null;
      this._connections = null;
      this._trust = null;
      this._levels = null;
      this._overview = null;
      this._tracker = null;
      this._learning = null;
      this._pin = null;
      this._assist = null;
      this._asset = null;
      this._research = null;
      this._proposal = null;
    this._ideas = null;
      this._making = null;
      this._reset = null;
      this._form = keepForm ? this._form : null;
      this._merge = null;
      // A notice meant for the view being opened (a Person just added) is kept.
      this._notice = this._notice?.key === key ? this._notice : null;
    } else if (this._data.state.status !== "idle") {
      return; // Already loading or loaded for this view.
    }
    this._syncPresence();
    // The route can arrive before hass: load as soon as both are present.
    if (key !== null && this._hass) {
      this._loadData();
    } else if (render) {
      this._render();
    }
  }

  _loadData() {
    const key = this._data.key;
    if (key === null || !this._hass) {
      return Promise.resolve();
    }
    const request =
      key === "places"
        ? () => listPlaces(this._hass)
        : key === "people"
          ? () => listPeople(this._hass)
          : key === "assets"
            ? () => listAssets(this._hass)
          : key.startsWith("asset:")
            ? () => getAsset(this._hass, key.slice("asset:".length))
          : key === "guest"
            ? () => Promise.resolve({ guest: true })
            : key === "home"
            ? () => Promise.resolve({ home: true })
          : key === "settings"
            ? // Only an administrator's panel reads Settings, so wait to know who is viewing.
              () => Promise.resolve(this._appInfoLoaded).then(() => (this._isAdmin() ? getSettings(this._hass) : { available: false }))
          : key.startsWith("person:")
            ? () => getPerson(this._hass, key.slice("person:".length))
            : () => getPlace(this._hass, key.slice("place:".length));
    this._loadConcierge();
    this._loadPlaylist();
    const connections = this._loadConnections();
    this._loadTrust();
    const loaded = loadWith(request, (event) => {
      if (this._data.key !== key) {
        return; // The user has moved on; this result belongs to another view.
      }
      this._data = { key, state: transition(this._data.state, event) };
      this._assetOverview();
      this._render();
    });
    // A Person's own vocabulary is on the page too: a save waits until both are read again.
    return Promise.all([loaded, connections]);
  }

  // --- Room Setup (#226) ------------------------------------------------------------------
  //
  // Room Setup is a workspace, not a form that closes: each card saves only its own part,
  // and the household stays here, on the same Place, after every save. The other cards'
  // unsaved input is kept. Saving a Room reloads the integration entry; the panel and this
  // workspace stay (the panel is never withdrawn by a reload), and the Place is read again
  // while its last loaded data stays on screen.

  _isAdmin() {
    return Boolean(this._state.data && this._state.data.is_admin);
  }

  // What the vocabulary editor on this page edits: the Place, or on Settings the Home, or on a
  // Person's page what is theirs. All use the same editor and save the same way (DL-247).
  _formPlace() {
    const data = this._data.state.data;
    const key = this._data.key;
    if (key && key.startsWith("person:")) {
      const own = this._connections && this._connections.key === key ? this._connections.view : null;
      return data ? personPlace(own, data.person_id, data.name) : null;
    }
    return this._data.key === "settings" ? homePlace(data) : data;
  }

  _ensureWorkspace() {
    const state = this._data.state;
    if (this._data.key && this._data.key.startsWith("person:")) {
      const own = this._form ? null : this._formPlace();
      if (own) {
        this._form = newWorkspace(own);
      }
      return;
    }
    if (this._data.key === "settings") {
      const home = state.status === "ready" && this._isAdmin() ? homePlace(state.data) : null;
      if (home && !this._form) {
        this._form = newWorkspace(home);
      }
      return;
    }
    const place = state.data;
    if (this._form || !place || state.status !== "ready" || this._data.key !== `place:${place.area_id}`) {
      return;
    }
    if (placeEditable(place, this._isAdmin())) {
      this._form = newWorkspace(place);
    }
  }

  // Text fields update the draft on change; read them once more so a value typed just
  // before pressing Enter is never lost.
  _syncTextFields(form) {
    if (!this._form) {
      return;
    }
    let groups = this._form.groups;
    const groupInputs = form.querySelectorAll("input[data-group-name]");
    if (groupInputs.length) {
      groups = groups ?? startGroups(this._formPlace());
      for (const input of groupInputs) {
        groups = setGroupName(groups, input.dataset.groupName, input.value);
      }
      for (const input of form.querySelectorAll("input[data-group-also]")) {
        groups = setGroupAlso(groups, input.dataset.groupAlso, input.value);
      }
    }
    const merged = form.querySelector("input[data-merged-name]");
    this._form = { ...this._form, groups, ...(merged ? { name: merged.value } : {}) };
  }

  // Runs one card's save: shows it pending, writes, reads the Place again, then reports.
  // On failure the card's unsaved input is kept and nothing else changes.
  async _saveCard(card, write, { onSaved = () => ({}), describe = describeWriteError } = {}) {
    // Resolves true only after Home Assistant has confirmed the write (Save and leave
    // continues only then); false when nothing was written or the write failed.
    const key = this._data.key;
    if (!this._form || this._form.pending) {
      return false;
    }
    this._form = { ...this._form, pending: card, error: null, saved: null };
    this._render();
    try {
      await write(this._formPlace());
    } catch (error) {
      if (this._data.key === key && this._form) {
        this._form = { ...this._form, pending: null, error: { card, code: describe(error) } };
        this._failureFocus = `#${card}-feedback`;
        this._render();
        this._focus(`#${card}-feedback`);
      }
      return false;
    }
    if (this._data.key !== key) {
      return true; // Saved; the user has moved on.
    }
    await this._loadData();
    if (this._data.key !== key || !this._form) {
      return true;
    }
    this._form = { ...this._form, ...onSaved(this._form), pending: null, saved: card };
    this._render();
    this._focus(`#${card}-feedback`);
    return true;
  }

  // Save and leave for Room Setup (DL-223 clause 4): each card with unsaved input is saved
  // through its own governed save, one at a time; the first failure (or an invalid card)
  // stops, keeps every input and is shown on its card. True only when nothing is left unsaved.
  async _saveWorkspace() {
    this._failureFocus = null;
    this._syncTextFields(this.shadowRoot);
    const steps = [
      () => (Object.keys(this._form?.defaults ?? {}).length ? this._saveInteraction() : true),
      () => (Object.keys(this._form?.environment ?? {}).length ? this._saveEnvironment() : true),
      () => (postureChanged(this._formPlace(), this._form) ? this._savePostures() : true),
      () => (mergedNameDirty(this._formPlace(), this._form) ? this._submitMergedName(null) : true),
    ];
    for (const step of steps) {
      if (!this._form || !(await step())) {
        return false;
      }
    }
    for (let round = 0; round < 64 && this._form; round += 1) {
      const place = this._formPlace();
      const groups = this._form.groups ?? [];
      const index = groups.findIndex((group) => groupDirty(place, group));
      if (index < 0) {
        break;
      }
      if (!groupSaveReady(place, groups, index)) {
        this._failureFocus = `input[data-group-name="${index}"]`;
        return false;
      }
      if (!(await this._saveGroup(index))) {
        return false;
      }
    }
    return !workspaceDirty(this._formPlace(), this._form);
  }

  // Discard changes: drop the uncommitted Room Setup input; the next view starts again
  // from what Home Assistant holds. Nothing stored is touched.
  _discardWorkspace() {
    this._form = null;
    this._render();
  }

  _focusFailure() {
    const selector = this._failureFocus;
    this._failureFocus = null;
    if (selector) {
      this._focus(selector);
    }
  }

  _saveInteraction() {
    const place = this._data.state.data;
    if (!place || !this._form) {
      return Promise.resolve(false);
    }
    const { selections, defaults } = interactionChanges(place, this._form.defaults ?? {});
    if (!Object.keys(defaults).length) {
      return Promise.resolve(false);
    }
    return this._saveCard(
      "interaction",
      (p) =>
        p.kind === "merged"
          ? saveMergedPlace(this._hass, { mergedId: p.area_id, selections, defaults })
          : saveRoom(this._hass, { exists: Boolean(p.room), areaId: p.area_id, selections, defaults }),
      { onSaved: () => ({ defaults: {} }) },
    );
  }

  _saveEnvironment() {
    const place = this._data.state.data;
    if (!place || !this._form) {
      return Promise.resolve(false);
    }
    const choices = this._form.environment ?? {};
    const changes = environmentChanges(place, choices);
    const authority = authorityChanges(place, choices);
    if (!Object.keys(changes).length && !Object.keys(authority).length) {
      return Promise.resolve(false);
    }
    // The Primary Authority record first (Core), then any native Area setting (DL-157).
    const write = async (p) => {
      if (Object.keys(authority).length) {
        await updateEnvironmentAuthority(this._hass, p.area_id, authority);
      }
      if (Object.keys(changes).length) {
        await updateAreaEnvironment(this._hass, p.area_id, changes);
      }
    };
    return this._saveCard("environment", write, {
      onSaved: () => ({ environment: {} }),
      describe: describeEnvironmentError,
    });
  }

  // The Room Postures card's own Save (DL-236): only whether this Place uses them.
  _savePostures() {
    const place = this._data.state.data;
    if (!place || !this._form || !postureChanged(place, this._form)) {
      return Promise.resolve(false);
    }
    const enabled = this._form.postures;
    // A Merged Place whose Areas differ shares the posture the household chose (DL-238).
    const choice = postureChoiceNeeded(place, this._form) ? this._form.postureChoice || null : null;
    return this._saveCard("postures", (p) => setPostureParticipation(this._hass, p.area_id, enabled, choice), {
      onSaved: () => ({ postures: undefined, postureChoice: undefined }),
    });
  }

  // Overview: change the current Room Posture at once (DL-236). The backend decides from the
  // signed-in Person's role; the Place's posture comes back and replaces what is shown.
  async _changePosture(postureId) {
    const place = this._data.state.data;
    if (!place || !postureId || (this._postureChange && this._postureChange.pending)) {
      return;
    }
    const key = this._data.key;
    this._postureChange = { key, pending: true, error: null, done: false };
    this._render();
    try {
      const posture = await setPlacePosture(this._hass, place.area_id, postureId);
      if (this._data.key !== key) {
        return;
      }
      this._data = { key, state: { ...this._data.state, data: { ...this._data.state.data, posture } } };
      this._postureChange = { key, pending: false, error: null, done: true };
    } catch (err) {
      if (this._data.key !== key) {
        return;
      }
      this._postureChange = { key, pending: false, error: (err && err.code) || "unknown", done: false };
      // Read the Place again, so what is shown is what is in effect.
      await this._loadData();
    }
    this._render();
    this._focus(this._postureChange && this._postureChange.error ? "#posture-feedback" : "#posture-select");
  }

  // One of the speaker's volumes (DL-300): saved at once, as Room Posture is. What isn't a whole
  // number from 0 to 100 is never sent, and what is shown goes back to what is in effect.
  async _changeVolume(volume, text, speaker = null) {
    const place = this._data.state.data;
    if (!place?.volumes || this._volumeChange?.pending) {
      return;
    }
    const key = this._data.key;
    const value = /^\d{1,3}$/.test(text.trim()) ? Number(text) : null;
    const at = speaker ? (place.volumes.speakers ?? []).findIndex((s) => s.id === speaker) : -1;
    const now = speaker ? place.volumes.speakers?.[at]?.resume : place.volumes[volume];
    if (value === now && value !== null) {
      return;
    }
    if (value === null || value > 100) {
      this._volumeChange = { key, volume, speaker, pending: false, error: "invalid_volume", done: false };
      this._render();
      this._focus("#volume-feedback");
      return;
    }
    this._volumeChange = { key, volume, speaker, pending: true, error: null, done: false };
    this._render();
    try {
      const volumes = await setPlaceVolume(this._hass, place.area_id, volume, value, speaker);
      if (this._data.key !== key) {
        return;
      }
      this._data = { key, state: { ...this._data.state, data: { ...this._data.state.data, volumes } } };
      this._volumeChange = { key, volume, speaker, pending: false, error: null, done: Boolean(volumes?.available) };
    } catch (err) {
      if (this._data.key !== key) {
        return;
      }
      this._volumeChange = { key, volume, speaker, pending: false, error: (err && err.code) || "unknown", done: false };
      await this._loadData();
    }
    this._render();
    this._focus(this._volumeChange?.error ? "#volume-feedback" : speaker ? `#volume-${volume}-${at}` : `#volume-${volume}`);
  }

  // What one light comes back to (DL-305): saved at once, as a volume is. ``change`` is a level
  // as typed, or a color.
  async _changeLight(light, change) {
    const place = this._data.state.data;
    if (!place?.lights || this._lightChange?.pending) {
      return;
    }
    const key = this._data.key;
    const field = "level" in change ? "level" : "color";
    const sent = field === "color" ? { hs: hsOf(change.color) } : { level: /^\d{1,3}$/.test(change.level.trim()) ? Number(change.level) : null };
    const before = place.lights.lights.find((l) => l.id === light);
    if (field === "level" && sent.level !== null && sent.level === before?.level) {
      return;
    }
    if (field === "level" && (sent.level === null || sent.level < 1 || sent.level > 100)) {
      this._lightChange = { key, light, pending: false, error: "invalid_level", done: false };
      this._render();
      this._focus("#light-feedback");
      return;
    }
    this._lightChange = { key, light, pending: true, error: null, done: false };
    this._render();
    try {
      const lights = await setPlaceLight(this._hass, place.area_id, light, sent);
      if (this._data.key !== key) {
        return;
      }
      this._data = { key, state: { ...this._data.state, data: { ...this._data.state.data, lights } } };
      this._lightChange = { key, light, pending: false, error: null, done: Boolean(lights?.available) };
    } catch (err) {
      if (this._data.key !== key) {
        return;
      }
      this._lightChange = { key, light, pending: false, error: (err && err.code) || "unknown", done: false };
      await this._loadData();
    }
    this._render();
    this._focus(this._lightChange?.error ? "#light-feedback" : `[id="light-${light}-${field}"]`);
  }

  // One vocabulary card's Save (DL-172): writes the saved vocabulary with only this
  // card's change, through the same administrator-only command as before. Save is enabled
  // only for a valid unsaved change; it is checked again here. Success comes only after
  // Home Assistant has stored it; a failure keeps the card's edits and says why.
  _saveGroup(index, form) {
    const place = this._formPlace();
    if (!this._form || !place || this._form.pending) {
      return Promise.resolve(false);
    }
    if (form) {
      this._syncTextFields(form);
    }
    const groups = this._form.groups ?? startGroups(place);
    const group = groups[Number(index)];
    if (!group || !groupSaveReady(place, groups, index)) {
      return Promise.resolve(false);
    }
    const card = `group-${Number(index)}`;
    const vocabulary = vocabularyWith(place, group);
    this._form = { ...this._form, groups };
    return this._saveCard(
      card,
      (p) => this._writeVocabulary(p, vocabulary),
      { onSaved: (current) => ({ groups: afterGroupSaved(this._formPlace(), current.groups ?? groups, index), removed: null }) },
    );
  }

  // The whole vocabulary of a Room, a Merged Place, the Home or a Person, through its own command.
  _writeVocabulary(place, groups) {
    if (place.kind === "home") {
      return saveHomeResources(this._hass, { changes: { vocabulary: resourcesPayload(groups) } });
    }
    if (place.kind === "person") {
      return saveConnections(this._hass, place.person_id, resourcesPayload(groups));
    }
    const vocabulary = vocabularyPayload(groups, place.capability_kinds ?? {});
    const selections = storedSelections(place);
    return place.kind === "merged"
      ? saveMergedPlace(this._hass, { mergedId: place.area_id, selections, vocabulary })
      : saveRoom(this._hass, { exists: Boolean(place.room), areaId: place.area_id, selections, vocabulary });
  }

  // While typing the Merged Place name, Rename follows it (DL-223 clause 7): blue while
  // the name differs from the saved name, its clean outline when it matches again. The
  // page is not redrawn, so focus and the caret stay where they are.
  _syncMergedName(input) {
    if (!this._form || this._form.pending) {
      return;
    }
    this._form = { ...this._form, name: input.value, saved: null };
    const button = this.shadowRoot.querySelector("[data-rename]");
    if (button) {
      button.className = saveActionClass(mergedNameState(this._data.state.data, this._form));
    }
    this._guard.sync();
  }

  // While typing a name, only this card's Save button follows it; the page is not
  // redrawn, so focus and the caret stay where they are.
  _syncGroupSave(input) {
    const place = this._formPlace();
    if (!this._form || !place) {
      return;
    }
    const also = input.dataset.groupAlso !== undefined;
    const index = also ? input.dataset.groupAlso : input.dataset.groupName;
    const groups = (also ? setGroupAlso : setGroupName)(this._form.groups ?? startGroups(place), index, input.value);
    // The draft follows the typing, so leaving at once still knows about it (DL-223).
    this._form = { ...this._form, groups };
    this._guard.sync();
    const button = this.shadowRoot.querySelector(`[data-save-group="${CSS.escape(index)}"]`);
    if (button) {
      button.disabled = Boolean(this._form.pending) || !groupSaveReady(place, groups, index);
    }
  }

  // Remove Vocabulary (DL-171 G, H): a saved group is removed from Home Assistant's
  // stored configuration at once, through the same administrator-only write as any save,
  // and the derived summaries follow. Only a confirmed write removes it from the card; a
  // refusal leaves it in place with the reason. A draft group never saved is just dropped.
  _removeGroup(index) {
    const place = this._formPlace();
    if (!this._form || !place || this._form.pending) {
      return;
    }
    const draft = this._form.groups ?? startGroups(place);
    const group = draft[Number(index)];
    if (!group) {
      return;
    }
    const without = (groups) => removeGroup(groups, index);
    // Show all state is per selector; group positions shift, so it starts afresh.
    const showAll = Object.fromEntries(Object.entries(this._form.showAll ?? {}).filter(([k]) => !k.startsWith("group:")));
    if (!group.saved) {
      this._editForm((form) => ({ groups: without(form.groups), showAll }));
      this._focus(`[data-action="add-group"]`);
      return;
    }
    const name = (place.vocabulary ?? []).find((g) => savedKey(g) === group.saved)?.name ?? group.name;
    const vocabulary = vocabularyWithout(place, group.saved);
    this._form = { ...this._form, groups: draft };
    this._saveCard(
      "vocabulary",
      (p) => this._writeVocabulary(p, vocabulary),
      { onSaved: (form) => ({ groups: without(form.groups ?? draft), showAll, removed: name }) },
    );
  }

  _submitMergedName(form) {
    const place = this._data.state.data;
    if (!this._form || !place || place.kind !== "merged" || this._form.pending) {
      return Promise.resolve(false);
    }
    if (form) {
      this._syncTextFields(form);
    }
    const name = String(this._form.name ?? place.name).trim();
    const selections = storedSelections(place);
    return this._saveCard("name", (p) => saveMergedPlace(this._hass, { mergedId: p.area_id, name, selections }), {
      onSaved: () => ({ name: undefined }),
    });
  }

  async _submitMerge(form) {
    const merge = this._merge;
    if (!merge || merge.mode !== "merge" || merge.pending) {
      return false;
    }
    const name = form?.querySelector("input[data-merge-name]")?.value ?? merge.name;
    const problem = mergeProblem(merge.selected, name);
    if (problem) {
      this._merge = { ...merge, name, error: problem };
      this._render();
      return false;
    }
    const key = this._data.key;
    this._merge = { ...merge, name, pending: true, error: null };
    this._render();
    try {
      await createMergedPlace(this._hass, { areaIds: merge.selected, name: name.trim() });
      if (this._data.key !== key) {
        return true;
      }
      this._merge = null;
      this._notice = { kind: "merged", name: name.trim() };
      await this._loadData();
      return true;
    } catch (error) {
      if (this._data.key === key && this._merge) {
        this._merge = { ...this._merge, pending: false, error: describeWriteError(error) };
        this._render();
      }
      return false;
    }
  }

  async _loadUnmergePlan(mergedId) {
    const key = this._data.key;
    this._merge = { ...this._merge, selected: mergedId, plan: transition(INITIAL, { type: "load" }), destinations: {}, error: null };
    this._render();
    let plan;
    try {
      plan = transition(this._merge.plan, { type: "loaded", data: await getUnmergePlan(this._hass, mergedId) });
    } catch (error) {
      plan = transition(this._merge.plan, { type: "failed", error });
    }
    if (this._data.key === key && this._merge && this._merge.selected === mergedId) {
      this._merge = { ...this._merge, plan };
      this._render();
    }
  }

  async _submitUnmerge() {
    const merge = this._merge;
    if (!merge || merge.mode !== "unmerge" || merge.pending || !merge.plan || merge.plan.status !== "ready") {
      return false;
    }
    if (!unmergeReady(merge.plan.data, merge.destinations)) {
      this._merge = { ...merge, error: "missing" };
      this._render();
      return false;
    }
    const key = this._data.key;
    this._merge = { ...merge, pending: true, error: null };
    this._render();
    try {
      await unmergePlace(this._hass, { mergedId: merge.selected, destinations: merge.destinations });
      if (this._data.key !== key) {
        return true;
      }
      this._merge = null;
      this._notice = { kind: "unmerged", name: merge.plan.data.name };
      await this._loadData();
      return true;
    } catch (error) {
      if (this._data.key === key && this._merge) {
        this._merge = { ...this._merge, pending: false, error: describeWriteError(error) };
        this._render();
      }
      return false;
    }
  }

  _onSubmit(event) {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) {
      return;
    }
    event.preventDefault();
    if (form.dataset.form === "group") {
      this._saveGroup(form.dataset.group, form);
    } else if (form.dataset.form === "merged-name") {
      this._submitMergedName(form);
    } else if (form.dataset.form === "merge") {
      this._submitMerge(form);
    } else if (form.dataset.form === "unmerge") {
      this._submitUnmerge();
    }
  }

  _render({ focusMain = false } = {}) {
    if (!this.isConnected) {
      return;
    }
    this._ensureWorkspace();
    const route = this._currentRoute();
    const context = {
      data: this._data.state,
      form: this._form,
      merge: this._merge,
      notice: this._notice,
      voice: this._voice,
      tracker: this._tracker,
      learning: this._learning,
      pin: this._pin,
      assist: this._assist,
      asset: this._assetState(),
      picture: this._picture ?? null,
      making: this._making,
      assetList: this._assetList,
      homeAdvice: this._homeAdvice ?? null,
      research: this._research?.key === this._data.key ? this._research : null,
      proposal: this._proposal?.key === this._data.key ? this._proposal : null,
      ideas: this._ideas?.key === this._data.key ? this._ideas : null,
      care: this._care,
      reset: this._reset,
      concierge: this._concierge && this._concierge.key === this._data.key ? this._concierge : null,
      playlist: this._playlist?.key === this._data.key ? this._playlist : null,
      connections: this._connections && this._connections.key === this._data.key ? this._connections : null,
      settings: this._settingsShown(),
      trust: this._trust && this._trust.key === this._data.key ? this._trust : null,
      levels: this._levels,
      overview: this._overview && this._overview.key === this._data.key ? this._overview : null,
      live: { hass: this._hass },
      presence: this._presence?.key === this._data.key ? this._presence.view : null,
      collapsed: this._collapsed,
      postureChange: this._postureChange && this._postureChange.key === this._data.key ? this._postureChange : null,
      following: this._following && this._following.key === this._data.key ? this._following : null,
      lightChange: this._lightChange && this._lightChange.key === this._data.key ? this._lightChange : null,
      volumeChange: this._volumeChange && this._volumeChange.key === this._data.key ? this._volumeChange : null,
      // Setup input kept while the Overview tab is shown (WP-19): the Overview says so.
      dirty: workspaceDirty(this._formPlace(), this._form),
    };
    const markup = renderShell(route, this._state, { narrow: this._narrow, context }).value;
    this._mount();
    if (this._app) {
      this._app.innerHTML = markup;
    } else {
      this.shadowRoot.innerHTML = `<style>${STYLE}</style>${markup}`;
    }
    this._rendered = true;
    this._guard.sync();
    this._syncMenuButton();
    this._syncEntityIcons();
    this._syncLive();
    this._syncPicture();
    releasePreviews(this._assetState()?.draft);
    if (focusMain) {
      const mainHeading = this.shadowRoot.getElementById("main-heading");
      if (mainHeading) {
        mainHeading.focus();
      }
    }
  }

  // Devices & Capabilities resource icons (DL-177): hand each ha-state-icon its entity's
  // current Home Assistant state object, after every redraw and every hass update.
  _syncEntityIcons() {
    if (this._rendered && this.shadowRoot) {
      hydrateEntityIcons(this.shadowRoot, this._hass?.states);
    }
  }

  // The picture on an Asset's Overview (DL-341): read once, and let go when another is shown.
  async _syncPicture() {
    const { key, state } = this._data;
    if (state.status !== "ready" && this._picture?.key === key) {
      return;
    }
    const asset = state.status === "ready" ? this._currentAsset() : null;
    const id = pictureOf(asset)?.id ?? null;
    if (id === (this._picture?.id ?? null)) {
      return;
    }
    this._dropPicture();
    if (id === null) {
      return;
    }
    const held = { key, id, url: null };
    this._picture = held;
    // Without it the page is whole; the document itself says why it can't be opened.
    const url = await documentPicture(this._hass, asset.asset_id, id).catch(() => null);
    if (this._picture !== held) {
      if (url) URL.revokeObjectURL(url);
    } else if (url) {
      this._picture = { ...held, url };
      this._render();
    }
  }

  _dropPicture() {
    if (this._picture?.url) {
      URL.revokeObjectURL(this._picture.url);
    }
    this._picture = null;
  }

  // Each Overview detail, read again from Home Assistant's own states (DL-273).
  _syncLive() {
    if (this._rendered && this._overview && this.shadowRoot) {
      hydrateLive(this.shadowRoot, this._hass, this._overview.events);
    }
  }

  // One Activity & Evidence item in the shared details popup (DL-279). Focus goes back to it.
  _showActivity(index) {
    const view = this._overview?.view;
    const item = view?.activity?.items?.[index];
    if (item) {
      this._details.show(activityDetails(item, view, this._hass ?? {}), () => this._focusQuietly(`[data-action="activity-details"][data-index="${index}"]`));
    }
  }

  // The view renders into its own container, so the Area modal beside it keeps its state
  // across every redraw. (Without a DOM, as in the unit tests, the view is the whole root.)
  _mount() {
    if (this._app !== undefined) {
      return;
    }
    if (typeof document === "undefined" || typeof this.shadowRoot.append !== "function") {
      this._app = null;
      return;
    }
    const style = document.createElement("style");
    style.textContent = STYLE;
    this._app = document.createElement("div");
    this._app.className = "app-root";
    this.shadowRoot.append(style, this._app);
  }

  // --- Create/Update Area (DL-173) --------------------------------------------------------
  //
  // Add Place and the Place header's pencil open one modal inside BehavesWell Core; the
  // household never leaves the current view. The modal writes Home Assistant's own Area
  // registry (administrator only, enforced by Home Assistant); the panel then reads the
  // view again, keeping the selected Place and any unsaved Room Setup input.

  _openAreaDialog(mode, areaId = null) {
    if (!this._isAdmin() || typeof document === "undefined") {
      return;
    }
    defineAreaDialog();
    if (!this._areaDialog) {
      this._areaDialog = document.createElement(AREA_DIALOG_TAG);
      this._areaDialog.addEventListener("htbw-area-saved", (event) => this._areaSaved(event.detail));
      this._areaDialog.addEventListener("htbw-area-dialog-closed", () => this._areaDialogClosed());
      // Closing the modal with unsaved input asks through the same shared dialog, and the
      // browser's warning covers it too (DL-223).
      this._areaDialog.leaveGuard = this._guard;
      this._guard.register(this._areaDialog.leaveSource);
      this.shadowRoot.append(this._areaDialog);
    }
    this._areaOpener = mode === "create" ? '[data-action="add-place"]' : '[data-action="edit-area"]';
    this._areaDialog.open({ hass: this._hass, mode, areaId });
  }

  // Home Assistant has confirmed the write. A new Area appears under its Floor in Places;
  // an edited Area's name, icon, picture and Floor show on the same Place.
  _areaSaved({ mode, name }) {
    if (mode === "create" && this._data.key === "places") {
      this._notice = { kind: "created", name };
    }
    return this._loadData();
  }

  _areaDialogClosed() {
    const opener = this._areaOpener;
    this._areaOpener = null;
    if (opener) {
      setTimeout(() => this._focus(opener), 0);
    }
  }

  // --- The Person dialog (WP-20, DL-227) ----------------------------------------------
  //
  // Add Person and the pencil beside a Person's name open one dialog inside BehavesWell
  // Core, as Places do. It writes only through Home Assistant's own People and user
  // commands with the household's own session, and Home Assistant decides who may use
  // them: an administrator, or a household member changing their own name and picture.
  // The controls follow the same rule, but Home Assistant's refusal is the protection.

  _openPersonDialog(mode, personId = null) {
    const allowed = mode === "self" || this._isAdmin();
    if (!allowed || typeof document === "undefined") {
      return;
    }
    definePersonDialog();
    if (!this._personDialog) {
      this._personDialog = document.createElement(PERSON_DIALOG_TAG);
      this._personDialog.addEventListener("htbw-person-saved", (event) => this._personSaved(event.detail));
      this._personDialog.addEventListener("htbw-person-dialog-closed", () => this._personDialogClosed());
      this._personDialog.leaveGuard = this._guard;
      this._guard.register(this._personDialog.leaveSource);
      this.shadowRoot.append(this._personDialog);
    }
    this._personOpener = mode === "create" ? '[data-action="add-person"]' : '[data-action="edit-person"]';
    this._personDialog.open({ hass: this._hass, mode, personId });
  }

  // Home Assistant has confirmed the Person. A new Person's page opens; an edited Person's
  // page, or the People cards, are read again.
  _personSaved({ mode, personId, complete }) {
    if (mode === "create" && personId) {
      const key = `person:${personId}`;
      this._notice = { kind: complete ? "person-created" : "person-created-no-sign-in", key };
      if (this._data.key !== key) {
        this._personOpener = null;
        navigate(personPath(personId));
        return Promise.resolve();
      }
    } else if (personId && complete) {
      this._notice = { kind: "person-saved", key: `person:${personId}` };
    }
    return this._loadData();
  }

  // --- Voice Enrollment and its consent (WP-21, WP-22, DL-56, DL-263) ---------------------
  //
  // The Person's own steps, or a currently authorized caretaker's (DL-232; the button then
  // names the Person). Delete deletes the voiceprint and revokes the consent, so it asks
  // first, with the safe choice focused. The backend decides who may act, every time, and
  // answers with the Person again, which replaces the page's data.
  _openVoiceEnrollment(personId) {
    const person = this._data.key === `person:${personId}` ? this._data.state.data : null;
    if (!person?.voice_identity?.enrollment?.available || typeof document === "undefined") {
      return;
    }
    defineVoiceEnrollmentDialog();
    if (!this._voiceDialog) {
      this._voiceDialog = document.createElement(VOICE_ENROLLMENT_TAG);
      this._voiceDialog.addEventListener("htbw-voice-enrollment-closed", (event) => this._voiceEnrollmentClosed(event.detail));
      this.shadowRoot.append(this._voiceDialog);
    }
    this._voice = null;
    this._voiceDialog.open({ hass: this._hass, person });
  }

  // The accuracy test (DL-270) changes nothing on the page, so closing it only returns focus.
  _openVoiceTest(personId) {
    const person = this._data.key === `person:${personId}` ? this._data.state.data : null;
    if (!person?.voice_identity?.accuracy?.available || typeof document === "undefined") {
      return;
    }
    defineVoiceAccuracyDialog();
    if (!this._voiceTestDialog) {
      this._voiceTestDialog = document.createElement(VOICE_ACCURACY_TAG);
      this._voiceTestDialog.addEventListener("htbw-voice-accuracy-closed", () => this._focusQuietly('[data-action="voice-test"]'));
      this.shadowRoot.append(this._voiceTestDialog);
    }
    this._voiceTestDialog.open({ hass: this._hass, person });
  }

  _voiceEnrollmentClosed({ personId, person, error }) {
    const key = `person:${personId}`;
    this._voice = error ? { personId, pending: false, error } : null;
    if (person && this._data.key === key) {
      this._data = { key, state: { ...this._data.state, status: "ready", data: person } };
    }
    this._render();
    this._focusQuietly(".consent-actions button:not([disabled])", ".consent-actions button");
  }

  async _voiceAction(kind, personId, decision, forName = null) {
    if (!personId || (this._voice && this._voice.pending)) {
      return;
    }
    const C = STRINGS.people.voiceIdentity.consent;
    const confirmation =
      decision === "withdraw"
        ? forName
          ? C.delegated.confirmWithdraw(forName)
          : this._currentPerson()?.voice_identity?.consent?.caretaker_required
            ? C.confirmWithdrawNeedsCaretaker
            : C.confirmWithdraw
        : null;
    const opener = `[data-action="${kind}"]${decision ? `[data-decision="${decision}"]` : ""}`;
    if (confirmation && !(await this._confirm.ask(confirmation))) {
      this._focus(opener);
      return;
    }
    const request =
      kind === "voice-retry"
        ? () => retryVoiceDeletion(this._hass, personId)
        : () => decideVoiceConsent(this._hass, personId, decision);
    const key = `person:${personId}`;
    this._voice = { personId, pending: true, error: null };
    this._render();
    try {
      const person = await request();
      this._voice = null;
      if (this._data.key === key) {
        this._data = { key, state: { ...this._data.state, status: "ready", data: person } };
      }
    } catch (err) {
      this._voice = { personId, pending: false, error: (err && err.code) || "unknown" };
    }
    this._render();
    this._focusQuietly(opener, ".consent-actions button");
  }

  // Care and responsibility (WP-21, DL-231 to DL-234): Role, Minor and Caretaker, with each
  // caretaker's permissions, are one workflow with one Save. Every choice is held as unsaved
  // input (Unsaved Changes Protection, DL-223) until saved; removing a caretaker asks first,
  // with the safe choice focused. Only an administrator sends these; the backend enforces
  // that and every eligibility rule again. Each answer is the Person, which replaces the page.
  _careDraft(personId) {
    const care = this._care && this._care.personId === personId ? this._care : null;
    return care && care.draft ? care.draft : emptyCareDraft();
  }

  _careState(personId, changes) {
    const current = this._care && this._care.personId === personId ? this._care : { personId, pending: false, error: null };
    this._care = { draft: this._careDraft(personId), ...current, ...changes };
  }

  _currentPerson() {
    const data = this._data.state && this._data.state.data;
    return data && this._data.key === `person:${data.person_id}` ? data : null;
  }

  // A Role, Minor, caretaker or permission choice changed: kept as unsaved input only.
  _onCareChange(target) {
    const personId = target.dataset.personId ?? this._currentPerson()?.person_id;
    if (!personId || (this._care && this._care.pending)) {
      return false;
    }
    const person = this._currentPerson();
    const care = person && person.person_id === personId ? person.care : null;
    const draft = this._careDraft(personId);
    let focus;
    if (target.matches("select[data-care-role-select]")) {
      draft.setup = { ...draft.setup, household_role: target.value || null };
      focus = "[data-care-role-select]";
    } else if (target.matches("input[data-care-minor]")) {
      draft.setup = { ...draft.setup, minor: target.value === "yes" };
      focus = `#care-minor-${target.value}`;
    } else if (target.matches("input[data-care-clear-mark]")) {
      draft.setup = { ...draft.setup, requires_caretaker: !target.checked };
      focus = "[data-care-clear-mark]";
    } else if (target.matches("input[data-care-select]")) {
      draft.selected = { ...draft.selected, [target.dataset.careSelect]: target.checked };
      focus = `input[data-care-select="${target.dataset.careSelect}"]`;
    } else {
      return false;
    }
    this._careState(personId, { draft, error: null });
    this._render();
    this._focus(focus);
    return true;
  }

  _careDirty() {
    const person = this._currentPerson();
    return person ? careDirty(person.care, this._careDraft(person.person_id)) : [];
  }

  // Save every unsaved care choice, in order (Role and Minor, removals, new caretakers,
  // changed permissions), one at a time; stops at the first failure and keeps the rest.
  async _saveCareDraft() {
    const person = this._currentPerson();
    if (!person) {
      return true;
    }
    for (const unit of careDirty(person.care, this._careDraft(person.person_id))) {
      if (!(await this._careSave(person.person_id, unit))) {
        return false;
      }
    }
    return true;
  }

  _discardCareDraft() {
    if (this._care) {
      this._care = { ...this._care, draft: emptyCareDraft(), error: null };
    }
    this._render();
  }

  // Save one part of the card, and clear that part of the draft once it is saved.
  async _careSave(personId, unit) {
    const person = this._currentPerson();
    const care = person && person.person_id === personId ? person.care : null;
    if (!care) {
      return false;
    }
    const draft = this._careDraft(personId);
    const [kind, id] = unit === "setup" ? ["setup", null] : [unit.slice(0, unit.indexOf(":")), unit.slice(unit.indexOf(":") + 1)];
    let request;
    let settle;
    if (kind === "setup") {
      const changes = setupChanges(care, draft);
      request = () => this._reviewed((confirmed) => updatePersonSetup(this._hass, personId, changes, confirmed));
      settle = (saved) => {
        saved.setup = {};
      };
    } else if (kind === "add") {
      request = () => assignCaretaker(this._hass, personId, id);
      settle = (saved) => {
        const selected = { ...saved.selected };
        delete selected[id];
        saved.selected = selected;
      };
    } else {
      const caretaker = care.caretakers.find((c) => c.relationship_id === id);
      if (!caretaker) {
        return false;
      }
      request =
        kind === "remove"
          ? () => revokeCaretaker(this._hass, personId, id)
          : () => setCaretakerPermissions(this._hass, personId, id, draftOperations(caretaker, draft));
      settle = (saved) => {
        const rows = { ...saved.rows };
        delete rows[id];
        saved.rows = rows;
        if (kind === "remove") {
          const selected = { ...saved.selected };
          delete selected[caretaker.person_id];
          saved.selected = selected;
        }
      };
    }
    return this._careRequest(personId, request, settle);
  }

  // Send one care change. On success the Person replaces the page and ``settle`` clears the
  // saved part of the draft. On failure the draft is kept and the error shown; the Person is
  // read again, so the page shows what is actually in effect (a half-saved caretaker holds
  // no permission).
  async _careRequest(personId, request, settle = null) {
    const key = `person:${personId}`;
    this._careState(personId, { pending: true, error: null });
    this._render();
    let ok = true;
    try {
      const person = await request();
      const draft = this._careDraft(personId);
      if (settle) {
        settle(draft);
      }
      this._care = { personId, pending: false, error: null, draft };
      if (this._data.key === key) {
        this._data = { key, state: { ...this._data.state, status: "ready", data: person } };
      }
      this._loadConcierge(); // A role or Minor change can change the Concierge card.
      this._loadConnections(); // And what the viewer may connect.
      this._loadTrust(); // And what is asked of whoever asks for it.
    } catch (err) {
      ok = false;
      const code = (err && err.code) || "unknown";
      this._careState(personId, { pending: false, error: code === REVIEW_DECLINED ? null : code });
      try {
        const person = await getPerson(this._hass, personId);
        if (this._data.key === key) {
          this._data = { key, state: { ...this._data.state, status: "ready", data: person } };
        }
      } catch (_reload) {
        // The page keeps what it had; the error says the change was not saved.
      }
    }
    this._render();
    return ok;
  }

  // A change that may remove access: asked about first when the backend says it does.
  _reviewed(send) {
    return withAccessReview(send, (content) => this._confirm.ask(content));
  }

  // The card's Save: the one save path, shared with Save when leaving the page.
  async _careAction(action) {
    const personId = action.dataset.personId;
    const person = this._currentPerson();
    if (!personId || !person || person.person_id !== personId || (this._care && this._care.pending)) {
      return;
    }
    const opener = '[data-action="care-save"]';
    if (!(await this._saveCareConfirmed())) {
      this._focusQuietly(this._care && this._care.error ? "[data-care-error]" : opener, "#person-care-title");
      return;
    }
    this._focusQuietly(opener, "#person-care-title");
  }

  // Save every care choice, asking first when it removes a caretaker, whether Save was
  // pressed on the card or chosen when leaving (DL-235 clause 18). Keeping the caretakers
  // saves nothing and resolves false, so the page stays with every choice kept.
  async _saveCareConfirmed() {
    const person = this._currentPerson();
    if (!person) {
      return true;
    }
    const dirty = careDirty(person.care, this._careDraft(person.person_id));
    const removing = dirty
      .filter((unit) => unit.startsWith("remove:"))
      .map((unit) => person.care.caretakers.find((c) => c.relationship_id === unit.slice("remove:".length)))
      .filter(Boolean)
      .map((c) => c.name ?? STRINGS.people.care.inactive.person_missing);
    if (removing.length && !(await this._confirm.ask(STRINGS.people.care.confirmRemove(removing, person.name)))) {
      return false;
    }
    return this._saveCareDraft();
  }

  // A caretaker assigned before DL-235, or whose grant could not be saved: give them the
  // consent responsibility their assignment now carries, as unsaved input until Save.
  _careGrant(action) {
    const person = this._currentPerson();
    const relationship = action.dataset.relationshipId;
    if (!person || !relationship || (this._care && this._care.pending)) {
      return;
    }
    const draft = this._careDraft(person.person_id);
    draft.rows = { ...draft.rows, [relationship]: [...(person.care.consent_operations ?? [])] };
    this._careState(person.person_id, { draft, error: null });
    this._render();
    this._focus(`input[data-care-select="${person.care.caretakers.find((c) => c.relationship_id === relationship)?.person_id}"]`);
  }

  // --- Concierge (WP-83, DL-243) ------------------------------------------------------------
  //
  // One Person's Persona and Minor instructions, or Guest's Persona, held as unsaved input
  // until Save. Read separately from the Person: the backend refuses whoever may not change them.
  _conciergeSubject() {
    const key = this._data.key;
    if (key === "guest") {
      return { key, personId: null };
    }
    return key && key.startsWith("person:") ? { key, personId: key.slice("person:".length) } : null;
  }

  async _loadConcierge() {
    const subject = this._conciergeSubject();
    await Promise.resolve(this._appInfoLoaded);
    if (!subject || (subject.personId === null && !this._isAdmin()) || this._data.key !== subject.key) {
      return;
    }
    let result;
    try {
      result = { view: await getConcierge(this._hass, subject.personId), failed: false };
    } catch (_err) {
      result = { failed: true };
    }
    if (this._data.key !== subject.key || (this._concierge && this._concierge.pending)) {
      return;
    }
    // Unsaved input is kept; a failed read keeps what was already shown.
    this._concierge = { view: null, draft: {}, pending: false, error: null, saved: false, ...(this._concierge ?? {}), key: subject.key, ...result };
    this._renderKeepingFocus();
  }

  // Nothing is shown where it can't be read: only whoever may change the page may.
  async _loadPlaylist() {
    const subject = this._conciergeSubject();
    await Promise.resolve(this._appInfoLoaded);
    if (!subject || (subject.personId === null && !this._isAdmin())) {
      return;
    }
    const { key, personId } = subject;
    let view;
    try {
      view = await getPlaylist(this._hass, personId);
    } catch (_err) {
      return;
    }
    if (this._data.key === key && !this._playlist?.pending) {
      this._playlist = { ...(this._playlist ?? {}), key, view };
      this._renderKeepingFocus();
    }
  }

  _draftPlaylist(change) {
    const { key, view, draft } = this._playlist;
    this._playlist = { key, view, draft: { ...draft, ...change } };
  }

  _discardPlaylist() {
    if (this._playlist) {
      this._playlist = { key: this._playlist.key, view: this._playlist.view };
    }
    this._render();
  }

  // Resolves true once the backend has confirmed it; a refusal keeps the choice on the page.
  async _savePlaylist() {
    const state = this._playlist;
    if (!state || state.pending) {
      return false;
    }
    if (!playlistDirty(state)) {
      return true;
    }
    const { key, view, draft } = state;
    this._playlist = { key, view, draft, pending: true };
    this._render();
    let result;
    try {
      result = { view: await savePlaylist(this._hass, this._conciergeSubject().personId, playlistChanges(state)), saved: true };
    } catch (err) {
      result = { view, draft, error: (err && err.code) || "unknown" };
    }
    if (this._data.key === key) {
      this._playlist = { key, ...result };
      this._render();
      this._focusQuietly(result.saved ? "[data-playlist-saved]" : "[data-playlist-error]", "#my-playlist-title");
    }
    return Boolean(result.saved);
  }

  _conciergeDirty() {
    const c = this._concierge;
    return Boolean(c && c.view && c.key === this._data.key) && conciergeDirty(c.view, c.draft);
  }

  // Typing keeps the field as it is: only the buttons follow.
  _onConciergeInput(target) {
    const c = this._concierge;
    if (!c || !c.view || c.pending) {
      return;
    }
    const field = target.dataset.conciergeText;
    this._concierge = { ...c, draft: { ...c.draft, [field]: target.value }, saved: false };
    const idle = !this._conciergeDirty();
    for (const action of ["concierge-save", "concierge-cancel"]) {
      const button = this.shadowRoot.querySelector(`[data-action="${action}"]`);
      if (button) {
        button.disabled = idle;
      }
    }
    const restore = this.shadowRoot.querySelector(`[data-action="concierge-restore"][data-field="${field}"]`);
    if (restore) {
      restore.disabled = conciergeText(c.view, this._concierge.draft, field).trim() === c.view[`default_${field}`];
    }
    this._guard.sync();
  }

  _discardConcierge() {
    if (this._concierge) {
      this._concierge = { ...this._concierge, draft: {}, error: null, saved: false };
    }
    this._render();
  }

  // Resolves true once the backend has confirmed the save. What the AI provider did with it
  // is in the view it answers with: a provider problem never undoes the household's save.
  async _saveConcierge({ apply = false } = {}) {
    const c = this._concierge;
    const subject = this._conciergeSubject();
    if (!c || !c.view || c.pending || !subject || c.key !== subject.key) {
      return false;
    }
    const changes = apply ? {} : conciergePayload(c.view, c.draft);
    if (!apply && Object.keys(changes).length === 0) {
      return true;
    }
    this._concierge = { ...c, pending: true, error: null, saved: false };
    this._render();
    let result;
    try {
      const view = await saveConcierge(this._hass, subject.personId, { changes, apply });
      result = { view, draft: apply ? c.draft : {}, error: null, saved: !apply };
    } catch (err) {
      result = { error: (err && err.code) || "unknown" };
    }
    if (this._concierge && this._concierge.key === subject.key) {
      this._concierge = { ...this._concierge, pending: false, ...result };
      this._render();
    }
    return !result.error;
  }

  // Stop following, on a Person's own Overview (DL-315): as "Stop following me" does.
  async _stopFollowing() {
    const key = this._data.key;
    if (this._following?.key === key && this._following.pending) {
      return;
    }
    this._following = { key, pending: true };
    this._render();
    let change;
    try {
      const { stays_in: staysIn } = await stopFollowing(this._hass);
      change = { key, done: true, staysIn };
    } catch (_err) {
      change = { key, error: true };
    }
    if (this._data.key !== key) {
      return;
    }
    this._following = change;
    if (change.done && this._presence?.view) {
      this._presence.view = { ...this._presence.view, follow: null };
    }
    this._render();
    this._focusQuietly(change.done ? "[data-following-stopped]" : "[data-following-error]", "#following-title");
  }

  _conciergeAction(action) {
    const c = this._concierge;
    if (!c || !c.view || c.pending) {
      return;
    }
    const kind = action.dataset.action;
    if (kind === "concierge-restore") {
      const field = action.dataset.field;
      this._concierge = { ...c, draft: { ...c.draft, [field]: c.view[`default_${field}`] }, saved: false };
      this._render();
      this._focus(`[data-concierge-text="${field}"]`);
    } else if (kind === "concierge-cancel") {
      this._discardConcierge();
      this._focus('[data-concierge-text="persona"]');
    } else if (kind === "concierge-save") {
      this._saveConcierge().then((saved) =>
        this._focusQuietly(saved ? "[data-concierge-saved]" : "[data-concierge-error]", "#concierge-title"),
      );
    } else if (kind === "concierge-apply") {
      this._saveConcierge({ apply: true }).then((saved) =>
        this._focusQuietly(saved ? '[data-action="concierge-apply"]' : "[data-concierge-error]", "#concierge-title"),
      );
    }
  }

  // --- What is a Person's own (WP-25, DL-139, DL-247) ---------------------------------------
  //
  // Read for every viewer: the backend answers whoever may not see the page (DL-262) with
  // nothing but that they have no access (DL-244). It is edited in the vocabulary editor, whose
  // unsaved input is the page's workspace.
  async _loadConnections() {
    const key = this._data.key;
    if (!key || !key.startsWith("person:")) {
      return;
    }
    let result;
    try {
      result = { view: await getConnections(this._hass, key.slice("person:".length)), failed: false };
    } catch (_err) {
      result = { failed: true };
    }
    if (this._data.key !== key) {
      return;
    }
    this._connections = { view: null, ...(this._connections ?? {}), key, ...result };
    this._renderKeepingFocus();
  }

  // --- Operational Trust where something is set up (WP-24, DL-248, DL-259) ------------------
  //
  // The same question for the Home, a Place, a Person and Guest, read for each page and held as
  // unsaved input until Save. Whoever may not see it is answered with nothing.
  _trustSubject() {
    const key = this._data.key;
    if (key === "settings" || key === "home") {
      return "home";
    }
    return key === "guest" || /^(person|place):/.test(key ?? "") ? key : null;
  }

  // What the Overview shows of what is set up (DL-273), then each calendar's events. Read with
  // the levels, because the same changes affect both.
  async _loadOverview() {
    const key = this._data.key;
    const subject = this._trustSubject();
    let view = null;
    try {
      view = await getOverview(this._hass, subject);
    } catch (_err) {
      // Said on the page: what can't be read is never shown as nothing set up.
    }
    if (this._data.key !== key) {
      return;
    }
    const shown = this._overview?.key === key ? this._overview : null;
    const overview = { key, view, events: { ...shown?.events }, usage: shown?.usage, filter: shown?.filter };
    this._overview = overview;
    this._renderKeepingFocus();
    const meters = meterStatistics(view);
    if (meters.length) {
      readUsage(this._hass, meters).then((usage) => {
        overview.usage = usage;
        if (this._overview === overview) {
          this._renderKeepingFocus();
        }
      });
    }
    await Promise.all(
      calendarEntities(view).map(async (entityId) => {
        overview.events[entityId] = await readEvents(this._hass, entityId);
        if (this._overview === overview) {
          this._syncLive();
        }
      }),
    );
  }

  async _loadTrust() {
    const key = this._data.key;
    const subject = this._trustSubject();
    if (!subject) {
      return;
    }
    if (key !== "settings") {
      this._loadOverview();
    }
    let entries = null;
    let reach = null;
    try {
      ({ entries, reach = null } = await getOperationalTrust(this._hass, subject));
    } catch (_err) {
      // Said on the page: what can't be read is never shown as nothing to confirm.
    }
    if (this._data.key === key) {
      this._trust = { key, entries, reach };
      this._renderKeepingFocus();
    }
  }

  _levelEntries() {
    return this._trust && this._trust.key === this._data.key ? this._trust.entries : null;
  }

  _levelsAreDirty() {
    return Boolean(this._levels) && levelsDirty(this._levelEntries(), this._levels.draft);
  }

  _onLevelChange(target) {
    const approval = target.matches("input[data-security-approval]");
    if (!approval && !target.matches("select[data-security-level]")) {
      return false;
    }
    if (!this._levels?.pending) {
      const { entryKey, operation } = target.dataset;
      const part = approval ? { approval: target.checked } : { sure: target.value };
      const draft = changedDraft(this._levelEntries(), this._levels?.draft, entryKey, operation, part);
      this._levels = { draft, pending: false, error: null, saved: false };
      this._renderKeepingFocus();
    }
    return true;
  }

  _discardLevels() {
    this._levels = null;
    this._render();
  }

  // True once the backend has confirmed the save.
  async _saveLevels() {
    const key = this._data.key;
    if (this._levels?.pending) {
      return false;
    }
    if (!this._levelsAreDirty()) {
      return true;
    }
    const { draft } = this._levels;
    const changes = levelsPayload(this._levelEntries(), draft);
    this._levels = { draft, pending: true, error: null, saved: false };
    this._render();
    let result;
    let view = null;
    try {
      view = await saveOperationalTrust(this._hass, this._trustSubject(), changes);
      result = { draft: {}, pending: false, error: null, saved: true };
    } catch (err) {
      result = { draft, pending: false, error: (err && err.code) || "unknown", saved: false };
    }
    if (this._data.key === key) {
      this._levels = result;
      if (view) {
        this._trust = { key, entries: view.entries, reach: view.reach ?? null };
        if (key !== "settings") {
          this._loadOverview();
        }
      }
      this._render();
    }
    return !result.error;
  }

  _levelsAction(kind) {
    if (kind === "security-levels-cancel") {
      this._discardLevels();
      this._focus("select[data-security-level]");
      return;
    }
    this._saveLevels().then((saved) =>
      this._focusQuietly(saved ? "[data-security-levels-saved]" : "[data-security-levels-error]", "#security-levels-title"),
    );
  }

  // Remove BehavesWell Setup (DL-228). Unsaved edits on the page are asked about first, then
  // the reset itself, with the safe choice focused. The answer is the Person again.
  async _resetSetup(personId) {
    const person = this._currentPerson();
    if (!person || person.person_id !== personId || (this._reset && this._reset.pending)) {
      return;
    }
    await this._guard.leave(() => this._confirmReset(person), {
      sources: [this._careSource, this._setupSource, this._conciergeSource, this._playlistSource, this._trackerSource, this._learningSource, this._levelsSource],
    });
  }

  _trackerDraft() {
    const personId = this._currentPerson()?.person_id;
    return (personId && this._tracker?.personId === personId && this._tracker.draft) || {};
  }

  _trackerChanges() {
    return trackerChanges(this._currentPerson()?.tracker_evidence, this._trackerDraft());
  }

  // What is chosen on the Device Trackers card and not saved yet (DL-271, DL-287).
  _draftTracker(entityId, change) {
    const person = this._currentPerson();
    if (!person || this._tracker?.pending) {
      return;
    }
    const draft = this._trackerDraft();
    this._tracker = { personId: person.person_id, draft: { ...draft, [entityId]: { ...draft[entityId], ...change } } };
  }

  // Typing keeps the field as it is: only the buttons follow.
  _onTrackerInput(target) {
    this._draftTracker(target.dataset.trackerName, { name: target.value });
    const idle = this._trackerChanges().length === 0;
    for (const action of ["trackers-save", "trackers-cancel"]) {
      const button = this.shadowRoot.querySelector(`[data-action="${action}"]`);
      if (button) {
        button.disabled = idle;
      }
    }
    this._guard.sync();
  }

  _discardTrackers() {
    this._tracker = null;
    this._render();
  }

  // Resolves true once the backend has confirmed it. The answer is the Person, which replaces
  // the page; what was refused stays in the fields to correct. ``only``: these changes and
  // nothing else that is still being chosen.
  async _saveTrackers(only = null) {
    const personId = this._currentPerson()?.person_id;
    if (!personId || this._tracker?.pending) {
      return false;
    }
    const changes = only ?? this._trackerChanges();
    if (!changes.length) {
      return true;
    }
    const key = `person:${personId}`;
    const draft = this._trackerDraft();
    this._tracker = { personId, draft, pending: true };
    this._render();
    let result;
    try {
      const person = await saveTrackers(this._hass, personId, changes);
      result = { draft: only ? draft : {}, saved: true };
      if (this._data.key === key) {
        this._data = { key, state: { ...this._data.state, status: "ready", data: person } };
      }
    } catch (err) {
      result = { draft, error: (err && err.code) || "unknown" };
    }
    if (this._data.key === key) {
      this._tracker = { personId, ...result };
      this._render();
      this._focusQuietly(result.saved ? "[data-tracker-saved]" : "[data-tracker-error]", "#tracker-evidence-title");
      if (result.saved) {
        this._loadTrust(); // What a voice request can reach depends on them (DL-295).
      }
    }
    return Boolean(result.saved);
  }

  _learningIsDirty() {
    const person = this._currentPerson();
    const view = person?.voice_identity?.learning;
    return Boolean(view) && this._learning?.personId === person.person_id && (this._learning.draft ?? view.on) !== view.on;
  }

  _onLearningChange(target) {
    const person = this._currentPerson();
    if (!person || this._learning?.pending) {
      return;
    }
    this._learning = { personId: person.person_id, draft: target.checked };
    this._render();
    this._focus("input[data-voice-learn]");
  }

  _discardLearning() {
    this._learning = null;
    this._render();
  }

  // Resolves true once the backend has confirmed it; a refusal keeps the choice on the page.
  async _saveLearning() {
    if (this._learning?.pending) {
      return false;
    }
    if (!this._learningIsDirty()) {
      return true;
    }
    const { personId, draft } = this._learning;
    const key = `person:${personId}`;
    this._learning = { personId, draft, pending: true };
    this._render();
    let result;
    try {
      const person = await saveVoiceLearning(this._hass, personId, draft);
      result = { saved: true };
      if (this._data.key === key) {
        this._data = { key, state: { ...this._data.state, status: "ready", data: person } };
      }
    } catch (err) {
      result = { draft, error: (err && err.code) || "unknown" };
    }
    if (this._data.key === key) {
      this._learning = { personId, ...result };
      this._render();
      this._focusQuietly(result.saved ? "[data-learning-saved]" : "[data-learning-error]", "#voice-learning-title");
    }
    return Boolean(result.saved);
  }

  // --- Assets (DL-322) ----------------------------------------------------------------------
  //
  // The list, its rooms and the Add page share one answer; each card of an Asset's Setup saves
  // only its own part, as the Save standard asks.

  _assetState() {
    return this._asset?.key === this._data.key ? this._asset : null;
  }

  _currentAsset() {
    return this._data.key?.startsWith("asset:") ? this._data.state.data : null;
  }

  // Its history comes with the Asset itself, and is shown and opened as any Overview's is.
  _assetOverview() {
    const asset = this._currentAsset();
    if (asset) {
      this._overview = { key: this._data.key, view: asset, events: {}, filter: this._overview?.filter };
    }
  }

  _assetIsDirty() {
    const draft = this._assetState()?.draft;
    return this._data.key === "assets" ? newAssetDirty(draft) : assetDirty(this._currentAsset(), draft);
  }

  _draftAsset(change) {
    this._asset = { key: this._data.key, draft: { ...this._assetState()?.draft, ...change } };
  }

  // Typing keeps the field as it is: only the card's own buttons follow.
  _onAssetInput(target) {
    if (this._assetState()?.pending) {
      return;
    }
    this._draftAsset({ [target.dataset.assetField]: target.value });
    const draft = this._asset.draft;
    const set = (button, ready, accent) => {
      if (button) {
        button.disabled = !ready;
        if (accent) {
          button.className = ready ? "button accent" : "button outlined";
        }
      }
    };
    if (this._data.key === "assets") {
      set(this.shadowRoot.querySelector('[data-action="asset-create"]'), Boolean(newAssetChanges(draft).name), true);
    }
    const enough = this._data.key === "assets" ? researchable(draft) : assetResearchable(this._currentAsset(), draft);
    set(this.shadowRoot.querySelector('[data-action="asset-research"]'), enough && !this._research?.pending, false);
    this.shadowRoot.querySelector("[data-asset-research-needs]")?.toggleAttribute("hidden", enough);
    for (const card of this._data.key === "assets" ? [] : ASSET_CARDS) {
      const changes = assetChanges(this._currentAsset(), draft, card);
      set(this.shadowRoot.querySelector(`[data-action="asset-save"][data-card="${card}"]`), assetReady(changes), true);
      set(this.shadowRoot.querySelector(`[data-action="asset-cancel"][data-card="${card}"]`), Object.keys(changes).length > 0, false);
    }
    this._guard.sync();
  }

  _onAssetChange(target) {
    if (this._assetState()?.pending) {
      return;
    }
    if (target.matches("[data-asset-caretaker]")) {
      const id = target.dataset.assetCaretaker;
      const others = shownValue(this._currentAsset(), this._assetState()?.draft, "caretakers").filter((p) => p !== id);
      this._draftAsset({ caretakers: target.checked ? [...others, id] : others });
    } else if (target.matches("[data-asset-check]")) {
      this._draftAsset({ [target.dataset.assetCheck]: target.checked });
    } else {
      this._draftAsset({ [target.dataset.assetField]: target.value });
    }
    this._renderKeepingFocus();
  }

  // The name of a chosen file is a start for its title, unless one was written.
  // The files chosen for a visit, a check-out or a check-in; ``change`` gives the new ones.
  _changePapers(form, change) {
    if (!this._assetState()?.pending) {
      const papers = change(this._assetState()?.draft?.[`f:${form}:papers`] || []);
      this._draftAsset({ [`f:${form}:papers`]: papers.length ? papers : "" });
      this._renderKeepingFocus();
    }
  }

  _onAssetFile(file) {
    if (!file || this._assetState()?.pending) {
      return;
    }
    const title = this._assetState()?.draft?.["f:document:title"]?.trim() || fileTitle(file.name);
    this._draftAsset({ "f:document:upload": file, "f:document:title": title, "f:document:link": "" });
    this._renderKeepingFocus();
  }

  // Files go to Home Assistant first; saving what they came with keeps them.
  async _withFile(changes) {
    const file = changes.document?.upload;
    const forms = Object.keys(PAPER_FORMS).filter((form) => changes[form]);
    const papersOf = (form) => changes[form].papers || [];
    if ([file, ...forms.flatMap((form) => papersOf(form).map((one) => one.file))].some((one) => one?.size > FILE_MAX)) {
      throw { code: "asset_file_large" };
    }
    const result = { ...changes };
    if (file) {
      result.document = { ...changes.document, upload: await uploadFile(this._hass, file) };
    }
    for (const form of forms) {
      const { papers: _, ...said } = changes[form];
      result[form] = form === "visit" ? visitSent(said) : said;
      for (const [index, { file: paper, type }] of papersOf(form).entries()) {
        const title = form === "photos" ? STRINGS.assets.research.photos.titled(index + 1) : fileTitle(paper.name);
        ((result.papers ??= {})[form] ??= []).push({ upload: await uploadFile(this._hass, paper), title, type });
      }
      if (form === "photos") {
        delete result.photos; // They belong to the Asset itself.
      }
    }
    return result;
  }

  async _openDocument(id) {
    const { key } = this._data;
    try {
      const link = document.createElement("a");
      link.href = await documentAddress(this._hass, this._currentAsset().asset_id, id);
      link.target = "_blank";
      link.rel = "noopener";
      link.click();
    } catch {
      if (this._data.key === key) {
        this._asset = { ...this._assetState(), key, error: { card: "document", code: "asset_open_failed" } };
        this._render();
        this._focusQuietly('[data-asset-error="document"]', "#main-heading");
      }
    }
  }

  _assetAction(action) {
    const { card } = action.dataset;
    switch (action.dataset.action) {
      case "asset-sort": {
        const { column } = action.dataset;
        if (ASSET_COLUMNS.includes(column)) {
          this._assetList = { ...this._assetList, sort: column, down: this._assetList.sort === column && !this._assetList.down };
          this._render();
          this._focus(`#asset-sort-${column}`);
        }
        break;
      }
      case "asset-list-clear":
        this._assetList = { ...ASSET_LIST, sort: this._assetList.sort, down: this._assetList.down };
        this._render();
        this._focus("#asset-search");
        break;
      case "asset-add":
        this._asset = { key: this._data.key, draft: action.dataset.area ? { area_id: action.dataset.area } : {} };
        navigate(assetPath(NEW_ASSET));
        break;
      case "asset-create":
        this._createAsset({ open: true });
        break;
      case "asset-save":
        this._saveAssetCards(card).then((saved) => this._focusQuietly(saved ? `[data-asset-saved="${card}"]` : `[data-asset-error="${card}"]`, "#main-heading"));
        break;
      case "asset-cancel":
        this._asset = { key: this._data.key, draft: draftWithout(this._assetState()?.draft, card) };
        this._render();
        break;
      case "asset-clear-device":
        this._draftAsset({ device_id: "" });
        this._render();
        this._focusQuietly('[data-combo-input="asset:device"]', "#main-heading");
        break;
      case "asset-clear-tracker":
        this._draftAsset({ tracker_id: "" });
        this._render();
        this._focusQuietly('[data-combo-input="asset:tracker"]', "#main-heading");
        break;
      case "asset-fill":
        this._draftAsset(offeredDetails(this._currentAsset(), this._assetState()?.draft));
        this._render();
        this._focus("#asset-detail-maker");
        break;
      case "asset-research":
        this._researchAsset();
        break;
      case "asset-use": {
        const suggestion = this._research?.found?.[Number(action.dataset.index)];
        if (suggestion) {
          this._draftAsset(suggestionDraft(suggestion));
          if (suggestion.again) {
            // It takes the place of the one that was used before.
            const found = this._research.found.filter((one) => one === suggestion || one.field !== suggestion.field).map((one) => (one === suggestion ? { ...one, again: false } : one));
            this._research = { ...this._research, found };
          }
          this._render();
          this._focusQuietly(`[data-asset-used="${action.dataset.index}"]`, "#main-heading");
        }
        break;
      }
      case "asset-answer":
        if (hasReplies(this._research)) {
          this._researchAsset();
        }
        break;
      case "asset-discard":
        this._discardSuggestion(Number(action.dataset.index));
        break;
      case "asset-propose":
        this._proposeProfile();
        break;
      case "asset-profile-use": {
        const { purpose } = action.dataset;
        const line = this._proposal?.lines?.find((one) => one.purpose === purpose);
        if (line) {
          this._draftAsset(proposalDraft(line));
          this._render();
          this._focusQuietly(`[data-asset-proposed-used="${purpose}"]`, "#main-heading");
        }
        break;
      }
      case "asset-advice-keep": {
        const { purpose, name } = action.dataset;
        const line = purpose ? this._proposal?.lines?.find((one) => one.purpose === purpose) : this._proposal?.others?.find((one) => one.name === name);
        if (line) {
          this._changeAsset({ advice: adviceOf(line) }, "advice");
        }
        break;
      }
      case "asset-advice-use": {
        const one = this._currentAsset()?.advice.find((held) => held.key === action.dataset.key);
        if (one?.limit && !this._assetState()?.pending) {
          this._draftAsset(proposalDraft({ purpose: one.key, why: one.text, source: one.source, limit: one.limit }));
          this._render();
          this._focusQuietly(`#${domId(`low:${one.key}`)}`, "#main-heading");
        }
        break;
      }
      case "asset-advice-decline":
      case "asset-advice-want":
        this._declineAdvice(action.dataset.key, action.dataset.action === "asset-advice-decline");
        break;
      case "asset-challenge": {
        const { purpose } = action.dataset;
        const open = this._proposal?.open !== purpose;
        this._proposal = { ...this._proposal, open: open ? purpose : null, objection: "", none: null };
        this._render();
        this._focus(open ? `#asset-objection-${purpose}` : `[data-action="asset-challenge"][data-purpose="${purpose}"]`);
        break;
      }
      case "asset-challenge-send":
        this._proposeProfile(action.dataset.purpose);
        break;
      case "asset-profile-keep":
        this._keepProfile();
        break;
      case "asset-drop":
        this._dropRecord(action.dataset.kind, action.dataset.id);
        break;
      case "asset-duty-done": {
        const now = new Date();
        this._changeAsset({ visit: { duty: action.dataset.id, date: isoDay(now) } }, "duty");
        break;
      }
      case "asset-duty-skip":
        this._changeAsset({ visit: { duty: action.dataset.id, skip: true } }, "duty");
        break;
      case "asset-duty-edit":
      case "asset-duty-use": {
        const { id, index } = action.dataset;
        const duty = id ? this._currentAsset()?.duties.find((one) => one.id === id) : this._ideas?.lines?.[Number(index)];
        if (duty && !this._assetState()?.pending) {
          this._draftAsset(dutyDraft(id ? duty : { ...duty, id: "" }));
          this._render();
          this._focusQuietly("#asset-duty-form", "#main-heading");
        }
        break;
      }
      case "asset-custody-edit": {
        const period = this._currentAsset()?.custody.periods.find((one) => one.id === action.dataset.id);
        if (period && !this._assetState()?.pending) {
          this._asset = { ...this._assetState(), key: this._data.key, draft: draftWithout(this._assetState()?.draft, "custody") };
          this._draftAsset(custodyDraft(period));
          this._render();
          this._focusQuietly("#asset-custody-form", "#main-heading");
        }
        break;
      }
      case "asset-document-open":
        this._openDocument(action.dataset.id);
        break;
      case "asset-document-edit": {
        const held = this._currentAsset()?.documents.find((one) => one.id === action.dataset.id);
        if (held && !this._assetState()?.pending) {
          this._asset = { ...this._assetState(), key: this._data.key, draft: draftWithout(this._assetState()?.draft, "document") };
          this._draftAsset(documentDraft(held));
          this._render();
          this._focusQuietly("#asset-document-form", "#main-heading");
        }
        break;
      }
      case "asset-paper-drop":
        this._changePapers(action.dataset.form, (papers) => papers.filter((_, index) => index !== Number(action.dataset.index)));
        break;
      case "asset-duty-ideas":
        this._suggestDuties();
        break;
      case "asset-insurance":
        this._insuranceList();
        break;
      case "asset-checked":
        this._checkedAsset();
        break;
      case "asset-remove":
        this._removeAsset();
        break;
      default:
    }
  }

  // Resolves true once Home Assistant has confirmed it. ``card`` null saves every changed card.
  async _saveAssetCards(card = null) {
    const { key } = this._data;
    const asset = this._currentAsset();
    const draft = this._assetState()?.draft ?? {};
    const changes = assetChanges(asset, draft, card);
    if (!asset || this._assetState()?.pending) {
      return false;
    }
    if (!Object.keys(changes).length) {
      return true;
    }
    // The card an answer is said on: the one that isn't ready, else the first that is saved.
    const shown = card ?? ASSET_CARDS.filter((c) => Object.keys(assetChanges(asset, draft, c)).length).sort((a, b) => assetReady(assetChanges(asset, draft, a)) - assetReady(assetChanges(asset, draft, b)))[0];
    const fail = (code) => {
      if (this._data.key === key) {
        this._asset = { key, draft, error: { card: shown, code } };
        this._render();
      }
      return false;
    };
    if (!assetReady(changes)) {
      return fail(changes.name === "" ? "asset_name_required" : changes.matters && !changes.matters.reason ? "reason" : "incomplete");
    }
    this._asset = { key, draft, pending: shown };
    this._render();
    try {
      const view = await saveAsset(this._hass, asset.asset_id, await this._withFile(changes));
      if (this._data.key === key) {
        this._data = { key, state: { ...this._data.state, status: "ready", data: view } };
        this._asset = { key, draft: card ? draftWithout(draft, card) : {}, saved: shown };
        this._assetOverview();
        this._render();
      }
      return true;
    } catch (err) {
      return fail(err?.code ?? "unknown");
    }
  }

  async _createAsset({ open }) {
    const { key } = this._data;
    const draft = this._assetState()?.draft ?? {};
    const changes = newAssetChanges(draft, Boolean(this._data.state.data?.storage));
    if (this._assetState()?.pending) {
      return false;
    }
    if (!changes.name) {
      this._asset = { key, draft, error: { card: NEW_ASSET, code: "asset_name_required" } };
      this._render();
      return false;
    }
    this._asset = { key, draft, pending: NEW_ASSET };
    this._render();
    try {
      const asset = await saveAsset(this._hass, null, await this._withFile(changes));
      if (this._data.key === key) {
        this._asset = null;
        if (open) {
          navigate(assetPath(asset.asset_id, "setup"));
        }
      }
      return true;
    } catch (err) {
      if (this._data.key === key) {
        this._asset = { key, draft, error: { card: NEW_ASSET, code: err?.code ?? "unknown" } };
        this._render();
        this._focus("[data-asset-error]");
      }
      return false;
    }
  }

  // Only suggestions: what is used goes into the page's own unsaved draft. On the Add page there
  // is no Asset yet, so what was typed is sent, and what is used already stays listed there.
  async _researchAsset() {
    const { key } = this._data;
    const making = key === "assets";
    const asset = this._currentAsset();
    const draft = this._assetState()?.draft;
    const before = this._research?.key === key ? this._research : null;
    if ((!asset && !making) || before?.pending || this._assetState()?.pending || !(making ? researchable(draft) : assetResearchable(asset, draft) || answersOf(before).length)) {
      return;
    }
    const answers = answersOf(before);
    const asked = { ...before, key, pending: true, error: undefined };
    const done = (result) => {
      if (this._research === asked) {
        this._research = { ...before, key, error: undefined, ...result };
        this._render();
        this._focusQuietly("[data-asset-research]", "#main-heading");
      }
    };
    this._research = asked;
    this._render();
    try {
      const photos = [];
      for (const { file } of photosOf(draft)) {
        photos.push(await uploadFile(this._hass, await smallCopy(file)));
      }
      const said = researchSaid(draft, making);
      const more = { ...(Object.keys(said).length ? { said } : {}), ...(photos.length ? { photos } : {}), ...(answers.length ? { answers } : {}) };
      const { suggestions, questions = [] } = await researchAsset(this._hass, asset?.asset_id ?? null, more);
      const found = making ? suggestionsWith(before?.found, this._assetState()?.draft, suggestions) : suggestions;
      done({ found, questions, answers, replies: {}, discarded: false });
    } catch (err) {
      done({ error: err?.code ?? "unknown" });
    }
  }

  // An answer is kept while it is typed, without drawing the page again.
  _onAssetAnswer(target) {
    const question = this._research?.questions?.[Number(target.dataset.assetAnswer)];
    if (question === undefined || this._research.pending) {
      return;
    }
    this._research = { ...this._research, replies: { ...this._research.replies, [question]: target.value } };
    const send = this.shadowRoot.querySelector('[data-action="asset-answer"]');
    if (send) {
      send.disabled = !hasReplies(this._research);
    }
  }

  // One suggestion that isn't wanted; on the Add page also what was filled in from it.
  _discardSuggestion(index) {
    const gone = this._research?.found?.[index];
    if (!gone || this._research.pending || this._assetState()?.pending) {
      return;
    }
    this._research = { ...this._research, found: this._research.found.filter((one) => one !== gone), discarded: true };
    if (this._data.key === "assets" && !gone.again && gone.field !== "name" && gone.field !== "type") {
      this._draftAsset(Object.fromEntries(Object.keys(suggestionDraft(gone)).map((field) => [field, undefined])));
    }
    this._render();
    this._focusQuietly("[data-asset-research]", "#main-heading");
  }

  // Only a proposal: what is used goes into the page's own unsaved draft (DL-332).
  async _proposeProfile(purpose = null) {
    const { key } = this._data;
    const asset = this._currentAsset();
    const held = this._proposal?.key === key ? this._proposal : {};
    const doubted = purpose ? held.lines?.find((one) => one.purpose === purpose) : null;
    if (!asset || held.pending || this._assetState()?.pending || (purpose && (!doubted || !held.objection?.trim()))) {
      return;
    }
    const done = (result, focus) => {
      if (this._data.key === key) {
        this._proposal = { key, ...result };
        this._render();
        this._focusQuietly(focus, "#main-heading");
      }
    };
    this._proposal = { ...held, key, pending: purpose ?? true, error: null, none: null };
    this._render();
    try {
      const challenge = doubted ? { purpose, objection: held.objection.trim(), said: proposalText(doubted) } : null;
      const { lines, others = [], rest = [], unsure = [] } = await proposeProfile(this._hass, asset.asset_id, challenge);
      if (!doubted) {
        let marked = [];
        if (this._data.key === key) {
          const marks = proposalMarks(this._currentAsset() ?? asset, this._assetState()?.draft, { lines, rest });
          ({ marked } = marks);
          if (Object.keys(marks.draft).length) {
            this._draftAsset(marks.draft);
          }
        }
        done({ lines, others, rest, unsure, marked }, "[data-asset-proposal]");
      } else if (lines.length) {
        done({ ...held, open: null, objection: "", looked: purpose, lines: held.lines.map((one) => (one.purpose === purpose ? lines[0] : one)) }, `[data-asset-proposed="${purpose}"]`);
      } else {
        done({ ...held, none: purpose }, `[data-asset-proposed="${purpose}"]`);
      }
    } catch (err) {
      done({ ...held, error: err?.code ?? "unknown" }, "[data-asset-proposal-error]");
    }
  }

  // Somebody looked at the profile again and it still fits: saved as their review.
  _keepProfile() {
    return this._changeAsset({ profile: {} }, "profile");
  }

  async _dropRecord(kind, id) {
    const asked = DROPPED[kind];
    if (asked && !this._assetState()?.pending && (await this._confirm.ask(asked))) {
      await this._changeAsset({ [`drop_${kind}`]: id }, kind);
    }
  }

  // One change that a button makes at once; what was typed elsewhere on the page stays.
  async _changeAsset(changes, card) {
    const { key } = this._data;
    const asset = this._currentAsset();
    if (!asset || this._assetState()?.pending) {
      return;
    }
    const draft = this._assetState()?.draft ?? {};
    this._asset = { key, draft, pending: card };
    this._render();
    let outcome = { saved: card };
    try {
      const data = await saveAsset(this._hass, asset.asset_id, changes);
      if (this._data.key === key) {
        this._data = { key, state: { ...this._data.state, status: "ready", data } };
      }
    } catch (err) {
      outcome = { error: { card, code: err?.code ?? "unknown" } };
    }
    if (this._data.key === key) {
      this._asset = { key, draft, ...outcome };
      this._assetOverview();
      this._render();
      this._focusQuietly(outcome.saved ? `[data-asset-saved="${card}"]` : `[data-asset-error="${card}"]`, "#main-heading");
    }
  }

  // Only suggestions: using one puts it in the form, unsaved (DL-334).
  async _suggestDuties() {
    const { key } = this._data;
    const asset = this._currentAsset();
    if (!asset || (this._ideas?.key === key && this._ideas.pending)) {
      return;
    }
    const done = (result, focus) => {
      if (this._data.key === key) {
        this._ideas = { key, ...result };
        this._render();
        this._focusQuietly(focus, "#main-heading");
      }
    };
    this._ideas = { key, pending: true };
    this._render();
    try {
      done({ lines: (await suggestDuties(this._hass, asset.asset_id)).lines }, "[data-asset-ideas]");
    } catch (err) {
      done({ error: err?.code ?? "unknown" }, "[data-asset-ideas-error]");
    }
  }

  // The file is made in the browser, from what the list shows now; Home Assistant keeps no copy.
  async _insuranceList() {
    const view = this._data.state.data;
    try {
      const { rows } = await insuranceRows(this._hass, assetRows(view, this._assetList).map((row) => row.id));
      this._download(STRINGS.assets.worth.fileName(isoDay(new Date())), insuranceCsv(rows));
    } catch {
      const help = this.shadowRoot.querySelector("#asset-insurance-help");
      if (help) {
        help.textContent = STRINGS.assets.worth.listFailed;
        help.setAttribute("role", "alert");
      }
    }
  }

  _download(name, text) {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  }

  // After water: only somebody saying so ends it (DL-331).
  async _declineAdvice(measure, declined) {
    const { key } = this._data;
    if (this._homeAdvice?.pending) {
      return;
    }
    this._homeAdvice = { pending: true };
    this._render();
    let focus = `[data-home-advice="${measure}"]`;
    try {
      const data = await declineAdvice(this._hass, measure, declined);
      this._homeAdvice = null;
      if (this._data.key === key) {
        this._data = { key, state: { ...this._data.state, status: "ready", data } };
      }
    } catch (err) {
      this._homeAdvice = { error: err?.code ?? "unknown" };
      focus = "[data-home-advice-error]";
    }
    if (this._data.key === key) {
      this._render();
      this._focusQuietly(focus, "#main-heading");
    }
  }

  async _checkedAsset() {
    const { key } = this._data;
    const asset = this._currentAsset();
    if (!asset || this._assetState()?.pending) {
      return;
    }
    const draft = this._assetState()?.draft ?? {};
    this._asset = { key, draft, pending: "checked" };
    this._render();
    let outcome = { saved: "checked" };
    try {
      const data = await checkedAsset(this._hass, asset.asset_id);
      if (this._data.key === key) {
        this._data = { key, state: { ...this._data.state, status: "ready", data } };
      }
    } catch (err) {
      outcome = { error: { card: "checked", code: err?.code ?? "unknown" } };
    }
    if (this._data.key === key) {
      this._asset = { key, draft, ...outcome };
      this._render();
      this._focusQuietly(outcome.saved ? '[data-asset-saved="checked"]' : '[data-asset-error="checked"]', "#main-heading");
    }
  }

  async _removeAsset() {
    const { key } = this._data;
    const asset = this._currentAsset();
    if (!asset || this._assetState()?.pending || !(await this._confirm.ask(STRINGS.assets.confirmRemove(asset.name)))) {
      return;
    }
    const draft = this._assetState()?.draft ?? {};
    this._asset = { key, draft, pending: "remove" };
    this._render();
    try {
      await removeAsset(this._hass, asset.asset_id);
      if (this._data.key === key) {
        this._asset = null;
        navigate(buildPath({ destination: "assets" }));
      }
    } catch (err) {
      if (this._data.key === key) {
        this._asset = { key, draft, error: { card: "remove", code: err?.code ?? "unknown" } };
        this._render();
        this._focus('[data-asset-error="remove"]');
      }
    }
  }

  // --- Labels: this Asset's, or the ones new Assets start with (target "home") ---------------

  _labelsBusy(target) {
    return Boolean(this._making?.pending || (target === "home" ? this._settings?.pending : this._assetState()?.pending));
  }

  _changeLabels(target, change) {
    if (target === "home") {
      const draft = this._settingsDrafts().asset_labels;
      this._setSettingsDraft("asset_labels", { ...draft, labels: change(shownLabels(this._settingsView(), draft)) });
    } else {
      this._draftAsset({ labels: change(shownValue(this._currentAsset(), this._assetState()?.draft, "labels")) });
    }
  }

  _setLabel(target, id, on) {
    if (!id || this._labelsBusy(target)) {
      return;
    }
    this._changeLabels(target, (labels) => (on ? [...labels.filter((l) => l !== id), id] : labels.filter((l) => l !== id)));
    this._render();
    this._focusQuietly(`#label-add-${target}`, `#label-new-${target}`);
  }

  // Made in Home Assistant, offered here at once, and chosen; Save puts it on.
  async _makeLabel(target) {
    const { key } = this._data;
    const name = (this._making?.target === target ? this._making.name : "").trim();
    if (this._labelsBusy(target)) {
      return;
    }
    if (!name) {
      this._making = { target, name, error: "name" };
      this._render();
      this._focus(`#label-new-${target}`);
      return;
    }
    this._making = { target, name, pending: true };
    this._render();
    try {
      const label = await createLabel(this._hass, { name });
      const data = await (target === "home" ? getSettings(this._hass) : getAsset(this._hass, key.slice("asset:".length)));
      if (this._data.key !== key) {
        return;
      }
      this._making = null;
      this._data = { key, state: { ...this._data.state, status: "ready", data } };
      this._assetOverview();
      this._setLabel(target, label.label_id, true);
    } catch (err) {
      if (this._data.key === key) {
        this._making = { target, name, error: err?.code ?? "unknown" };
        this._render();
      }
    }
    this._focusQuietly(`#label-new-${target}`, "#main-heading");
  }

  _onPinInput(target) {
    const personId = this._currentPerson()?.person_id;
    if (!personId) {
      return;
    }
    const draft = { ...(this._pin?.draft ?? {}), [target.dataset.assistPin]: target.value };
    this._pin = { personId, draft };
    const save = this.shadowRoot.querySelector('[data-action="assist-pin-save"]');
    if (save) {
      save.disabled = !pinReady(draft);
      save.className = save.disabled ? "button outlined" : "button accent";
    }
  }

  async _savePin(pin) {
    const personId = this._currentPerson()?.person_id;
    if (!personId || this._pin?.pending) {
      return;
    }
    const key = `person:${personId}`;
    this._pin = { personId, pending: true };
    this._render();
    try {
      const person = await savePin(this._hass, personId, pin);
      this._pin = { personId, saved: pin === null ? "removed" : "saved" };
      if (this._data.key === key) {
        this._data = { key, state: { ...this._data.state, status: "ready", data: person } };
      }
    } catch (err) {
      this._pin = { personId, error: (err && err.code) || "unknown" };
    }
    this._render();
    this._focusQuietly('[data-assist-pin="pin"]', "#assist-pin-title");
  }

  async _addToAssist() {
    if (this._assist?.pending) {
      return;
    }
    this._assist = { pending: true };
    this._render();
    try {
      await addToAssist(this._hass);
      this._assist = null;
    } catch (err) {
      this._assist = { error: (err && err.code) || "unknown" };
    }
    await this._loadOverview();
    this._focusQuietly('[data-action="assist-add"]', "#home-ai-overview-title");
  }

  _onTrackerChange(target) {
    if (target.matches("input[data-voice-learn]")) {
      this._onLearningChange(target);
      return true;
    }
    if (target.matches("input[data-tracker-name]")) {
      this._onTrackerInput(target);
      return true;
    }
    const allow = target.matches("input[data-tracker-allow]");
    if (!allow && !target.matches("select[data-tracker-reliability]")) {
      return false;
    }
    const id = allow ? target.dataset.trackerAllow : target.dataset.trackerReliability;
    const held = this._currentPerson()?.tracker_evidence?.trackers?.find((t) => t.entity_id === id);
    const on = (held?.allowed && held.reliability) || SUGGESTED_RELIABILITY;
    this._draftTracker(id, { reliability: allow ? (target.checked ? on : null) : target.value });
    this._render();
    this._focus(allow ? `input[data-tracker-allow="${id}"]` : `select[data-tracker-reliability="${id}"]`);
    return true;
  }

  async _confirmReset(person) {
    const personId = person.person_id;
    if (!(await this._confirm.ask(STRINGS.people.reset.confirm(person.name)))) {
      this._focus('[data-action="reset-setup"]');
      return;
    }
    this._reset = { personId, pending: true, error: null };
    this._render();
    try {
      const answer = await resetPersonSetup(this._hass, personId);
      // Said by the answer, because an administrator isn't shown another Person's consent.
      this._reset = { personId, pending: false, error: null, outstanding: answer.voice_deletion_outstanding !== false };
    } catch (err) {
      this._reset = { personId, pending: false, error: (err && err.code) || "unknown" };
    }
    // Every card on the page may have changed, also when the reset stopped part way.
    this._voice = null;
    this._tracker = null;
    this._learning = null;
    this._pin = null;
    this._concierge = null;
    this._playlist = null;
    this._connections = null;
    this._levels = null;
    this._form = null;
    await this._loadData();
    this._focusQuietly("[data-reset-error]", "[data-reset-done]");
  }

  // --- Entire Home > Setup (DL-235, DL-236) -------------------------------------------------------
  //
  // Roles, function permissions and Room Postures, each held as its own card's unsaved input
  // until that card's Save. The backend checks every part again and answers with the
  // settings, which replace the page; only the saved card's input is cleared.
  _settingsView() {
    return this._data.key === "settings" && this._data.state.status === "ready" ? this._data.state.data : null;
  }

  _settingsDrafts() {
    return this._settings && this._settings.draft ? this._settings.draft : emptySettingsDraft();
  }

  _settingsCardDirty(card) {
    const view = this._settingsView();
    return Boolean(view) && cardDirty(view, this._settingsDrafts(), card);
  }

  _setSettingsDraft(card, draft) {
    const current = this._settings ?? { pending: null, error: null, saved: null };
    const error = current.error && current.error.card === card ? null : current.error;
    this._settings = { ...current, draft: { ...this._settingsDrafts(), [card]: draft }, error, saved: null };
  }

  // Rerender, keeping focus on the same control.
  _renderKeepingFocus() {
    const active = this.shadowRoot.activeElement;
    const id = active && active.id ? active.id : null;
    this._render();
    if (id) {
      this._focus(`#${CSS.escape(id)}`);
    }
  }

  _settingsAction(action) {
    if (this._settings && this._settings.pending) {
      return;
    }
    const kind = action.dataset.action;
    const card = action.dataset.card;
    if (!SETTINGS_CARDS.includes(card)) {
      return;
    }
    const draft = this._settingsDrafts()[card];
    if (kind === "settings-refresh") {
      this._refreshCapabilities().then(() => this._focusQuietly('[data-action="settings-refresh"]', "#settings-functions-title"));
      return;
    }
    if (kind === "settings-fold") {
      this._settingsListOpen = !capabilityListOpen(this._settingsView(), this._settingsShown());
      this._render();
      this._focus('[data-action="settings-fold"]');
      return;
    }
    if (kind === "settings-filter") {
      this._settingsFilter = action.dataset.filter;
      this._settingsListOpen = true;
      this._render();
      this._focus(`.settings-filter [data-filter="${this._settingsFilter}"]`);
      return;
    }
    if (kind === "activity-filter") {
      if (this._overview) {
        this._overview.filter = action.dataset.filter;
        this._render();
        this._focus(`.activity-filter [data-filter="${this._overview.filter}"]`);
      }
      return;
    }
    if (kind === "settings-accept") {
      this._acceptCapabilities().then((saved) => this._focusQuietly(saved ? "[data-capabilities-accepted]" : '[data-settings-error="permissions"]', "#settings-functions-title"));
      return;
    }
    if (kind === "settings-cancel") {
      // Discards only this card's unsaved input (DL-237).
      this._setSettingsDraft(card, emptyCardDraft(card));
      this._render();
      this._guard.sync();
      this._focus(`[data-action="settings-save"][data-card="${card}"]`);
      return;
    }
    if (kind === "settings-save") {
      this._saveSettingsCard(card).then((saved) =>
        this._focusQuietly(saved ? `[data-settings-saved="${card}"]` : `[data-settings-error="${card}"]`, `[data-action="settings-save"][data-card="${card}"]`),
      );
      return;
    }
    if (kind === "settings-add" && card !== "permissions" && !isChoice(card)) {
      const added = addItem(draft);
      this._setSettingsDraft(card, added.draft);
      this._render();
      this._focus(`input[data-settings-new="${added.key}"][data-card="${card}"]`);
      return;
    }
    const itemId = action.dataset.itemId;
    if (kind === "settings-retire" && itemId) {
      this._setSettingsDraft(card, { ...draft, retires: { ...draft.retires, [itemId]: true } });
      this._render();
      this._focus(`[data-action="settings-keep"][data-card="${card}"][data-item-id="${itemId}"]`);
    } else if (kind === "settings-keep" && itemId) {
      const retires = { ...draft.retires };
      delete retires[itemId];
      this._setSettingsDraft(card, { ...draft, retires });
      this._render();
      this._focus(`[data-action="settings-retire"][data-card="${card}"][data-item-id="${itemId}"]`);
    } else if (kind === "settings-discard-new" && action.dataset.itemKey) {
      const key = action.dataset.itemKey;
      this._setSettingsDraft(card, { ...draft, adds: draft.adds.filter((a) => a.key !== key) });
      this._render();
      this._focus(`[data-action="settings-add"][data-card="${card}"]`);
    }
  }

  // A permission ticked or unticked, or a name changed (on change): unsaved input.
  _onSettingsChange(target) {
    if (target.matches("select[data-settings-choice]")) {
      if (this._settingsView() && !(this._settings && this._settings.pending)) {
        const card = target.dataset.settingsChoice;
        this._setSettingsDraft(card, { ...this._settingsDrafts()[card], source: target.value });
        this._renderKeepingFocus();
      }
      return true;
    }
    if (target.matches("[data-settings-care]")) {
      this._settingsCare(target);
      this._renderKeepingFocus();
      return true;
    }
    if (target.matches("input[data-settings-web]")) {
      if (this._settingsView() && !(this._settings && this._settings.pending)) {
        this._setSettingsDraft("ai_source", { ...this._settingsDrafts().ai_source, web: target.checked });
        this._renderKeepingFocus();
      }
      return true;
    }
    if (target.matches("input[data-settings-eligible]")) {
      const view = this._settingsView();
      if (!view || (this._settings && this._settings.pending)) {
        return true;
      }
      const draft = this._settingsDrafts().roles;
      const key = target.dataset.settingsEligible;
      const role = (view.roles ?? []).find((r) => r.role_id === key);
      const eligibility = { ...(draft.eligibility ?? {}), [key]: target.checked };
      if (role && target.checked === shownEligible(role, null)) {
        delete eligibility[key];
      }
      this._setSettingsDraft("roles", { ...draft, eligibility });
      this._renderKeepingFocus();
      return true;
    }
    if (target.matches("select[data-settings-place]")) {
      if (this._settingsView() && !(this._settings && this._settings.pending)) {
        const draft = this._settingsDrafts().permissions;
        const fn = target.dataset.settingsPlace;
        this._setSettingsDraft("permissions", { ...draft, [fn]: { ...(draft[fn] ?? {}), place: target.value } });
        this._renderKeepingFocus();
      }
      return true;
    }
    if (target.matches("input[data-settings-confirm]")) {
      if (this._settingsView() && !(this._settings && this._settings.pending)) {
        const draft = this._settingsDrafts().permissions;
        const { settingsConfirm: fn, operation } = target.dataset;
        const confirms = { ...(draft[fn]?.confirms ?? {}), [operation]: target.checked };
        this._setSettingsDraft("permissions", { ...draft, [fn]: { ...(draft[fn] ?? {}), confirms } });
        this._renderKeepingFocus();
      }
      return true;
    }
    if (target.matches("input[data-settings-learning], select[data-settings-learning-minutes]")) {
      if (this._settingsView() && !(this._settings && this._settings.pending)) {
        const draft = this._settingsDrafts().permissions;
        const on = target.dataset.settingsLearning;
        const fn = on ?? target.dataset.settingsLearningMinutes;
        const learning = { ...(draft[fn]?.learning ?? {}), ...(on ? { on: target.checked } : { minutes: Number(target.value) }) };
        this._setSettingsDraft("permissions", { ...draft, [fn]: { ...(draft[fn] ?? {}), learning } });
        this._renderKeepingFocus();
      }
      return true;
    }
    if (!target.matches("input[data-settings-permission]")) {
      if (target.matches("input[data-settings-rename], input[data-settings-new]")) {
        this._renderKeepingFocus();
        return true;
      }
      return false;
    }
    const view = this._settingsView();
    if (!view || (this._settings && this._settings.pending)) {
      return true;
    }
    const draft = this._settingsDrafts().permissions;
    const fn = target.dataset.settingsPermission;
    const op = target.dataset.operation;
    const chosen = withPermission(view, draft, fn, op, target.dataset.roleId, target.checked);
    this._setSettingsDraft("permissions", { ...draft, [fn]: { ...(draft[fn] ?? {}), ...chosen } });
    this._renderKeepingFocus();
    return true;
  }

  // A name being typed: kept as its card's unsaved input without redrawing, so typing is
  // not interrupted; that card's Save follows at once.
  _settingsName(target) {
    const card = target.dataset.card;
    if (!SETTINGS_CARDS.includes(card) || card === "permissions" || isChoice(card)) {
      return;
    }
    const draft = this._settingsDrafts()[card];
    if (target.dataset.settingsRename) {
      this._setSettingsDraft(card, { ...draft, renames: { ...draft.renames, [target.dataset.settingsRename]: target.value } });
    } else {
      const key = target.dataset.settingsNew;
      this._setSettingsDraft(card, { ...draft, adds: draft.adds.map((a) => (a.key === key ? { ...a, name: target.value } : a)) });
    }
    this._settingsSaveFollows(card);
  }

  _settingsSaveFollows(card) {
    const save = this.shadowRoot.querySelector(`[data-action="settings-save"][data-card="${card}"]`);
    const dirty = this._settingsCardDirty(card);
    if (save) {
      save.disabled = !dirty;
      save.className = dirty ? "button accent" : "button outlined";
    }
    this._guard.sync();
  }

  // A time or weight for the status of Assets (DL-331), kept as it is typed.
  _settingsCare(target) {
    if (this._settingsView() && !(this._settings && this._settings.pending)) {
      this._setSettingsDraft("asset_care", { ...this._settingsDrafts().asset_care, [target.dataset.settingsCare]: target.value });
      this._settingsSaveFollows("asset_care");
    }
  }

  // The page's save state with how its capability list is shown. Something new opens the list,
  // and it then stays as it is until the household folds it or leaves (DL-276).
  _settingsShown() {
    const view = this._settingsView();
    if (view && !this._settingsListOpen && this._settingsListOpen !== false && newCapabilities(view).length) {
      this._settingsListOpen = true;
    }
    return { ...(this._settings ?? {}), filter: this._settingsFilter, listOpen: this._settingsListOpen ?? undefined };
  }

  // Refresh Capabilities (DL-237): the administrator's intentional reconciliation. The page
  // shows the settings it returns and what changed; every card keeps its unsaved input.
  async _refreshCapabilities() {
    this._settings = { ...(this._settings ?? {}), draft: this._settingsDrafts(), pending: "refresh", error: null, saved: null, refreshed: null };
    this._render();
    try {
      const result = await refreshCapabilities(this._hass);
      const { refresh, ...view } = result;
      this._settings = { ...this._settings, pending: null, refreshed: refresh };
      // New since the household folded it: the list opens again.
      this._settingsListOpen = refresh.new?.length ? true : this._settingsListOpen;
      if (this._data.key === "settings") {
        this._data = { key: "settings", state: { ...this._data.state, status: "ready", data: view } };
        this._loadTrust();
      }
    } catch (err) {
      this._settings = { ...this._settings, pending: null, error: { card: "permissions", code: (err && err.code) || "unknown" } };
    }
    this._render();
  }

  // Accept all suggestions (DL-272): exactly the new capabilities this page shows. What is unsaved
  // on this page stays unsaved.
  async _acceptCapabilities() {
    const accept = newCapabilities(this._settingsView());
    this._settings = { ...(this._settings ?? {}), draft: this._settingsDrafts(), pending: "permissions", error: null, saved: null };
    this._render();
    try {
      const view = await this._reviewed((confirmed) => saveSettings(this._hass, { adds: {}, renames: {}, retires: [], permissions: {}, accept }, confirmed));
      this._settings = { ...this._settings, pending: null, saved: "accept", refreshed: null };
      this._settingsFilter = null;
      if (this._data.key === "settings") {
        this._data = { key: "settings", state: { ...this._data.state, status: "ready", data: view } };
        this._loadTrust();
      }
      this._load();
      this._render();
      return true;
    } catch (err) {
      const declined = err && err.code === REVIEW_DECLINED;
      this._settings = { ...this._settings, pending: null, error: declined ? null : { card: "permissions", code: (err && err.code) || "unknown" } };
      this._render();
      return false;
    }
  }

  // One card's save path, for its Save button and for Save when leaving: asks first when it
  // removes a role, a posture or an asset type, then saves only that card's changes. True only when that
  // card was saved; every other card keeps its own input.
  async _saveSettingsCard(card) {
    const view = this._settingsView();
    const drafts = this._settingsDrafts();
    if (!view || !cardDirty(view, drafts, card)) {
      return true;
    }
    if (card !== "permissions" && !isChoice(card)) {
      const removing = removingNames(view, drafts[card], card);
      const S = STRINGS.settings;
      const ask = { roles: S.confirmRemove, postures: S.confirmRemovePosture, asset_types: S.assetTypes.confirmRemove }[card];
      if (removing.length && !(await this._confirm.ask(ask(removing)))) {
        return false;
      }
    }
    this._settings = { ...(this._settings ?? {}), draft: drafts, pending: card, error: null, saved: null };
    this._render();
    const payload = cardPayload(view, drafts, card);
    try {
      const saved =
        isChoice(card)
          ? await this._saveSource(payload)
          : card === "postures"
          ? await savePostureSettings(this._hass, payload)
          : card === "asset_types"
          ? await saveAssetTypes(this._hass, payload)
          : await this._reviewed((confirmed) =>
              saveSettings(this._hass, card === "roles" ? { ...payload, permissions: {} } : { adds: {}, renames: {}, retires: [], ...payload }, confirmed),
            );
      this._settings = { draft: { ...this._settingsDrafts(), [card]: emptyCardDraft(card) }, pending: null, error: null, saved: card };
      if (this._data.key === "settings") {
        this._data = { key: "settings", state: { ...this._data.state, status: "ready", data: saved } };
        this._loadTrust();
      }
      if (card === "permissions") {
        this._load(); // The main page's count of what waits for a review.
      }
      this._render();
      return true;
    } catch (err) {
      if (err && err.code === REVIEW_DECLINED) {
        this._settings = { draft: this._settingsDrafts(), pending: null, error: null, saved: null };
        this._render();
        return false;
      }
      this._settings = { draft: this._settingsDrafts(), pending: null, error: { card, code: (err && err.code) || "unknown" }, saved: null };
      // Read again, so the page shows what is in effect; the input is kept to try again.
      try {
        const current = await getSettings(this._hass);
        if (this._data.key === "settings") {
          this._data = { key: "settings", state: { ...this._data.state, status: "ready", data: current } };
        }
      } catch (_reload) {
        // The page keeps what it had; the error says the change was not saved.
      }
      this._render();
      return false;
    }
  }

  // A new AI source moves BehavesWell's conversation agents: the backend says so, and the
  // household confirms before the same change is sent again (DL-243 clause 7).
  async _saveSource(payload) {
    try {
      return await saveHomeResources(this._hass, payload);
    } catch (err) {
      if (!err || err.code !== "agents_move_unconfirmed" || !(await this._confirm.ask(STRINGS.settings.confirmMoveAgents))) {
        throw err;
      }
    }
    return saveHomeResources(this._hass, payload, { moveAgents: true });
  }

  _personDialogClosed() {
    const opener = this._personOpener;
    this._personOpener = null;
    if (opener) {
      setTimeout(() => this._focus(opener), 0);
    }
  }

  // On narrow screens Home Assistant hides its sidebar; the panel offers the control
  // that opens it (Home Assistant panel documentation). Bounded compatibility: if
  // ha-menu-button is unavailable, a plain button fires the same event it fires.
  _syncMenuButton() {
    const slot = this.shadowRoot.getElementById("ha-menu");
    if (!slot) {
      return;
    }
    let button = slot.firstElementChild;
    if (!button) {
      if (customElements.get("ha-menu-button")) {
        button = document.createElement("ha-menu-button");
      } else {
        button = document.createElement("button");
        button.type = "button";
        button.className = "menu-fallback";
        button.setAttribute("aria-label", STRINGS.openHomeAssistantSidebar);
        button.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${MENU_PATH}"/></svg>`;
        button.addEventListener("click", () => {
          this.dispatchEvent(
            new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true, detail: {} }),
          );
        });
      }
      slot.append(button);
    }
    if (button.localName === "ha-menu-button") {
      button.hass = this._hass;
      button.narrow = this._narrow;
    }
  }

  _setMenuOpen(open) {
    const toggle = this.shadowRoot.querySelector(".menu-toggle");
    const list = this.shadowRoot.getElementById("primary-menu");
    if (!toggle || !list) {
      return;
    }
    toggle.setAttribute("aria-expanded", String(open));
    list.hidden = !open;
    if (open) {
      const current = list.querySelector('a[aria-current="page"]') || list.querySelector("a");
      if (current) {
        current.focus();
      }
    }
  }

  _onClick(event) {
    const target = event.target instanceof Element ? event.target : null;
    const option = target ? target.closest("[data-combo-option]") : null;
    if (option) {
      const own = { "asset:device": "device_id", "asset:tracker": "tracker_id" }[option.dataset.comboOption];
      if (own) {
        if (!this._assetState()?.pending) {
          this._draftAsset({ [own]: option.dataset.value });
          this._render();
          this._focusQuietly(`[data-combo-input="${option.dataset.comboOption}"]`, "#main-heading");
        }
        return;
      }
      if (this._form && !this._form.pending) {
        this._chooseOption(option.dataset.comboOption, option.dataset.value);
      }
      return;
    }
    // A click on a search field opens its choices even when it already has focus (after a
    // choice, focus stays in the field with the list closed, so no focusin follows).
    const comboInput = target ? target.closest("[data-combo-input]") : null;
    if (comboInput) {
      this._openComboField(comboInput);
      return;
    }
    const action = target ? target.closest("[data-action]") : null;
    if (action) {
      if (action.dataset.action === "toggle-menu") {
        this._setMenuOpen(action.getAttribute("aria-expanded") !== "true");
      } else if (action.dataset.action === "open-assist") {
        openAssist(this);
      } else if (action.dataset.action === "toggle-section") {
        // Shows or hides one Framework section in place, without a re-render: inputs keep
        // their focus, values and unsaved state, and nothing is saved or cancelled.
        const key = action.dataset.sectionKey;
        const open = this._collapsed.has(key);
        if (open) {
          this._collapsed.delete(key);
        } else {
          this._collapsed.add(key);
        }
        applySectionState(action, open);
      } else if (action.dataset.action === "activity-details") {
        this._showActivity(Number(action.dataset.index));
      } else if (action.dataset.action === "retry") {
        this._appInfoLoaded = this._load();
      } else if (action.dataset.action === "reload-data") {
        this._loadData();
      } else if (action.dataset.action === "add-place") {
        this._openAreaDialog("create");
      } else if (action.dataset.action === "edit-area") {
        this._openAreaDialog("update", action.dataset.areaId);
      } else if (action.dataset.action === "open-combo") {
        // The picker's drop-down arrow: open the choices to replace this resource.
        const input = this.shadowRoot.querySelector(`input[data-combo-input="${CSS.escape(action.dataset.comboKey)}"]`);
        if (input) {
          input.focus();
          this._openComboField(input);
        }
      } else if (action.dataset.action === "open-merge" || action.dataset.action === "open-unmerge") {
        this._notice = null;
        this._merge =
          action.dataset.action === "open-merge"
            ? { mode: "merge", selected: [], name: "", pending: false, error: null }
            : { mode: "unmerge", selected: null, plan: null, destinations: {}, pending: false, error: null };
        this._render();
        this._focus(".merge-form h2");
      } else if (
        action.dataset.action === "voice-consent" ||
        action.dataset.action === "voice-retry"
      ) {
        this._voiceAction(
          action.dataset.action,
          action.dataset.personId,
          action.dataset.decision ?? null,
          action.dataset.forName ?? null,
        );
      } else if (action.dataset.action === "tracker-confirm") {
        const id = action.dataset.entityId;
        const held = this._currentPerson()?.tracker_evidence?.trackers?.find((t) => t.entity_id === id);
        this._saveTrackers([{ entity_id: id, reliability: held?.reliability ?? SUGGESTED_RELIABILITY }]);
      } else if (action.dataset.action === "trackers-save") {
        this._saveTrackers();
      } else if (action.dataset.action === "trackers-cancel") {
        this._discardTrackers();
        this._focus("input[data-tracker-name]");
      } else if (action.dataset.action === "follow-stop") {
        this._stopFollowing();
      } else if (action.dataset.action === "playlist-save") {
        this._savePlaylist();
      } else if (action.dataset.action === "playlist-cancel") {
        this._discardPlaylist();
      } else if (action.dataset.action === "learning-save") {
        this._saveLearning();
      } else if (action.dataset.action === "learning-cancel") {
        this._discardLearning();
        this._focus("input[data-voice-learn]");
      } else if (action.dataset.action === "assist-pin-save") {
        this._savePin(this._pin?.draft?.pin ?? "");
      } else if (action.dataset.action === "assist-pin-remove") {
        this._savePin(null);
      } else if (action.dataset.action === "assist-add") {
        this._addToAssist();
      } else if (action.dataset.action === "voice-enroll") {
        this._openVoiceEnrollment(action.dataset.personId);
      } else if (action.dataset.action === "voice-test") {
        this._openVoiceTest(action.dataset.personId);
      } else if (action.dataset.action === "care-save") {
        this._careAction(action);
      } else if (action.dataset.action === "care-grant") {
        this._careGrant(action);
      } else if (action.dataset.action.startsWith("concierge-")) {
        this._conciergeAction(action);
      } else if (action.dataset.action.startsWith("security-levels-")) {
        this._levelsAction(action.dataset.action);
      } else if (action.dataset.action === "reset-setup") {
        this._resetSetup(action.dataset.personId);
      } else if (action.dataset.action.startsWith("asset-")) {
        this._assetAction(action);
      } else if (action.dataset.action === "label-remove") {
        this._setLabel(action.dataset.target, action.dataset.label, false);
      } else if (action.dataset.action === "label-make") {
        this._makeLabel(action.dataset.target);
      } else if (action.dataset.action.startsWith("settings-")) {
        this._settingsAction(action);
      } else if (action.dataset.action === "add-person") {
        this._openPersonDialog("create");
      } else if (action.dataset.action === "edit-person") {
        this._openPersonDialog(action.dataset.mode === "self" ? "self" : "update", action.dataset.personId);
      } else if (action.dataset.action === "cancel-merge") {
        this._merge = null;
        this._render();
        this._focus(`[data-action="open-merge"]`);
      } else if (action.dataset.action === "save-interaction") {
        this._saveInteraction();
      } else if (action.dataset.action === "save-environment") {
        this._saveEnvironment();
      } else if (action.dataset.action === "save-postures") {
        this._savePostures();
      } else if (action.dataset.action === "add-group") {
        this._editForm((form) => ({ groups: addGroup(form.groups) }));
        this._focus(`input[data-group-name="${this._form.groups.length - 1}"]`);
      } else if (action.dataset.action === "remove-group") {
        this._removeGroup(action.dataset.group);
      } else if (action.dataset.action === "remove-group-target") {
        // The gray X: clears one resource from this card's unsaved draft only.
        if (this._form && !this._form.pending) {
          const { group, index } = action.dataset;
          this._editForm((form) => ({ groups: removeGroupTarget(form.groups, group, index), saved: null }));
          this._focusQuietly(`input[data-combo-input="gr:${group}:${index}"]`, `input[data-combo-input="gt:${group}"]`);
        }
      } else if (action.dataset.action === "remove-group-label") {
        const { group, label } = action.dataset;
        this._editForm((form) => ({ groups: toggleGroupLabel(form.groups, group, label, false) }));
        this._focus(`input[data-combo-input="gl:${group}"]`);
      }
      return;
    }
    const field = target ? target.closest(".picker-field") : null;
    if (field && !target.closest("button")) {
      const input = field.querySelector("input");
      if (input) {
        input.focus();
        this._openComboField(input);
      }
      return;
    }
    const link = target ? target.closest("a[data-nav]") : null;
    if (!link || event.defaultPrevented || event.button !== 0) {
      return;
    }
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    event.preventDefault();
    const href = link.getAttribute("href");
    // Tabs, breadcrumbs, Place cards and every other panel link: a departure that would
    // leave unsaved input asks first (DL-223 clauses 4 and 5); otherwise it goes at once.
    this._guard.leave(() => navigate(href), { sources: this._departing(this._routePathOf(href)), returnFocus: link });
  }

  // The panel route path of a link (null when it leaves the panel).
  _routePathOf(href) {
    const prefix = this._route?.prefix ?? "/htbw";
    if (href === prefix) {
      return "";
    }
    return href.startsWith(`${prefix}/`) ? href.slice(prefix.length) : null;
  }

  // The surfaces a move to `path` (a panel route path, or null for outside the panel)
  // would leave. Room Setup is left unless the move stays on the same Place's Setup tab;
  // the Merge and Unmerge forms unless it stays on the Places list; caretaker permissions
  // being chosen unless it stays on the same Person. The same page is no
  // departure. The Area and Person dialogs stay open over any panel view, so only leaving
  // the panel leaves them.
  _departing(path) {
    if (path !== null && this._route && path === this._route.path) {
      return [];
    }
    const target = path === null ? null : parseRoute(path);
    const places = Boolean(target?.valid) && target.destination === "places";
    const sources = [];
    const staysInSetup =
      places && this._form && target.subjectId === this._form.areaId && currentPerspective(target)?.key === "setup";
    const staysInSettings = Boolean(target?.valid) && dataKeyFor(target) === "settings" && this._data.key === "settings";
    // What is a Person's own stays with the other input on their page.
    const person = this._currentPerson();
    const samePerson = Boolean(target?.valid) && target.destination === "people" && person && target.subjectId === person.person_id;
    if (!staysInSetup && !staysInSettings && !samePerson) {
      sources.push(this._setupSource);
    }
    if (!(places && target.subjectId === null)) {
      sources.push(this._mergeSource);
    }
    // Caretaker permissions being chosen (DL-233) stay while the same Person is shown.
    if (!samePerson) {
      sources.push(this._careSource, this._trackerSource, this._learningSource);
    }
    // So does how sure to be who asks, while the same Place's Setup tab, Person or Guest is shown.
    const samePage = target !== null && dataKeyFor(target) === this._data.key;
    if (!samePage || (places && currentPerspective(target)?.key !== "setup")) {
      sources.push(this._levelsSource);
    }
    // An Asset's input stays while its own page is shown; the Add page's while it is.
    if (!samePage || (target.destination === "assets" && this._data.key === "assets" && target.subjectId !== NEW_ASSET)) {
      sources.push(this._assetSource);
    }
    const concierge = this._conciergeSubject();
    if (!(Boolean(target?.valid) && target.destination === "people" && concierge && dataKeyFor(target) === concierge.key)) {
      sources.push(this._conciergeSource, this._playlistSource);
    }
    if (!(Boolean(target?.valid) && dataKeyFor(target) === "settings")) {
      sources.push(...Object.values(this._settingsSources));
    }
    if (path === null && this._areaDialog?.leaveSource) {
      sources.push(this._areaDialog.leaveSource);
    }
    if (path === null && this._personDialog?.leaveSource) {
      sources.push(this._personDialog.leaveSource);
    }
    return sources;
  }

  // Browser Back and Forward, and any other route change Home Assistant hands the panel:
  // the URL has already changed. If the move would leave unsaved input, the previous URL is
  // put back (Home Assistant's own navigation convention: the History API and
  // location-changed) and the household is asked; the move is then made only after Save
  // and leave succeeds or after Discard changes.
  _holdRoute(route) {
    if (!route || !this._route || this._routeKey === null || this._route.prefix !== route.prefix) {
      return false;
    }
    const sources = this._departing(route.path);
    if (this._guard.dirtySources(sources).length === 0) {
      return false;
    }
    const target = `${route.prefix}${route.path}`;
    if (typeof history.replaceState === "function") {
      history.replaceState(null, "", `${this._route.prefix}${this._route.path}`);
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: true } }));
    }
    this._guard.leave(() => navigate(target), { sources });
    return true;
  }

  _onChange(event) {
    const target = event.target;
    if (!(target instanceof Element)) {
      return;
    }
    if (this._merge && !this._merge.pending && this._onMergeChange(target)) {
      return;
    }
    if (target.matches("[data-asset-file]")) {
      this._onAssetFile(target.files?.[0]);
      return;
    }
    if (target.matches("[data-asset-papers]")) {
      const form = target.dataset.assetPapers;
      this._changePapers(form, (papers) => papersWith(form, papers, target.files ?? []));
      return;
    }
    if (target.matches("[data-asset-paper]")) {
      this._changePapers(target.dataset.form, (papers) => papers.map((one, index) => (index === Number(target.dataset.assetPaper) ? { ...one, type: target.value } : one)));
      return;
    }
    if (target.matches("[data-asset-caretaker], [data-asset-check], select[data-asset-field]")) {
      this._onAssetChange(target);
      return;
    }
    if (target.matches("select[data-assets-filter], select[data-assets-sort]")) {
      const { assetsFilter } = target.dataset;
      this._assetList = assetsFilter
        ? assetListWith(this._data.state.data, this._assetList, { [assetsFilter]: target.value })
        : { ...this._assetList, sort: target.value, down: false };
      this._renderKeepingFocus();
      return;
    }
    if (target.matches("select[data-label-add]")) {
      this._setLabel(target.dataset.labelAdd, target.value, true);
      return;
    }
    if (this._onCareChange(target)) {
      return;
    }
    if (target.matches("select[data-concierge-voice]")) {
      if (this._concierge && !this._concierge.pending) {
        this._concierge = { ...this._concierge, draft: { ...this._concierge.draft, voice: target.value }, saved: false };
        this._render();
        this._focus("[data-concierge-voice]");
      }
      return;
    }
    if (target.matches("select[data-my-playlist]")) {
      if (this._playlist && !this._playlist.pending) {
        this._draftPlaylist({ uri: target.value });
        this._render();
        this._focus("[data-my-playlist]");
      }
      return;
    }
    if (target.matches("select[data-music-follow]")) {
      if (this._playlist && !this._playlist.pending) {
        this._draftPlaylist({ follow_after: { ...this._playlist.draft?.follow_after, [target.dataset.musicFollow]: Number(target.value) } });
        this._render();
        this._focus(`[data-music-follow="${target.dataset.musicFollow}"]`);
      }
      return;
    }
    if (target.matches("input[data-music-share]")) {
      if (this._playlist && !this._playlist.pending) {
        this._draftPlaylist({ share_taste: target.checked });
        this._renderKeepingFocus();
        this._guard.sync();
      }
      return;
    }
    if (target.matches("input[data-music-talk]")) {
      if (this._playlist && !this._playlist.pending) {
        this._draftPlaylist({ talk: { ...this._playlist.draft?.talk, [target.dataset.musicTalk]: target.checked } });
        this._renderKeepingFocus();
        this._guard.sync();
      }
      return;
    }
    if (target.matches("input[data-concierge-tick]")) {
      if (this._concierge && !this._concierge.pending) {
        this._concierge = { ...this._concierge, draft: { ...this._concierge.draft, [target.dataset.conciergeTick]: target.checked }, saved: false };
        this._renderKeepingFocus();
        this._guard.sync();
      }
      return;
    }
    if (this._onTrackerChange(target)) {
      return;
    }
    if (this._onLevelChange(target)) {
      return;
    }
    if (this._onSettingsChange(target)) {
      return;
    }
    if (target.matches("input[data-volume]")) {
      this._changeVolume(target.dataset.volume, target.value, target.dataset.volumeSpeaker ?? null);
      return;
    }
    if (target.matches("input[data-light-level]")) {
      this._changeLight(target.dataset.lightLevel, { level: target.value });
      return;
    }
    if (target.matches("input[data-light-color]")) {
      this._changeLight(target.dataset.lightColor, { color: target.value });
      return;
    }
    if (target.matches("select[data-posture-select]")) {
      this._changePosture(target.value);
      return;
    }
    if (!this._form || this._form.pending) {
      return;
    }
    this._onFormChange(target);
  }

  _onMergeChange(target) {
    const data = this._data.state.data;
    if (target.matches("input[data-merge-area]") && this._merge.mode === "merge") {
      const id = target.dataset.mergeArea;
      const selected = toggleSelection(this._merge.selected, id);
      // Only Areas still eligible stay selected (the first selection sets the Floor).
      const eligible = mergeEligible(data, selected.slice(0, 1));
      this._merge = { ...this._merge, selected: selected.filter((a) => eligible.has(a)), error: null };
      this._render();
      this._focus(`input[data-merge-area="${id}"]`);
      return true;
    }
    if (target.matches("input[data-merge-name]")) {
      this._merge = { ...this._merge, name: target.value };
      return true;
    }
    if (target.matches("input[data-unmerge]") && this._merge.mode === "unmerge") {
      const id = target.dataset.unmerge;
      if (target.checked) {
        this._loadUnmergePlan(id);
      } else {
        this._merge = { ...this._merge, selected: null, plan: null, destinations: {} };
        this._render();
      }
      this._focus(`input[data-unmerge="${id}"]`);
      return true;
    }
    if (target.matches("select[data-destination]")) {
      const destinations = { ...this._merge.destinations, [target.dataset.destination]: target.value };
      this._merge = { ...this._merge, destinations, error: null };
      this._render();
      this._focus(`select[data-destination="${CSS.escape(target.dataset.destination)}"]`);
      return true;
    }
    return false;
  }

  // Selectors and Show all keep their state in the form, so a re-render (or a reload of
  // the Place) never loses an unsaved choice. After a pick from an Add another selector,
  // the next one starts with its own Show all off (Owner decision, #226).
  _onFormChange(target) {
    if (target.matches("input[data-posture-enabled]")) {
      this._editForm(() => ({ postures: target.checked, saved: null }));
      this._focus("#posture-enabled");
      return;
    }
    if (target.matches("select[data-posture-choice]")) {
      this._editForm(() => ({ postureChoice: target.value || undefined, saved: null }));
      this._focus("#posture-choice");
      return;
    }
    if (target.matches("input[data-show-all]")) {
      const key = target.dataset.showAll;
      this._editForm((form) => ({ showAll: { ...(form.showAll ?? {}), [key]: target.checked } }));
      this._focus(`input[data-show-all="${key}"]`);
    } else if (target.matches("input[data-merged-name]")) {
      this._form = { ...this._form, name: target.value };
    } else if (target.matches("input[data-group-name]")) {
      this._editForm((form) => ({ groups: setGroupName(form.groups, target.dataset.groupName, target.value) }));
    } else if (target.matches("input[data-group-also]")) {
      this._editForm((form) => ({ groups: setGroupAlso(form.groups, target.dataset.groupAlso, target.value) }));
    } else if (target.matches("select[data-group-capability]")) {
      const index = target.dataset.groupCapability;
      this._editForm((form) => ({ groups: setGroupCapability(form.groups, index, target.value) }));
      this._focus(`select[data-group-capability="${index}"]`);
    }
  }

  // --- Searchable selectors (combobox.js) ---------------------------------------------
  // Typing filters the options in place, so focus and the caret are never disturbed;
  // only choosing an option changes the form, and then the panel re-renders.

  _combo(element) {
    const root = element.closest("[data-combo]");
    if (!root) {
      return null;
    }
    return {
      root,
      key: root.dataset.combo,
      input: root.querySelector("[data-combo-input]"),
      list: root.querySelector('[role="listbox"]'),
    };
  }

  _visibleOptions(combo) {
    return [...combo.list.querySelectorAll('[role="option"]')].filter((option) => !option.hidden);
  }

  _filterCombo(combo) {
    // A single-value selector showing its selected name lists every option.
    const selectedLabel = combo.root.dataset.selectedLabel;
    const query = selectedLabel !== undefined && combo.input.value === selectedLabel ? "" : combo.input.value;
    const words = normalizeQuery(query);
    let shown = 0;
    for (const option of combo.list.querySelectorAll('[role="option"]')) {
      option.hidden = !words.every((word) => option.dataset.search.includes(word));
      shown += option.hidden ? 0 : 1;
    }
    combo.list.querySelector(".combo-empty").hidden = shown > 0;
    this._setActive(combo, null);
  }

  _openCombo(combo, open) {
    combo.list.hidden = !open;
    combo.input.setAttribute("aria-expanded", String(open));
    if (!open) {
      this._setActive(combo, null);
    }
  }

  _setActive(combo, id) {
    for (const option of combo.list.querySelectorAll('[role="option"]')) {
      const active = option.id === id;
      option.classList.toggle("active", active);
      option.setAttribute("aria-selected", String(active));
      if (active) {
        option.scrollIntoView({ block: "nearest" });
      }
    }
    if (id) {
      combo.input.setAttribute("aria-activedescendant", id);
    } else {
      combo.input.removeAttribute("aria-activedescendant");
    }
  }

  // A Room Interaction role's new default ("field|id"); choosing what is saved is no change.
  _chooseRole(fn, value) {
    const place = this._data.state.data;
    const at = value.indexOf("|");
    const choice = value === TOGETHER ? { together: true } : { field: value.slice(0, at), id: value.slice(at + 1) };
    this._editForm((form) => {
      const defaults = { ...(form.defaults ?? {}) };
      if (sameAsSaved(place, fn, choice)) {
        delete defaults[fn];
      } else {
        defaults[fn] = choice;
      }
      return { defaults, saved: null };
    });
    this._focusQuietly(`[data-combo-input="role:${fn}"]`, `[data-action="save-interaction"]`);
  }

  // A source among several. Choosing what is already in effect (the native setting, or the
  // recorded Primary Authority) is no change.
  _chooseEnvironment(purpose, id) {
    const place = this._data.state.data;
    const baseline = environmentBaseline(place, purpose);
    this._editForm((form) => {
      const environment = { ...(form.environment ?? {}) };
      if (id === baseline) {
        delete environment[purpose];
      } else {
        environment[purpose] = id;
      }
      return { environment, saved: null };
    });
    this._focusQuietly(`[data-combo-input="env:${purpose}"]`, `[data-action="save-environment"]`);
  }

  _chooseOption(key, value) {
    const [kind, index, row] = key.split(":");
    if (kind === "gr") {
      // Replace one assigned resource in this card's draft; Save persists it.
      this._editForm((form) => ({ groups: setGroupTarget(form.groups, index, row, value), saved: null }));
      this._focusQuietly(`input[data-combo-input="${CSS.escape(key)}"]`, `[data-save-group="${index}"]`);
      return;
    }
    if (kind === "role") {
      this._chooseRole(index, value);
      return;
    }
    if (kind === "env") {
      this._chooseEnvironment(index, value);
      return;
    }
    if (kind === "gt") {
      this._editForm((form) => ({
        groups: setGroupTarget(form.groups, index, "new", value),
        showAll: { ...(form.showAll ?? {}), [`group:${index}`]: false },
      }));
    } else if (kind === "gl") {
      this._editForm((form) => ({ groups: toggleGroupLabel(form.groups, index, value, true) }));
    }
    const input = this.shadowRoot.querySelector(`input[data-combo-input="${CSS.escape(key)}"]`);
    if (input) {
      input.focus();
      this._openCombo(this._combo(input), false);
    }
  }

  _onInput(event) {
    const target = event.target;
    if (target instanceof Element && target.matches("input[data-settings-rename], input[data-settings-new]")) {
      this._settingsName(target);
      return;
    }
    if (target instanceof Element && target.matches("input[data-settings-care]")) {
      this._settingsCare(target);
      return;
    }
    if (target instanceof Element && target.matches("textarea[data-asset-objection]")) {
      this._proposal = { ...this._proposal, objection: target.value };
      const send = this.shadowRoot.querySelector('[data-action="asset-challenge-send"]');
      if (send) {
        send.disabled = !target.value.trim();
      }
      return;
    }
    if (target instanceof Element && target.matches("input[data-asset-field], textarea[data-asset-field]")) {
      this._onAssetInput(target);
      return;
    }
    if (target instanceof Element && target.matches("input[data-asset-answer]")) {
      this._onAssetAnswer(target);
      return;
    }
    if (target instanceof Element && target.matches("input[data-assets-query]")) {
      // Only the results change, so typing keeps its place.
      this._assetList = { ...this._assetList, query: target.value };
      this.shadowRoot.getElementById("asset-results").innerHTML = renderAssetResults(this._data.state.data, this._assetList).value;
      return;
    }
    if (target instanceof Element && target.matches("input[data-label-new]")) {
      this._making = { target: target.dataset.labelNew, name: target.value };
      return;
    }
    if (target instanceof Element && target.matches("input[data-assist-pin]")) {
      this._onPinInput(target);
      return;
    }
    if (target instanceof Element && target.matches("input[data-tracker-name]")) {
      this._onTrackerInput(target);
      return;
    }
    if (target instanceof Element && target.matches("textarea[data-concierge-text], input[data-concierge-text]")) {
      this._onConciergeInput(target);
      return;
    }
    if (target instanceof Element && target.matches("input[data-group-name], input[data-group-also]")) {
      this._syncGroupSave(target);
      return;
    }
    if (target instanceof Element && target.matches("input[data-merged-name]")) {
      this._syncMergedName(target);
      return;
    }
    if (target instanceof Element && target.matches("input[data-merge-name]") && this._merge && !this._merge.pending) {
      this._merge = { ...this._merge, name: target.value };
      this._guard.sync();
      return;
    }
    if (!(target instanceof Element) || !target.matches("[data-combo-input]")) {
      return;
    }
    const combo = this._combo(target);
    this._filterCombo(combo);
    this._openCombo(combo, true);
  }

  _onFocusIn(event) {
    const target = event.target;
    // DEC-15 (WP-11): a tab focused by keyboard is brought fully into view inside the
    // header's tab scroller; the browser alone leaves a partly visible tab clipped.
    if (target instanceof Element && target.matches(".app-header:not(.narrow) nav.primary a")) {
      target.scrollIntoView({ block: "nearest", inline: "nearest" });
      return;
    }
    if (target instanceof Element && target.matches("[data-combo-input]")) {
      const combo = this._combo(target);
      if (this._quiet) {
        return;
      }
      if (combo.root.dataset.selectedLabel !== undefined) {
        target.select(); // Typing replaces the shown name with a search.
      }
      this._filterCombo(combo);
      this._openCombo(combo, true);
    }
  }

  // Opens a focused search field's closed list, filtered by what it shows; an open list
  // is left as it is. Disabled fields never open.
  _openComboField(input) {
    const combo = this._combo(input);
    if (!combo || input.disabled || !combo.list.hidden || this.shadowRoot.activeElement !== input) {
      return;
    }
    this._filterCombo(combo);
    this._openCombo(combo, true);
  }

  _onFocusOut(event) {
    const target = event.target;
    if (!(target instanceof Element) || !target.matches("[data-combo-input]")) {
      return;
    }
    const combo = this._combo(target);
    if (!(event.relatedTarget instanceof Element) || !combo.root.contains(event.relatedTarget)) {
      this._openCombo(combo, false);
      // Leaving a single-value selector without choosing keeps what it showed.
      if (combo.root.dataset.selectedLabel !== undefined) {
        combo.input.value = combo.root.dataset.selectedLabel;
      }
    }
  }

  _onComboKeydown(event) {
    const combo = this._combo(event.target);
    if (!combo) {
      return false;
    }
    const key = event.key;
    if (["ArrowDown", "ArrowUp", "Home", "End"].includes(key) && (key.startsWith("Arrow") || !combo.list.hidden)) {
      event.preventDefault();
      this._openCombo(combo, true);
      const ids = this._visibleOptions(combo).map((option) => option.id);
      this._setActive(combo, nextActive(ids, combo.input.getAttribute("aria-activedescendant"), key));
      return true;
    }
    if (key === "Enter") {
      const active = combo.input.getAttribute("aria-activedescendant");
      const option = active ? this.shadowRoot.getElementById(active) : null;
      event.preventDefault(); // Never submits the form from a search field.
      if (option && !option.hidden) {
        this._chooseOption(combo.key, option.dataset.value);
      }
      return true;
    }
    if (key === "Escape" && !combo.list.hidden) {
      event.preventDefault();
      event.stopPropagation();
      this._openCombo(combo, false);
      return true;
    }
    return false;
  }

  _editForm(change) {
    const place = this._formPlace();
    if (!this._form || !place) {
      return;
    }
    // Groups become a draft only when a change touches them, so a save elsewhere still
    // shows the saved vocabulary.
    const current = { ...this._form, groups: this._form.groups ?? startGroups(place) };
    this._form = { ...this._form, ...change(current), error: null };
    this._render();
  }

  // Focus a single-value selector after a choice without reopening its list; else the
  // fallback (the next control the household needs).
  _focusQuietly(selector, fallback) {
    const element = this.shadowRoot.querySelector(selector) ?? this.shadowRoot.querySelector(fallback);
    if (element) {
      this._quiet = true;
      element.focus();
      this._quiet = false;
    }
  }

  _focus(selector) {
    const element = this.shadowRoot.querySelector(selector);
    if (element) {
      element.focus();
    }
    return element ?? null;
  }

  _onKeydown(event) {
    if (event.target instanceof Element && event.target.matches("[data-combo-input]") && this._onComboKeydown(event)) {
      return;
    }
    if (event.key !== "Escape") {
      return;
    }
    const toggle = this.shadowRoot.querySelector(".menu-toggle");
    if (toggle && toggle.getAttribute("aria-expanded") === "true") {
      this._setMenuOpen(false);
      toggle.focus();
    }
  }
}

if (!customElements.get("htbw-panel")) {
  customElements.define("htbw-panel", HtbwPanel);
}
