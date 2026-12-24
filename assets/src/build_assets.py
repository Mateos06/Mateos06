#!/usr/bin/env python3
"""Generate every image used by the profile README.

    pip install -r assets/src/requirements.txt
    python assets/src/build_assets.py

The output is self-contained SVG: no scripts, no web fonts, no network calls.
Text is converted to vector paths so it renders identically on every device.
Animations are CSS only; with "reduce motion" enabled each image shows its
finished state.

Numbers drawn in a chart are copied from the source named beside them. Anything
that is not measured data is labelled as a toy example or a schematic.
"""
from __future__ import annotations

import hashlib
import io
import math
import random
import urllib.request
from html import escape
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
CACHE = Path(__file__).resolve().parent / ".fontcache"

GROUND, RAISED, RULE = "#1A1423", "#241C31", "#3A2F4A"
INK, MUTED = "#F5F0FA", "#B5A9C4"
AMBER, ROSE, IRIS, PLUM = "#FFB454", "#F2668B", "#9D8CFF", "#6C3F86"

# ---------------------------------------------------------------- typography
_GF = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FONT_FILES = {
    "stix": (_GF + "stixtwotext/STIXTwoText%5Bwght%5D.ttf",
             "7962b8b7811e6a896c9a91a0bccbb5241047770eb24d4997c5cb5fe21d5c0df2"),
    "plex": (_GF + "ibmplexsans/IBMPlexSans%5Bwdth,wght%5D.ttf",
             "3b031aa4216174205bd8471f88a49b91f093169e9e87bd5262242bc5967fe2e3"),
}
STYLES = {"serif": ("stix", {"wght": 600}),
          "body": ("plex", {"wght": 400, "wdth": 100}),
          "bold": ("plex", {"wght": 600, "wdth": 100})}


def _font_bytes(key: str) -> bytes:
    url, digest = FONT_FILES[key]
    path = CACHE / f"{key}.ttf"
    if not path.exists():
        CACHE.mkdir(exist_ok=True)
        with urllib.request.urlopen(url, timeout=60) as response:
            path.write_bytes(response.read())
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit(f"{path} does not match the pinned checksum; upstream font changed.")
    return data


