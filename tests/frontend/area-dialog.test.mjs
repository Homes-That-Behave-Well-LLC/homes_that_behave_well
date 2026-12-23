// The Create/Update Area modal (Issue #226, DL-173).
//
// The pure logic and markup are tested directly; the element is driven with minimal
// browser stand-ins and a scripted Home Assistant connection, so every write it sends is
// checked: what Create sends, that Save sends only changed fields (never the native
// Temperature or Humidity sources), that failures keep every pending value, and the Label
// and picture flows. Synthetic data only.

import assert from "node:assert/strict";
import { test } from "node:test";

globalThis.HTMLElement = class {
  constructor() {
    this.events = [];
  }
  attachShadow() {
    this.shadowRoot = { addEventListener() {}, activeElement: null };
    return this.shadowRoot;
  }
  dispatchEvent(event) {
    this.events.push(event);
    return true;
  }
};
globalThis.window = {};

const form = await import(new URL("../../custom_components/htbw/frontend/area-form.js", import.meta.url).href);
const view = await import(new URL("../../custom_components/htbw/frontend/area-dialog-view.js", import.meta.url).href);
const { HtbwAreaDialog, AREA_DIALOG_TAG } = await import(
  new URL("../../custom_components/htbw/frontend/area-dialog.js", import.meta.url).href
);
const { AREA_ICONS } = await import(new URL("../../custom_components/htbw/frontend/area-icons.js", import.meta.url).href);
const { UnsavedChangesGuard, LEAVE, OUTCOME } = await import(
  new URL("../../custom_components/htbw/frontend/unsaved-changes.js", import.meta.url).href
);

// The shared "Unsaved changes" dialog (DL-223), answered by the test.
function scriptedGuard(...answers) {
  const asked = { count: 0, saving: 0, closed: 0 };
  const guard = new UnsavedChangesGuard({
    win: null,
    dialog: {
      ask: async () => (asked.count++, answers.shift()),
      saving: () => asked.saving++,
      close: () => asked.closed++,
    },
  });
  return { guard, asked };
}
const settled = () => new Promise((resolve) => setTimeout(resolve, 0));

const FLOORS = [
  { floor_id: "upper", name: "Upper", level: 1, icon: null },
  { floor_id: "ground", name: "Ground", level: 0, icon: null },
];
const LABELS = [
  { label_id: "quiet", name: "Quiet", icon: "mdi:bed", color: "indigo", description: "Rest" },
  { label_id: "guest", name: "Guest", icon: null, color: "#aa3300", description: null },
];
const DEN = {
  area_id: "den",
  name: "Den",
  icon: "mdi:sofa",
  floor_id: "ground",
  labels: ["quiet"],
  picture: "/api/image/serve/old/512x512",
  aliases: ["Family room"],
  temperature_entity_id: "sensor.den_t",
  humidity_entity_id: "sensor.den_h",
};
const AREAS = [DEN, { area_id: "kitchen", name: "Kitchen", icon: null, floor_id: null, labels: [], picture: null, aliases: [] }];
const REGISTRIES = { areas: AREAS, floors: FLOORS, labels: LABELS };

// A scripted Home Assistant: registries, and every write the modal sends.
function homeAssistant({ fail = {}, upload = { status: 200, body: { id: "img1" } } } = {}) {
  const state = { calls: [], uploads: 0, labels: structuredClone(LABELS) };
  state.hass = {
    callWS: async (msg) => {
      state.calls.push(msg);
      if (fail[msg.type]) {
        throw fail[msg.type];
      }
      switch (msg.type) {
        case "config/area_registry/list":
          return structuredClone(AREAS);
        case "config/floor_registry/list":
          return structuredClone(FLOORS);
        case "config/label_registry/list":
          return structuredClone(state.labels);
        case "config/area_registry/create":
          return { area_id: "study", ...msg, type: undefined };
        case "config/area_registry/update":
          return { ...DEN, ...msg };
        case "config/label_registry/create": {
          const label = { label_id: "new_label", name: msg.name, icon: msg.icon ?? null, color: msg.color ?? null, description: msg.description ?? null };
          state.labels.push(label);
          return label;
        }
        default:
          throw new Error(`unexpected ${msg.type}`);
      }
    },
    fetchWithAuth: async (path, init) => {
      state.uploads += 1;
      state.lastUpload = { path, init };
      return { status: upload.status, ok: upload.status >= 200 && upload.status < 300, json: async () => upload.body };
    },
  };
  return state;
}

