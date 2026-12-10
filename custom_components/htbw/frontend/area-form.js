// The Create/Update Area modal's logic (Issue #226, DL-173). Pure functions, tested with
// Node's built-in runner; area-dialog.js renders them.
//
// Home Assistant's Area registry is the only record (DL-09, DL-31, DL-149): the modal
// reads the native Area, Floor and Label registries, and writes only through Home
// Assistant's administrator-only commands. An update sends only the fields that changed;
// Home Assistant leaves every field it is not sent unchanged, so the native Temperature
// and Humidity sources (DL-157), which the modal does not show, are never touched.

// Home Assistant's own Area picture value: the uploaded image at 512 x 512 (the size Home
// Assistant's Area dialog stores; the image upload integration makes it).
export const PICTURE_SIZE = 512;
export const PICTURE_TYPES = Object.freeze(["image/png", "image/jpeg", "image/gif"]);
export const PICTURE_MAX_BYTES = 10 * 1024 * 1024;

// Home Assistant's named Label colors (config/label_registry SUPPORTED_LABEL_THEME_COLORS),
// in the order its color picker lists them; a Label may also hold a #rrggbb color.
export const LABEL_COLORS = Object.freeze([
  "primary", "accent", "red", "pink", "purple", "deep-purple", "indigo", "blue", "light-blue",
  "cyan", "teal", "green", "light-green", "lime", "yellow", "amber", "orange", "deep-orange",
  "brown", "light-grey", "grey", "dark-grey", "blue-grey", "black", "white", "disabled",
]);

export function pictureUrl(imageId) {
  return `/api/image/serve/${encodeURIComponent(imageId)}/${PICTURE_SIZE}x${PICTURE_SIZE}`;
}

// Only Home Assistant's own relative URLs and http(s) URLs are shown as pictures.
export function safePictureUrl(value) {
  if (typeof value !== "string" || !value) {
    return null;
  }
  return value.startsWith("/") || /^https?:\/\//i.test(value) ? value : null;
}

// A theme color name as Home Assistant's frontend draws it, or a #rrggbb color; else null.
export function labelColor(color) {
  if (typeof color !== "string" || !color) {
    return null;
  }
  if (/^#[0-9a-f]{6}$/i.test(color)) {
    return color;
  }
  return LABEL_COLORS.includes(color) ? `var(--${color}-color)` : null;
}

// "mdi:sofa" → "sofa"; anything else (another icon set, or none) → null.
export function mdiName(icon) {
  return typeof icon === "string" && icon.startsWith("mdi:") ? icon.slice(4) : null;
}

export function emptyAreaForm() {
  return { name: "", icon: null, floor_id: null, labels: [], picture: null, aliases: [] };
}

export function areaFormFrom(entry) {
  return {
    name: entry.name ?? "",
    icon: entry.icon ?? null,
    floor_id: entry.floor_id ?? null,
    labels: [...(entry.labels ?? [])],
    picture: entry.picture ?? null,
    aliases: [...(entry.aliases ?? [])],
  };
}

// Aliases as Home Assistant keeps them: trimmed, without blanks or repeats.
export function cleanAliases(aliases) {
  const seen = new Set();
  const out = [];
  for (const alias of aliases ?? []) {
    const value = String(alias ?? "").trim();
    if (value && !seen.has(value)) {
      seen.add(value);
      out.push(value);
    }
  }
  return out;
}

// Home Assistant compares Area names case-insensitively, ignoring spaces.
export function normalizeAreaName(name) {
  return String(name ?? "").normalize("NFKC").toLocaleLowerCase().replace(/\s+/g, "");
}

const sameList = (a, b) => a.length === b.length && a.every((value, index) => value === b[index]);
const sameSet = (a, b) => a.length === b.length && a.every((value) => b.includes(value));

// The fields to send to config/area_registry/update: only those that differ from the
// native Area. Empty optional fields clear the native value (null), as Home Assistant's
// own dialog does; Labels and aliases are sent whole when they change.
export function areaChanges(entry, form) {
  const changes = {};
  const name = String(form.name ?? "").trim();
  if (name !== entry.name) {
    changes.name = name;
  }
  for (const key of ["icon", "floor_id", "picture"]) {
    const value = form[key] || null;
    if (value !== (entry[key] ?? null)) {
      changes[key] = value;
    }
  }
  if (!sameSet(form.labels ?? [], entry.labels ?? [])) {
    changes.labels = [...form.labels];
  }
  const aliases = cleanAliases(form.aliases);
  if (!sameList(aliases, cleanAliases(entry.aliases))) {
    changes.aliases = aliases;
  }
  return changes;
}

// The fields for config/area_registry/create: the name and only what was filled in.
export function createPayload(form) {
  const payload = { name: String(form.name ?? "").trim() };
  for (const key of ["icon", "floor_id", "picture"]) {
    if (form[key]) {
      payload[key] = form[key];
    }
  }
  if ((form.labels ?? []).length) {
    payload.labels = [...form.labels];
  }
  const aliases = cleanAliases(form.aliases);
  if (aliases.length) {
    payload.aliases = aliases;
  }
  return payload;
}

