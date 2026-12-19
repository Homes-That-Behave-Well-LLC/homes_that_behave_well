# Issue #226 Explainability App Product-Mark Concepts (NOT CANONICAL)

> **Document status: Operational — experimental prototypes.**
> Three proposed product marks for the optional **BehavesWell Explainability App** (Owner direction
> recorded as DL-185), for Owner visual review on Issue **#226**. **Nothing in this folder is
> canonical, accepted, deployed or released**, and it creates no authority. No accepted icon, brand
> image, App manifest or the Core wordmark is changed. Accepted masters live only in
> [../../../docs/visual-canon/](../../../docs/visual-canon/README.md), after Owner acceptance. Design
> specification:
> [../../../docs/architecture/behaveswell-visual-identity-and-iconography.md](../../../docs/architecture/behaveswell-visual-identity-and-iconography.md)
> (product marks: sections 3, 8 and 15.5 to 15.7).

## Contents

- `build_concepts.py`: the construction record. `.venv/Scripts/python -B
  design/prototypes/issue-226-explainability/build_concepts.py --render` regenerates every file here.
- `svg/explainability-{A,B,C}-*.svg`: editable vector masters in `currentColor` (theme-following, as the
  canon's masters), plus `-light.svg` (ink `#1A1A1A`) and `-dark.svg` (ink `#F4F1EA`) fixed-ink variants.
  Every `<title>` says *PROTOTYPE - not canonical*.
- `png/explainability-{A,B,C}-{light,dark}-{16,20,24,32,48,64,128}.png`: small-size previews at the
  canon's export sizes, transparent background.
- `comparison-board.png`: the three concepts beside the accepted Voice Evidence A and Extended
  Intelligence A marks, on dark and light, at every export size.

**Rendering note.** The canon build renders with headless Edge, which returned no output on the
authoring workstation. The previews are therefore drawn by a small Pillow rasteriser in
`build_concepts.py` that implements only the SVG subset these marks use (circles, and paths with M, L,
H, V and circular arcs). The accepted marks on the board are drawn by the same rasteriser from their
canon masters, so the comparison is like for like. Final exports, if a concept is accepted, come from
the canon build.

## Construction rules followed

The canon's product-mark grammar (specification §15.5 to §15.7), measured from the accepted masters:
48-unit grid; `currentColor`; outer field ring r = 20 at stroke 2.6 (as Voice Evidence A); principal
strokes at 3 and secondary at 2 (Extended Intelligence A and Voice Evidence A); round caps; filled nodes
of radius 2.6 to 5 (Extended Intelligence A uses 3 and 5); no colour, gradient, effect, house,
database cylinder, magnifier, robot or AI sparkle; `role="img"` and a `<title>`. Theme inversion is by
ink only, exactly as the canon exports.

## The three concepts

| Concept | Metaphor | Construction | Small sizes (16 to 24 px) |
|---|---|---|---|
| **A. Evidence and Causality** | Several pieces of evidence converge on one explained outcome, inside the bounded record | Record ring (r 20, 2.6); three evidence nodes (r 2.6) joined by 2-unit lines to an outcome node (r 5) | The ring holds; the three lines merge into a blob at 16 px |
| **B. History and Understanding** | Memory layers reaching further back in time around an understood present | Three anticlockwise arcs from twelve o'clock (r 19, 13, 7; sweeps 320, 250, 180 degrees; stroke 3); centre node (r 2.8) | Holds well, but reads as concentric rings with a centre |
| **C. Change and Traceability** | A trace leaves the memory ring, records one change (open before-marker, step, filled after-marker) and keeps only what changed | Memory ring (r 20, 2.6); a stepped trace (stroke 3) starting on the ring; open before-marker (r 2.6, stroke 2) and filled after-marker (r 3.6) | The ring and the step hold at 16 px; the before-marker fills in, which still reads |

## Family consistency

| Check | A | B | C |
|---|---|---|---|
| Circular construction and canon stroke weights | Yes | Yes | Yes |
| Visual weight beside Voice Evidence A and Extended Intelligence A | Lighter (thin 2-unit lines) | Matched | Matched |
| Distinct from Voice Evidence A at 16 px | Yes | Yes | Yes |
| Distinct from Extended Intelligence A at 16 px | Yes | **Weak**: concentric arcs and a centre node are Extended Intelligence's own vocabulary | Yes |
| Avoids imagery the specification rejects | **Weak**: converging nodes read as a network or "share" hub, which §8.3 rejects for Extended Intelligence | Yes | Yes |
| Says what the App does | Causality, but not memory | Memory, but not evidence of change | Change history, the changed-fields-only model DL-184 preserves |

## Recommendation (PROPOSED, not approved)

**Concept C, Change and Traceability.** It is the most distinct of the three beside both accepted
marks, it holds at 16 px, and it expresses the Owner's governing principle for Explainability, *record
what changed*, and the Asset Intelligence change-audit model, without a database or clock cliché. It
shares the Voice Evidence ring, so the two Apps read as one family of specialized Apps. Open items if
the Owner selects it: the before-marker's size at 16 to 20 px (a small-size variant may drop it, as
Places has a small variant), and its final exports through the canon build. Selection, acceptance and
adoption into the canon, the App and any brand folder are Owner decisions recorded on #226.