const writes = (ha) => ha.calls.filter((c) => !c.type.endsWith("/list"));

async function opened(mode = "create", areaId = null, options = {}) {
  const ha = homeAssistant(options);
  const dialog = new HtbwAreaDialog();
  await dialog.open({ hass: ha.hass, mode, areaId });
  return { ha, dialog };
}

// --- Pure logic -----------------------------------------------------------------------

test("Create sends the name and only the fields filled in", () => {
  assert.deepEqual(form.createPayload({ ...form.emptyAreaForm(), name: "  Study " }), { name: "Study" });
  assert.deepEqual(
    form.createPayload({ name: "Study", icon: "mdi:desk", floor_id: "upper", labels: ["quiet"], picture: "/api/image/serve/x/512x512", aliases: [" Office ", "", "Office"] }),
    { name: "Study", icon: "mdi:desk", floor_id: "upper", picture: "/api/image/serve/x/512x512", labels: ["quiet"], aliases: ["Office"] },
  );
});

test("Save sends only changed fields; omitted fields, including the sensors, are never sent", () => {
  const unchanged = form.areaFormFrom(DEN);
  assert.deepEqual(form.areaChanges(DEN, unchanged), {});
  assert.deepEqual(form.areaChanges(DEN, { ...unchanged, name: "Den " }), {}, "trimmed name is no change");
  assert.deepEqual(form.areaChanges(DEN, { ...unchanged, name: "Family Room" }), { name: "Family Room" });
  assert.deepEqual(form.areaChanges(DEN, { ...unchanged, floor_id: null, icon: null, picture: null }), { icon: null, floor_id: null, picture: null });
  assert.deepEqual(form.areaChanges(DEN, { ...unchanged, labels: ["quiet", "guest"] }), { labels: ["quiet", "guest"] });
  assert.deepEqual(form.areaChanges(DEN, { ...unchanged, aliases: ["Family room", "Lounge"] }), { aliases: ["Family room", "Lounge"] });
  for (const changes of [form.areaChanges(DEN, { ...unchanged, name: "X", aliases: [] }), form.createPayload(unchanged)]) {
    assert.ok(!("temperature_entity_id" in changes) && !("humidity_entity_id" in changes), "DL-157 sources untouched");
  }
});

test("validation: name required, duplicate names (case and spaces ignored), missing Floor or Label", () => {
  const base = { ...form.emptyAreaForm(), name: "Study" };
  assert.equal(form.areaFormProblem({ ...base, name: "  " }, REGISTRIES), "name_required");
  assert.equal(form.areaFormProblem({ ...base, name: "den" }, REGISTRIES), "name_duplicate");
  assert.equal(form.areaFormProblem({ ...base, name: "Kit chen" }, REGISTRIES), "name_duplicate");
  assert.equal(form.areaFormProblem({ ...base, name: "Den" }, { ...REGISTRIES, areaId: "den" }), null, "its own name");
  assert.equal(form.areaFormProblem({ ...base, floor_id: "gone" }, REGISTRIES), "floor_missing");
  assert.equal(form.areaFormProblem({ ...base, labels: ["gone"] }, REGISTRIES), "label_missing");
  assert.equal(form.areaFormProblem(base, REGISTRIES), null);
  // Create needs a valid form; Save also needs a change.
  assert.equal(form.areaSaveReady("create", null, base, REGISTRIES), true);
  assert.equal(form.areaSaveReady("create", null, form.emptyAreaForm(), REGISTRIES), false);
  assert.equal(form.areaSaveReady("update", DEN, form.areaFormFrom(DEN), { ...REGISTRIES, areaId: "den" }), false);
  assert.equal(form.areaSaveReady("update", DEN, { ...form.areaFormFrom(DEN), icon: "mdi:tv" }, { ...REGISTRIES, areaId: "den" }), true);
});

