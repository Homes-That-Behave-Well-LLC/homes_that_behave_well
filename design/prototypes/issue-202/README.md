# Issue #202 Stage 3 Prototypes (NOT CANONICAL)

> **Document status: Operational — experimental prototypes.**
> Working prototypes for Owner visual review on Issue **#202**. **Nothing in this folder is canonical,
> accepted, deployed, or released.** It creates no authority. Accepted SVG masters live only in
> [../../../docs/visual-canon/](../../../docs/visual-canon/README.md), after Owner acceptance recorded on
> #202 (decision **D4**). Design specification:
> [../../../docs/architecture/behaveswell-visual-identity-and-iconography.md](../../../docs/architecture/behaveswell-visual-identity-and-iconography.md).

## Contents

- `build_prototypes.py`: a standard-library generator. It regenerates every file in `svg/`, the review
  board, and `validation.txt`: `python design/prototypes/issue-202/build_prototypes.py`.
- `review-board.html`: the review board. Open it in a browser. It shows every prototype at 16, 20, 24,
  32, 48, 64 and 128 px, on light, dark and monochrome backgrounds.
- `validation.txt`: the numeric Interlock mating results.
- `svg/`: the prototype SVGs. Every file's `<title>` says *PROTOTYPE - not canonical*. The `ref-*` files
  are comparison references only (Home Assistant subject colours and Material Design Icons glyphs, as
  the generator cites) and are never BehavesWell assets.

## What is prototyped

| Subject | Files | Basis |
|---|---|---|
| Places | `places-*` | D5: two interior partition stubs, inward door, `#E48629` field. Includes a heavier-wall variant for small sizes |
| Interlock block | `interlock-block-*`, `interlock-foundation-*` | One profile defines both the male connectors and the female recesses, so mating is exact by construction. D1: Foundation uses identical geometry and is distinguished by its glyph (provisional) and placement |
| Interlock stacks | `interlock-stack-*` | Exploded pair, connected pair, three nonconsecutive layers (Foundation, Identity, Concierge), and the full stack of seven, with Layer 0 labelling |
| Assets | `assets-A-*`, `assets-B-*` | A: the handoff composition (picture, device, sofa). B: the framed object dominant, with a smaller sofa |
| Operational Trust | `ot-A`, `ot-B`, `ot-C` | A: a literal shield and padlock. B: a faceted architectural shield. C: a faceted shield carrying one Interlock connector |

## Validation method

- **Mating.** The generator samples the joint band of a seated pair on a fine grid and counts overlap
  and gap points. It checks that the upper block's bottom edge equals the lower block's top edge. It
  lowers the upper block through 31 positions to check that vertical insertion never collides. It also
  checks that every connector narrows or keeps its width upward, so there is no undercut.
- **Small sizes and themes.** The review board was rendered with Microsoft Edge headless and inspected.
  This is engineering inspection only; the Owner's visual review decides.