class Face:
    def __init__(self, style: str):
        key, axes = STYLES[style]
        font = TTFont(io.BytesIO(_font_bytes(key)))
        instantiateVariableFont(font, axes, inplace=True)
        buffer = io.BytesIO()
        font.save(buffer)
        data = buffer.getvalue()
        self.style = style
        self.font = TTFont(io.BytesIO(data))
        self.glyphs = self.font.getGlyphSet()
        self.order = self.font.getGlyphOrder()
        self.upm = self.font["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(data))

    def shape(self, text: str):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": True})
        missing = [text[i.cluster] for i in buf.glyph_infos if i.codepoint == 0]
        if missing:
            raise SystemExit(f"{self.style} has no glyph for {missing!r}")
        return buf.glyph_infos, buf.glyph_positions

    def width(self, text: str, size: float) -> float:
        return sum(p.x_advance for p in self.shape(text)[1]) * size / self.upm


FACES: dict[str, Face] = {}


def face(style: str) -> Face:
    if style not in FACES:
        FACES[style] = Face(style)
    return FACES[style]


# ---------------------------------------------------------------- SVG canvas
def n(value: float) -> str:
    text = f"{value:.1f}"
    return text[:-2] if text.endswith(".0") else text


class Svg:
    def __init__(self, width: int, height: int, title: str, radius: int = 14, fill: str = GROUND):
        self.w, self.h, self.title = width, height, title
        self.body: list[str] = []
        self.css: list[str] = []
        self.defs: list[str] = []
        self.used: dict[str, str] = {}
        self.add(f'<rect width="{width}" height="{height}" rx="{radius}" fill="{fill}"/>')

    def add(self, markup: str):
        self.body.append(markup)

    def rect(self, x, y, w, h, fill, rx=0, extra=""):
        self.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{rx}" fill="{fill}" {extra}/>')

    def circle(self, x, y, r, fill, extra=""):
        self.add(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{fill}" {extra}/>')

    def path(self, d, stroke="none", width=1.0, fill="none", extra=""):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" {extra}/>')

    def text(self, x, y, content, size=18, color=INK, style="body", anchor="start", extra=""):
        f = face(style)
        infos, positions = f.shape(content)
        total = sum(p.x_advance for p in positions)
        scale = size / f.upm
        x -= {"start": 0, "middle": total * scale / 2, "end": total * scale}[anchor]
        uses, pen_x = [], 0
        for info, pos in zip(infos, positions):
            gid = f"{style[0]}{style[-1]}{info.codepoint}"
            if gid not in self.used:
                pen = SVGPathPen(f.glyphs)
                f.glyphs[f.order[info.codepoint]].draw(pen)
                self.used[gid] = pen.getCommands()
            if self.used[gid]:
                offset = f' y="{pos.y_offset}"' if pos.y_offset else ""
                uses.append(f'<use href="#{gid}" x="{pen_x + pos.x_offset}"{offset}/>')
            pen_x += pos.x_advance
        self.add(f'<g transform="translate({n(x)} {n(y)}) scale({scale:.5f} {-scale:.5f})" '
                 f'fill="{color}" {extra}>{"".join(uses)}</g>')
        return total * scale

    def save(self, name: str):
        css = ""
        if self.css:
            css = ("<style>" + "".join(self.css) +
                   "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>")
        glyphs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.used.items() if d)
        out = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(self.title)}">'
               f"<title>{escape(self.title)}</title><defs>{glyphs}{''.join(self.defs)}</defs>{css}"
               f"{''.join(self.body)}</svg>\n")
        path = ASSETS / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(out, encoding="utf-8")
        print(f"built assets/{name}  {len(out.encode()) / 1024:.1f} kB")


# ---------------------------------------------------------------- hero: real optimizers
def loss(x, y):
    """Toy non-convex surface: a curved, badly conditioned valley with mild ripples."""
    valley = y - 0.16 * x * x
    return 0.05 * x * x + 1.4 * valley * valley + 0.04 * (1 - math.cos(2.2 * x)) * math.exp(-0.15 * x * x)


def grad(x, y, h=1e-5):
    return ((loss(x + h, y) - loss(x - h, y)) / (2 * h),
            (loss(x, y + h) - loss(x, y - h)) / (2 * h))


def descend(kind: str, start=(3.4, 2.6), steps=90):
    x, y = start
    path = [(x, y)]
    m, v = [0.0, 0.0], [0.0, 0.0]
    for t in range(1, steps + 1):
        g = grad(x, y)
        if kind == "sgd":
            dx, dy = (-0.20 * g[0], -0.20 * g[1])
        elif kind == "momentum":
            m = [0.88 * m[i] + g[i] for i in range(2)]
            dx, dy = (-0.05 * m[0], -0.05 * m[1])
        else:  # Adam
            b1, b2 = 0.9, 0.99
            m = [b1 * m[i] + (1 - b1) * g[i] for i in range(2)]
            v = [b2 * v[i] + (1 - b2) * g[i] * g[i] for i in range(2)]
            mh = [m[i] / (1 - b1**t) for i in range(2)]
            vh = [v[i] / (1 - b2**t) for i in range(2)]
            dx, dy = (-0.32 * mh[i] / (math.sqrt(vh[i]) + 1e-8) for i in range(2))
        x, y = x + dx, y + dy
        path.append((x, y))
    return path


