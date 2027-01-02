// Calls from the BehavesWell Core panel to Home Assistant (Issue #226). Every call uses
// the panel's authenticated hass connection; the backend enforces authorization.

export function listPlaces(hass) {
  return hass.callWS({ type: "htbw/places/list" });
}

export function getPlace(hass, areaId) {
  return hass.callWS({ type: "htbw/places/get", area_id: areaId });
}

// --- People (WP-20, CAP-020; DL-31, DL-166) ------------------------------------------------
// Home Assistant's own People, read live by the backend; nothing is copied.

export function listPeople(hass) {
  return hass.callWS({ type: "htbw/people/list" });
}

export function getPerson(hass, personId) {
  return hass.callWS({ type: "htbw/people/get", person_id: personId });
}

// The caller's own Voice Identity consent and voice data (WP-21, DL-56). Each resolves with
// the Person again; the backend refuses anyone but the Person themselves.
export function decideVoiceConsent(hass, personId, decision) {
  return hass.callWS({ type: "htbw/people/voice_identity/consent", person_id: personId, decision });
}

// What changed on the Person's Device Trackers card, saved together (DL-271, DL-287): for each
// tracker its name, and how reliable it is, or null to stop it helping to recognize them.
export function saveTrackers(hass, personId, changes) {
  return hass.callWS({ type: "htbw/people/tracker_evidence/save", person_id: personId, changes });
}

// Whether a Person's everyday requests may join their voiceprint (DL-297).
export function saveVoiceLearning(hass, personId, on) {
  return hass.callWS({ type: "htbw/people/voice_learning/save", person_id: personId, on });
}

// A Person's PIN for shared screens, or null to remove it (DL-287). The answer never has it.
export function savePin(hass, personId, pin) {
  return hass.callWS({ type: "htbw/people/pin/save", person_id: personId, pin });
}

// Adds BehavesWell Core to Home Assistant's assistants (DL-286); answers where it stands.
export function addToAssist(hass) {
  return hass.callWS({ type: "htbw/assist/add" });
}

// The ten recordings go to Home Assistant once, after the last phrase, and nowhere else
// (WP-22). An HTTP request, because they are larger than one websocket message may be.
// The ten recordings, or null to finish with the ten the App saved (DL-264).
// ``microphones`` names what each was recorded with, where the browser says (DL-144).
export function enrollVoice(hass, personId, recordings, microphones = []) {
  const named = recordings && microphones.some(Boolean) ? { microphones } : {};
  return postEnrollment(hass, { person_id: personId, ...(recordings ? { recordings, ...named } : { saved: true }) });
}

// Has a voice assistant prompt for one phrase and record it (DL-267). Answers {captured}, which
// stands for the recording: the sound stays in Home Assistant and never comes to this page.
export function captureVoicePhrase(hass, personId, index, assistant) {
  return hass.callWS({ type: "htbw/people/voice_identity/capture", person_id: personId, index, assistant });
}

// The household voice accuracy test (DL-270). Agreeing comes first and answers with what was read
// before; each command is recorded by the voice assistant and scored by the App, and neither the
// sound nor a score comes to this page.
export function agreeToVoiceTest(hass, personId) {
  return hass.callWS({ type: "htbw/people/voice_accuracy/agree", person_id: personId });
}

export function readTestCommand(hass, personId, { command, distance }, assistant) {
  return hass.callWS({ type: "htbw/people/voice_accuracy/capture", person_id: personId, command, distance, assistant });
}

export function getVoiceTest(hass, personId) {
  return hass.callWS({ type: "htbw/people/voice_accuracy/results", person_id: personId });
}

export function deleteVoiceTest(hass, personId) {
  return hass.callWS({ type: "htbw/people/voice_accuracy/delete", person_id: personId });
}

// Adds the commands read to the voiceprint, or takes out everything that was added (DL-292).
export function keepVoiceTraining(hass, personId) {
  return hass.callWS({ type: "htbw/people/voice_accuracy/keep", person_id: personId });
}

export function resetVoiceTraining(hass, personId) {
  return hass.callWS({ type: "htbw/people/voice_accuracy/reset", person_id: personId });
}

// One phrase, saved by the App so the enrollment can be finished later (DL-264).
export function saveVoicePhrase(hass, personId, index, recording, microphone = null) {
  return postEnrollment(hass, { person_id: personId, index, recording, ...(microphone ? { microphone } : {}) });
}

