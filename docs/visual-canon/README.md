# BehavesWell Visual Canon

> **Document status: Operational.**
> The governed location for accepted BehavesWell SVG masters (Issue #202, decision **D4**, Owner direction
> 2026-12-08). Creates no authority. A file belongs here only after explicit Owner acceptance recorded on
> #202; this README never accepts an asset. The design specification is
> [../architecture/behaveswell-visual-identity-and-iconography.md](../architecture/behaveswell-visual-identity-and-iconography.md).

## Rules

- **Accepted SVG masters only.** Each master is added here after the Owner accepts it on #202, together
  with a row in the inventory below that cites that acceptance.
- **SVG is the master.** PNG and other raster exports are derived from these masters and are never
  edited independently.
- **No prototypes.** Experimental and candidate artwork stays in
  [../../design/prototypes/](../../design/prototypes/issue-202/README.md), clearly marked as a prototype.
- **Semantic glyphs are never altered to show state.** State is shown by surrounding treatment, not by
  changing a glyph.
- Existing brand assets (`brand/`, `custom_components/htbw/brand/`) are not replaced from here without
  Owner direction.

## Owner acceptance

The masters below were accepted by Owner direction on 2026-12-08, recorded on #202 by the Engineering
Agent's progress checkpoint, which quotes the direction verbatim:

- **Production-integration direction:** "Tom Grounds has approved the selected visual directions. We are
  ending visual concept exploration and moving to production integration and issue closure." The
  approved directions are a wordmark-led master identity (WB1: "Behaves" lighter, "Well" stronger),
  "BehavesWell Core" with option B inline qualifier, Voice Evidence A, Extended Intelligence A, People
  reusing the Home Assistant icon, the approved Places floor plan with its simplified small size, Assets
  B/B2, and the Interlock with Foundation as Layer 0 and six stages.
- **Owner selections (same day):** Operational Trust glyph **A2**, Foundation glyph **F1**, Interlock
  proportions **family B**, Assets **B2**.