def contour_segments(level, x_range, y_range, nx=150, ny=100):
    """Marching squares. Returns line segments in surface coordinates."""
    xs = [x_range[0] + (x_range[1] - x_range[0]) * i / nx for i in range(nx + 1)]
    ys = [y_range[0] + (y_range[1] - y_range[0]) * j / ny for j in range(ny + 1)]
    z = [[loss(x, y) - level for x in xs] for y in ys]
    segments = []
    for j in range(ny):
        for i in range(nx):
            corners = [(xs[i], ys[j], z[j][i]), (xs[i + 1], ys[j], z[j][i + 1]),
                       (xs[i + 1], ys[j + 1], z[j + 1][i + 1]), (xs[i], ys[j + 1], z[j + 1][i])]
            cuts = []
            for k in range(4):
                (ax, ay, av), (bx, by, bv) = corners[k], corners[(k + 1) % 4]
                if (av < 0) != (bv < 0):
                    t = av / (av - bv)
                    cuts.append((ax + (bx - ax) * t, ay + (by - ay) * t))
            for k in range(0, len(cuts) - 1, 2):
                segments.append((cuts[k], cuts[k + 1]))
    return segments


def join(segments):
    """Chain segments into polylines so the contour paths stay small."""
    key = lambda p: (round(p[0], 5), round(p[1], 5))
    ends: dict = {}
    for index, (a, b) in enumerate(segments):
        ends.setdefault(key(a), []).append(index)
        ends.setdefault(key(b), []).append(index)
    seen, lines = set(), []
    for index, (a, b) in enumerate(segments):
        if index in seen:
            continue
        seen.add(index)
        line = [a, b]
        for _ in range(2):
            while True:
                tail = key(line[-1])
                nxt = next((i for i in ends.get(tail, []) if i not in seen), None)
                if nxt is None:
                    break
                seen.add(nxt)
                p, q = segments[nxt]
                line.append(q if key(p) == tail else p)
            line.reverse()
        lines.append(line)
    return lines


def simplify(points, tolerance=0.45):
    out = [points[0]]
    for p in points[1:-1]:
        if math.dist(p, out[-1]) > tolerance * 8:
            out.append(p)
    out.append(points[-1])
    return out


RUNS = (("sgd", "SGD", IRIS), ("momentum", "Momentum", ROSE), ("adam", "Adam", AMBER))
CYCLE = 11  # seconds