test("Floors in Home Assistant's order; Labels by name, searched, without chosen ones", () => {
  assert.deepEqual(form.floorOptions(FLOORS).map((f) => f.floor_id), ["ground", "upper"]);
  assert.deepEqual(form.filterLabels(LABELS, [], "").map((l) => l.label_id), ["guest", "quiet"]);
  assert.deepEqual(form.filterLabels(LABELS, ["guest"], "").map((l) => l.label_id), ["quiet"]);
  assert.deepEqual(form.filterLabels(LABELS, [], "rest").map((l) => l.label_id), ["quiet"], "by description too");
});

test("the icon catalog is searchable by name and room words, and keeps Home Assistant's identifier", () => {
  const names = (query) => form.filterIcons(AREA_ICONS, query).map((icon) => icon.name);
  assert.ok(names("bed").includes("bed") && names("bed").includes("bed-king"));
  assert.ok(names("kitchen").includes("stove") && names("kitchen").includes("fridge"));
  assert.ok(names("living room").includes("sofa"));
  assert.deepEqual(names("no such icon zzz"), []);
  assert.equal(form.mdiName("mdi:sofa"), "sofa");
  assert.equal(form.mdiName("hass:other"), null);
  assert.ok(view.iconPath("mdi:sofa"));
  assert.equal(view.iconPath("mdi:not-in-catalog"), null);
});

test("Label colors as Home Assistant draws them; Label form validation and payload", () => {
  assert.equal(form.labelColor("indigo"), "var(--indigo-color)");
  assert.equal(form.labelColor("#AA3300"), "#AA3300");
  assert.equal(form.labelColor("url(x)"), null);
  assert.equal(form.labelFormProblem({ name: " " }, LABELS), "label_name_required");
  assert.equal(form.labelFormProblem({ name: "quiet" }, LABELS), "label_name_duplicate");
  assert.equal(form.labelFormProblem({ name: "Pets" }, LABELS), null);
  assert.deepEqual(form.labelPayload({ name: " Pets ", icon: null, color: "teal", description: "" }), { name: "Pets", color: "teal" });
});

test("pictures: Home Assistant's upload types and limit, its stored value, and safe display", () => {
  assert.equal(form.pictureProblem({ type: "image/svg+xml", size: 10 }), "picture_type");
  assert.equal(form.pictureProblem({ type: "image/png", size: 11 * 1024 * 1024 }), "picture_too_large");
  assert.equal(form.pictureProblem({ type: "image/jpeg", size: 1000 }), null);
  assert.equal(form.pictureUrl("ab c"), "/api/image/serve/ab%20c/512x512");
  assert.equal(form.safePictureUrl("javascript:alert(1)"), null);
  assert.equal(form.safePictureUrl("/api/image/serve/x/512x512"), "/api/image/serve/x/512x512");
});

test("errors: Home Assistant's refusal, invalid input and lost connection are told apart", () => {
  assert.deepEqual(form.describeAreaError({ code: "unauthorized", message: "Unauthorized" }), { key: "unauthorized" });
  assert.deepEqual(form.describeAreaError({ code: "invalid_info", message: "The name Den (den) is already in use" }), {
    key: "invalid",
    detail: "The name Den (den) is already in use",
  });
  assert.deepEqual(form.describeAreaError({ code: 3 }), { key: "network" });
  assert.equal(form.describeAreaError({ code: "picture_too_large" }).key, "picture_too_large");
});

