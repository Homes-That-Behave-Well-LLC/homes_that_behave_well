# ruff: noqa: E501  (SVG path data and markup are intentionally long)
"""Issue #202 Stage 3 prototype generator (PROTOTYPES - NOT CANONICAL).

Standard library only. Regenerates every SVG in ./svg, the review board, and
the numeric validation report (validation.txt). Run from any directory:

    python design/prototypes/issue-202/build_prototypes.py

Nothing produced here is a canonical asset. Accepted SVG masters are promoted to
docs/visual-canon/ only after explicit Owner acceptance recorded on #202.
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
SVG_DIR = HERE / "svg"

# Home Assistant Settings colours, verified from home-assistant/frontend
# src/panels/config/config-sections.ts at commit 119e077a544c33789d62a154478400560f5c299e.
HA_PEOPLE = "#5A87FA"
HA_AREAS = "#E48629"
HA_DEVICES = "#0D47A1"

# Material Design Icons reference paths (Templarian/MaterialDesign-SVG @ 9e04201,
# Apache-2.0), used ONLY as comparison references for the differentiation checks.
MDI = {
    "sofa": "M12.5 7C12.5 5.89 13.39 5 14.5 5H18C19.1 5 20 5.9 20 7V9.16C18.84 9.57 18 10.67 18 11.97V14H12.5V7M6 14H11.5V7C11.5 5.89 10.61 5 9.5 5H6C4.9 5 4 5.9 4 7V9.16C5.16 9.57 6 10.67 6 11.97V14M21.12 10.54C20.44 10.27 19.67 10.43 19.15 10.95C18.75 11.35 18.5 11.9 18.5 12.5V15H5.5V12.5C5.5 11.5 4.83 10.65 3.91 10.31C3.24 10.07 2.44 10.18 1.88 10.66C1.26 11.13 1 11.79 1 12.5V18C1 18.55 1.45 19 2 19H3V20C3 20.55 3.45 21 4 21H6C6.55 21 7 20.55 7 20V19H17V20C17 20.55 17.45 21 18 21H20C20.55 21 21 20.55 21 20V19H22C22.55 19 23 18.55 23 18V12.5C23 11.67 22.5 10.89 21.12 10.54Z",
    "devices": "M3 6H21V4H3C1.9 4 1 4.9 1 6V18C1 19.1 1.9 20 3 20H7V18H3V6M13 12H9V13.78C8.39 14.33 8 15.11 8 16C8 16.89 8.39 17.67 9 18.22V20H13V18.22C13.61 17.67 14 16.88 14 16S13.61 14.33 13 13.78V12M11 17.5C10.17 17.5 9.5 16.83 9.5 16S10.17 14.5 11 14.5 12.5 15.17 12.5 16 11.83 17.5 11 17.5M22 8H16C15.5 8 15 8.5 15 9V19C15 19.5 15.5 20 16 20H22C22.5 20 23 19.5 23 19V9C23 8.5 22.5 8 22 8M21 18H17V10H21V18Z",
    "account": "M12,4A4,4 0 0,1 16,8A4,4 0 0,1 12,12A4,4 0 0,1 8,8A4,4 0 0,1 12,4M12,14C16.42,14 20,15.79 20,18V20H4V18C4,15.79 7.58,14 12,14Z",
    "shield-lock": "M12,1L3,5V11C3,16.55 6.84,21.74 12,23C17.16,21.74 21,16.55 21,11V5L12,1M12,7C13.4,7 14.8,8.1 14.8,9.5V11C15.4,11 16,11.6 16,12.3V15.8C16,16.4 15.4,17 14.7,17H9.2C8.6,17 8,16.4 8,15.7V12.2C8,11.6 8.6,11 9.2,11V9.5C9.2,8.1 10.6,7 12,7M12,8.2C11.2,8.2 10.5,8.7 10.5,9.5V11H13.5V9.5C13.5,8.7 12.8,8.2 12,8.2Z",
    "security": "M12,12H19C18.47,16.11 15.72,19.78 12,20.92V12H5V6.3L12,3.19M12,1L3,5V11C3,16.55 6.84,21.73 12,23C17.16,21.73 21,16.55 21,11V5L12,1Z",
}


def svg(view_w: float, view_h: float, body: str, title: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {view_w:g} {view_h:g}" '
        f'role="img" aria-labelledby="t">\n<title id="t">{escape(title)} (PROTOTYPE - not canonical)</title>\n'
        f"{body}\n</svg>\n"
    )


def write(name: str, content: str) -> None:
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    (SVG_DIR / name).write_text(content, encoding="utf-8")


# ---------------------------------------------------------------------------
# BehavesWell Interlock
# ---------------------------------------------------------------------------
# Block body: width W, height H. The top-edge profile is a list of (x, rise)
# points from x=0 to x=W; rise >= 0 is the height above the edge. Male
# connectors are the profile drawn upward from the top edge. Female recesses are
# the SAME profile drawn upward from the bottom edge, i.e. cut into the body.
# Because both edges use one profile, a block's bottom edge is congruent with
# any block's top edge: blocks mate exactly (no gap, no overlap) by construction.
W = 96.0
H = 108.0
R = 12.0  # connector height

# Four connectors from the horizontal cross-section through the tops of H T B W:
#   1 short left (H)  2 long central (T bar)  3 short angled (B)  4 W-derived diagonals
PROFILE: list[tuple[float, float]] = [
    (0, 0),
    (8, 0),
    (8, R),
    (18, R),
    (18, 0),  # 1  short left
    (26, 0),
    (26, R),
    (52, R),
    (52, 0),  # 2  long central
    (60, 0),
    (60, R),
    (66, R),
    (71, 0),  # 3  short angled (one slanted side)
    (76, 0),
    (79, R),
    (81.5, R),
    (83, R * 0.42),
    (84.5, R),
    (87, R),
    (90, 0),  # 4  W diagonals
    (96, 0),
]


def block_outline(x0: float = 0.0, y0: float = 0.0) -> list[tuple[float, float]]:
    """Closed outline of one block; (x0, y0) is the top-left of the body."""
    top = [(x0 + x, y0 - r) for x, r in PROFILE]
    bottom = [(x0 + x, y0 + H - r) for x, r in reversed(PROFILE)]
    return top + bottom


def path_d(points: list[tuple[float, float]]) -> str:
    return "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in points) + " Z"


def point_in_polygon(px: float, py: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > py) != (y2 > py):
            xc = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
            if px < xc:
                inside = not inside
    return inside


def validate_mating() -> list[str]:
    """Numeric proof of exact mating and vertical insertability."""
    lines: list[str] = []
    lower = block_outline(0, 0)
    upper_seated = block_outline(0, -H)  # upper block resting on the lower block
    step = 0.137  # irrational-ish step so samples avoid vertices
    xs = [i * step + 0.0313 for i in range(int(W / step))]
    ys = [-R - 2 + j * step + 0.0271 for j in range(int((R + 4) / step))]
    overlap = gap = samples = 0
    for x in xs:
        for y in ys:
            a = point_in_polygon(x, y, upper_seated)
            b = point_in_polygon(x, y, lower)
            samples += 1
            if a and b:
                overlap += 1
            elif not a and not b and -R <= y <= 0:
                gap += 1
    lines.append(f"Seated joint band: {samples} samples, overlap={overlap}, gap={gap}")
    # Congruence of edges: the upper block's bottom edge equals the lower block's top edge.
    up_bottom = sorted((round(x, 6), round(y, 6)) for x, y in upper_seated[len(PROFILE) :])
    lo_top = sorted((round(x, 6), round(y, 6)) for x, y in lower[: len(PROFILE)])
    lines.append(f"Edge congruence (upper bottom == lower top): {up_bottom == lo_top}")
    # Vertical insertion: lower the upper block from 1.5 R above seat to seated; no overlap at any step.
    collisions = 0
    for k in range(0, 31):
        lift = 1.5 * R * (1 - k / 30)
        poly = block_outline(0, -H - lift)
        for x in xs[::3]:
            for y in ys[::3]:
                if point_in_polygon(x, y, poly) and point_in_polygon(x, y, lower):
                    collisions += 1
    lines.append(f"Vertical insertion (31 positions): collisions={collisions}")
    # Nested slices: every connector narrows (or keeps width) upward, so no undercut.
    ok = True
    for c in _connectors():
        prev = None
        for t in [i / 20 for i in range(1, 21)]:
            iv = _intervals(c, t * R * 0.999)
            if prev is not None and not all(
                any(p0 - 1e-9 <= a and b <= p1 + 1e-9 for p0, p1 in prev) for a, b in iv
            ):
                ok = False
            prev = iv
    lines.append(f"Connectors free of undercut (nested horizontal slices): {ok}")
    return lines


def _connectors() -> list[list[tuple[float, float]]]:
    out, cur = [], []
    for x, r in PROFILE:
        cur.append((x, r))
        if r == 0 and len(cur) > 1 and any(rr > 0 for _, rr in cur):
            out.append(cur)
            cur = [(x, r)]
        elif r == 0:
            cur = [(x, r)]
    return out


def _intervals(conn: list[tuple[float, float]], h: float) -> list[tuple[float, float]]:
    xs = []
    for (x1, r1), (x2, r2) in zip(conn, conn[1:], strict=False):
        if (r1 - h) * (r2 - h) < 0:
            xs.append(x1 + (h - r1) * (x2 - x1) / (r2 - r1))
        elif r1 == h and r2 == h:
            xs.extend([x1, x2])
    xs.sort()
    return [(xs[i], xs[i + 1]) for i in range(0, len(xs) - 1, 2)]


THEMES = {
    "light": {"fill": "#FFFFFF", "stroke": "#1A1A1A", "glyph": "#1A1A1A"},
    "dark": {"fill": "#1C1F24", "stroke": "#F4F1EA", "glyph": "#F4F1EA"},
    "mono-bw": {"fill": "#FFFFFF", "stroke": "#000000", "glyph": "#000000"},
    "mono-wb": {"fill": "#000000", "stroke": "#FFFFFF", "glyph": "#FFFFFF"},
}


def foundation_glyph(cx: float, cy: float, s: float, colour: str, sw: float) -> str:
    """PROVISIONAL Foundation glyph: datum, three rising beams, three piers (24-unit box)."""

    def p(x: float, y: float) -> str:
        return f"{cx + (x - 12) * s:.2f} {cy + (y - 12) * s:.2f}"

    w = sw
    return (
        f'<g fill="none" stroke="{colour}" stroke-width="{w:.2f}" stroke-linecap="square">'
        f'<path d="M{p(12, 13.5)} L{p(12, 2.5)}"/>'  # front corner beam, tallest
        f'<path d="M{p(5.5, 13.5)} L{p(5.5, 6.5)}"/>'  # rear-left beam
        f'<path d="M{p(18.5, 13.5)} L{p(18.5, 6.5)}"/>'  # rear-right beam
        f'<path d="M{p(2.5, 14.5)} L{p(21.5, 14.5)}" stroke-width="{w * 1.6:.2f}"/>'  # datum / footing
        "</g>"
        f'<g fill="{colour}">'
        f'<path d="M{p(4, 16.5)} L{p(7, 16.5)} L{p(6.4, 21.5)} L{p(4.6, 21.5)} Z"/>'
        f'<path d="M{p(10.5, 16.5)} L{p(13.5, 16.5)} L{p(12.9, 21.5)} L{p(11.1, 21.5)} Z"/>'
        f'<path d="M{p(17, 16.5)} L{p(20, 16.5)} L{p(19.4, 21.5)} L{p(17.6, 21.5)} Z"/>'
        "</g>"
    )


def block_svg_body(
    x0: float, y0: float, theme: str, sw: float, glyph: str = "", label: str = ""
) -> str:
    t = THEMES[theme]
    out = (
        f'<path d="{path_d(block_outline(x0, y0))}" fill="{t["fill"]}" stroke="{t["stroke"]}" '
        f'stroke-width="{sw:g}" stroke-linejoin="round"/>'
    )
    if glyph == "foundation":
        out += foundation_glyph(x0 + W / 2, y0 + H * 0.45, 2.6, t["glyph"], 2.0)
    if label:
        out += (
            f'<text x="{x0 + W / 2:.1f}" y="{y0 + H - R - 6:.1f}" text-anchor="middle" '
            f'font-family="Segoe UI, Roboto, sans-serif" font-size="11" fill="{t["glyph"]}">{label}</text>'
        )
    return out


def build_interlock() -> None:
    pad = 8
    for theme in THEMES:
        # Single block (icon form), with provisional Foundation glyph and empty glyph field.
        vb_w, vb_h = W + 2 * pad, H + R + 2 * pad
        write(
            f"interlock-block-{theme}.svg",
            svg(
                vb_w,
                vb_h,
                block_svg_body(pad, pad + R, theme, 4),
                f"BehavesWell Interlock block, {theme}",
            ),
        )
        write(
            f"interlock-foundation-{theme}.svg",
            svg(
                vb_w,
                vb_h,
                block_svg_body(pad, pad + R, theme, 4, glyph="foundation"),
                f"BehavesWell Interlock Foundation block (provisional glyph), {theme}",
            ),
        )
    # Solid small-size variant (silhouette, glyph knocked out) for 16-24 px evaluation.
    vb_w, vb_h = W + 16, H + R + 16
    for theme, (fg, bg) in {
        "light": ("#1A1A1A", "#FFFFFF"),
        "dark": ("#F4F1EA", "#1C1F24"),
    }.items():
        body = f'<path d="{path_d(block_outline(8, 8 + R))}" fill="{fg}"/>' + foundation_glyph(
            8 + W / 2, 8 + R + H * 0.45, 2.6, bg, 5.2
        )
        write(
            f"interlock-foundation-solid-{theme}.svg",
            svg(vb_w, vb_h, body, f"Interlock Foundation, solid small-size variant, {theme}"),
        )

    # Stacks: two connected; exploded pair; three nonconsecutive; full stack.
    names = [
        "Foundation",
        "Truth",
        "Identity",
        "Operational Trust",
        "Stewardship",
        "Continuity",
        "Concierge",
    ]
    for theme in ("light", "dark", "mono-bw"):

        def stack(
            members: list[str], explode: float = 0.0, theme: str = theme
        ) -> tuple[str, float, float]:
            n = len(members)
            vb_w = W + 2 * pad
            vb_h = n * H + R + 2 * pad + explode * (n - 1)
            body = ""
            for i, name in enumerate(members):  # members listed bottom-up
                y0 = pad + R + (n - 1 - i) * (H + explode)
                glyph = "foundation" if name == "Foundation" else ""
                body += block_svg_body(pad, y0, theme, 3, glyph=glyph, label=name)
            return body, vb_w, vb_h

        for key, members, explode in [
            ("stack-two", ["Foundation", "Truth"], 0.0),
            ("stack-two-exploded", ["Foundation", "Truth"], 22.0),
            ("stack-three-nonconsecutive", ["Foundation", "Identity", "Concierge"], 0.0),
            ("stack-full", names, 0.0),
        ]:
            body, vw, vh = stack(members, explode)
            write(f"interlock-{key}-{theme}.svg", svg(vw, vh, body, f"Interlock {key}, {theme}"))


# ---------------------------------------------------------------------------
# Subject icons
# ---------------------------------------------------------------------------
def places_body(field: str | None, ink: str, wall: float = 4.2) -> str:
    """Places floor plan on a 100-unit circle; two partition stubs (D5)."""
    c = f'<circle cx="50" cy="50" r="50" fill="{field}"/>' if field else ""
    x0, y0, x1, y1 = 26.0, 26.0, 74.0, 74.0
    door_top, door_hinge = 47.0, 62.0  # opening on the right wall; leaf length = opening = 15
    leaf = door_hinge - door_top
    walls = (
        f'<path d="M{x1} {door_top} L{x1} {y0} L{x0} {y0} L{x0} {y1} L{x1} {y1} L{x1} {door_hinge}" '
        f'fill="none" stroke="{ink}" stroke-width="{wall}" stroke-linejoin="round" stroke-linecap="round"/>'
        f'<path d="M47.5 {y0} L47.5 46" stroke="{ink}" stroke-width="{wall}" stroke-linecap="round"/>'  # stub from top wall
        f'<path d="M{x0} 48.5 L42.5 48.5" stroke="{ink}" stroke-width="{wall}" stroke-linecap="round"/>'  # stub from left wall
    )
    thin = wall * 0.45
    door = (
        f'<path d="M{x1} {door_hinge} L{x1 - leaf} {door_hinge}" stroke="{ink}" stroke-width="{thin:.2f}" stroke-linecap="round"/>'
        f'<path d="M{x1 - leaf} {door_hinge} A{leaf} {leaf} 0 0 1 {x1} {door_top}" fill="none" stroke="{ink}" stroke-width="{thin:.2f}"/>'
    )
    return c + walls + door


def assets_body(variant: str, field: str | None, ink: str) -> str:
    c = f'<circle cx="50" cy="50" r="50" fill="{field}"/>' if field else ""
    sw = 4.0
    frame = lambda x, y, w, h: (  # noqa: E731
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="1.5" fill="none" stroke="{ink}" stroke-width="{sw}"/>'
        f'<path d="M{x + 4} {y + h - 4} L{x + w * 0.42} {y + h * 0.45} L{x + w * 0.62} {y + h * 0.68} '
        f'L{x + w * 0.74} {y + h * 0.56} L{x + w - 4} {y + h - 4}" fill="none" stroke="{ink}" stroke-width="{sw * 0.6}" stroke-linejoin="round"/>'
    )
    device = lambda x, y, w, h: (  # noqa: E731
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2.5" fill="none" stroke="{ink}" stroke-width="{sw}"/>'
        f'<circle cx="{x + w / 2}" cy="{y + h - 4.5}" r="1.4" fill="{ink}"/>'
    )
    sofa_outline = lambda x, y, w, h: (  # noqa: E731
        f'<path d="M{x + 4} {y + h * 0.45} L{x + 4} {y + 3} L{x + w - 4} {y + 3} L{x + w - 4} {y + h * 0.45}" '
        f'fill="none" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>'
        f'<path d="M{x} {y + h * 0.4} L{x} {y + h - 2} L{x + w} {y + h - 2} L{x + w} {y + h * 0.4}" '
        f'fill="none" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="round"/>'
        f'<path d="M{x + 4} {y + h * 0.62} L{x + w - 4} {y + h * 0.62}" stroke="{ink}" stroke-width="{sw * 0.8}"/>'
    )
    if variant == "A":  # handoff composition: frame + device above, sofa below (equal weight)
        return c + frame(24, 24, 26, 20) + device(57, 22, 17, 25) + sofa_outline(25, 55, 50, 20)
    # B: framed object dominant; device and a small sofa secondary (sofa de-emphasized)
    return c + frame(22, 22, 36, 28) + device(63, 22, 15, 24) + sofa_outline(41, 58, 34, 16)


def build_subjects() -> None:
    write("places-colour.svg", svg(100, 100, places_body(HA_AREAS, "#FFFFFF"), "Places, colour"))
    write(
        "places-mono-bw.svg",
        svg(100, 100, places_body("#000000", "#FFFFFF"), "Places, black field"),
    )
    write(
        "places-mono-wb.svg",
        svg(100, 100, places_body("#FFFFFF", "#000000"), "Places, white field"),
    )
    write(
        "places-glyph-only.svg",
        svg(100, 100, places_body(None, "currentColor"), "Places, glyph only"),
    )
    write(
        "places-colour-heavy.svg",
        svg(
            100,
            100,
            places_body(HA_AREAS, "#FFFFFF", wall=6.0),
            "Places, heavy walls (small sizes)",
        ),
    )
    for v in ("A", "B"):
        write(
            f"assets-{v}-colour.svg",
            svg(100, 100, assets_body(v, HA_DEVICES, "#FFFFFF"), f"Assets variant {v}"),
        )
        write(
            f"assets-{v}-mono-bw.svg",
            svg(100, 100, assets_body(v, "#000000", "#FFFFFF"), f"Assets variant {v}, black field"),
        )

    # Home Assistant references for the differentiation check (MDI glyph scaled into a 100 circle).
    def ha_ref(path: str, colour: str) -> str:
        return f'<circle cx="50" cy="50" r="50" fill="{colour}"/><g transform="translate(22 22) scale(2.333)"><path d="{path}" fill="#FFFFFF"/></g>'

    write(
        "ref-ha-areas.svg",
        svg(100, 100, ha_ref(MDI["sofa"], HA_AREAS), "Reference: Home Assistant Areas"),
    )
    write(
        "ref-ha-devices.svg",
        svg(
            100,
            100,
            ha_ref(MDI["devices"], HA_DEVICES),
            "Reference: Home Assistant Devices & services",
        ),
    )
    write(
        "ref-ha-people.svg",
        svg(100, 100, ha_ref(MDI["account"], HA_PEOPLE), "Reference: Home Assistant People"),
    )


# ---------------------------------------------------------------------------
# Operational Trust differentiation (glyph-only, 24-unit box)
# ---------------------------------------------------------------------------
def ot_glyph(variant: str, ink: str) -> str:
    sw = 1.6
    if (
        variant == "A"
    ):  # literal selected metaphor: curved shield + rounded padlock (closest to generic)
        shield = (
            '<path d="M12 2.2 L20 5.4 V11 C20 16 16.6 20.4 12 21.8 C7.4 20.4 4 16 4 11 V5.4 Z"/>'
        )
        lock = '<rect x="8.8" y="11" width="6.4" height="5.4" rx="0.8"/><path d="M10.2 11 V9.3 A1.8 1.8 0 0 1 13.8 9.3 V11"/>'
    elif variant == "B":  # architectural: faceted shield, squared shackle, datum line as the check
        shield = '<path d="M5 3.2 H19 V10.5 L12 21.2 L5 10.5 Z"/>'
        lock = '<path d="M10 11.5 V8 H14 V11.5"/><rect x="8.5" y="11.5" width="7" height="4.8"/><path d="M8.5 13.9 H15.5"/>'
    else:  # C: faceted shield whose top edge carries a single Interlock connector; squared padlock
        shield = '<path d="M4.5 3.5 H10 V2 H14 V3.5 H19.5 V10.5 L12 21.2 L4.5 10.5 Z"/>'
        lock = '<path d="M10 11.5 V8.2 H14 V11.5"/><rect x="8.5" y="11.5" width="7" height="4.8"/>'
    return f'<g fill="none" stroke="{ink}" stroke-width="{sw}" stroke-linejoin="miter" stroke-linecap="square">{shield}{lock}</g>'


def build_ot() -> None:
    for v in ("A", "B", "C"):
        write(
            f"ot-{v}.svg",
            svg(
                24,
                24,
                ot_glyph(v, "currentColor"),
                f"Operational Trust glyph variant {v} (provisional)",
            ),
        )
    write(
        "ref-mdi-shield-lock.svg",
        svg(
            24,
            24,
            f'<path d="{MDI["shield-lock"]}" fill="currentColor"/>',
            "Reference: MDI shield-lock (generic)",
        ),
    )
    write(
        "ref-mdi-security.svg",
        svg(
            24,
            24,
            f'<path d="{MDI["security"]}" fill="currentColor"/>',
            "Reference: MDI security (generic)",
        ),
    )


# ---------------------------------------------------------------------------
# Review board
# ---------------------------------------------------------------------------
SIZES = [16, 20, 24, 32, 48, 64, 128]


def board() -> None:
    def row(files: list[str], bg: str, fg: str, sizes: list[int] = SIZES, label: str = "") -> str:
        cells = ""
        for f in files:
            imgs = "".join(
                f'<img src="svg/{f}" style="height:{s}px;margin:4px;vertical-align:bottom" alt="{f} at {s}px">'
                for s in sizes
            )
            cells += f'<div class="cell"><div class="cap">{f}</div>{imgs}</div>'
        return f'<div class="row" style="background:{bg};color:{fg}"><div class="lab">{label}</div>{cells}</div>'

    def glyph_row(files: list[str], bg: str, fg: str, label: str) -> str:
        cells = ""
        for f in files:
            raw = (SVG_DIR / f).read_text(encoding="utf-8").replace("currentColor", fg)
            imgs = "".join(
                f'<span style="display:inline-block;width:{s}px;height:{s}px;margin:4px">{raw.replace("<svg ", f"<svg width={s} height={s} ")}</span>'
                for s in SIZES
            )
            cells += f'<div class="cell"><div class="cap">{f}</div>{imgs}</div>'
        return f'<div class="row" style="background:{bg};color:{fg}"><div class="lab">{label}</div>{cells}</div>'

    html = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>#202 Stage 3 prototypes (NOT CANONICAL)</title>",
        "<style>body{font-family:Segoe UI,Roboto,sans-serif;margin:0;background:#888}h2{margin:0;padding:10px 14px;background:#222;color:#fff;font-size:16px}"
        ".row{padding:8px 14px;display:flex;flex-wrap:wrap;align-items:flex-end;gap:14px}.cell{display:inline-block}.cap{font-size:11px;opacity:.75}"
        ".lab{width:100%;font-size:12px;font-weight:600}.banner{background:#b00020;color:#fff;padding:8px 14px;font-weight:700}</style></head><body>",
        "<div class='banner'>PROTOTYPES FOR OWNER VISUAL REVIEW - NOT CANONICAL - Issue #202 Stage 3</div>",
    ]
    html.append("<h2>Places (two partition stubs, D5) - 16 to 128 px</h2>")
    html.append(
        row(["places-colour.svg", "places-colour-heavy.svg"], "#FAFAFA", "#111", label="Light page")
    )
    html.append(
        row(["places-colour.svg", "places-colour-heavy.svg"], "#111111", "#EEE", label="Dark page")
    )
    html.append(
        row(["places-mono-bw.svg", "places-mono-wb.svg"], "#DDDDDD", "#111", label="Monochrome")
    )
    html.append("<h2>Assets vs Home Assistant Areas / Devices (differentiation)</h2>")
    html.append(
        row(
            [
                "assets-A-colour.svg",
                "assets-B-colour.svg",
                "ref-ha-devices.svg",
                "ref-ha-areas.svg",
                "places-colour.svg",
                "ref-ha-people.svg",
            ],
            "#FAFAFA",
            "#111",
            sizes=[20, 24, 40, 64],
            label="Light page: Assets A, Assets B, HA Devices, HA Areas, Places, HA People",
        )
    )
    html.append(
        row(
            ["assets-A-mono-bw.svg", "assets-B-mono-bw.svg"],
            "#DDDDDD",
            "#111",
            sizes=[20, 24, 40, 64],
            label="Monochrome: Assets A, Assets B (colour removed: does the sofa read as Areas?)",
        )
    )
    html.append("<h2>BehavesWell Interlock - single block and Foundation (provisional glyph)</h2>")
    html.append(
        row(
            [
                "interlock-block-light.svg",
                "interlock-foundation-light.svg",
                "interlock-foundation-solid-light.svg",
            ],
            "#FAFAFA",
            "#111",
            label="Light",
        )
    )
    html.append(
        row(
            [
                "interlock-block-dark.svg",
                "interlock-foundation-dark.svg",
                "interlock-foundation-solid-dark.svg",
            ],
            "#111111",
            "#EEE",
            label="Dark",
        )
    )
    html.append(
        row(
            ["interlock-foundation-mono-bw.svg", "interlock-foundation-mono-wb.svg"],
            "#888888",
            "#111",
            label="Monochrome",
        )
    )
    html.append(
        "<h2>Interlock stacks - exploded pair, connected pair, nonconsecutive three, full stack</h2>"
    )
    for theme, bg in (("light", "#FAFAFA"), ("dark", "#111111"), ("mono-bw", "#DDDDDD")):
        html.append(
            row(
                [
                    f"interlock-stack-two-exploded-{theme}.svg",
                    f"interlock-stack-two-{theme}.svg",
                    f"interlock-stack-three-nonconsecutive-{theme}.svg",
                    f"interlock-stack-full-{theme}.svg",
                ],
                bg,
                "#888",
                sizes=[420],
                label=theme,
            )
        )
    html.append("<h2>Operational Trust vs generic security imagery (glyph only)</h2>")
    files = ["ot-A.svg", "ot-B.svg", "ot-C.svg", "ref-mdi-shield-lock.svg", "ref-mdi-security.svg"]
    html.append(
        glyph_row(
            files,
            "#FAFAFA",
            "#1A1A1A",
            "Light: OT-A literal, OT-B architectural, OT-C Interlock-notched, MDI shield-lock, MDI security",
        )
    )
    html.append(glyph_row(files, "#111111", "#F4F1EA", "Dark"))
    html.append("</body></html>")
    (HERE / "review-board.html").write_text("\n".join(html), encoding="utf-8")


def main() -> None:
    build_interlock()
    build_subjects()
    build_ot()
    board()
    report = [
        "Issue #202 Stage 3 - Interlock mating validation (generated by build_prototypes.py)",
        "",
    ]
    report += validate_mating()
    (HERE / "validation.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))


if __name__ == "__main__":
    main()