def landscape(svg: Svg, box, x_range, y_range):
    """Draw contours and the three animated optimizer runs inside box=(x, y, w, h)."""
    bx, by, bw, bh = box

    def project(p):
        return (bx + (p[0] - x_range[0]) / (x_range[1] - x_range[0]) * bw,
                by + (y_range[1] - p[1]) / (y_range[1] - y_range[0]) * bh)

    ramp = ["#FFB454", "#FA8D68", "#F2668B", "#C956A0", "#A04DA6", "#8449A0", "#6C3F86",
            "#5A3A76", "#4C3566", "#443159", "#3D2D51", "#382A4A"]
    levels = [0.04, 0.14, 0.32, 0.6, 1.0, 1.6, 2.5, 3.8, 5.6, 8.0, 11.5, 16.0]
    for index, level in enumerate(levels):
        d = []
        for line in join(contour_segments(level, x_range, y_range)):
            pts = simplify([project(p) for p in line])
            d.append("M" + "L".join(f"{n(x)} {n(y)}" for x, y in pts))
        svg.path("".join(d), ramp[index], 1.3, extra=f'opacity="{max(0.28, 0.75 - index * 0.045):.2f}"')

    mx, my = project((0, 0))
    svg.circle(mx, my, 11, "none", extra=f'stroke="{INK}" stroke-width="1.5" class="target"')
    svg.circle(mx, my, 3.5, INK)
    svg.css.append(f".target{{transform-origin:{n(mx)}px {n(my)}px;animation:ping 2.2s ease-out infinite}}"
                   "@keyframes ping{0%{transform:scale(.6);opacity:1}100%{transform:scale(2);opacity:0}}")

    draw_share = 0.62  # part of each cycle spent optimizing
    for kind, _, color in RUNS:
        raw = descend(kind)
        pts = [project(p) for p in raw]
        along = [0.0]
        for a, b in zip(pts, pts[1:]):
            along.append(along[-1] + math.dist(a, b))
        total = along[-1]
        picks = list(range(0, 24)) + list(range(24, len(pts), 3))
        if picks[-1] != len(pts) - 1:
            picks.append(len(pts) - 1)
        draw, move = [], []
        for i in picks:
            pct = f"{4 + draw_share * 100 * i / (len(pts) - 1):.2f}%"
            draw.append(f"{pct}{{stroke-dashoffset:{n(total - along[i])}}}")
            move.append(f"{pct}{{transform:translate({n(pts[i][0])}px,{n(pts[i][1])}px)}}")
        end = pts[-1]
        d = "M" + "L".join(f"{n(x)} {n(y)}" for x, y in pts)
        svg.path(d, color, 2.6, extra=f'class="run-{kind}" stroke-linejoin="round" stroke-linecap="round" '
                                      f'stroke-dasharray="{n(total)} {n(total)}"')
        svg.add(f'<g class="dot-{kind}" transform="translate({n(end[0])} {n(end[1])})">'
                f'<circle r="11" fill="{color}" opacity=".22"/><circle r="5" fill="{color}"/></g>')
        svg.css.append(
            f".run-{kind}{{animation:draw-{kind} {CYCLE}s linear infinite}}"
            f".dot-{kind}{{animation:move-{kind} {CYCLE}s linear infinite}}"
            f"@keyframes draw-{kind}{{0%{{stroke-dashoffset:{n(total)};opacity:1}}{''.join(draw)}"
            f"94%{{stroke-dashoffset:0;opacity:1}}99%,100%{{stroke-dashoffset:0;opacity:0}}}}"
            f"@keyframes move-{kind}{{0%{{transform:translate({n(pts[0][0])}px,{n(pts[0][1])}px);opacity:1}}"
            f"{''.join(move)}94%{{transform:translate({n(end[0])}px,{n(end[1])}px);opacity:1}}"
            f"99%,100%{{transform:translate({n(end[0])}px,{n(end[1])}px);opacity:0}}}}")


def legend(svg: Svg, x, y, size=15):
    for _, label, color in RUNS:
        svg.rect(x, y - size * 0.42, 18, 4, color, 2)
        x += 26
        x += svg.text(x, y, label, size, INK) + 24


def hero():
    title = ("Mateos Sharka, AI and machine learning engineer. Animation of SGD, momentum and Adam "
             "descending a toy loss surface to its minimum.")
    for mobile in (False, True):
        w, h = (480, 640) if mobile else (880, 440)
        svg = Svg(w, h, title)
        svg.defs.append(f'<clipPath id="frame"><rect width="{w}" height="{h}" rx="14"/></clipPath>')
        svg.add('<g clip-path="url(#frame)">')
        if mobile:
            landscape(svg, (0, 262, 480, 352), (-3.0, 4.6), (-1.0, 3.0))
        else:
            landscape(svg, (0, -10, 880, 460), (-7.0, 4.4), (-1.4, 3.1))
            svg.defs.append(f'<linearGradient id="veil" x1="0" x2="1"><stop offset="0" stop-color="{GROUND}"/>'
                            f'<stop offset=".78" stop-color="{GROUND}" stop-opacity=".92"/>'
                            f'<stop offset="1" stop-color="{GROUND}" stop-opacity="0"/></linearGradient>')
            svg.rect(0, 0, 540, 440, "url(#veil)")
        svg.add("</g>")
        if mobile:
            svg.text(32, 82, "Mateos Sharka", 58, INK, "serif")
            svg.text(34, 128, "AI and machine learning engineer", 23, AMBER, "bold")
            svg.text(34, 174, "I build models and check whether", 21, MUTED)
            svg.text(34, 202, "they beat the baseline.", 21, MUTED)
            legend(svg, 34, 250, 17)
            svg.text(32, 614, "Three optimizers on a toy loss surface", 16, MUTED)
        else:
            svg.text(44, 116, "Mateos Sharka", 66, INK, "serif")
            svg.text(46, 166, "AI and machine learning engineer", 25, AMBER, "bold")
            svg.text(46, 222, "I build models and check whether", 20, MUTED)
            svg.text(46, 250, "they actually beat the baseline.", 20, MUTED)
            svg.text(46, 304, "Third-year AI undergraduate in Tirana.", 16, INK)
            svg.text(46, 328, "Studying machine learning at Holberton School.", 16, INK)
            svg.rect(34, 388, 318, 34, GROUND, 8, 'opacity=".88"')
            legend(svg, 46, 410)
            svg.rect(634, 404, 232, 26, GROUND, 6, 'opacity=".88"')
            svg.text(856, 422, "Toy loss surface, real optimizers", 14, MUTED, anchor="end")
        svg.save("hero-mobile.svg" if mobile else "hero.svg")