// --- Markup -----------------------------------------------------------------------------

test("Create area: Home Assistant's dialog layout, fields, and Cancel then a disabled Create", async () => {
  const { dialog } = await opened();
  const markup = dialog.markup();
  assert.match(markup, /<h2 id="dialog-title" class="dialog-title">Create area<\/h2><button type="button" class="icon-button" data-dlg="close" aria-label="Close">/);
  for (const field of ['for="area-name">Name', 'for="icon-input">Icon', 'for="floor-input">Floor', 'for="label-input">Labels', ">Aliases<", ">Upload picture<"]) {
    assert.ok(markup.includes(field), field);
  }
  assert.match(markup, /data-dlg="close" >Cancel<\/button><button type="button" class="button accent" data-dlg="submit" disabled>Create<\/button><\/footer>$/);
  // Approved omissions: no related sensors, no Delete, no Floor creation, no Area ID.
  assert.ok(!/temperature|humidity|delete|data-area-id/i.test(markup));
});

test("Update area: the read-only native Area ID, prefilled values, and Save disabled until a change", async () => {
  const { dialog } = await opened("update", "den");
  const markup = dialog.markup();
  assert.match(markup, />Update area<\/h2>/);
  assert.match(markup, /<span class="field-hint">Area ID<\/span> <code data-area-id>den<\/code>/);
  assert.match(markup, /id="area-name" class="text-input" type="text" data-field="name" value="Den"/);
  assert.match(markup, /data-search="icon" data-shown="sofa" value="sofa"/);
  assert.match(markup, /data-search="floor" data-shown="Ground" value="Ground"/);
  assert.match(markup, /<li class="chip" style="--chip-color:var\(--indigo-color\)">[\s\S]*<span>Quiet<\/span><button type="button" class="chip-x" data-dlg="remove-label" data-label="quiet" aria-label="Remove label Quiet"/);
  assert.match(markup, /<img src="\/api\/image\/serve\/old\/512x512" alt="Picture of Den">/);
  assert.match(markup, />Replace picture<\/button><button type="button" class="button plain danger" data-dlg="clear-picture" >Clear picture</);
  assert.match(markup, /data-alias="0" value="Family room"/);
  assert.match(markup, /data-dlg="submit" disabled>Save<\/button>/);
  dialog.setField("name", "Family Room");
  assert.match(dialog.markup(), /data-dlg="submit" >Save<\/button>/);
});

test("the Label list shows icons, colors and descriptions, with Add new label… at the bottom", () => {
  const markup = view.labelOptionsMarkup(LABELS, ["guest"], "").map((item) => String(item)).join("");
  assert.ok(!markup.includes('data-option="guest"'), "chosen labels are not offered again");
  // The Label's own native icon, drawn by Home Assistant's ha-icon (DL-176).
  assert.match(markup, /data-option="quiet"[^>]*><span class="native-icon" data-icon="mdi:bed"[^>]*><ha-icon icon="mdi:bed"><\/ha-icon>[\s\S]*?Quiet<span class="option-secondary">Rest<\/span><\/span><span class="swatch" style="background:var\(--indigo-color\)">/);
  assert.match(markup, /class="add-option" data-option="__add__" aria-selected="false">[\s\S]*Add new label…<\/span><\/li>$/);
  const none = view.labelOptionsMarkup(LABELS, [], "zzz").map(String).join("");
  assert.match(none, /No labels match\.[\s\S]*Add new label…/);
});

