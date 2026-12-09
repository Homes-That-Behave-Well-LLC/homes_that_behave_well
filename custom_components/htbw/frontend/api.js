// Calls from the BehavesWell Core panel to Home Assistant (Issue #226). Every call uses
// the panel's authenticated hass connection; the backend enforces authorization.

export function listPlaces(hass) {
  return hass.callWS({ type: "htbw/places/list" });
}

export function getPlace(hass, areaId) {
  return hass.callWS({ type: "htbw/places/get", area_id: areaId });
}

// Home Assistant's own Area creation (DL-149 Tier 1). Home Assistant requires an
// administrator and rejects a duplicate name; BehavesWell Core creates no Areas itself.
export function createArea(hass, name) {
  return hass.callWS({ type: "config/area_registry/create", name });
}

// Writes the existing Room subentry: create for an Area that is not a Room yet,
// update for an existing Room. Administrator only, enforced by the backend.
export function saveRoom(hass, { exists, areaId, selections }) {
  return hass.callWS({
    type: exists ? "htbw/rooms/update" : "htbw/rooms/create",
    area_id: areaId,
    selections,
  });
}