# ---------------------------------------------------------------- project figures
W, H = 880, 300


def figure(title_text, alt, note):
    svg = Svg(W, H, alt)
    svg.text(36, 54, title_text, 30, INK, "serif")
    svg.text(36, H - 22, note, 16, MUTED)
    return svg


def energyshield():
    svg = figure("Which meters should be inspected first?",
                 "Schematic: a synthetic electricity consumption series drops far below its expected "
                 "range and is flagged for inspection.",
                 "Schematic drawn from synthetic values. A flag is a reason to inspect, not proof of theft.")
    rng = random.Random(7)
    x0, x1, base = 40, 840, 150
    values = []
    for i in range(81):
        season = 24 * math.sin(i / 6.2)
        noise = rng.uniform(-8, 8)
        drop = 68 if i >= 56 else 0
        values.append((x0 + (x1 - x0) * i / 80, base - season - noise + drop, base - season))
    upper = [(x, e - 20) for x, _, e in values]
    lower = [(x, e + 20) for x, _, e in values]
    band = "M" + "L".join(f"{n(x)} {n(y)}" for x, y in upper + lower[::-1]) + "Z"
    svg.path(band, fill=PLUM, extra='opacity=".38"')
    line = "M" + "L".join(f"{n(x)} {n(y)}" for x, y, _ in values)
    svg.path(line, INK, 2.4, extra='stroke-linejoin="round" class="trace" pathLength="100" stroke-dasharray="100 100"')
    flagged = "M" + "L".join(f"{n(x)} {n(y)}" for x, y, _ in values[56:])
    svg.path(flagged, ROSE, 3.4, extra='stroke-linejoin="round" class="late"')
    fx, fy, _ = values[58]
    svg.add('<g class="late">')
    svg.circle(fx, fy, 9, "none", extra=f'stroke="{ROSE}" stroke-width="2"')
    svg.text(fx - 16, fy + 26, "flagged for inspection", 18, ROSE, "bold", "end")
    svg.add("</g>")
    svg.rect(622, 76, 14, 14, PLUM, 3, 'opacity=".7"')
    svg.text(644, 89, "expected consumption", 16, MUTED)
    svg.css.append(".trace{animation:trace 8s linear infinite}.late{animation:late 8s linear infinite}"
                   "@keyframes trace{0%,60%{stroke-dashoffset:0}61%{stroke-dashoffset:100}88%,100%{stroke-dashoffset:0}}"
                   "@keyframes late{0%,60%{opacity:1}61%,80%{opacity:0}90%,100%{opacity:1}}")
    svg.save("projects/energyshield.svg")


