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
| `subjects/{people,places,places-small,assets}.svg` | Master | Subject navigation icons (People reuses Home Assistant `mdiAccount`; Assets B2) |
| `subjects/derived/*-mono.svg` | Derived | Single-ink variants for monochrome and high contrast |
| `products/voice-evidence.svg` | Master | Voice Evidence product mark A (canon copy; the App's own icon is unchanged) |
| `products/extended-intelligence.svg` | Master | Extended Intelligence product mark A (canon copy for transfer to its repository) |
| `wordmark/behaveswell.svg` | Master | BehavesWell master wordmark, outlined Barlow (Regular + SemiBold) |
| `wordmark/behaveswell-core.svg` | Master | BehavesWell Core wordmark, option B inline qualifier |
| `png/framework/{stage}-{light,dark}-{16..128}.png` | Derived | 98 glyph exports at 16, 20, 24, 32, 48, 64 and 128 px |
| `png/subjects/{subject}-{16..128}.png` | Derived | 28 subject exports at the same sizes |
| `png/products/{mark}-{light,dark}-{16..128}.png` | Derived | 28 product mark exports |
| `png/wordmark/{wordmark}-{light,dark}-h{32,64,128}.png` | Derived | 12 wordmark exports by height |
| `validation/board-*.png`, `validation/validation.txt` | Evidence | Five validation boards and the numeric build report |
| `../../custom_components/htbw/brand/{,dark_}logo{,@2x}.png` | Runtime (derived) | Home Assistant brand logo: BehavesWell Core wordmark |

The integration's `icon.png` and `dark_icon.png` remain the transitional icon and are not generated here.