test("an existing Area icon outside the curated suggestions is kept and drawn natively", async () => {
  // DL-175, DL-176: the suggestions never limit display; the identifier is never changed.
  const ha = homeAssistant();
  const dialog = new HtbwAreaDialog();
  await dialog.open({ hass: ha.hass, mode: "update", areaId: "den" });
  dialog.setField("icon", "mdi:custom-thing");
  const markup = dialog.markup();
  assert.match(markup, /<span class="native-icon" data-icon="mdi:custom-thing"[^>]*><ha-icon icon="mdi:custom-thing"><\/ha-icon><span class="native-fallback"><svg class="mdi quiet"/);
  assert.match(markup, /value="custom-thing"/);
  assert.equal(dialog.state.form.icon, "mdi:custom-thing");
  // A value that is not an icon identifier is still kept as it is, and never sent to ha-icon.
  dialog.setField("icon", "not an icon");
  assert.match(dialog.markup(), /value="not an icon \(kept as it is\)"/);
  assert.ok(!dialog.markup().includes('<ha-icon icon="not an icon"'));
  // Rendering wrote nothing: only the three registry reads were sent.
  assert.deepEqual(ha.calls.map((c) => c.type), ["config/area_registry/list", "config/floor_registry/list", "config/label_registry/list"]);
});