def graft():
    svg = figure("Every AI finding cites its evidence",
                 "Schematic of the Graft workflow: evidence leads to a cited AI finding, which a person "
                 "accepts or dismisses before follow-up.",
                 "Workflow schematic of the team product.")
    boxes = [(36, "Evidence", "documents, records", IRIS), (254, "AI finding", "with citations", ROSE),
             (472, "Human decision", "accept or dismiss", AMBER), (690, "Follow-up", "named owner", INK)]
    for i, (x, head, sub, color) in enumerate(boxes):
        svg.rect(x, 106, 154, 112, RAISED, 12, f'stroke="{color}" stroke-width="1.5" class="step s{i}"')
        svg.text(x + 77, 156, head, 20, INK, "bold", "middle")
        svg.text(x + 77, 186, sub, 15, MUTED, anchor="middle")
        if i < 3:
            svg.path(f"M{x + 160} 162H{x + 208}m-8-6 8 6-8 6", MUTED, 2)
    svg.path("M113 240H767", RULE, 2)
    svg.add(f'<circle class="token" r="7" fill="{AMBER}" transform="translate(767 240)"/>')
    svg.css.append(".token{animation:token 8s ease-in-out infinite}"
                   "@keyframes token{0%,8%{transform:translate(113px,240px)}28%,36%{transform:translate(331px,240px)}"
                   "56%,66%{transform:translate(549px,240px)}86%,100%{transform:translate(767px,240px)}}"
                   ".step{animation:lit 8s linear infinite}@keyframes lit{0%,22%{stroke-width:4}30%,100%{stroke-width:1.5}}"
                   ".s1{animation-delay:2.2s}.s2{animation-delay:4.5s}.s3{animation-delay:6.8s}")
    svg.save("projects/graft.svg")


def white_lies():
    # Source: White_Lies final report. Weighted expected score 51.776%, 95% CI 51.653 to 51.899.
    svg = figure("How large is White's first-move advantage?",
                 "Chart: White's weighted expected score is 51.776 percent with a 95 percent confidence "
                 "interval of 51.653 to 51.899, above the neutral 50 percent.",
                 "836,070 sampled Lichess games, March 2025. Observational, not causal.")

    def px(score):
        return 80 + (score - 49.75) / (52.25 - 49.75) * 720

    axis = 196
    svg.path(f"M{n(px(49.75))} {axis}H{n(px(52.25))}", RULE, 2)
    for tick in (50.0, 50.5, 51.0, 51.5, 52.0):
        svg.path(f"M{n(px(tick))} {axis}v8", RULE, 2)
        svg.text(px(tick), axis + 32, f"{tick:.1f}%", 17, MUTED, anchor="middle")
    svg.path(f"M{n(px(50))} 92V{axis}", MUTED, 2, extra='stroke-dasharray="5 6"')
    svg.text(px(50) + 10, 108, "no advantage", 17, MUTED)
    lo, mid, hi = px(51.653), px(51.776), px(51.899)
    svg.rect(px(50), 143, mid - px(50), 6, PLUM, 3, 'class="grow"')
    svg.add('<g class="est">')
    svg.path(f"M{n(lo)} 146H{n(hi)}M{n(lo)} 134v24M{n(hi)} 134v24", AMBER, 3)
    svg.circle(mid, 146, 7, AMBER)
    svg.text(mid, 116, "51.776%", 34, AMBER, "serif", "middle")
    svg.add("</g>")
    svg.css.append(f".grow{{transform-origin:{n(px(50))}px 146px;animation:grow 7s cubic-bezier(.2,.7,.2,1) infinite}}"
                   "@keyframes grow{0%,65%{transform:scaleX(1)}66%{transform:scaleX(0)}84%,100%{transform:scaleX(1)}}"
                   ".est{animation:est 7s linear infinite}@keyframes est{0%,65%{opacity:1}66%,76%{opacity:0}86%,100%{opacity:1}}")
    svg.save("projects/white-lies.svg")


