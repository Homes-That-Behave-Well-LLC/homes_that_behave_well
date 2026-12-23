// Merge Places and Unmerge Place (Issue #226, Slice 2; DL-162). Pure helpers.
//
// The backend enforces every rule; these helpers only decide what the Places list
// offers: a Merged Place card replaces its members' cards, checkboxes appear only on
// eligible individual Areas, and never on a Merged Place card.

// The cards for the Places list, in Home Assistant's own Area order. A Merged Place
// card stands where its first member Area would be; its members are not shown.
export function placeCards(data) {
  const merged = new Map((data.merged_places ?? []).map((m) => [m.merged_id, m]));
  const cards = [];
  const shown = new Set();
  const mergedCard = (m) => ({ ...m, kind: "merged", area_id: m.merged_id, picture: null });
  for (const place of data.places ?? []) {
    if (place.merged_id && merged.has(place.merged_id)) {
      if (!shown.has(place.merged_id)) {
        shown.add(place.merged_id);
        cards.push(mergedCard(merged.get(place.merged_id)));
      }
      continue;
    }
    cards.push({ ...place, kind: "area" });
  }
  for (const m of merged.values()) {
    if (!shown.has(m.merged_id)) {
      cards.push(mergedCard(m)); // Every member Area was deleted: still shown, never lost.
    }
  }
  return cards;
}

// Areas that may show a checkbox now: individual (never merged), on a Floor that
// exists, and on the first selected Area's Floor once one is selected.
export function mergeEligible(data, selected) {
  const floors = new Set((data.floors ?? []).map((floor) => floor.floor_id));
  const byId = new Map((data.places ?? []).map((place) => [place.area_id, place]));
  const firstFloor = selected.length ? byId.get(selected[0])?.floor_id : null;
  const eligible = new Set();
  for (const place of data.places ?? []) {
    if (place.merged_id || !floors.has(place.floor_id)) {
      continue;
    }
    if (firstFloor && place.floor_id !== firstFloor) {
      continue;
    }
    eligible.add(place.area_id);
  }
  return eligible;
}

export function toggleSelection(selected, id) {
  return selected.includes(id) ? selected.filter((item) => item !== id) : [...selected, id];
}

export function mergeProblem(selected, name) {
  if (selected.length < 2) {
    return "too_few";
  }
  return String(name ?? "").trim() ? null : "name";
}

// Every item the unmerge plan lists needs a destination before confirming.
export function unmergeReady(plan, destinations) {
  return (plan?.items ?? []).every((item) => Boolean(destinations?.[item.key]));
}

// Unsaved Changes Protection (CAP-115, DL-223): whether the open Merge or Unmerge form
// holds a choice not yet committed. A write already sent is not unsaved input.
export function mergeDirty(merge) {
  if (!merge || merge.pending) {
    return false;
  }
  if (merge.mode === "merge") {
    return (merge.selected ?? []).length > 0 || String(merge.name ?? "").trim() !== "";
  }
  return merge.mode === "unmerge" && merge.selected !== null && merge.selected !== undefined;
}