async function postEnrollment(hass, request) {
  const response = await hass.fetchWithAuth("/api/htbw/voice_enrollment", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  let body = null;
  try {
    body = await response.json();
  } catch {
    // No answer in the expected form: reported below as a failure.
  }
  if (!response.ok || !body?.person) {
    throw { code: body?.code ?? "enrollment_failed_unknown" };
  }
  return body.person;
}

export function retryVoiceDeletion(hass, personId) {
  return hass.callWS({ type: "htbw/people/voice_identity/retry_deletion", person_id: personId });
}

// Person Setup designations, caretaker relationships and their permissions (WP-21, DL-231,
// DL-233, DL-235). Administrators only; each resolves with the Person again. Assigning a
// caretaker makes them responsible for the Person's consent, and gives nothing else.
// ``confirmed`` names the access review the administrator confirmed (DL-239 clause 8).
export function updatePersonSetup(hass, personId, changes, confirmed = null) {
  return hass.callWS({ type: "htbw/people/setup/update", person_id: personId, ...changes, ...(confirmed ? { confirmed_review: confirmed } : {}) });
}

export function assignCaretaker(hass, personId, caretakerId) {
  return hass.callWS({ type: "htbw/people/caretakers/assign", person_id: personId, caretaker_id: caretakerId });
}

export function setCaretakerPermissions(hass, personId, relationshipId, operations) {
  return hass.callWS({
    type: "htbw/people/caretakers/permissions",
    person_id: personId,
    relationship_id: relationshipId,
    operations,
  });
}

export function revokeCaretaker(hass, personId, relationshipId) {
  return hass.callWS({ type: "htbw/people/caretakers/revoke", person_id: personId, relationship_id: relationshipId });
}

// --- Entire Home > Setup: household roles and function permissions (DL-235) --------------------
// Administrators only, enforced by the backend. The save resolves with the settings again.
export function getSettings(hass) {
  return hass.callWS({ type: "htbw/settings/roles/get" });
}

export function saveSettings(hass, { adds, renames, retires, permissions, eligibility, placements, confirms, accept, learning }, confirmed = null) {
  return hass.callWS({ type: "htbw/settings/roles/save", adds, renames, retires, permissions, eligibility: eligibility ?? {}, ...(confirms && Object.keys(confirms).length ? { confirms } : {}), ...(placements ? { placements } : {}), ...(accept?.length ? { accept } : {}), ...(learning && Object.keys(learning).length ? { learning } : {}), ...(confirmed ? { confirmed_review: confirmed } : {}) });
}

// Refresh Capabilities (administrators; DL-237): resolves with what changed and the settings.
export function refreshCapabilities(hass) {
  return hass.callWS({ type: "htbw/settings/capabilities/refresh" });
}

// What belongs to the Home (DL-243, DL-247): its whole vocabulary, or its AI source; resolves
// with the settings.
// ``moveAgents`` is the household's confirmation that a new AI source moves the agents.
export function saveHomeResources(hass, { changes }, { moveAgents = false } = {}) {
  const message = { type: "htbw/settings/home/save", changes };
  if (moveAgents) {
    message.move_agents = true;
  }
  return hass.callWS(message);
}

// A Person's Concierge settings, or Guest's when personId is null (administrators; DL-243).
export function getConcierge(hass, personId) {
  return hass.callWS({ type: "htbw/concierge/get", person_id: personId });
}

// Save changed texts (null restores the suggestion), or put them back on an agent changed or
// removed in Home Assistant (apply); resolves with the Concierge settings again.
export function saveConcierge(hass, personId, { changes = {}, apply = false }) {
  return hass.callWS({ type: "htbw/concierge/save", person_id: personId, changes, apply });
}

// A Person's playlist for "Play my playlist", or the house playlist when personId is null
// (administrators; DL-303), and every one offered (DL-301).
export function getPlaylist(hass, personId) {
  return hass.callWS({ type: "htbw/people/playlist/get", person_id: personId });
}

// ``changes``: { uri, talk, follow_after, share_taste }, any of them.
export function savePlaylist(hass, personId, changes) {
  return hass.callWS({ type: "htbw/people/playlist/save", person_id: personId, ...changes });
}

// Remove BehavesWell Setup, for the viewer's own Person (DL-228); resolves with the Person again.
export function resetPersonSetup(hass, personId) {
  return hass.callWS({ type: "htbw/people/setup/reset", person_id: personId });
}

// The viewer's own calendars, lists and mailboxes; for another Person, only that they aren't (DL-139).
export function getConnections(hass, personId) {
  return hass.callWS({ type: "htbw/people/connections/get", person_id: personId });
}

// Save the Person's own vocabulary whole; resolves with it again.
export function saveConnections(hass, personId, vocabulary) {
  return hass.callWS({ type: "htbw/people/connections/save", person_id: personId, vocabulary });
}

// How sure to be who asks by voice, for what is set up there (DL-259). ``subject`` is "home",
// "guest", "person:<id>" or "place:<id>". Administrators save; both resolve with { entries }.
export function getOperationalTrust(hass, subject) {
  return hass.callWS({ type: "htbw/operational_trust/get", subject });
}

// What is set up there, as this viewer may see it on the Overview (DL-273).
// Where a Person probably is, for as long as their page is open (DL-280). Resolves to its stop.
export function followHomePlaying(hass, _home, changed) {
  return hass.connection.subscribeMessage(changed, { type: "htbw/home/playing/subscribe" });
}

export function followPlacePresence(hass, areaId, changed) {
  return hass.connection.subscribeMessage(changed, { type: "htbw/places/room_presence/subscribe", area_id: areaId });
}

export function followRoomPresence(hass, personId, changed) {
  return hass.connection.subscribeMessage(changed, { type: "htbw/people/room_presence/subscribe", person_id: personId });
}

export function stopFollowing(hass) {
  return hass.callWS({ type: "htbw/people/follow/stop" });
}

export function getOverview(hass, subject) {
  return hass.callWS({ type: "htbw/overview/get", subject });
}

export function saveOperationalTrust(hass, subject, changes) {
  return hass.callWS({ type: "htbw/operational_trust/save", subject, changes });
}

// The Asset types card's own save (DL-329); resolves with the settings again.
export function saveAssetTypes(hass, { adds, renames, retires }) {
  return hass.callWS({ type: "htbw/settings/asset_types/save", adds, renames, retires });
}

// The Room Postures card's own save (DL-236); resolves with the settings again.
export function savePostureSettings(hass, { adds, renames, retires }) {
  return hass.callWS({ type: "htbw/settings/postures/save", adds, renames, retires });
}

// Place Setup: whether a Room uses Room Postures (administrators; DL-236).
export function setPostureParticipation(hass, areaId, enabled, postureId = null) {
  const message = { type: "htbw/places/postures/setup", area_id: areaId, enabled };
  if (postureId) {
    // A Merged Place whose Areas differ: the posture they will share (DL-238).
    message.posture_id = postureId;
  }
  return hass.callWS(message);
}

// Place Overview: change the current Room Posture. The backend decides from the signed-in
// Person's role (Room Posture: Control); it resolves with the Place's posture again.
export function setPlacePosture(hass, areaId, postureId) {
  return hass.callWS({ type: "htbw/places/postures/set", area_id: areaId, posture_id: postureId });
}

// One of a Place's three volumes (DL-300); resolves with them all as they are now.
export function setPlaceVolume(hass, areaId, volume, value, speaker = null) {
  return hass.callWS({ type: "htbw/places/volumes/set", area_id: areaId, volume, value, ...(speaker ? { speaker } : {}) });
}

// The level or the color one light comes back to (DL-305); resolves with them all.
export function setPlaceLight(hass, areaId, light, change) {
  return hass.callWS({ type: "htbw/places/lights/set", area_id: areaId, light, ...change });
}

// --- Native People and Users (DL-149 Tier 1, DL-227) ---------------------------------------
// Home Assistant's own commands, with the household's own session. Home Assistant decides
// who may use each: person/list is open to any signed-in user; person/update_own_profile
// changes only the caller's own Person; every other command here is administrator-only.
// BehavesWell keeps no copy of any of it, and a password goes only to Home Assistant.

// { storage: [...], config: [...] }: People made in the UI, and those in YAML.
export function listPersonRegistry(hass) {
  return hass.callWS({ type: "person/list" });
}

// Resolves with the new Person, including its id.
// The integrations' own names (Home Assistant's manifests), by domain.
export async function integrationNames(hass, domains) {
  const manifests = await hass.callWS({ type: "manifest/list", integrations: domains });
  return Object.fromEntries(manifests.map((manifest) => [manifest.domain, manifest.name]));
}

export function createPerson(hass, fields) {
  return hass.callWS({ type: "person/create", ...fields });
}

export function updatePerson(hass, personId, fields) {
  return hass.callWS({ type: "person/update", person_id: personId, ...fields });
}


// The caller's own name and picture (no administrator needed).
export function updateOwnProfile(hass, changes) {
  return hass.callWS({ type: "person/update_own_profile", ...changes });
}

export function listUsers(hass) {
  return hass.callWS({ type: "config/auth/list" });
}

// Resolves with { user }, including its id.
export function createUser(hass, fields) {
  return hass.callWS({ type: "config/auth/create", ...fields });
}

// Home Assistant's own sign-in (username and password) for a user.
export function createSignIn(hass, { userId, username, password }) {
  return hass.callWS({
    type: "config/auth_provider/homeassistant/create",
    user_id: userId,
    username,
    password,
  });
}

export function deleteUser(hass, userId) {
  return hass.callWS({ type: "config/auth/delete", user_id: userId });
}

// --- Native Area, Floor and Label registries (DL-149 Tier 1, DL-173) --------------------
// The Create/Update Area modal reads and writes Home Assistant's own registries with the
// household's own session: listing is open to any signed-in user; creating and updating
// require an administrator, which Home Assistant enforces (require_admin). BehavesWell
// keeps no copy of any of it.

export function listAreaRegistry(hass) {
  return hass.callWS({ type: "config/area_registry/list" });
}

export function listFloorRegistry(hass) {
  return hass.callWS({ type: "config/floor_registry/list" });
}

export function listLabelRegistry(hass) {
  return hass.callWS({ type: "config/label_registry/list" });
}

// Resolves with the new native Area, including its area_id.
export function createArea(hass, fields) {
  return hass.callWS({ type: "config/area_registry/create", ...fields });
}

// ``changes`` holds only the changed fields; Home Assistant leaves the rest unchanged.
export function updateArea(hass, areaId, changes) {
  return hass.callWS({ type: "config/area_registry/update", area_id: areaId, ...changes });
}

// Resolves with the new native Label, including its label_id.
export function createLabel(hass, fields) {
  return hass.callWS({ type: "config/label_registry/create", ...fields });
}

// Home Assistant's image upload (the image_upload integration, as its own Area dialog
// uses): POST /api/image/upload with the file, through hass.fetchWithAuth (the hass
// object reference). Resolves with the stored image, including its id. Rejects with
// { code: "picture_too_large" } for Home Assistant's 413, else { code: "picture_failed" }.
export async function uploadPicture(hass, file) {
  const body = new FormData();
  body.append("file", file);
  let response;
  try {
    response = await hass.fetchWithAuth("/api/image/upload", { method: "POST", body });
  } catch {
    throw { code: "network" };
  }
  if (response.status === 413) {
    throw { code: "picture_too_large" };
  }
  if (response.status === 401 || response.status === 403) {
    throw { code: "unauthorized" };
  }
  if (!response.ok) {
    throw { code: "picture_failed" };
  }
  return response.json();
}

// Writes the Area's Place record: create for an Area that is not a Room yet,
// update for an existing Room. Household vocabulary (DL-163) is sent only when given.
// Administrator only, enforced by the backend.
export function saveRoom(hass, { exists, areaId, selections, vocabulary, functionNames, defaults }) {
  return hass.callWS({
    type: exists ? "htbw/rooms/update" : "htbw/rooms/create",
    area_id: areaId,
    selections,
    ...(vocabulary ? { vocabulary } : {}),
    ...(functionNames ? { function_names: functionNames } : {}),
    ...(defaults && Object.keys(defaults).length ? { defaults } : {}),
  });
}

// A Merged Place's configuration; the backend stores Area-bound items with their Area.
// Omitted parts are unchanged; selections are always sent in full.
export function saveMergedPlace(hass, { mergedId, name, selections, vocabulary, functionNames, defaults }) {
  return hass.callWS({
    type: "htbw/merged_places/update",
    merged_id: mergedId,
    ...(name !== undefined ? { name } : {}),
    selections,
    ...(vocabulary ? { vocabulary } : {}),
    ...(functionNames ? { function_names: functionNames } : {}),
    ...(defaults && Object.keys(defaults).length ? { defaults } : {}),
  });
}

// Room Environment (DL-157): a native Area's Temperature or Humidity source is changed
// only through Home Assistant's own Area update, which requires an Administrator.
// BehavesWell keeps no copy; ``changes`` holds only the changed fields.
export function updateAreaEnvironment(hass, areaId, changes) {
  return updateArea(hass, areaId, changes);
}

// Environmental Primary Authority (DEC-13, DL-217): the administrator's choice for each
// changed purpose, recorded in the Place's (or Merged Place's) own record. ``authority``
// maps purpose -> entity_id; the backend checks each is commissioned and available.
export function updateEnvironmentAuthority(hass, placeId, authority) {
  return hass.callWS({ type: "htbw/places/environment/update", place_id: placeId, authority });
}

// Merge Places and Unmerge Place (DL-162). The backend enforces every merge rule.
export function createMergedPlace(hass, { areaIds, name }) {
  return hass.callWS({ type: "htbw/merged_places/create", area_ids: areaIds, name });
}

export function getUnmergePlan(hass, mergedId) {
  return hass.callWS({ type: "htbw/merged_places/unmerge_plan", merged_id: mergedId });
}

export function unmergePlace(hass, { mergedId, destinations }) {
  return hass.callWS({ type: "htbw/merged_places/unmerge", merged_id: mergedId, destinations });
}

// Assets (DL-322): who may see and change them is decided by the backend each time.
export function listAssets(hass) {
  return hass.callWS({ type: "htbw/assets/list" });
}

export function getAsset(hass, assetId) {
  return hass.callWS({ type: "htbw/assets/get", asset_id: assetId });
}

// Adds an Asset (assetId null) or changes what ``changes`` names; resolves with its page again.
// Home Assistant's own file upload: the file waits there until saving the Asset keeps it (DL-335).
export async function uploadFile(hass, file) {
  const body = new FormData();
  body.append("file", file);
  const response = await hass.fetchWithAuth("/api/file_upload", { method: "POST", body }).catch(() => null);
  if (!response?.ok) {
    throw { code: response?.status === 413 ? "asset_file_large" : "asset_file_failed" };
  }
  return (await response.json()).file_id;
}

// An address that opens one document for a minute, signed by Home Assistant.
export async function documentAddress(hass, assetId, documentId) {
  const path = `/api/htbw/assets/document/${encodeURIComponent(assetId)}/${documentId}`;
  const signed = await hass.callWS({ type: "auth/sign_path", path, expires: 60 });
  return hass.hassUrl ? hass.hassUrl(signed.path) : signed.path;
}

// One picture as an address inside this page, which stays good while the page is open.
export async function documentPicture(hass, assetId, documentId) {
  const response = await fetch(await documentAddress(hass, assetId, documentId));
  if (!response.ok) {
    throw { code: "asset_open_failed" };
  }
  return URL.createObjectURL(await response.blob());
}

export function saveAsset(hass, assetId, changes) {
  return hass.callWS({ type: "htbw/assets/save", asset_id: assetId, changes });
}

// Whether a measure that research recommends is for this household (DL-342).
export function declineAdvice(hass, key, declined) {
  return hass.callWS({ type: "htbw/assets/advice", key, declined });
}

// What the home's AI suggests about an Asset, or one that is being added (assetId null); nothing
// is saved (DL-324, DL-339). ``more``: what was ``said`` about it, and the ``photos`` to show.
export function researchAsset(hass, assetId, more = {}) {
  return hass.callWS({ type: "htbw/assets/research", asset_id: assetId, ...more });
}

// Care duties the home's AI suggests (DL-334).
export function suggestDuties(hass, assetId) {
  return hass.callWS({ type: "htbw/assets/duties", asset_id: assetId });
}

// The rows of a list for an insurer, of the chosen Assets (DL-333).
export function insuranceRows(hass, assetIds) {
  return hass.callWS({ type: "htbw/assets/insurance", asset_ids: assetIds });
}

// A care profile the home's AI proposes, or one line again after a challenge (DL-332).
export function proposeProfile(hass, assetId, challenge = null) {
  return hass.callWS({ type: "htbw/assets/profile", asset_id: assetId, ...(challenge ? { challenge } : {}) });
}

// Somebody checked an Asset after water (DL-331); resolves with its page again.
export function checkedAsset(hass, assetId) {
  return hass.callWS({ type: "htbw/assets/checked", asset_id: assetId });
}

export function removeAsset(hass, assetId) {
  return hass.callWS({ type: "htbw/assets/remove", asset_id: assetId });
}