// What stops Create or Save, checked before Home Assistant is asked (which checks again):
// a missing name, a name another Area has, or a Floor or Label that no longer exists.
export function areaFormProblem(form, { areas = [], floors = [], labels = [], areaId = null } = {}) {
  const name = String(form.name ?? "").trim();
  if (!name) {
    return "name_required";
  }
  const key = normalizeAreaName(name);
  if (areas.some((area) => area.area_id !== areaId && normalizeAreaName(area.name) === key)) {
    return "name_duplicate";
  }
  if (form.floor_id && !floors.some((floor) => floor.floor_id === form.floor_id)) {
    return "floor_missing";
  }
  const known = new Set(labels.map((label) => label.label_id));
  if ((form.labels ?? []).some((id) => !known.has(id))) {
    return "label_missing";
  }
  return null;
}

// Whether the primary action is enabled: Create needs a valid form; Save needs a valid
// change.
export function areaSaveReady(mode, entry, form, registries) {
  if (areaFormProblem(form, registries)) {
    return false;
  }
  return mode === "create" || Object.keys(areaChanges(entry, form)).length > 0;
}

// Floors in Home Assistant's order: by level when set, then by name.
export function floorOptions(floors) {
  const collator = new Intl.Collator(undefined, { sensitivity: "base", numeric: true });
  return [...(floors ?? [])].sort((a, b) => {
    const la = a.level ?? Number.POSITIVE_INFINITY;
    const lb = b.level ?? Number.POSITIVE_INFINITY;
    return la !== lb ? la - lb : collator.compare(a.name, b.name);
  });
}

export function labelOptions(labels) {
  const collator = new Intl.Collator(undefined, { sensitivity: "base", numeric: true });
  return [...(labels ?? [])].sort((a, b) => collator.compare(a.name, b.name));
}

// Case- and accent-insensitive search: every word anywhere.
export function searchWords(query) {
  return String(query ?? "")
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .toLocaleLowerCase()
    .split(/\s+/)
    .filter(Boolean);
}

function matchesWords(text, words) {
  const haystack = String(text).normalize("NFD").replace(/\p{M}/gu, "").toLocaleLowerCase();
  return words.every((word) => haystack.includes(word));
}

// Labels not yet chosen that match the search.
export function filterLabels(labels, chosen, query) {
  const words = searchWords(query);
  return labelOptions(labels).filter(
    (label) => !chosen.includes(label.label_id) && matchesWords(`${label.name} ${label.description ?? ""}`, words),
  );
}

// Icons matching the search, by name and keywords ("bed", "kitchen", "sofa").
export function filterIcons(icons, query) {
  const words = searchWords(query);
  return icons.filter((icon) => matchesWords(`${icon.name.replace(/-/g, " ")} ${icon.keywords}`, words));
}

// A new Label's own form: Home Assistant requires a name; icon, color and description are
// optional. A name another Label has is refused here, as Home Assistant refuses it.
export function emptyLabelForm(name = "") {
  return { name, icon: null, color: null, description: "" };
}

export function labelFormProblem(form, labels) {
  const name = String(form.name ?? "").trim();
  if (!name) {
    return "label_name_required";
  }
  const key = name.toLocaleLowerCase();
  if ((labels ?? []).some((label) => String(label.name).trim().toLocaleLowerCase() === key)) {
    return "label_name_duplicate";
  }
  return null;
}

export function labelPayload(form) {
  const payload = { name: String(form.name ?? "").trim() };
  if (form.icon) {
    payload.icon = form.icon;
  }
  if (form.color) {
    payload.color = form.color;
  }
  const description = String(form.description ?? "").trim();
  if (description) {
    payload.description = description;
  }
  return payload;
}

// A file the household chose for the picture: Home Assistant's image upload accepts PNG,
// JPEG and GIF up to 10 MB.
export function pictureProblem(file) {
  if (!file) {
    return "picture_missing";
  }
  if (!PICTURE_TYPES.includes(file.type)) {
    return "picture_type";
  }
  if (file.size > PICTURE_MAX_BYTES) {
    return "picture_too_large";
  }
  return null;
}

// Home Assistant's error for a write, as a message key; invalid_info carries Home
// Assistant's own explanation, which is shown as it is.
export function describeAreaError(error) {
  const code = error && typeof error === "object" ? error.code : error;
  if (code === "unauthorized") {
    return { key: "unauthorized" };
  }
  if (code === "invalid_info" || code === "invalid_format") {
    return { key: "invalid", detail: error?.message ?? null };
  }
  if (code === "picture_too_large" || code === "picture_type" || code === "picture_failed") {
    return { key: code };
  }
  if (code === 3 || code === "connection_lost" || code === "network" || error instanceof TypeError) {
    return { key: "network" };
  }
  return { key: "failed", detail: error?.message ?? null };
}