test("the modal draws existing Area, Label and Floor icons natively; suggestions stay curated", async () => {
  const ha = homeAssistant();
  const dialog = new HtbwAreaDialog();
  await dialog.open({ hass: ha.hass, mode: "update", areaId: "den" });
  const markup = dialog.markup();
  // The Area's icon field, the chosen Label chip, and the Floor field.
  assert.match(markup, /<span class="native-icon" data-icon="mdi:sofa"[^>]*><ha-icon icon="mdi:sofa">/);
  assert.match(markup, /<li class="chip"[^>]*><span class="native-icon" data-icon="mdi:bed" style="--mdc-icon-size: 18px;/);
  assert.match(markup, /<span class="native-icon" data-icon="mdi:home-floor-0"[^>]*><ha-icon icon="mdi:home-floor-0">/, "Home Assistant's level default");
  // A Floor's own icon, even outside the catalog, is drawn natively.
  assert.equal(view.floorIcon({ level: 0, icon: "mdi:stairs-box" }), "mdi:stairs-box");
  assert.match(view.floorOptionsMarkup([{ floor_id: "x", name: "X", level: 2, icon: "mdi:stairs-box" }], null).map(String).join(""), /<ha-icon icon="mdi:stairs-box">/);
  // A Label without an icon keeps the bundled Label icon, without ha-icon.
  const guest = view.labelOptionsMarkup(LABELS, [], "guest").map(String).join("");
  assert.ok(!guest.includes("<ha-icon"));
  // Suggestions come from the curated catalog, drawn from it, never through ha-icon.
  const suggestions = view.iconOptions("bed").map(String).join("");
  assert.ok(suggestions.includes('data-option="mdi:bed-king"') && !suggestions.includes("<ha-icon"));
  // A new Label's icon is chosen from the suggestions, so its field is drawn from the catalog.
  dialog._openLabelView("Pets");
  dialog.setLabelField("icon", "mdi:bed");
  const labelView = dialog.markup();
  const field = labelView.slice(labelView.indexOf('data-picker="label-icon"'));
  assert.ok(field.length > 0 && !field.slice(0, field.indexOf("</ul>")).includes("<ha-icon"));
  // The modal's own styles carry the native icon rules.
  assert.match(view.DIALOG_STYLE, /\.native-icon > ha-icon:not\(:defined\) \{ display: none; \}/);
});

// --- Element flows ----------------------------------------------------------------------

test("opening reads Home Assistant's Area, Floor and Label registries, and nothing else", async () => {
  const { ha, dialog } = await opened();
  assert.deepEqual(ha.calls.map((c) => c.type), ["config/area_registry/list", "config/floor_registry/list", "config/label_registry/list"]);
  assert.equal(dialog.state.status, "ready");
  assert.equal(AREA_DIALOG_TAG, "htbw-area-dialog");
});

test("Create: one native Area with name, icon, Floor, Labels, picture and aliases; the new area_id is reported", async () => {
  const { ha, dialog } = await opened();
  dialog.setField("name", "Study");
  dialog.setField("icon", "mdi:desk");
  dialog.setField("floor_id", "upper");
  dialog.setField("labels", ["quiet"]);
  dialog.setField("aliases", ["Office", " "]);
  dialog.setField("picture", "/api/image/serve/img1/512x512");
  await dialog._submit();
  assert.deepEqual(writes(ha), [
    { type: "config/area_registry/create", name: "Study", icon: "mdi:desk", floor_id: "upper", picture: "/api/image/serve/img1/512x512", labels: ["quiet"], aliases: ["Office"] },
  ]);
  const saved = dialog.events.find((e) => e.type === "htbw-area-saved");
  assert.deepEqual(saved.detail, { mode: "create", areaId: "study", name: "Study" });
  assert.equal(dialog.state.open, false);
  assert.equal(dialog.events.at(-1).type, "htbw-area-dialog-closed");
});

test("Create refuses an empty or duplicate name before asking Home Assistant", async () => {
  const { ha, dialog } = await opened();
  await dialog._submit();
  dialog.setField("name", "den");
  await dialog._submit();
  assert.deepEqual(writes(ha), []);
  assert.equal(dialog.state.open, true);
  assert.match(dialog.markup(), /aria-invalid="true"[^>]*>[\s\S]*Another area already has this name\./);
});

test("Update: only the changed fields, for the same native Area ID; the sensors are never sent", async () => {
  const { ha, dialog } = await opened("update", "den");
  await dialog._submit();
  assert.deepEqual(writes(ha), [], "unchanged: nothing is sent");
  dialog.setField("name", "Family Room");
  dialog.setField("labels", ["quiet", "guest"]);
  dialog.setField("aliases", []);
  await dialog._submit();
  assert.deepEqual(writes(ha), [{ type: "config/area_registry/update", area_id: "den", name: "Family Room", labels: ["quiet", "guest"], aliases: [] }]);
  assert.deepEqual(dialog.events.find((e) => e.type === "htbw-area-saved").detail, { mode: "update", areaId: "den", name: "Family Room" });
});

test("a refused write keeps the modal open with every pending value and Home Assistant's reason", async () => {
  const refusal = { code: "invalid_info", message: "The name Study (study) is already in use" };
  const { ha, dialog } = await opened("create", null, { fail: { "config/area_registry/create": refusal } });
  dialog.setField("name", "Study");
  dialog.setField("floor_id", "upper");
  await dialog._submit();
  assert.equal(dialog.state.open, true);
  assert.equal(dialog.state.form.name, "Study");
  assert.equal(dialog.state.form.floor_id, "upper");
  assert.ok(!dialog.events.some((e) => e.type === "htbw-area-saved"), "no success is reported");
  assert.match(dialog.markup(), /<div class="alert" role="alert">Home Assistant did not accept this\. Nothing was changed\.<span class="alert-detail">The name Study \(study\) is already in use<\/span>/);
  assert.equal(writes(ha).length, 1, "no silent retry");
});

test("a non-administrator's write is refused by Home Assistant and told plainly", async () => {
  const { dialog } = await opened("update", "den", { fail: { "config/area_registry/update": { code: "unauthorized", message: "Unauthorized" } } });
  dialog.setField("name", "Family Room");
  await dialog._submit();
  assert.equal(dialog.state.open, true);
  assert.match(dialog.markup(), /Only a Home Assistant administrator can do this\. Nothing was changed\./);
});

test("Add new label…: created in Home Assistant, selected at once, and back to the same Area edits", async () => {
  const { ha, dialog } = await opened("update", "den");
  dialog.setField("name", "Family Room");
  dialog._choose("label", "__add__");
  assert.equal(dialog.state.view, "label");
  assert.match(dialog.markup(), />Create label<\/h2>/);
  assert.match(dialog.markup(), /data-dlg="label-back" aria-label="Back to area"/);
  dialog.setLabelField("name", "Pets");
  dialog.setLabelField("color", "teal");
  dialog.setLabelField("icon", "mdi:paw");
  await dialog._submitLabel();
  assert.deepEqual(writes(ha), [{ type: "config/label_registry/create", name: "Pets", icon: "mdi:paw", color: "teal" }]);
  assert.equal(ha.calls.at(-1).type, "config/label_registry/list", "Labels are read again");
  assert.equal(dialog.state.view, "area");
  assert.deepEqual(dialog.state.form.labels, ["quiet", "new_label"], "selected immediately");
  assert.equal(dialog.state.form.name, "Family Room", "other pending edits are kept");
  // The Label is assigned to the Area only with the Area's own Save.
  await dialog._submit();
  assert.deepEqual(writes(ha).at(-1), { type: "config/area_registry/update", area_id: "den", name: "Family Room", labels: ["quiet", "new_label"] });
});

test("a refused Label stays in the Label form with the reason; Back returns with nothing created", async () => {
  const { ha, dialog } = await opened("create", null, { fail: { "config/label_registry/create": { code: "unauthorized" } } });
  dialog.setField("name", "Study");
  dialog._openLabelView("Pets");
  await dialog._submitLabel();
  assert.equal(dialog.state.view, "label");
  assert.match(dialog.markup(), /Only a Home Assistant administrator can do this/);
  dialog._backToArea();
  assert.equal(dialog.state.view, "area");
  assert.deepEqual(dialog.state.form.labels, []);
  assert.equal(dialog.state.form.name, "Study");
  assert.equal(writes(ha).length, 1);
});

test("picture upload: Home Assistant's image upload, then the 512 x 512 reference, saved with the Area", async () => {
  const { ha, dialog } = await opened("update", "den");
  await dialog._uploadPicture({ type: "image/png", size: 2048, name: "den.png" });
  assert.equal(ha.uploads, 1);
  assert.equal(ha.lastUpload.path, "/api/image/upload");
  assert.equal(ha.lastUpload.init.method, "POST");
  assert.ok(ha.lastUpload.init.body instanceof FormData);
  assert.equal(dialog.state.form.picture, "/api/image/serve/img1/512x512");
  assert.deepEqual(writes(ha), [], "the Area is not changed until Save");
  await dialog._submit();
  assert.deepEqual(writes(ha), [{ type: "config/area_registry/update", area_id: "den", picture: "/api/image/serve/img1/512x512" }]);
});

test("picture clear and replace; refused uploads keep the current picture", async () => {
  const big = await opened("update", "den", { upload: { status: 413, body: {} } });
  await big.dialog._uploadPicture({ type: "image/png", size: 2048 });
  assert.equal(big.dialog.state.pictureProblem, "picture_too_large");
  assert.equal(big.dialog.state.form.picture, DEN.picture);
  const failed = await opened("update", "den", { upload: { status: 500, body: {} } });
  await failed.dialog._uploadPicture({ type: "image/png", size: 2048 });
  assert.equal(failed.dialog.state.pictureProblem, "picture_failed");
  assert.match(failed.dialog.markup(), /The picture could not be uploaded\. Try again\./);
  const wrong = await opened("update", "den");
  await wrong.dialog._uploadPicture({ type: "image/svg+xml", size: 10 });
  assert.equal(wrong.ha.uploads, 0, "refused before uploading");
  wrong.dialog.setField("picture", null);
  await wrong.dialog._submit();
  assert.deepEqual(writes(wrong.ha), [{ type: "config/area_registry/update", area_id: "den", picture: null }]);
});

test("Cancel writes nothing; unsaved input asks through the shared Unsaved changes dialog (DL-223)", async () => {
  const { ha, dialog } = await opened("update", "den");
  const { guard, asked } = scriptedGuard(LEAVE.KEEP, LEAVE.DISCARD);
  dialog.leaveGuard = guard;
  assert.equal(dialog.requestClose(), true, "nothing entered: closes at once, no question");
  assert.equal(asked.count, 0);
  await dialog.open({ hass: ha.hass, mode: "update", areaId: "den" });
  dialog.setField("name", "Family Room");
  // Keep editing: the modal stays with the entered name.
  assert.equal(dialog.requestClose(), false);
  await settled();
  assert.equal(asked.count, 1);
  assert.equal(dialog.state.open, true);
  assert.equal(dialog.state.form.name, "Family Room");
  // Discard changes: the modal closes; nothing is written.
  dialog.requestClose();
  await settled();
  assert.equal(asked.count, 2);
  assert.equal(dialog.state.open, false);
  assert.equal(dialog.events.at(-1).detail.reason, "cancel");
  assert.deepEqual(writes(ha), []);
  assert.equal(dialog.dirty(), false, "a closed modal holds nothing unsaved");
});

test("Save and leave from the Area modal saves through its own Update, then closes (DL-223)", async () => {
  const { ha, dialog } = await opened("update", "den");
  const { guard, asked } = scriptedGuard(LEAVE.SAVE);
  dialog.leaveGuard = guard;
  dialog.setField("name", "Family Room");
  dialog.requestClose();
  await settled();
  await settled();
  assert.equal(asked.saving, 1, "the dialog shows Saving… while the save runs");
  assert.deepEqual(writes(ha), [{ type: "config/area_registry/update", area_id: "den", name: "Family Room" }]);
  assert.equal(dialog.state.open, false);
  assert.equal(dialog.events.at(-1).detail.reason, "saved");
});

test("Save and leave that fails keeps the Area modal open with the entered values and the error", async () => {
  const { ha, dialog } = await opened("update", "den", { fail: { "config/area_registry/update": { code: "unauthorized" } } });
  const { guard } = scriptedGuard(LEAVE.SAVE);
  dialog.leaveGuard = guard;
  dialog.setField("name", "Family Room");
  const outcome = guard.leave(() => dialog._close("cancel"), { sources: [dialog.leaveSource] });
  assert.equal(await outcome, OUTCOME.FAILED);
  assert.equal(dialog.state.open, true, "never closed after a failed save");
  assert.equal(dialog.state.form.name, "Family Room");
  assert.ok(dialog.state.error, "the reason is shown");
  assert.equal(writes(ha).length, 1);
  assert.equal(dialog.dirty(), true, "still unsaved");
});

test("an invalid Area (empty name) is not saved by Save and leave; the modal stays", async () => {
  const { ha, dialog } = await opened("update", "den");
  const { guard } = scriptedGuard(LEAVE.SAVE);
  dialog.leaveGuard = guard;
  dialog.setField("name", "");
  assert.equal(await guard.leave(() => dialog._close("cancel"), { sources: [dialog.leaveSource] }), OUTCOME.FAILED);
  assert.equal(dialog.state.open, true);
  assert.deepEqual(writes(ha), []);
});

test("an Area that no longer exists, or unreadable registries, show an error and allow no write", async () => {
  const gone = await opened("update", "removed_area");
  assert.equal(gone.dialog.state.status, "error");
  assert.match(gone.dialog.markup(), /role="alert">This area no longer exists in Home Assistant\. Nothing was changed\./);
  assert.ok(!gone.dialog.markup().includes('data-dlg="submit"'));
  await gone.dialog._submit();
  assert.deepEqual(writes(gone.ha), []);
  const offline = await opened("create", null, { fail: { "config/floor_registry/list": { code: 3 } } });
  assert.equal(offline.dialog.state.status, "error");
  assert.match(offline.dialog.markup(), /role="alert">Home Assistant&#39;s Areas, Floors or Labels could not be read/);
});