def doom():
    # Source: D.O.O.M docs/benchmarks.md, Wine holdout (36 rows), macro F1.
    svg = figure("Does the model beat guessing the majority class?",
                 "Chart: on the Wine holdout set, logistic regression scores 0.971 macro F1 and the "
                 "most-frequent baseline scores 0.187.",
                 "Wine dataset, 36-row holdout, macro F1. A small benchmark that checks the pipeline works.")
    for i, (label, value, color) in enumerate((("Logistic regression", 0.971, AMBER),
                                               ("Most-frequent baseline", 0.187, MUTED))):
        y = 100 + i * 66
        svg.text(36, y + 24, label, 19, INK, "bold" if i == 0 else "body")
        svg.rect(286, y, 480, 34, RAISED, 6)
        svg.rect(286, y, 480 * value, 34, color, 6, 'class="bar"')
        svg.text(844, y + 27, f"{value:.3f}", 26, color, "serif", "end")
    svg.css.append(".bar{transform-origin:286px 0;animation:bar 7s cubic-bezier(.2,.7,.2,1) infinite}"
                   "@keyframes bar{0%,65%{transform:scaleX(1)}66%{transform:scaleX(0)}86%,100%{transform:scaleX(1)}}")
    svg.save("projects/doom.svg")


def tei_snn():
    # Source: TEI-SNN reports/v04/research_report.md, pooled EUR/ALL H5 level MAE (ALL), lower is better.
    rows = (("Random walk", 0.20334, MUTED), ("AR(2)", 0.19481, MUTED), ("Matched RNN", 0.19005, IRIS),
            ("Binary spiking (LIF)", 0.18772, AMBER), ("Hybrid spiking (LIF)", 0.18710, AMBER))
    w, h = 880, 390
    svg = Svg(w, h, "Chart: pooled five-step EUR/ALL forecast error on development folds. Random walk "
                    "0.203, AR(2) 0.195, matched RNN 0.190, binary spiking 0.188, hybrid spiking 0.187.")
    svg.text(36, 54, "Do spiking networks forecast EUR/ALL better?", 30, INK, "serif")
    svg.text(36, 86, "Mean absolute error five observations ahead. Lower is better.", 17, MUTED)

    def px(v):
        return 270 + (v - 0.184) / (0.206 - 0.184) * 480

    for tick in (0.185, 0.190, 0.195, 0.200, 0.205):
        svg.path(f"M{n(px(tick))} 108V322", RULE, 1)
        svg.text(px(tick), 344, f"{tick:.3f}", 15, MUTED, anchor="middle")
    for i, (label, value, color) in enumerate(rows):
        y = 130 + i * 43
        svg.text(36, y + 6, label, 18, INK)
        svg.path(f"M{n(px(0.184))} {y}H{n(px(value))}", color, 2, extra='opacity=".5"')
        svg.circle(px(value), y, 8, color, f'class="pt p{i}"')
        svg.text(844, y + 7, f"{value:.4f}", 19, color, "serif", "end")
        svg.css.append(f".p{i}{{animation-delay:{i * 0.25}s}}")
    svg.text(36, h - 18, "Development folds, axis does not start at zero. The locked prospective test is not yet scored.",
             15, MUTED)
    svg.css.append(".pt{transform-box:fill-box;transform-origin:center;animation:beat 3.5s ease-in-out infinite}"
                   "@keyframes beat{0%,20%,100%{transform:scale(1)}10%{transform:scale(1.55)}}")
    svg.save("research/tei-snn.svg")


def button(slug, label, primary=False):
    size = 17
    width = round(face("bold").width(label, size)) + 48
    svg = Svg(width, 44, label, radius=10, fill=AMBER if primary else GROUND)
    if not primary:
        svg.add(f'<rect x=".75" y=".75" width="{width - 1.5}" height="42.5" rx="9.5" fill="none" '
                f'stroke="{PLUM}" stroke-width="1.5"/>')
    svg.text(width / 2, 28, label, size, GROUND if primary else INK, "bold", "middle")
    svg.save(f"buttons/{slug}.svg")


def main():
    hero()
    energyshield()
    graft()
    white_lies()
    doom()
    tei_snn()
    button("portfolio", "View portfolio", primary=True)
    button("linkedin", "Connect on LinkedIn")
    button("paper", "Read the paper abstract")
    button("agrosmart", "Visit AgroSmart")


if __name__ == "__main__":
    main()
