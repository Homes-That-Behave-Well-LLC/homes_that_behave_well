// The Add Person and Edit Person dialog's logic (WP-20, CAP-020; Issue #267). Pure
// functions, tested with Node's built-in runner; person-dialog.js renders them.
//
// Home Assistant owns People and Users (DL-31, DL-166 clause 5). The dialog reads Home
// Assistant's own Person list and writes only through Home Assistant's own commands, with
// the household's own session (DL-149 Tier 1), which Home Assistant authorizes (DL-227):
//   person/create, person/update (administrators; Core never deletes a Person, DL-228);
//   person/update_own_profile (a household member's own name and picture);
//   config/auth/create and config/auth_provider/homeassistant/create (Allow login,
//   administrators).
// A password typed for Allow login is sent only to Home Assistant's own sign-in command;
// it is never sent to BehavesWell Core, never stored and never logged.

export { pictureProblem, pictureUrl, safePictureUrl } from "./area-form.js";

// Home Assistant's user groups (homeassistant/auth/const.py).
export const GROUP_ADMIN = "system-admin";
export const GROUP_USER = "system-users";

export function emptyPersonForm() {
  return {
    name: "",
    picture: null,
    device_trackers: [],
    confirmSame: false,
    allowLogin: false,
    username: "",
    password: "",
    confirm: "",
    administrator: false,
    localOnly: false,
  };
}

// The form for an existing native Person (an entry of person/list).
export function personFormFrom(entry) {
  return {
    ...emptyPersonForm(),
    name: entry.name ?? "",
    picture: entry.picture ?? null,
    device_trackers: [...(entry.device_trackers ?? [])],
  };
}

function trimmed(value) {
  return String(value ?? "").trim();
}

// Home Assistant's own suggestion for a new sign-in: the name, lower case, no spaces.
export function suggestedUsername(name) {
  return trimmed(name).toLocaleLowerCase().replace(/\s+/g, "");
}

// Whether another Person already has this name (case and surrounding spaces ignored).
// Home Assistant allows two People with one name; the household is asked to confirm.
export function sameNameExists(names, name, ownName = null) {
  const wanted = trimmed(name).toLocaleLowerCase();
  if (!wanted || (ownName !== null && trimmed(ownName).toLocaleLowerCase() === wanted)) {
    return false;
  }
  return (names ?? []).some((other) => trimmed(other).toLocaleLowerCase() === wanted);
}

// Whether the form asks for a new sign-in (only where the Person has none yet).
export function wantsLogin(form, account) {
  return Boolean(form.allowLogin) && !account?.linked;
}

// The first problem that keeps Create or Save from being sent; null when it can be sent.
// context: { names, ownName, account, mode }.
export function personFormProblem(form, { names = [], ownName = null, account = null, mode = "create" } = {}) {
  if (!trimmed(form.name)) {
    return "name_required";
  }
  if (sameNameExists(names, form.name, ownName) && !form.confirmSame) {
    return "same_name";
  }
  if (mode !== "self" && wantsLogin(form, account)) {
    if (!trimmed(form.username)) {
      return "username_required";
    }
    if (!form.password) {
      return "password_required";
    }
    if (form.password !== form.confirm) {
      return "password_mismatch";
    }
  }
  return null;
}

function sameList(a, b) {
  const left = [...(a ?? [])].sort();
  const right = [...(b ?? [])].sort();
  return left.length === right.length && left.every((value, index) => value === right[index]);
}

// What Create sends to person/create: the name and the fields filled in.
export function createPayload(form) {
  const payload = { name: trimmed(form.name) };
  if (form.picture) {
    payload.picture = form.picture;
  }
  if (form.device_trackers.length) {
    payload.device_trackers = [...form.device_trackers];
  }
  return payload;
}

// What Save sends to person/update. Home Assistant resets device trackers when they are
// not sent, so they are always sent; the linked user is left as it is unless given.
export function updatePayload(form, userId = undefined) {
  const payload = {
    name: trimmed(form.name),
    picture: form.picture ?? null,
    device_trackers: [...form.device_trackers],
  };
  if (userId !== undefined) {
    payload.user_id = userId;
  }
  return payload;
}

// What a household member's own Save sends to person/update_own_profile: only what changed.
export function ownProfileChanges(entry, form) {
  const changes = {};
  if (trimmed(form.name) !== trimmed(entry.name)) {
    changes.name = trimmed(form.name);
  }
  if ((form.picture ?? null) !== (entry.picture ?? null)) {
    changes.picture = form.picture ?? null;
  }
  return changes;
}

// Whether the native Person's own fields differ from what Home Assistant holds.
export function personChanged(entry, form) {
  return (
    trimmed(form.name) !== trimmed(entry.name) ||
    (form.picture ?? null) !== (entry.picture ?? null) ||
    !sameList(form.device_trackers, entry.device_trackers)
  );
}

// Unsaved Changes Protection (CAP-115, DL-223): whether closing would discard input.
export function personFormDirty(mode, entry, form, account = null) {
  if (mode === "create") {
    return (
      trimmed(form.name) !== "" ||
      Boolean(form.picture) ||
      form.device_trackers.length > 0 ||
      Boolean(form.allowLogin)
    );
  }
  if (!entry) {
    return false;
  }
  if (mode === "self") {
    return Object.keys(ownProfileChanges(entry, form)).length > 0;
  }
  return personChanged(entry, form) || wantsLogin(form, account);
}

// Whether Create or Save can be sent now.
export function personSaveReady(mode, entry, form, context) {
  if (personFormProblem(form, { ...context, mode })) {
    return false;
  }
  return mode === "create" || personFormDirty(mode, entry, form, context.account);
}

// The new user Home Assistant creates for Allow login (config/auth/create).
export function userPayload(form) {
  return {
    name: trimmed(form.name),
    group_ids: [form.administrator ? GROUP_ADMIN : GROUP_USER],
    local_only: Boolean(form.localOnly),
  };
}

// The device trackers Home Assistant has, by name, for the device tracker choices.
export function trackerOptions(states) {
  return Object.values(states ?? {})
    .filter((state) => typeof state?.entity_id === "string" && state.entity_id.startsWith("device_tracker."))
    .map((state) => ({ entity_id: state.entity_id, name: state.attributes?.friendly_name || state.entity_id }))
    .sort((a, b) => a.name.localeCompare(b.name) || a.entity_id.localeCompare(b.entity_id));
}

// Home Assistant's error for a write, as a message key; Home Assistant's own explanation
// is shown as it is when it gives one.
export function describePersonError(error) {
  const code = error && typeof error === "object" ? error.code : error;
  if (code === "unauthorized" || code === "not_system_user" || code === "only_active_user") {
    return { key: "unauthorized" };
  }
  if (code === "invalid_format" || code === "invalid_info" || code === "home_assistant_error") {
    return { key: "invalid", detail: error?.message ?? null };
  }
  if (code === "credentials_exist") {
    return { key: "credentials_exist" };
  }
  if (code === "picture_too_large" || code === "picture_type" || code === "picture_failed") {
    return { key: code };
  }
  if (code === 3 || code === "connection_lost" || code === "network" || error instanceof TypeError) {
    return { key: "network" };
  }
  return { key: "failed", detail: error?.message ?? null };
}