- **BehavesWell Core square icon D (2026-12-30, Issue #227, recorded as DL-274):** "I accept your
  recommendation of D". The wordmark's own letters, stacked in a rounded square, light and dark.
- **Solid background for the Voice Evidence and Explainability icons (2026-12-30, Issue #228, recorded as
  DL-275):** "I approve of the added circle. If you need to do the same for Explainability, please do".
  The approved marks are unchanged; only their App icons have the background.
- **Entire Home (2026-12-30, Issue #226, recorded as DL-276):** "even just a simple house outline would clearly
  articulate different from Places" and "I approve #1". Home Assistant's `mdiHomeOutline`, white on a teal
  circle (`#00796B`).
- **Explainability A (2026-12-19, Issue #226, recorded as DL-186):** "Explainability Concept A is the
  Owner-selected visual direction", with the direction to finalize it in dark and light themes, record
  it in the visual canon and asset register, preserve the Voice Evidence and Extended Intelligence assets,
  keep Concepts B and C as rejected alternatives, and not modify App manifests, deploy the App or
  publish runtime assets before the App implementation is authorized. This is the one canon master
  accepted on #226 rather than #202; the design history is
  [../../design/prototypes/issue-226-explainability/README.md](../../design/prototypes/issue-226-explainability/README.md).

## How the canon is built

[`scripts/visual_canon/build_visual_canon.py`](../../scripts/visual_canon/build_visual_canon.py) is the
single construction record: every SVG here is generated from it, and `tests/test_visual_canon.py` fails
when a committed file drifts from it. Change the construction there, never the files here.

```text
python -B scripts/visual_canon/build_visual_canon.py            # rewrite SVGs, print validation
python -B scripts/visual_canon/build_visual_canon.py --render   # also PNGs, brand logos, boards (Windows, Edge)
```

The wordmark outlines need the pinned Barlow fonts outside the repository (`HTBW_BARLOW_DIR`, verified by
SHA-256; see the specification, section 15.6). Without them the committed wordmark masters are kept
unchanged. Font files are never committed.

## Inventory

**Masters** are the accepted artwork. **Derived** files are generated from masters and never edited
independently. **Runtime** files are the copies a shipped component loads.

| Path | Kind | Content |
|---|---|---|
| `framework/glyphs/foundation.svg` | Master | Foundation, Layer 0 (F1) |
| `framework/glyphs/{truth,identity,operational-trust,stewardship,continuity,concierge}.svg` | Master | Six Framework stage glyphs (Operational Trust A2); 24-unit box, 2-unit stroke, `currentColor` |
| `framework/interlock/interlock-block.svg` | Master | Interlock block, family B: one connector profile, four connectors |
| `framework/blocks/{stage}-{solid,outlined}.svg` | Derived | 14 blocks: glyph knocked out of a solid block, or outlined |
| `framework/stacks/*-{solid,outlined}.svg` | Derived | Full, partial (nonconsecutive) and pair stacks; composability, not dependency or state |
| `subjects/{people,places,places-small,assets,entire-home}.svg` | Master | Subject navigation icons (People reuses Home Assistant `mdiAccount`, Entire Home `mdiHomeOutline`; Assets B2) |
| `subjects/derived/*-mono.svg` | Derived | Single-ink variants for monochrome and high contrast |
| `products/behaveswell-core-icon.svg` | Master | BehavesWell Core square icon D (DL-274), built from the committed wordmark |
| `products/voice-evidence.svg` | Master | Voice Evidence product mark A (the App's `icon.png` is derived from it, #228) |
| `products/extended-intelligence.svg` | Master | Extended Intelligence product mark A (canon copy for transfer to its repository) |
| `products/explainability.svg` | Master | Explainability product mark A, Evidence and Causality (DL-186). Canon only: not a runtime asset until the Explainability App is authorized |
| `wordmark/behaveswell.svg` | Master | BehavesWell master wordmark, outlined Barlow (Regular + SemiBold) |
| `wordmark/behaveswell-core.svg` | Master | BehavesWell Core wordmark, option B inline qualifier |
| `png/framework/{stage}-{light,dark}-{16..128}.png` | Derived | 98 glyph exports at 16, 20, 24, 32, 48, 64 and 128 px |
| `png/subjects/{subject}-{16..128}.png` | Derived | 35 subject exports at the same sizes. Entire Home's were first exported from an Edge screenshot at 1024 px, scaled with Pillow, and are not on a validation board yet |
| `png/products/{mark}-{light,dark}-{16..128}.png` | Derived | 42 product mark exports (the 14 Explainability exports were rasterised with Pillow, see below) |
| `png/wordmark/{wordmark}-{light,dark}-h{32,64,128}.png` | Derived | 12 wordmark exports by height |
| `validation/board-*.png`, `validation/validation.txt` | Evidence | Five validation boards and the numeric build report |
| `../../custom_components/htbw/brand/{,dark_}logo{,@2x}.png` | Runtime (derived) | Home Assistant brand logo: BehavesWell Core wordmark |
| `../../custom_components/htbw/brand/{,dark_}icon{,@2x}.png` | Runtime (derived) | Home Assistant brand icon: the Core square icon on a solid tile, 256 and 512 px. First exported 2026-12-30 from an Edge screenshot at 1024 px, scaled with Pillow, because Edge returned no `--render` output |
| `png/app-icons/explainability-{light,dark}-128.png` | Derived | Explainability App icon, regular and reverse, ready for its App (DL-186) |
| `../../apps/htbw_voice_evidence/{,dark_}icon.png` | Runtime (derived) | Voice Evidence App icon, 128 px, regular and reverse: mark A on a light or dark disc (#228). Home Assistant shows one icon per App, `icon.png`, on every theme; it doesn't use `dark_icon.png` today. First exported from an Edge screenshot at 1024 px, scaled with Pillow |

**Explainability exports (2026-12-19).** Headless Edge returned no output on the authoring workstation,
so the 14 `png/products/explainability-*` exports were rasterised from the canon master by the 8x
supersampled Pillow rasteriser in
[../../design/prototypes/issue-226-explainability/build_concepts.py](../../design/prototypes/issue-226-explainability/build_concepts.py),
at the canon's sizes, inks and transparent background. The next `--render` run regenerates them with
Edge like every other export. Validation board 4 (product identity) was not re-rendered and does not yet
show Explainability; its finalization board is
[../../design/prototypes/issue-226-explainability/concept-A-final-board.png](../../design/prototypes/issue-226-explainability/concept-A-final-board.png).
