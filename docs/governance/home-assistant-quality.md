# Home Assistant distribution and quality conformance — HTBW repository

> **Document status: Operational.**
> Evidence record for this repository's Home Assistant Marketplace, app-store, and Integration
> Quality Scale conformance. **Creates no architecture authority** and decides nothing; the rules it
> applies are set by [home-assistant-distribution-and-quality-standard.md](home-assistant-distribution-and-quality-standard.md).
> Assessed 2026-11-08 against Home Assistant Core **2026.11.0**, Integration `htbw` **0.2.0**, App
> `htbw_voice_evidence` **0.1.0**. **Addendum 2026-11-10 (Issue #211, DL-151):** the External
> Storage Foundation rows below are added evidence for that implementation; they do not re-run or
> change the 2026-11-08 baseline for any other row. **Further addendum 2026-11-09 (Issue #211
> remediation, Owner Decision):** the External Storage Options flow no longer blocks saving a
> not-yet-authorized Share path; the selection is always preserved, and a guided,
> plain-language Repair (naming the exact path, with step-by-step `configuration.yaml`
> instructions for every existing-file case) explains the one-time Home Assistant permission
> step instead. **Addendum 2026-12-07 (Issue #212, agent-recorded engineering evidence, not Owner
> acceptance):** App `htbw_voice_evidence` **0.1.2** places Voiceprints in HTBW Connected Storage
> through `map: share` with `backup_exclude: models/*`. The Integration adds the household Voice
> Identity option, the Enroll Voice readiness gate, and distinct App DL-41 outcomes with Repairs. The
> rows marked "#212" below are added evidence; other rows keep their earlier baseline. App **0.1.3**
> adds Contract D deletion (Owner authorization 2026-12-07). The Integration uses it for the
> destructive household Voice Identity disable and confirms each deletion through Contract A. Retention
> **Yes → No** is reported as applied only after the App has verified disposal. App **0.1.4** adds
> Contract D in household scope (Owner-approved amendment 2026-12-07). Household disable now asks the
> App once to delete all App-owned biometric evidence, including unattributable and legacy `/data`
> evidence, verified by the App. No biometric write is possible during the deletion, and HTBW removes
> the folder only after that verified answer. App **0.1.5** (HA-DEV remediation, Owner-approved
> Contract A amendment 2026-12-07): HTBW mirrors the selected root's opaque identifier (never a path)
> into the App's options through the official hassio app-options helper, merging the App's existing
> options as Core's Z-Wave JS integration does. The App attaches only the matching root. While Voice
> Identity is on, HTBW refuses any External Storage path change.

## 1. Result

| Component | Channel | Result |
|---|---|---|
| HTBW Integration (`custom_components/htbw`) | Home Assistant Marketplace (link install) | **PASS** — conforms to the repository structure, `hacs.json`, manifest, brand, and validation requirements. Not in the catalog (Owner decision; needs a release). |
| BehavesWell Voice Evidence App, formerly HTBW Voice Evidence (`apps/htbw_voice_evidence`; **DL-154**) | Supervisor app repository | **PASS** for local-build distribution. Prebuilt images are not published (Owner decision). |
| Dual distribution | Both | **PASS** — each channel resolves only its own component (see section 3). |
| Integration Quality Scale | — | **NO TIER CLAIMED (2026-12-29).** `test-coverage` (Silver) failed when measured that day and now passes; no rule is recorded as failing. The earlier self-assessment below predates much of the current code, so every rule is assessed again before release (WP-70). Earlier self-assessment: **GOLD — HTBW self-assessed.** Every Bronze, Silver, and Gold rule is PASS or exempt with a recorded reason. Home Assistant awards no tier to custom integrations; this is not an official Home Assistant Gold rating. |

## 2. Sources

Retrieved 2026-11-08. Official sources only; HTBW's authority order still governs architecture.

| Source | URL |
|---|---|
| Quality Scale, all rules (54: 20 Bronze, 10 Silver, 21 Gold, 3 Platinum) | <https://contributors.home-assistant.io/core/quality-scale/rules/> |
| Marketplace: publish a custom integration | <https://contributors.home-assistant.io/marketplace/guides/integrations/> |
| Marketplace: repository structure | <https://contributors.home-assistant.io/marketplace/reference/repository-structure/> |
| Marketplace: `hacs.json` | <https://contributors.home-assistant.io/marketplace/reference/hacs-json/> |
| Marketplace: validation checks | <https://contributors.home-assistant.io/marketplace/reference/validation/> |
| Marketplace: releases and updates | <https://contributors.home-assistant.io/marketplace/guides/releases/> |
| Marketplace: get into the catalog | <https://contributors.home-assistant.io/marketplace/guides/catalog/> |
| Integration brands and images | <https://contributors.home-assistant.io/core/integrations/brands/> |
| Integration categories | <https://contributors.home-assistant.io/core/integrations/categories/> |
| Apps: create and share a repository | <https://contributors.home-assistant.io/apps/guides/repository/> |
| Apps: app files | <https://contributors.home-assistant.io/apps/reference/files/> |
| Apps: publish your app | <https://contributors.home-assistant.io/apps/guides/publishing/> |
| Apps: test your app | <https://contributors.home-assistant.io/apps/guides/testing/> |
| Marketplace source, core tag `2026.11.0` | `homeassistant/components/marketplace/repositories/integration.py`, `utils/validate.py` |
| Official example app repository | <https://github.com/home-assistant/apps-example> |

## 3. Dual-distribution verification

The repository is both a Marketplace integration repository and a Supervisor app repository. Each
channel's own rules were checked against the source that applies them:

| Question | Evidence | Result |
|---|---|---|
| Does the Marketplace resolve the integration? | Core 2026.11.0 `IntegrationRepository.resolve_content` takes the first folder under `custom_components/`; `custom_components/htbw` is the only one. | PASS |
| Does `repository.yaml` make the Marketplace refuse the repository? | `AppRepositoryError` is raised **only** when `custom_components/` has no folder **and** a `repository.yaml` exists. Here the folder exists. | PASS — no interference |
| Does the Supervisor find exactly one app? | The Supervisor reads `config.yaml` at any depth except hidden and `rootfs` folders; the only one is `apps/htbw_voice_evidence/config.yaml`. | PASS |
| Does Marketplace metadata affect the app store? | The Supervisor ignores `hacs.json` and `custom_components/`. | PASS |
| Is the download clean? | The Marketplace installs only `custom_components/htbw/`, which holds only `.py`, `.json`, and brand `.png` files. | PASS |
| Are versions unambiguous? | Integration version: `manifest.json` (future release tags). App version: `config.yaml` + `CHANGELOG.md`. Neither derives from the other. | PASS |
| Do the docs say which channel installs what? | README "Use HTBW in Home Assistant" and [../user-guide/htbw-in-home-assistant.md](../user-guide/htbw-in-home-assistant.md). | PASS |

Regression protection: `tests/test_distribution.py` encodes every structural row above;
`.github/workflows/validate.yaml`
runs the HACS action and hassfest; `.github/workflows/app.yaml` lints the App and builds it for both
architectures without pushing.

Not automatable here: an end-to-end install into a live Home Assistant. That remains the Owner
retest on HA-DEV (add both repository links, install, start setup).

## 4. Marketplace conformance (Integration)

| Requirement | Evidence | Result |
|---|---|---|
| Public GitHub repository, description, topics, issues on | GitHub repository settings | PASS |
| `hacs.json` in the root, valid keys and types | `hacs.json`: `name`, `homeassistant: 2026.11.0` | PASS |
| `homeassistant` minimum is genuine | Config flow uses the 2026.11 Probatio form API; harness pinned to 2026.11.0. Only enforced once releases exist. | PASS |
| `custom_components/<domain>/`, domain characters | `custom_components/htbw`, `domain: htbw` | PASS |
| Manifest: `version`, `documentation`, `issue_tracker`, `codeowners`, `name` | `manifest.json` | PASS |
| `config_flow`, `integration_type: hub`, `iot_class` | `manifest.json`. `iot_class` is `local_push`; configuration and Repairs are event-driven, but the optional App status and the optional External Storage health (#211) are each polled every 5 minutes, so `local_polling` is also defensible. Display-only; left unchanged. | PASS (note) |
| `categories` | `["ai_voice.voice_assistants"]` — Owner decision 2026-12-01. The value is verified current in Core's category source (`homeassistant/components/homeassistant/strings.json`, which hassfest validates against) and on the categories page. **Why it fits:** HTBW's implemented household capability is voice-assistant interaction — Room `voice_input` / `spoken_response_output` assignments (#201) and BehavesWell Voice Evidence speaker evidence for those assistants. The category describes what a household would browse for. HTBW's wider household-governance scope has no matching category, so **no further categories were added for discoverability**. *(Previously: absent; optional for custom integrations; the HACS action only warned.)* | PASS |
| Translations shipped in `translations/en.json` | Identical to `strings.json` (test-enforced) | PASS |
| Brand images in `custom_components/htbw/brand/` | `icon.png` 256², `icon@2x.png` 512², `dark_icon.png`, `dark_icon@2x.png`: trimmed, resized crops of the approved `brand/icon_light.png` and `brand/icon_dark.png`. No new artwork. | PASS (Owner may review the crop) |
| HACS action and hassfest in CI | `.github/workflows/validate.yaml` | PASS (see CI run) |
| GitHub releases | None yet. Users get the default-branch commit. | **Owner decision** — required for the catalog and for `homeassistant` enforcement |
| Catalog listing | Not listed | **Owner decision** |
| README Marketplace exclusion markers | GitHub-only badges wrapped in `ha-marketplace:exclude` markers | PASS |

## 5. App conformance (Voice Evidence App)

| Requirement | Evidence | Result |
|---|---|---|
| `repository.yaml` with `name` | `name`, `url`, `maintainer` | PASS |
| `config.yaml` required keys; slug matches folder | `name`, `version`, `slug`, `description`, `arch`; test-enforced | PASS |
| Architectures | `amd64`, `aarch64`; CI builds both (QEMU for aarch64) | PASS |
| Dockerfile on official base image, pinned | `ghcr.io/home-assistant/base-debian:trixie-2026.11.0`; pip `--only-binary`, fully pinned `requirements.txt` | PASS |
| Translations, `DOCS.md`, `README.md`, `CHANGELOG.md` | Present; CHANGELOG top heading equals `version` (test-enforced) | PASS |
| `icon.png` / `logo.png` | Absent (optional) | Gap — optional; reuse approved branding when the Owner chooses. Cause of the generic puzzle-piece icon and adoption options: review §168 (separate App issue recommended) |
| Security: no host ports, no privileged access, no config-folder map, bearer secret, discovery provisioning | `config.yaml`, `DOCS.md`. #212: the only `map` entry is `share` with `read_only: false`, for the Voice Identity branch (DL-151 Decision 7), checked 2026-12-07 against the current App configuration reference. No Supervisor role is added. Test-enforced. | PASS |
| Lifecycle: default `startup` (application) and `boot` (auto), `init: false`, `watchdog` | `config.yaml`; redundant default keys removed per lint | PASS |
| Backups | Private `/data` is included in HA backups. #212: `backup_exclude: ["models/*"]` keeps the re-downloadable model out (test-enforced), and the secret's treatment is unchanged. Voiceprints are no longer in `/data`; they follow the household's External Storage backup policy (DL-151 SS2.7). Documented in `DOCS.md` and the user guide. | PASS |
| Model artifact external, pinned, verified | Revision-pinned download, SHA-256 before activation and on load (`MODEL_LICENSE.md`, `DOCS.md`) | PASS |
| Prebuilt images (`image:`) | Built on device. Official guidance prefers published multi-arch images. | **Owner decision** — production image publication |
| `stage: experimental` | Accurate for 0.1.0 | PASS |
| App lint | `frenck/action-addon-linter` (as used by `home-assistant/apps-example`), run from its pinned release in `.github/workflows/app.yaml`. Its one `watchdog` "obsolete" finding is overridden: the official configuration reference and the Supervisor schema accept `watchdog` without deprecation. Every other finding fails CI. | PASS (see CI run) |

## 6. Integration Quality Scale — rule by rule

Statuses: **PASS**, **EXEMPT** (rule does not apply; reason given), **FAIL**, **BLOCKED**.
`htbw` creates **no entities, devices, platforms, or actions** (`PLATFORMS = []`), which makes the
entity, device, and action rules not applicable.

### Bronze

| Rule | Status | Evidence |
|---|---|---|
| action-setup | EXEMPT | No actions registered. |
| appropriate-polling | PASS | Only the optional App status is pulled: every 300 s, 10 s timeout (`const.py`). No polled entities. |
| brands | PASS | `custom_components/htbw/brand/` |
| common-modules | EXEMPT | No coordinator and no entity base class. |
| config-flow | PASS | UI-only setup; `data_description` on every field; retention in `options`, App connection in `data`. |
| config-flow-test-coverage | PASS | `config_flow.py` 100 %; error-then-recovery (`test_add_room_area_not_found_shows_error`), duplicate abort, invalid discovery, options, discovery reconcile. |
| dependency-transparency | PASS | `requirements: []`; uses Home Assistant's aiohttp session only. |
| docs-actions | EXEMPT | No actions; the user guide states so. |
| docs-conditions | EXEMPT | No conditions; stated. |
| docs-high-level-description | PASS | User guide, "What HTBW is". |
| docs-installation-instructions | PASS | User guide, "Prerequisites", "Install the Integration". |
| docs-removal-instructions | PASS | User guide, "Remove HTBW". DL-179: the section states that removing the entry also deletes its Merged Place recovery evidence (M-6 Option A, Owner decision 2026-12-11; deleting one Merged Place keeps it). |
| docs-triggers | EXEMPT | No triggers; stated. |
| entity-event-setup | EXEMPT | No entities. |
| entity-unique-id | EXEMPT | No entities. |
| has-entity-name | EXEMPT | No entities. |
| runtime-data | PASS | `entry.runtime_data = HTBWRuntimeData(...)` |
| test-before-configure | EXEMPT | Setup connects to nothing: the household entry needs no connection, and the App is an optional DL-41 dependency whose discovery payload is validated (`_discovery_connection`) before use. |
| test-before-setup | PASS | Invalid stored Room data raises a translated `ConfigEntryError`. App absence or failure is deliberately not a setup failure (DL-41). |
| unique-config-entry | PASS | `HOUSEHOLD_UNIQUE_ID`; one Room per Area. |

### Silver

| Rule | Status | Evidence |
|---|---|---|
| action-exceptions | EXEMPT | No actions. |
| config-entry-unloading | PASS | `async_unload_entry`; every listener via `entry.async_on_unload`; `test_setup_and_unload_entry`, reload tests. |
| docs-configuration-parameters | PASS | User guide documents the one option. |
| docs-installation-parameters | PASS | User guide tables for setup and Room fields. |
| entity-unavailable | EXEMPT | No entities. |
| integration-owner | PASS | `codeowners: ["@tom-tagmdl"]`, `.github/CODEOWNERS`. |
| log-when-unavailable | PASS | One info log per App outcome transition (`VoiceEvidenceManager._set`), not per poll. |
| parallel-updates | EXEMPT | No entity platforms. |
| reauthentication-flow | EXEMPT | No user-entered credential. The App secret is generated by the App and re-provisioned by Supervisor Discovery; a Repair tells the user to restart the App. |
| test-coverage | PASS | **Measured 2026-12-29: 98.8 % overall, and every module is above 95 %.** It was 92.5 % with 19 of 47 modules at or below 95 % when first measured that day. `scripts/check_coverage.py` fails CI if any module is at or below 95 %, with no exceptions (DL-253). Earlier evidence: 100 % of every module (official pytest harness, 2026-11-08; External Storage Foundation module added 2026-11-10, `tests/components/htbw/test_external_storage.py`, including idempotence and sibling-ownership-safety coverage per DL-151 SS2.6). #212 adds `tests/components/htbw/test_voice_identity.py`, which tests each readiness prerequisite, each App outcome, enable/disable, file-safe removal, and diagnostics. The line-coverage percentage was **not re-measured** for #212 (pytest-cov is not installed in the standing WSL environment). |

### Gold

| Rule | Status | Evidence |
|---|---|---|
| devices | EXEMPT | No devices. HTBW Rooms are configuration, not HA Devices (README "Object distinctions are preserved"). |
| diagnostics | PASS | `diagnostics.py` with `async_redact_data`; secret never read; person IDs redacted (tests). External Storage (#211) reports configured/outcome/root-initialized only — never the configured path (`test_external_storage.py`). #212: `voice_identity` reports `enabled` and the household-wide enrollment blocker only. It never includes a path, a per-Person consent, or biometric data (`test_voice_identity.py`). DL-179: `merged_place_recovery` reports loaded/protected, counts and event kinds only, with no identifiers, names or configuration (`test_merged_recovery.py`). |
| discovery | PASS | Supervisor (hassio) discovery of the App: `async_step_hassio`. |
| discovery-update-info | PASS | `_abort_if_unique_id_configured(updates=...)`; `test_repeated_discovery_reconciles_the_one_household_entry`. |
| docs-data-update | PASS | User guide, "How data is updated". |
| docs-examples | EXEMPT | No entities, actions, or triggers to automate; stated in the user guide. |
| docs-known-limitations | PASS | User guide, "Known limitations". |
| docs-supported-devices | PASS | User guide, "Supported devices". |
| docs-supported-functions | PASS | User guide, "What HTBW provides". |
| docs-troubleshooting | PASS | User guide, "Troubleshooting" (every Repair) plus a dedicated "Authorizing External Storage for HTBW" walkthrough (#211 remediation, Owner Decision 2026-11-09) covering every `configuration.yaml` state a household may already be in. #212: Voice Identity setup section and a row for each new Repair. |
| docs-use-cases | PASS | User guide, "Use cases". |
| dynamic-devices | EXEMPT | No devices. |
| entity-category | EXEMPT | No entities. |
| entity-device-class | EXEMPT | No entities. |
| entity-disabled-by-default | EXEMPT | No entities. |
| entity-translations | EXEMPT | No entities. |
| exception-translations | PASS | `ConfigEntryError(translation_domain=..., translation_key="invalid_room_data")`; flow errors and aborts are translated. |
| icon-translations | EXEMPT | No entities or actions. |
| reconfiguration-flow | EXEMPT | **DL-216** (DEC-07 outcome C, Owner approved 2026-12-22; WP-14). Official exception: "Integrations without settings in their config flow are exempt from this rule." Applies to the current configuration model only. The entry holds no household-entered setup data: `async_step_user` creates it with empty data, and `async_step_hassio_confirm` stores only the Voice Evidence connection Supervisor Discovery supplies, which discovery reconciles (`test_repeated_discovery_reconciles_the_one_household_entry`); the rest is Store initialization markers. The one setup question, the DL-145 retention choice, is an optional household setting: the flow writes it to options, setup moves it to `htbw.household`, and Integration Settings changes it (`test_user_flow_creates_household_with_explicit_retention_choice`, `test_household_options_change_retention_only`); the rule itself says reconfigure is not for options ("Neither is for options"). No reconfigure step exists; the Room subentry step this row cited before was removed by WP-13. Guard: `test_reconfiguration_flow_exemption_holds` fails if a reconfigure step appears or entry data gains anything but discovery connection data and markers. Stated interpretation: a reviewer reading the exception literally could count the setup-time retention question as a setting ([slice-2-decision-preparation.md](../blueprint/slice-2-decision-preparation.md) §2.3). NF-5: a native household reconfigure step becomes required as soon as the entry holds household-entered setup data, at the latest with IF-11 appliance pairing. |
| repair-issues | PASS | Missing reference, migration conflict, App outcomes, retention sync, External Storage outcomes (#211: `path_not_allowed` — the primary first-run guided-authorization state, reported immediately with the exact selected path and a `learn_more_url`, not after a 3-miss threshold — plus `media_path_not_supported`, `unavailable`, `read_only`, `write_failed`, `invalid_root`, each of the latter raised only after it persists) — all actionable, none for transient states. #212 adds distinct App outcomes `not_configured`, `not_ready`, `model_unavailable`, `encoder_unavailable`, and `external_storage_unavailable`. `not_configured` gives install guidance through the official My Home Assistant `supervisor_add_addon_repository` redirect and, like `external_storage_unavailable`, is raised only while Voice Identity is on. `not_ready` and `model_unavailable` are raised only after they persist. `voice_identity_disable_failed` (persistent, ERROR severity; it names the failed step — App unreachable, App deletion failed or incomplete, files outside the App's locations, App not installed — and keeps the reason until a later disable succeeds) and a persistence-based `retention_sync_failed` for unverified recording disposal. DL-179 (#226) adds a fixable `merged_place_deleted_*` issue (Restore / Remove permanently fix flow, `repairs.py`; raised only for a standing loss, re-raised from stored evidence) and `merged_place_recovery_unavailable` while recovery evidence cannot be confirmed (`test_merged_recovery.py`). |
| stale-devices | EXEMPT | No devices. Stale *references* are surfaced as Repairs instead. |

When HTBW later adds entities, devices, or actions, every rule marked EXEMPT because of their absence
must be re-assessed in that change.

> **Change assessment 2026-12-09 (DL-172, #226; Places UI conformity).** A frontend change plus
> display-only Device and Area names on resource candidates. No entity, device, action, platform,
> config flow, or Repair is added or changed, so no EXEMPT row becomes applicable and every row above is
> unchanged. `docs-supported-functions` and `docs-known-limitations`: the user guide's Places section is
> updated in the same change. `strict-typing` (Platinum): the new backend helpers are typed and strict
> mypy passes. Test coverage: frontend and backend tests added for every changed behaviour. Detail:
> consolidation review Part VIII.

> **Change assessment 2026-12-10 (DL-173, #226; Create/Update Area modal).** A frontend-only change: a
> panel modal that writes Home Assistant's own Area and Label registries and uploads pictures through
> Core's `image_upload`, under Core's administrator checks. No entity, device, action, platform, config
> flow, Repair, or backend Python is added or changed, so every row above is unchanged.
> `docs-supported-functions` and `docs-known-limitations`: the user guide is updated in the same change.
> Test coverage: Node tests for the form logic, markup, and the create, update, Label, picture, refusal
> and cancel flows, plus a pytest guarding the bounded icon catalog. No tier is claimed. Detail:
> consolidation review Part X.

> **Change assessment 2026-12-10 (DL-174, #226; native Area icons and Places buttons).** Frontend only:
> Place cards and headers show the native Area picture or icon already returned by `htbw/places/*`, and
> the Places toolbar buttons share one geometry. No backend, entity, device, action, or Repair change;
> every row above is unchanged. `docs-supported-functions` and `docs-known-limitations`: the user guide
> is updated. Test coverage: Node tests for precedence, Merged Place fallback, header, refresh, and button
> geometry. No tier is claimed. Detail: consolidation review Part XI.

> **Governance note 2026-12-10 (DL-175, #226).** The Native-First Deviation Approval Gate
> ([home-assistant-distribution-and-quality-standard.md](home-assistant-distribution-and-quality-standard.md)
> §6.2) is a BehavesWell requirement **in addition to** the official Quality Scale; it changes no row
> above. Open item: native Area icons outside the panel's bundled icons are not drawn (a known defect,
> not an approved deviation); its remediation awaits the Owner's decision (consolidation review Part
> XII).

> **Change assessment 2026-12-10 (DL-176, #226; native icon display).** Frontend only: native Area,
> Label and Floor icon identifiers on five Places surfaces are drawn by Home Assistant's `ha-icon`
> under an Owner-approved DL-175 exception, which resolves the open item above. No entity, device,
> action, backend, or Repair change; every row above is unchanged. The Quality Scale has no rule for
> custom panel UI, so no rule changes status; the exception is a recorded dependency on frontend
> internals, carried as a per-release verification obligation (Platinum maintainability), with tests
> for every required case (consolidation review Part XIII). No tier is claimed.

> **Change assessment 2026-12-10 (DL-177, #226; native entity icons in resource selectors).** Frontend
> only: the Devices & Capabilities resource selectors show each entity's own icon through Home
> Assistant's internal `ha-state-icon` under a separate Owner-approved DL-175 exception; the bundled
> icon remains the fallback. No entity, device, action, backend, permission, or Repair change; every row
> above is unchanged. The Quality Scale has no rule for custom panel UI, so no rule changes status. The
> deviation is necessary because no supported interface resolves entity icons for a custom panel; it
> adds a second dependency on frontend internals (registration, `stateObj`, four contexts), carried as a
> per-release verification obligation (Platinum maintainability). Test evidence and the remaining
> fresh-load gap are in consolidation review Part XV. No tier is claimed.

> **Change assessment 2026-12-10 (DL-178, #226; native environmental-source icons in Room Environment).**
> Frontend only: each Room Environment row shows its selected source's icon through the same DL-177
> adapter, with the category's bundled icon as fallback. No entity, device, action, backend, permission,
> calculation, persistence or Repair change; every row above is unchanged, and no Quality Scale rule
> changes status. The internal dependency is the same one DL-177 recorded, now on one more surface;
> the per-release verification obligation (Platinum maintainability) covers it. The Asset Intelligence
> icon gap needs no Quality Scale change here: it belongs to the owning integration's entity icons
> (`icon-translations`, an Asset Intelligence or future HTBW Asset Device concern; review §117 – §118).
> Test evidence: consolidation review Part XVI. No tier is claimed.

> **Addendum 2026-12-01 (DL-158, Owner decision; #217).** The accepted target asset architecture
> (Model B) makes HTBW create one **HTBW-owned Asset Device** per governed Asset, with Asset-derived
> Entities (for example At Risk) on it. When that ships, at least `devices`, `dynamic-devices`,
> `stale-devices`, `entity-unique-id`, `has-entity-name`, `entity-translations`, `entity-category`,
> `entity-device-class`, `entity-disabled-by-default`, `icon-translations`, `entity-event-setup`,
> `entity-unavailable`, `parallel-updates`, `diagnostics`, `repair-issues`, and the documentation rules
> stop being EXEMPT and must be assessed in that change. Asset Device identifiers and Asset-derived
> Entity `unique_id`s derive from the stable HTBW Asset identifier, never a display name. The rows above
> are unchanged: they remain correct for the current `PLATFORMS = []` implementation.

> **Change assessment 2026-12-22 (DL-216, WP-14; DEC-07 outcome C).** Governance only: the
> `reconfiguration-flow` row now records the Owner-approved exemption in place of the stale Room
> subentry evidence. No runtime, flow, entity, device, action or Repair change. This record makes no
> new Gold claim: section 1's self-assessment dates from 2026-11-08 and has not been re-run against the
> WP-13 configuration model; that re-assessment stays open under CAP-140.
>
> **WP-14 closed 2026-12-22 (DL-219).** Governance acceptance PASS, Owner-directed: the official
> exception was re-read the same day and still reads "Integrations without settings in their config
> flow are exempt from this rule."; the config flow, options flow and translations are unchanged at
> `f5d5d6d`. No requirement is accepted and no Gold claim is made; the NF-5 obligation and the IF-11
> trigger stand.

### Platinum (engineering north star — not the mandatory delivery gate)

> Heading previously read "Platinum (not an HTBW objective)". Reconciled 2026-12-01 under **DL-155**:
> Gold is the mandatory gate; Platinum is the north star. The classifications below are unchanged.

| Rule | Status | Classification |
|---|---|---|
| async-dependency | PASS | A — already satisfied: no library; uses Home Assistant's aiohttp. |
| inject-websession | PASS | A — already satisfied: `async_get_clientsession(hass)`. |
| strict-typing | PASS | B — adopted (one annotation fix); `pyproject.toml` sets mypy `strict = true`. |

## 7. Repository hygiene

| Item | State |
|---|---|
| LICENSE | **Apache License 2.0**, copyright **Homes That Behave Well LLC** (`LICENSE`, `NOTICE`). Explicit Owner decision, 2026-12-01. *(Previously "Absent — Owner decision. No license was chosen on the Owner's behalf." The absence failed the HACS action's `license` check on every run; that check stays enabled.)* |
| SECURITY.md, CONTRIBUTING.md, CODEOWNERS, issue forms | Present |
| Dependabot | GitHub Actions, weekly |
| Actions permissions | Workflows default to `permissions: {}` or `contents: read`; checkouts do not persist credentials |
| Branch protection | None on `main` (recommend requiring the Validate and CI checks) |
| Private vulnerability reporting, secret scanning | Disabled (recommend enabling both) |
| Releases | None (see section 4) |

## 7.1 Review of the new Home Assistant contributors site (2026-12-29)

Requested by the Owner. The site's text was downloaded on 2026-12-29 and compared with Integration `htbw` **0.19.0** plus the
unreleased work on `main`, and App **0.1.5**. The 54 Quality Scale rules and their tiers are unchanged
from section 2. This is a targeted comparison, not a new rule-by-rule assessment, and claims no tier. Pages that
set rules for an integration, a panel or an App were compared with the code; pages about contributing to
Home Assistant itself were only checked for obligations on this repository.

| Area | Finding | Result |
|---|---|---|
| Quality Scale `test-coverage` (Silver) | More than 95 % of every module is required. The 100 % recorded on 2026-11-08 no longer holds: measured 2026-12-29, 92.5 % overall and 19 of 47 modules at or below 95 %. CI measures every module from now on (DL-253). The missing tests were added the same day: every module is above 95 %. | Failed; **now meets** |
| UI text and translation | All text people see is expected to go through translations. Integration text does (`translations/en.json`). The panel's text is English only, in `frontend/strings.js`; the site says never to put user-facing text directly in code. Scheduled for Milestone 6 (DL-253). | **Gap, scheduled** |
| UI text, *Remove or delete* | "Delete" is for what is gone for good. *Remove my voice profile* permanently deletes the voice profile, so it now reads *Delete my voice profile* (DL-253). | Corrected |
| Right to left | Logical CSS properties are expected. Some panel styles use left and right. | **Gap, small** |
| Apps | A custom `apparmor.txt` raises the security rating by 1, to the maximum of 8 (7 now by the published formula). `icon.png` and `logo.png` are still absent. | Optional improvement |
| Marketplace | The new optional manifest key `connectivity` is not set. Structure, manifest, `hacs.json`, brand images and validation are unchanged. | Optional |
| Backup | Pre-backup and post-backup hooks in `backup.py` are the documented mechanism, as WP-24 plans. | Conforms to plan |
| Confirmations, escaping, redaction, schemas, frontend serving | Safe choice focused first, specific button words, no closing by selecting outside; values escaped; `async_redact_data`; Probatio; versioned static files. | Meets |
| Brand, Writing, Releases, Architecture, Data, Roadmap | No new obligation for this repository found. Companion apps and OS do not apply today. | No change |

The gaps are carried by WP-70 (Issue #259).

## 8. Owner decisions recorded

1. Publish the first GitHub release of the Integration (prerequisite for catalog and version display).
2. Submit to the Marketplace catalog.
3. Publish prebuilt multi-architecture App images to GHCR and add `image:` to `config.yaml`.
4. ~~Choose a license.~~ **Decided 2026-12-01: Apache-2.0**, Homes That Behave Well LLC.
5. ~~Choose manifest `categories`.~~ **Decided 2026-12-01: `ai_voice.voice_assistants`** (section 4).
6. Enable branch protection, private vulnerability reporting, and secret scanning.
