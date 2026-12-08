"""Minimal TrueType reader used to set the BehavesWell wordmark as outlines (standard library only).

Reads cmap (format 4), hmtx, loca/glyf (simple and composite glyphs), legacy 'kern'
format 0, GPOS PairPos (formats 1 and 2, including Extension lookups) for the 'kern'
feature, the name table, OS/2 metrics and the fvar default instance. It does not apply
gvar, so a variable font yields its default instance only. It produces outlines in font
units; nothing here is shaping-complete (no ligatures, no contextual alternates), which
is adequate for the Latin string BehavesWell and stated as a limitation.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path

FONT_DIR = Path("C:/Windows/Fonts")


def _u16(b: bytes, o: int) -> int:
    return struct.unpack_from(">H", b, o)[0]


def _i16(b: bytes, o: int) -> int:
    return struct.unpack_from(">h", b, o)[0]


def _u32(b: bytes, o: int) -> int:
    return struct.unpack_from(">I", b, o)[0]


Contour = list[tuple[float, float, bool]]  # (x, y, on_curve)


@dataclass
class Font:
    path: Path
    data: bytes = field(repr=False)
    tables: dict[str, tuple[int, int]] = field(default_factory=dict, repr=False)

    @classmethod
    def load(cls, filename: str) -> Font:
        return cls.from_path(FONT_DIR / filename)

    @classmethod
    def from_path(cls, p: Path) -> Font:
        f = cls(p, p.read_bytes())
        n = _u16(f.data, 4)
        for i in range(n):
            o = 12 + 16 * i
            tag = f.data[o : o + 4].decode("latin-1")
            f.tables[tag] = (_u32(f.data, o + 8), _u32(f.data, o + 12))
        f._init()
        return f

    def t(self, tag: str) -> int:
        return self.tables[tag][0]

    # ------------------------------------------------------------------ metrics
    def _init(self) -> None:
        d = self.data
        head = self.t("head")
        self.upm = _u16(d, head + 18)
        self.loca_long = _i16(d, head + 50) == 1
        self.num_glyphs = _u16(d, self.t("maxp") + 4)
        hhea = self.t("hhea")
        self.num_hm = _u16(d, hhea + 34)
        os2 = self.t("OS/2")
        ver = _u16(d, os2)
        self.weight_class = _u16(d, os2 + 4)
        self.fs_type = _u16(d, os2 + 8)
        self.x_height = _i16(d, os2 + 86) if ver >= 2 else None
        self.cap_height = _i16(d, os2 + 88) if ver >= 2 else None
        self._cmap = self._read_cmap()
        self._kern = self._read_kern()
        self._gpos = self._read_gpos_pairs()

    def _read_cmap(self) -> dict[int, int]:
        d, base = self.data, self.t("cmap")
        best = None
        for i in range(_u16(d, base + 2)):
            pid, eid, off = (
                _u16(d, base + 4 + 8 * i),
                _u16(d, base + 6 + 8 * i),
                _u32(d, base + 8 + 8 * i),
            )
            if _u16(d, base + off) == 4 and (pid, eid) in ((3, 1), (0, 3), (0, 4)):
                best = base + off
                break
        if best is None:
            raise ValueError(f"{self.path.name}: no format 4 Unicode cmap")
        o = best
        segx2 = _u16(d, o + 6)
        ends, starts = o + 14, o + 16 + segx2
        deltas, ranges = starts + segx2, starts + 2 * segx2
        out: dict[int, int] = {}
        for s in range(segx2 // 2):
            end, start = _u16(d, ends + 2 * s), _u16(d, starts + 2 * s)
            delta, ro = _i16(d, deltas + 2 * s), _u16(d, ranges + 2 * s)
            for c in range(start, end + 1):
                if c > 0x24F:  # Latin is enough here
                    break
                if ro == 0:
                    g = (c + delta) & 0xFFFF
                else:
                    g = _u16(d, ranges + 2 * s + ro + 2 * (c - start))
                    g = (g + delta) & 0xFFFF if g else 0
                out[c] = g
        return out

    def glyph(self, ch: str) -> int:
        return self._cmap.get(ord(ch), 0)

    def advance(self, g: int) -> int:
        hm = self.t("hmtx")
        return _u16(self.data, hm + 4 * min(g, self.num_hm - 1))

    # ------------------------------------------------------------------ outlines
    def _loca(self, g: int) -> tuple[int, int]:
        loca = self.t("loca")
        if self.loca_long:
            return _u32(self.data, loca + 4 * g), _u32(self.data, loca + 4 * g + 4)
        return 2 * _u16(self.data, loca + 2 * g), 2 * _u16(self.data, loca + 2 * g + 2)

    def contours(self, g: int) -> list[Contour]:
        a, b = self._loca(g)
        if a == b:
            return []
        d, o = self.data, self.t("glyf") + a
        nc = _i16(d, o)
        if nc < 0:
            return self._composite(o + 10)
        ends = [_u16(d, o + 10 + 2 * i) for i in range(nc)]
        npts = ends[-1] + 1 if ends else 0
        p = o + 10 + 2 * nc
        p += 2 + _u16(d, p)  # skip instructions
        flags = []
        while len(flags) < npts:
            f = d[p]
            p += 1
            flags.append(f)
            if f & 8:
                r = d[p]
                p += 1
                flags.extend([f] * r)
        xs, ys = [], []
        for coords, short, same in ((xs, 2, 16), (ys, 4, 32)):
            v = 0
            for f in flags:
                if f & short:
                    dv = d[p]
                    p += 1
                    v += dv if f & same else -dv
                elif not f & same:
                    v += _i16(d, p)
                    p += 2
                coords.append(v)
        out, s = [], 0
        for e in ends:
            out.append([(xs[i], ys[i], bool(flags[i] & 1)) for i in range(s, e + 1)])
            s = e + 1
        return out

    def _composite(self, p: int) -> list[Contour]:
        d, out = self.data, []
        while True:
            flags, gi = _u16(d, p), _u16(d, p + 2)
            p += 4
            if flags & 1:
                dx, dy = _i16(d, p), _i16(d, p + 2)
                p += 4
            else:
                dx, dy = struct.unpack_from(">bb", d, p)
                p += 2
            a = b = c = e = 1.0
            b = c = 0.0
            if flags & 8:
                a = e = _i16(d, p) / 16384
                p += 2
            elif flags & 0x40:
                a, e = _i16(d, p) / 16384, _i16(d, p + 2) / 16384
                p += 4
            elif flags & 0x80:
                a, b, c, e = (_i16(d, p + 2 * k) / 16384 for k in range(4))
                p += 8
            for con in self.contours(gi):
                out.append([(a * x + c * y + dx, b * x + e * y + dy, on) for x, y, on in con])
            if not flags & 0x20:
                return out

    # ------------------------------------------------------------------ kerning
    def _read_kern(self) -> dict[tuple[int, int], int]:
        if "kern" not in self.tables:
            return {}
        d, o = self.data, self.t("kern")
        out: dict[tuple[int, int], int] = {}
        if _u16(d, o) != 0:
            return out
        p = o + 4
        for _ in range(_u16(d, o + 2)):
            length, cov = _u16(d, p + 2), _u16(d, p + 4)
            if cov >> 8 == 0 and cov & 1:
                n = _u16(d, p + 6)
                for i in range(n):
                    q = p + 14 + 6 * i
                    out[(_u16(d, q), _u16(d, q + 2))] = _i16(d, q + 4)
            p += length
        return out

    def _coverage(self, o: int) -> dict[int, int]:
        d, fmt, out = self.data, _u16(self.data, o), {}
        if fmt == 1:
            for i in range(_u16(d, o + 2)):
                out[_u16(d, o + 4 + 2 * i)] = i
        else:
            for i in range(_u16(d, o + 2)):
                s, e, idx = (_u16(d, o + 4 + 6 * i + 2 * k) for k in range(3))
                for g in range(s, e + 1):
                    out[g] = idx + g - s
        return out

    def _classdef(self, o: int) -> dict[int, int]:
        d, fmt, out = self.data, _u16(self.data, o), {}
        if fmt == 1:
            s = _u16(d, o + 2)
            for i in range(_u16(d, o + 4)):
                out[s + i] = _u16(d, o + 6 + 2 * i)
        else:
            for i in range(_u16(d, o + 2)):
                s, e, c = (_u16(d, o + 4 + 6 * i + 2 * k) for k in range(3))
                for g in range(s, e + 1):
                    out[g] = c
        return out

    @staticmethod
    def _vsize(fmt: int) -> int:
        return 2 * bin(fmt).count("1")

    def _xadv(self, o: int, fmt: int) -> int:
        """XAdvance of a ValueRecord (other fields skipped)."""
        if not fmt & 4:
            return 0
        skip = 2 * bin(fmt & 3).count("1")
        return _i16(self.data, o + skip)

    def _read_gpos_pairs(self):
        """Return a function (left, right) -> XAdvance adjustment from the GPOS 'kern' feature."""
        if "GPOS" not in self.tables:
            return None
        d, g = self.data, self.t("GPOS")
        fl, ll = g + _u16(d, g + 6), g + _u16(d, g + 8)
        lookups: set[int] = set()
        for i in range(_u16(d, fl)):
            if d[fl + 2 + 6 * i : fl + 6 + 6 * i] == b"kern":
                fo = fl + _u16(d, fl + 6 + 6 * i)
                for k in range(_u16(d, fo + 2)):
                    lookups.add(_u16(d, fo + 4 + 2 * k))
        subs: list[int] = []
        for li in sorted(lookups):
            lo = ll + _u16(d, ll + 2 + 2 * li)
            ltype = _u16(d, lo)
            for k in range(_u16(d, lo + 4)):
                so = lo + _u16(d, lo + 6 + 2 * k)
                if ltype == 9:
                    if _u16(d, so + 2) != 2:
                        continue
                    so = so + _u32(d, so + 4)
                elif ltype != 2:
                    continue
                subs.append(so)
        tables = []
        for so in subs:
            fmt = _u16(d, so)
            cov = self._coverage(so + _u16(d, so + 2))
            vf1, vf2 = _u16(d, so + 4), _u16(d, so + 6)
            rec = self._vsize(vf1) + self._vsize(vf2)
            if fmt == 1:
                tables.append(("p", so, cov, vf1, rec))
            elif fmt == 2:
                c1 = self._classdef(so + _u16(d, so + 8))
                c2 = self._classdef(so + _u16(d, so + 10))
                n2 = _u16(d, so + 14)
                tables.append(("c", so, cov, vf1, rec, c1, c2, n2))

        def pair(a: int, b: int) -> int | None:
            for tb in tables:
                kind, so, cov = tb[0], tb[1], tb[2]
                if a not in cov:
                    continue
                if kind == "p":
                    vf1, rec = tb[3], tb[4]
                    ps = so + _u16(d, so + 10 + 2 * cov[a])
                    for i in range(_u16(d, ps)):
                        q = ps + 2 + i * (2 + rec)
                        if _u16(d, q) == b:
                            return self._xadv(q + 2, vf1)
                else:
                    vf1, rec, c1, c2, n2 = tb[3:]
                    if b not in c2 and not c2:
                        continue
                    q = so + 16 + (c1.get(a, 0) * n2 + c2.get(b, 0)) * rec
                    v = self._xadv(q, vf1)
                    if v:
                        return v
            return None

        return pair

    def kern(self, a: int, b: int) -> tuple[int, str]:
        if self._gpos is not None:
            v = self._gpos(a, b)
            if v is not None:
                return v, "GPOS"
        if (a, b) in self._kern:
            return self._kern[(a, b)], "kern"
        return 0, "none"

    # ------------------------------------------------------------------ names
    def names(self) -> dict[int, str]:
        d, o = self.data, self.t("name")
        n, so = _u16(d, o + 2), o + _u16(d, o + 4)
        out: dict[int, str] = {}
        for i in range(n):
            r = o + 6 + 12 * i
            pid, eid, lang, nid, ln, off = (_u16(d, r + 2 * k) for k in range(6))
            if pid == 3 and eid == 1 and lang == 0x409 and nid not in out:
                out[nid] = d[so + off : so + off + ln].decode("utf-16-be", "replace")
        return out

    def fvar_default(self) -> dict[str, float] | None:
        if "fvar" not in self.tables:
            return None
        d, o = self.data, self.t("fvar")
        ao, n, size = _u16(d, o + 4), _u16(d, o + 8), _u16(d, o + 10)
        out = {}
        for i in range(n):
            a = o + ao + i * size
            tag = d[a : a + 4].decode("latin-1")
            out[tag] = struct.unpack_from(">i", d, a + 8)[0] / 65536
        return out


# ---------------------------------------------------------------------- set text
def contour_to_d(con: Contour, tx) -> str:
    """Quadratic TrueType contour to SVG path data through a point transform tx."""
    pts = list(con)
    if not pts:
        return ""
    if not pts[0][2]:
        if pts[-1][2]:
            pts = [pts[-1], *pts[:-1]]
        else:
            m = ((pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2, True)
            pts = [m, *pts]
    out = []
    x0, y0 = tx(pts[0][0], pts[0][1])
    out.append(f"M{x0:.2f} {y0:.2f}")
    i, n = 1, len(pts)
    while i <= n:
        x, y, on = pts[i % n]
        if on:
            X, Y = tx(x, y)
            out.append(f"L{X:.2f} {Y:.2f}")
            i += 1
        else:
            nx, ny, non = pts[(i + 1) % n]
            if not non:
                nx, ny = (x + nx) / 2, (y + ny) / 2
                adv = 1
            else:
                adv = 2
            cx, cy = tx(x, y)
            X, Y = tx(nx, ny)
            out.append(f"Q{cx:.2f} {cy:.2f} {X:.2f} {Y:.2f}")
            i += adv
    return " ".join(out) + " Z"


@dataclass
class Placed:
    ch: str
    glyph: int
    x: float  # pen position in font units (before scaling)
    contours: list[Contour]


def layout(font: Font, text: str, tracking: float = 0.0, extra: dict[int, float] | None = None):
    """Pen positions with font kerning; tracking in font units; extra[i] adds before glyph i."""
    placed, pen, log = [], 0.0, []
    prev = None
    for i, ch in enumerate(text):
        g = font.glyph(ch)
        if prev is not None:
            k, src = font.kern(prev, g)
            pen += k + tracking
            log.append((text[i - 1] + ch, k, src))
        if extra and i in extra:
            pen += extra[i]
        placed.append(Placed(ch, g, pen, font.contours(g)))
        pen += font.advance(g)
        prev = g
    return placed, pen, log
