#!/usr/bin/env python3
"""Generate the fortress console shown on the profile README.

    pip install -r assets/src/requirements.txt
    python assets/src/build_assets.py                  # everything
    python assets/src/build_assets.py contributions    # only the heatmap

The console is one tall screen cut into slices, so each slice can carry its own
link. Every slice has a desktop (840 px) and a phone (420 px) version. The theme
follows mateossharka.me: a fortress whose seven chambers hold fourteen projects.
All artwork here is original.

Output is self-contained SVG: no scripts, no web fonts, no network calls. Text is
converted to vector paths. Animation is CSS only, and "reduce motion" shows each
slice in its finished state.
"""
from __future__ import annotations

import io
import json
import math
import random
import sys
from datetime import date
from functools import lru_cache
from html import escape
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
FONT = Path(__file__).resolve().parent / "fonts" / "MartianMono.ttf"
CONTRIBUTIONS = ASSETS / "data" / "contributions.json"

INK, PANEL, LINE = "#080c0b", "#0d1513", "#22302a"
BONE, QUIET = "#f2ecdd", "#a9b4ab"
BRASS, LEAF, GREEN, DEEP = "#e3bd7b", "#8fe0b4", "#31c980", "#0f3d2a"

# ---------------------------------------------------------------- type
STYLES = {"name": {"wght": 800, "wdth": 112.5},
          "bold": {"wght": 700, "wdth": 87.5},
          "body": {"wght": 400, "wdth": 75}}


class Face:
    def __init__(self, style: str):
        font = TTFont(FONT)
        instantiateVariableFont(font, STYLES[style], inplace=True)
        buffer = io.BytesIO()
        font.save(buffer)
        data = buffer.getvalue()
        self.font = TTFont(io.BytesIO(data))
        self.glyphs = self.font.getGlyphSet()
        self.order = self.font.getGlyphOrder()
        self.upm = self.font["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(data))

    def shape(self, text: str):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": False, "calt": False})
        missing = [text[i.cluster] for i in buf.glyph_infos if i.codepoint == 0]
        if missing:
            raise SystemExit(f"font has no glyph for {missing!r}")
        return buf.glyph_infos, buf.glyph_positions

    def width(self, text: str, size: float) -> float:
        return sum(p.x_advance for p in self.shape(text)[1]) * size / self.upm


@lru_cache(maxsize=None)
def face(style: str) -> Face:
    return Face(style)


def wrap(text: str, size: float, limit: float, style="body") -> list[str]:
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if current and face(style).width(trial, size) > limit:
            lines.append(current)
            current = word
        else:
            current = trial
    return lines + [current]


# ---------------------------------------------------------------- canvas
def n(value: float) -> str:
    text = f"{value:.1f}"
    return text[:-2] if text.endswith(".0") else text


def poly(points, close=False) -> str:
    return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in points) + ("Z" if close else "")


class Slice:
    """One horizontal slice of the console frame."""

    def __init__(self, mobile: bool, height: int, title: str, edge: str = "middle", rule: bool = True):
        self.m, self.w, self.h, self.title = mobile, 420 if mobile else 840, height, title
        self.pad = 24 if mobile else 40
        self.body, self.css, self.defs, self.used = [], [], [], {}
        w, h, r = self.w, height, 16
        if edge == "top":
            shape = f"M.5 {h}V{r}Q.5 .5 {r} .5H{w - r}Q{w - .5} .5 {w - .5} {r}V{h}"
        elif edge == "bottom":
            shape = f"M.5 0V{h - r}Q.5 {h - .5} {r} {h - .5}H{w - r}Q{w - .5} {h - .5} {w - .5} {h - r}V0"
        else:
            shape = None
        if shape:
            self.path(shape, LINE, 1, INK)
        else:
            self.rect(0, 0, w, h, INK)
            self.path(f"M.5 0V{h}M{w - .5} 0V{h}", LINE)
        if rule and edge != "top":
            self.path(f"M{self.pad} .5H{w - self.pad}", LINE)

    def add(self, markup):
        self.body.append(markup)

    def rect(self, x, y, w, h, fill, rx=0, extra=""):
        self.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{rx}" fill="{fill}" {extra}/>')

    def circle(self, x, y, r, fill="none", extra=""):
        self.add(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{fill}" {extra}/>')

    def path(self, d, stroke="none", width=1.0, fill="none", extra=""):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" {extra}/>')

    def text(self, x, y, content, size=13, color=BONE, style="body", anchor="start", extra=""):
        f = face(style)
        infos, positions = f.shape(content)
        total = sum(p.x_advance for p in positions)
        scale = size / f.upm
        x -= {"start": 0, "middle": total * scale / 2, "end": total * scale}[anchor]
        uses, pen_x = [], 0
        for info, pos in zip(infos, positions):
            gid = f"{style}{info.codepoint}"
            if gid not in self.used:
                pen = SVGPathPen(f.glyphs)
                f.glyphs[f.order[info.codepoint]].draw(pen)
                self.used[gid] = pen.getCommands()
            if self.used[gid]:
                uses.append(f'<use href="#{gid}" x="{pen_x + pos.x_offset}"/>')
            pen_x += pos.x_advance
        self.add(f'<g {extra}><g transform="translate({n(x)} {n(y)}) scale({scale:.5f} {-scale:.5f})" '
                 f'fill="{color}">{"".join(uses)}</g></g>')
        return total * scale

    def prompt(self, y, command):
        self.path(f"M{self.pad} {y - 10}l6 5.5-6 5.5", BRASS, 2, extra='stroke-linecap="round" stroke-linejoin="round"')
        if command:
            self.text(self.pad + 16, y, command, 14, BONE)

    def save(self, name: str):
        css = "".join(self.css)
        if css:
            css = f"<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
        glyphs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.used.items() if d)
        out = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(self.title)}">'
               f"<title>{escape(self.title)}</title><defs>{glyphs}{''.join(self.defs)}</defs>{css}"
               f"{''.join(self.body)}</svg>\n")
        path = ASSETS / "console" / f"{name}{'-phone' if self.m else ''}.svg"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(out, encoding="utf-8")
        print(f"built {path.relative_to(ROOT)}  {len(out.encode()) / 1024:.1f} kB")


# ---------------------------------------------------------------- the fortress plan
CHAMBERS = (  # name, projects, icon drawn in a box from -10 to 10
    ("Intelligence", "D.O.O.M.  OncoLogic", "M-7-6a2 2 0 1 0 .1 0M-7 2a2 2 0 1 0 .1 0M1-7a2 2 0 1 0 .1 0M1 3a2 2 0 1 0 .1 0M8-2a2 2 0 1 0 .1 0M-5-4-1-5M-5-3-1 4M-5 4-1-4M-5 4.500-1 5M3-4 6-1M3 4 6 1"),
    ("Innovation", "AgroSmart  Kantora", "M-7 8C-8-4 0-9 8-8 9 2 3 8-5 6M-7 8 2-2"),
    ("Strategy", "White Lies  Brain Drain", "M-6 8H6M-4 5h8L2-1h-4ZM0-1a3.5 3.5 0 1 0-.1 0"),
    ("Environment", "VROYT  EnergyShield", "M2-9-6 2H0L-2 9 6-2H0Z"),
    ("Engineering", "Graft  Smart Ambulance", "M0-9 8-4.500V4.500L0 9-8 4.500V-4.500ZM0-3.500a3.500 3.500 0 1 0 .1 0"),
    ("Library", "UniAssist  ParadigmCart", "M0-5C-3-8-7-7-9-6V6C-7 5-3 5 0 8 3 5 7 5 9 6V-6C7-7 3-8 0-5V8"),
    ("Forecasting", "TEI-SNN  Tipping Point", "M-9 6h4L-3-8-1 6h4L5-3 7 6h2"),
)
BEAT = 2.4  # seconds each chamber stays lit


def fortress(s: Slice, cx, cy, radius):
    total = BEAT * 7
    pts = [(cx + radius * math.cos(math.radians(-90 + i * 360 / 7)),
            cy + radius * math.sin(math.radians(-90 + i * 360 / 7))) for i in range(7)]
    s.defs.append(f'<radialGradient id="aura"><stop stop-color="{GREEN}" stop-opacity=".34"/>'
                  f'<stop offset=".45" stop-color="{DEEP}" stop-opacity=".45"/>'
                  f'<stop offset="1" stop-color="{INK}" stop-opacity="0"/></radialGradient>')
    s.circle(cx, cy, radius * 1.5, "url(#aura)", 'class="aura"')
    # walls: outer battlement ring turns one way, inner gauge the other
    ticks = []
    for k in range(84):
        a = math.radians(k * 360 / 84)
        r0, r1 = radius * 1.27, radius * (1.34 if k % 12 else 1.39)
        ticks.append(f"M{n(cx + r0 * math.cos(a))} {n(cy + r0 * math.sin(a))}"
                     f"L{n(cx + r1 * math.cos(a))} {n(cy + r1 * math.sin(a))}")
    s.path("".join(ticks), BRASS, 1.4, extra='opacity=".55" class="turn"')
    gauge = 2 * math.pi * radius * 0.52
    s.circle(cx, cy, radius * 0.52, "none",
             f'stroke="{LEAF}" stroke-width="1.5" opacity=".6" class="back" '
             f'stroke-dasharray="{n(gauge * .2)} {n(gauge * .05)} {n(gauge * .02)} {n(gauge * .0633)}"')
    # every chamber connects to every other one
    edges = "".join(poly([pts[i], pts[j]]) for i in range(7) for j in range(i + 1, 7))
    s.path(edges, GREEN, 0.9, extra='opacity=".32"')
    s.path(poly(pts, True), BRASS, 1.8, extra='opacity=".85" stroke-linejoin="round"')
    for i, (x, y) in enumerate(pts):
        s.path(poly([(x, y), (cx, cy)]), LEAF, 2, extra=f'class="beam" opacity="0" style="animation-delay:{i * BEAT:.1f}s"')
    for i, (x, y) in enumerate(pts):
        s.add(f'<circle r="3.6" fill="{BONE}" opacity="0" class="pulse{i}"/>')
        s.css.append(f".pulse{i}{{animation:p{i} {total:.1f}s linear {i * BEAT:.1f}s infinite}}"
                     f"@keyframes p{i}{{0%{{transform:translate({n(x)}px,{n(y)}px);opacity:1}}"
                     f"9%{{transform:translate({n(cx)}px,{n(cy)}px);opacity:1}}10%,100%{{opacity:0}}}}")
    # core
    core = [(cx + radius * .3 * math.cos(math.radians(-90 + i * 360 / 7)),
             cy + radius * .3 * math.sin(math.radians(-90 + i * 360 / 7))) for i in range(7)]
    s.path(poly(core, True), GREEN, 2, DEEP, 'stroke-linejoin="round" class="core"')
    s.text(cx, cy + radius * .115, "M", radius * .32, BONE, "name", "middle")
    # chambers
    r = radius * .165
    for i, (x, y) in enumerate(pts):
        s.circle(x, y, r, INK, f'stroke="{BRASS}" stroke-width="1.6"')
        s.circle(x, y, r + 5, "none", f'stroke="{LEAF}" stroke-width="2.2" opacity="0" class="beam" '
                                      f'style="animation-delay:{i * BEAT:.1f}s"')
        s.add(f'<g transform="translate({n(x)} {n(y)}) scale({r / 17:.2f})"><path d="{CHAMBERS[i][2]}" fill="none" '
              f'stroke="{BONE}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></g>')
    s.css.append(
        f".aura{{animation:aura 4.8s ease-in-out infinite;transform-origin:{n(cx)}px {n(cy)}px}}"
        "@keyframes aura{50%{transform:scale(1.07);opacity:.75}}"
        f".turn,.back{{transform-origin:{n(cx)}px {n(cy)}px;animation:turn 90s linear infinite}}"
        ".back{animation:turn 40s linear infinite reverse}@keyframes turn{to{transform:rotate(360deg)}}"
        ".core{animation:core 2.4s ease-in-out infinite}@keyframes core{50%{stroke-width:4}}"
        f".beam{{animation:beam {total:.1f}s linear infinite}}"
        "@keyframes beam{0%{opacity:0}1.5%,12%{opacity:.95}14.3%,100%{opacity:0}}")


def chamber_caption(s: Slice, cx, y):
    """Names the chamber that is lit. With motion off, a fixed summary shows instead."""
    total = BEAT * 7
    s.text(cx, y, "Seven chambers, fourteen projects", 13, QUIET, anchor="middle", extra='class="still"')
    for i, (name, projects, _) in enumerate(CHAMBERS):
        s.add(f'<g class="cap" opacity="0" style="animation-delay:{i * BEAT:.1f}s">')
        s.text(cx, y - 9, name, 14, LEAF, "bold", "middle")
        s.text(cx, y + 11, projects, 12, QUIET, anchor="middle")
        s.add("</g>")
    s.css.append(f".still{{animation:hide 1s linear infinite}}@keyframes hide{{0%,100%{{opacity:0}}}}"
                 f".cap{{animation:cap {total:.1f}s linear infinite}}"
                 "@keyframes cap{0%{opacity:0}1%,13%{opacity:1}14.2%,100%{opacity:0}}")


def typed(s: Slice, x, y, phrases, size):
    """Type each phrase, hold it, then move to the next one."""
    hold = 4.6
    total = hold * len(phrases)
    advance = face("body").width("0", size)
    share = 100 / len(phrases)
    room = max(len(p) for p in phrases) * advance + 14
    s.defs.append(f'<clipPath id="line"><rect x="{n(x)}" y="{n(y - size * 1.1)}" width="{n(room)}" height="{n(size * 1.6)}"/></clipPath>')
    s.add('<g clip-path="url(#line)">')
    for i, phrase in enumerate(phrases):
        count = len(phrase)
        s.add(f'<g class="ph" opacity="{1 if i == 0 else 0}" style="animation-delay:{i * hold:.1f}s">')
        s.text(x, y, phrase, size, LEAF)
        s.add(f'<g class="cov{i}" transform="translate({n(count * advance)} 0)" style="animation-delay:{i * hold:.1f}s">')
        s.rect(x, y - size * 1.05, count * advance + 14, size * 1.5, INK)
        s.rect(x + 3, y - size * .92, size * .55, size * 1.15, BRASS, extra='class="blink"')
        s.add("</g></g>")
        s.css.append(f".cov{i}{{animation:cov{i} {total:.1f}s steps({count},end) infinite}}"
                     f"@keyframes cov{i}{{0%{{transform:translateX(0)}}{share * .42:.2f}%,100%"
                     f"{{transform:translateX({n(count * advance)}px)}}}}")
    s.add("</g>")
    s.css.append(f".ph{{animation:ph {total:.1f}s linear infinite}}"
                 f"@keyframes ph{{0%,{share - .2:.2f}%{{opacity:1}}{share:.2f}%,100%{{opacity:0}}}}"
                 ".blink{animation:blink 1s steps(2,jump-none) infinite}@keyframes blink{0%{opacity:1}100%{opacity:0}}")


PHRASES = ("beat the baseline, then talk", "real data, honest evaluation", "from notebook to working product")


def hero(m):
    s = Slice(m, 640 if m else 452, "Mateos Sharka, AI and machine learning engineer in Tirana. An animated plan "
              "of a fortress with seven chambers that hold fourteen projects.", "top")
    bar = 40
    s.path(f"M.5 {bar}H{s.w - .5}", LINE)
    s.path(poly([(s.pad + 7 + 7 * math.cos(math.radians(-90 + i * 360 / 7)),
                  20 + 7 * math.sin(math.radians(-90 + i * 360 / 7))) for i in range(7)], True), BRASS, 1.6)
    s.text(s.pad + 24, 25, "mateos@fortress", 13, QUIET)
    s.circle(s.w - s.pad - 4, 20, 4, GREEN, 'class="live"')
    s.text(s.w - s.pad - 16, 25, "open to work", 13, LEAF, anchor="end")
    s.css.append(".live{animation:live 2s ease-in-out infinite}@keyframes live{50%{opacity:.3}}")
    if m:
        fortress(s, 210, 448, 104)
        chamber_caption(s, 210, 616)
        s.prompt(76, "whoami")
        s.text(s.pad - 2, 134, "MATEOS", 48, BONE, "name")
        s.text(s.pad - 2, 183, "SHARKA", 48, BRASS, "name")
        s.text(s.pad, 214, "AI and machine learning engineer", 14, BONE, "bold")
        typed(s, s.pad, 246, PHRASES, 14)
    else:
        fortress(s, 630, 218, 122)
        chamber_caption(s, 630, 424)
        s.prompt(92, "whoami")
        s.text(s.pad - 3, 164, "MATEOS", 60, BONE, "name")
        s.text(s.pad - 3, 228, "SHARKA", 60, BRASS, "name")
        s.text(s.pad, 270, "AI and machine learning engineer", 15.5, BONE, "bold")
        typed(s, s.pad, 304, PHRASES, 14.5)
        s.text(s.pad, 372, "Third-year AI undergraduate, Tirana, Albania", 13, QUIET)
        s.text(s.pad, 394, "ML specialization at Holberton School Albania", 13, QUIET)
    s.save("hero")


# ---------------------------------------------------------------- links
def arrow(s, x, y, color=BRASS):
    s.path(f"M{x} {y}l9-9m-7 0h7v7", color, 1.8, extra='stroke-linecap="round" stroke-linejoin="round" class="go"')


def link(m, name, command, target, note, color):
    s = Slice(m, 60, f"{command}: {target}")
    s.prompt(36, command)
    x = s.pad + (150 if m else 210)
    width = s.text(x, 36, target, 14, color, "bold")
    s.path(f"M{n(x)} 43h{n(width)}", color, 1, extra='opacity=".6"')
    arrow(s, round(x + width + 10), 36, color)
    if not m:
        s.text(s.w - s.pad, 36, note, 12.5, QUIET, anchor="end")
    s.css.append(".go{animation:go 2.4s ease-in-out infinite}@keyframes go{50%{transform:translate(2px,-2px)}}")
    s.save(name)


# ---------------------------------------------------------------- identity
FACTS = (("degree", "BSc Artificial Intelligence, UMT, GPA 8.9/10"),
         ("training", "Machine Learning, Holberton School Albania"),
         ("award", "AADF National Scholarship"),
         ("research", "Conference paper co-author, ICITTBT 2026"),
         ("leads", "RoboTech robotics and AI student teams"),
         ("open to", "Internships, graduate and full-time AI/ML roles"))
NUMBERS = (("4", "first places in 2026", "Graft, Kantora, AgroSmart, VROYT"),
           ("836,070", "chess games analysed", "shared study, White Lies"),
           ("14", "projects documented", "open them at mateossharka.me"))


def identity(m):
    s = Slice(m, 522 if m else 292, "Profile: " + ". ".join(f"{k}: {v}" for k, v in FACTS) + ". "
              + ". ".join(f"{a} {b}" for a, b, _ in NUMBERS))
    s.prompt(38, "cat profile.yaml")
    for i, (key, value) in enumerate(FACTS):
        y = 76 + i * (41 if m else 35)
        s.text(s.pad, y, key, 13, LEAF, "bold")
        if m:
            s.text(s.pad, y + 17, value, 12.5, BONE)
        else:
            s.text(s.pad + 92, y, value, 13, BONE)
    if m:
        for i, (big, label, note) in enumerate(NUMBERS):
            y = 358 + i * 58
            s.path(f"M{s.pad} {y - 34}H{s.w - s.pad}", LINE)
            s.text(s.pad, y, big, 25, BRASS, "name")
            s.text(s.w - s.pad, y - 11, label, 13, BONE, "bold", "end")
            s.text(s.w - s.pad, y + 7, note, 11.5, QUIET, anchor="end")
    else:
        s.path("M520.5 30V262", LINE)
        for i, (big, label, note) in enumerate(NUMBERS):
            y = 54 + i * 83
            s.text(546, y, big, 27, BRASS, "name")
            s.text(546, y + 20, label, 13, BONE, "bold")
            s.text(546, y + 37, note, 11.5, QUIET)
    s.save("identity")


# ---------------------------------------------------------------- project chambers
def vis_doom(s, x, y):
    # Source: D.O.O.M docs/benchmarks.md, Wine holdout, macro F1.
    for i in range(5):
        s.rect(x + i * 42, y, 34, 26, DEEP, 4, f'stroke="{GREEN}" stroke-width="1" class="fold" '
                                               f'style="animation-delay:{i * .5:.1f}s"')
    s.text(x, y + 44, "five-fold model selection", 11, QUIET)
    for i, (label, value, color) in enumerate((("model", .971, BRASS), ("baseline", .187, QUIET))):
        yy = y + 62 + i * 22
        s.text(x, yy + 10.5, label, 11, QUIET)
        s.rect(x + 60, yy, 98, 12, LINE, 3)
        s.rect(x + 60, yy, 98 * value, 12, color, 3, 'class="bar"')
        s.text(x + 204, yy + 11, f"{value:.3f}", 13, color, "bold", "end")
    s.text(x, y + 118, "Wine holdout, macro F1", 11, QUIET)
    s.css.append(".fold{animation:fold 5s linear infinite}@keyframes fold{0%,8%{fill:#31c980}14%,100%{fill:#0f3d2a}}"
                 f".bar{{transform-origin:{n(x + 60)}px 0;animation:bar 7s cubic-bezier(.2,.7,.2,1) infinite}}"
                 "@keyframes bar{0%,65%{transform:scaleX(1)}66%{transform:scaleX(0)}86%,100%{transform:scaleX(1)}}")


def vis_energy(s, x, y):
    rng = random.Random(7)
    pts, band_top, band_bottom = [], [], []
    for i in range(52):
        px, expected = x + i * 4, y + 42 - 14 * math.sin(i / 4.4)
        pts.append((px, expected + rng.uniform(-5, 5) + (42 if i >= 36 else 0)))
        band_top.append((px, expected - 12))
        band_bottom.append((px, expected + 12))
    s.path(poly(band_top + band_bottom[::-1], True), fill=DEEP, extra='opacity=".8"')
    s.path(poly(pts[:37]), LEAF, 1.8, extra='stroke-linejoin="round" pathLength="100" stroke-dasharray="100 100" class="trace"')
    s.path(poly(pts[36:]), BRASS, 2.6, extra='stroke-linejoin="round" class="late"')
    s.circle(pts[38][0], pts[38][1], 8, "none", f'stroke="{BRASS}" stroke-width="1.6" class="late"')
    s.text(x + 132, y + 104, "inspect this meter", 11, BRASS, anchor="end", extra='class="late"')
    s.css.append(".trace{animation:trace 8s linear infinite}.late{animation:late 8s linear infinite}"
                 "@keyframes trace{0%,60%{stroke-dashoffset:0}61%{stroke-dashoffset:100}84%,100%{stroke-dashoffset:0}}"
                 "@keyframes late{0%,60%{opacity:1}61%,84%{opacity:0}90%,100%{opacity:1}}")


def vis_graft(s, x, y):
    xs = [x + 20, x + 104, x + 188]
    s.path(f"M{xs[0]} {y + 40}H{xs[2]}", LINE, 2)
    icons = ("M-6-8h8l4 4V8H-6ZM-3-1h6M-3 3h6", "M-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M-3 0 0 3 4-3", "M-7 9c0-9 14-9 14 0M0-1a4 4 0 1 0-.1 0")
    for i, (label, icon) in enumerate(zip(("evidence", "AI finding", "person"), icons)):
        s.circle(xs[i], y + 40, 20, INK, f'stroke="{BRASS if i == 2 else GREEN}" stroke-width="1.6"')
        s.add(f'<g transform="translate({xs[i]} {y + 40})"><path d="{icon}" fill="none" stroke="{BONE}" '
              'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></g>')
        s.text(xs[i], y + 80, label, 11, QUIET, anchor="middle")
        s.circle(xs[i], y + 40, 25, "none", f'stroke="{LEAF}" stroke-width="2" opacity="0" class="hit" '
                                            f'style="animation-delay:{i * 1.6:.1f}s"')
    s.add(f'<circle r="4" fill="{BONE}" opacity="0" class="tok"/>')
    s.css.append(f".hit{{animation:hit 6s linear infinite}}@keyframes hit{{0%{{opacity:0}}4%,18%{{opacity:1}}26%,100%{{opacity:0}}}}"
                 f".tok{{animation:tok 6s ease-in-out infinite}}@keyframes tok{{0%,10%{{opacity:0;transform:translate({xs[0] + 24}px,{y + 40}px)}}"
                 f"12%{{opacity:1}}26%{{opacity:1;transform:translate({xs[1] - 24}px,{y + 40}px)}}27%{{opacity:0;transform:translate({xs[1] - 24}px,{y + 40}px)}}"
                 f"28%,38%{{opacity:0;transform:translate({xs[1] + 24}px,{y + 40}px)}}40%{{opacity:1}}"
                 f"53%{{opacity:1;transform:translate({xs[2] - 24}px,{y + 40}px)}}54%,100%{{opacity:0;transform:translate({xs[2] - 24}px,{y + 40}px)}}}}")


def vis_chess(s, x, y):
    # Source: White Lies report. Weighted score 51.776%, 95% CI 51.653 to 51.899.
    def px(v):
        return x + 8 + (v - 50) / 2.2 * 196

    for i in range(16):  # one rank of a board, twice
        s.rect(x + i * 13, y + 78 + (i % 2) * 6, 13, 6, DEEP)
    s.path(f"M{n(px(50))} {y + 6}V{y + 72}", QUIET, 1.4, extra='stroke-dasharray="3 4"')
    s.text(px(50) + 6, y + 14, "50%", 11, QUIET)
    s.rect(px(50), y + 49, px(51.776) - px(50), 4, GREEN, 2, 'class="adv"')
    s.add('<g class="est">')
    s.path(f"M{n(px(51.653))} {y + 51}H{n(px(51.899))}M{n(px(51.653))} {y + 42}v18M{n(px(51.899))} {y + 42}v18", BRASS, 2.2)
    s.circle(px(51.776), y + 51, 5, BRASS)
    s.text(x + 208, y + 32, "51.776%", 17, BRASS, "bold", "end")
    s.add("</g>")
    s.text(x, y + 108, "White's score, 95% interval", 11, QUIET)
    s.css.append(f".adv{{transform-origin:{n(px(50))}px 0;animation:adv 7s cubic-bezier(.2,.7,.2,1) infinite}}"
                 "@keyframes adv{0%,65%{transform:scaleX(1)}66%{transform:scaleX(0)}84%,100%{transform:scaleX(1)}}"
                 ".est{animation:est 7s linear infinite}@keyframes est{0%,65%{opacity:1}66%,78%{opacity:0}86%,100%{opacity:1}}")


def vis_spikes(s, x, y):
    """A leaky integrate-and-fire neuron, simulated on a synthetic input current."""
    v, trace, spikes, rng = 0.0, [], [], random.Random(4)
    for i in range(104):
        v += -v / 9 + 0.15 + 0.07 * math.sin(i / 9) + rng.uniform(-.05, .05)
        px = x + i * 2
        if v >= 1:
            trace += [(px, y + 62 - 40), (px, y + 8), (px, y + 62)]
            spikes.append(px)
            v = 0.0
        else:
            trace.append((px, y + 62 - 40 * max(v, 0)))
    s.path(f"M{x} {y + 22}H{x + 208}", BRASS, 1, extra='stroke-dasharray="3 4" opacity=".8"')
    s.path(poly(trace), LEAF, 1.7, extra='stroke-linejoin="round"')
    s.path("".join(f"M{n(p)} {y + 74}v14" for p in spikes), BRASS, 2.4, extra='stroke-linecap="round"')
    s.rect(x - 3, y, 3, 92, BONE, 1, 'class="scan" opacity="0"')
    s.text(x, y + 106, "simulated spiking neuron", 11, QUIET)
    s.css.append(".scan{animation:scan 5s linear infinite}@keyframes scan{0%{transform:translateX(0);opacity:.75}"
                 "92%{transform:translateX(208px);opacity:.75}96%,100%{transform:translateX(208px);opacity:0}}")


def vis_leaf(s, x, y):
    s.defs.append(f'<clipPath id="leaf"><path d="M{x + 14} {y + 86}C{x + 2} {y + 34} {x + 44} {y - 2} {x + 96} {y + 6}'
                  f'C{x + 104} {y + 56} {x + 66} {y + 96} {x + 14} {y + 86}Z"/></clipPath>')
    s.path(f"M{x + 14} {y + 86}C{x + 2} {y + 34} {x + 44} {y - 2} {x + 96} {y + 6}C{x + 104} {y + 56} {x + 66} {y + 96} {x + 14} {y + 86}Z", GREEN, 1.8, DEEP)
    s.path(f"M{x + 4} {y + 96}L{x + 84} {y + 18}M{x + 34} {y + 66}l-2-26M{x + 34} {y + 66}l28 0M{x + 54} {y + 47}l-2-24M{x + 54} {y + 47}l27 0", LEAF, 1.4, extra='stroke-linecap="round"')
    for dx, dy in ((46, 32), (62, 74), (78, 34)):
        s.circle(x + dx, y + dy, 4, BRASS)
    s.add('<g clip-path="url(#leaf)">')
    s.rect(x, y - 12, 104, 12, LEAF, 0, 'opacity=".45" class="sweep"')
    s.add("</g>")
    cx, cy = x + 164, y + 46
    for r in (16, 30, 44):
        s.circle(cx, cy, r, "none", f'stroke="{LINE}" stroke-width="1.4"')
    s.circle(cx, cy, 16, "none", f'stroke="{LEAF}" stroke-width="1.6" class="ring" opacity="0"')
    s.circle(cx, cy, 4.5, BONE)
    for (dx, dy), color in (((14, -8), BRASS), ((-22, 20), QUIET), ((30, 30), QUIET), ((-30, -28), QUIET)):
        s.circle(cx + dx, cy + dy, 4, color)
    s.text(x + 50, y + 108, "diagnose", 11, QUIET, anchor="middle")
    s.text(cx, y + 108, "find supplier", 11, QUIET, anchor="middle")
    s.css.append(".sweep{animation:sweep 4s ease-in-out infinite}@keyframes sweep{0%,100%{transform:translateY(0)}50%{transform:translateY(104px)}}"
                 f".ring{{transform-origin:{cx}px {cy}px;animation:ring 3s ease-out infinite}}@keyframes ring{{0%{{transform:scale(.4);opacity:1}}100%{{transform:scale(2.9);opacity:0}}}}")


PROJECTS = (
    ("doom", "Intelligence chamber", "D.O.O.M.", "In development", GREEN,
     "Upload a CSV, ask a question, and learn whether a model really beats a simple baseline.",
     "I built the model engine. Team of three.", ("Python", "scikit-learn", "Streamlit"), vis_doom),
    ("energyshield", "Environment chamber", "EnergyShield AI", "Finalist", BRASS,
     "Compares each electricity meter with what it should read, then ranks which one to inspect first.",
     "Solo developer. JunctionX Tirana.", ("Python", "scikit-learn", "Plotly"), vis_energy),
    ("graft", "Engineering chamber", "Graft", "1st place", BRASS,
     "Shows whether a new colleague is ready to work alone, with the evidence behind each answer.",
     "I built the AI panel and chat. Team K.", ("React", "TypeScript", "FastAPI"), vis_graft),
    ("white-lies", "Strategy chamber", "White Lies", "Research", LEAF,
     "Does moving first matter in chess? A weighted statistical study of 836,070 Lichess games.",
     "I built the analysis. Team of four.", ("SciPy", "Bootstrap", "pytest"), vis_chess),
    ("tei-snn", "Forecasting chamber", "TEI-SNN", "Research", LEAF,
     "Can spiking networks forecast the Albanian lek? Lower error than AR(2) on past data. Final test pending.",
     "Research contributor and maintainer.", ("PyTorch", "NumPy", "Time series"), vis_spikes),
    ("agrosmart", "Innovation chamber", "AgroSmart", "1st place", BRASS,
     "Links a farmer's photo of a sick plant to advice and a nearby supplier. Platform in development.",
     "Co-founder and AI developer.", ("Vision-language", "Geospatial", "Paper"), vis_leaf),
)


def badge(s, right, y, label, color):
    width = face("bold").width(label, 11.5) + 22
    s.rect(right - width, y - 15, width, 22, INK, 11, f'stroke="{color}" stroke-width="1.2"')
    s.text(right - width / 2, y, label, 11.5, color, "bold", "middle")
    return width


def project(m, first, slug, chamber, title, status, color, blurb, role, chips, draw):
    head = 44 if first else 0
    s = Slice(m, (352 if m else 184) + head + (14 if slug == "agrosmart" else 0), f"{title}, {status}. {blurb} {role}", rule=first)
    if first:
        s.prompt(36, "ls ./chambers")
    x, y, w = s.pad, 8 + head, s.w - 2 * s.pad
    height = s.h - y - (20 if slug == "agrosmart" else 6)
    s.rect(x + .5, y + .5, w - 1, height - 1, PANEL, 8, f'stroke="{LINE}"')
    s.rect(x, y + 14, 3, height - 28, color, 1.5, 'class="spine"')
    s.css.append(".spine{animation:spine 3.6s ease-in-out infinite}@keyframes spine{50%{opacity:.35}}")
    tx, limit = x + 22, (w - 44 if m else 460)
    s.text(tx, y + 27, chamber, 12, QUIET)
    s.text(tx, y + 58, title, 21, BONE, "name")
    if m:
        badge(s, x + w - 16, y + 27, status, color)
    else:
        badge(s, tx + limit, y + 27, status, color)
    yy = y + 84
    for line in wrap(blurb, 13, limit):
        s.text(tx, yy, line, 13, BONE)
        yy += 19
    if face("body").width(role, 12.5) > limit:
        raise SystemExit(f"role line too long for {title}")
    s.text(tx, yy + 3, role, 12.5, color if color != GREEN else LEAF)
    cx, chip_y = tx, height + y - 34 if not m else yy + 18
    for chip in chips:
        width = face("body").width(chip, 11.5) + 16
        s.rect(cx, chip_y, width, 21, INK, 5, f'stroke="{LINE}"')
        s.text(cx + 8, chip_y + 14.5, chip, 11.5, QUIET)
        cx += width + 7
    if m:
        draw(s, round((s.w - 208) / 2), y + height - 126)
    else:
        s.path(f"M{x + w - 256}.5 {y + 18}V{y + height - 18}", LINE)
        draw(s, x + w - 232, y + 30)
    s.save(f"project-{slug}")


# ---------------------------------------------------------------- recognition and stack
AWARDS = (("1st", "Engineering Albania Student Hackathon", "Graft, November 2026"),
          ("1st", "Innovation Bootcamp Albania", "Kantora, October 2026"),
          ("1st", "Student StartUp Competition", "AgroSmart, April 2026"),
          ("1st", "Sprint2Pilot", "VROYT, 2026"),
          ("2nd", "CIT Tech Trek", "KrestonFlow, 2026"),
          ("3rd", "Startup City 8", "Kantora"),
          ("Top", "Highest Growth Potential", "AgroSmart, Startup City 8"),
          ("Finalist", "JunctionX Tirana", "Finalist, EnergyShield AI, 2026"))


def awards(m):
    s = Slice(m, 62 + (8 * 47 if m else 4 * 54) + 8, "Awards: " + ". ".join(" ".join(a) for a in AWARDS))
    s.prompt(38, "cat achievements.log")
    for i, (rank, event, detail) in enumerate(AWARDS):
        col, row = (0, i) if m else (i // 4, i % 4)
        x, y = s.pad + col * 392, 78 + row * (47 if m else 54)
        gold = rank == "1st"
        color = BRASS if gold else LEAF
        s.rect(x, y - 15, 46, 30, INK, 6, f'stroke="{color}" stroke-width="{1.6 if gold else 1}"')
        s.text(x + 23, y + 4.5, "Fin" if rank == "Finalist" else rank, 12.5, color, "bold", "middle")
        if gold:
            s.rect(x, y - 15, 46, 30, "none", 6, f'stroke="{BONE}" stroke-width="2" opacity="0" class="win" '
                                                 f'style="animation-delay:{row * .5:.1f}s"')
        s.text(x + 60, y - 1, event, 12.5, BONE, "bold" if not m else "body")
        s.text(x + 60, y + 16, detail, 12, QUIET)
    s.css.append(".win{animation:win 5s linear infinite}@keyframes win{0%{opacity:0}4%{opacity:1}16%,100%{opacity:0}}")
    s.save("awards")


STACK = (("Models", ("scikit-learn", "PyTorch", "Random Forest", "Isolation Forest", "Clustering")),
         ("Statistics", ("Bootstrap", "Hypothesis tests", "Monte Carlo", "Walk-forward CV")),
         ("Data", ("Python", "pandas", "NumPy", "SciPy", "SQL", "PostgreSQL", "Power BI")),
         ("Software", ("TypeScript", "React", "Java", "C", "C++", "Streamlit", "Git", "Linux", "pytest")),
         ("Learning", ("Deep learning", "RAG", "LLM apps", "Agents")))


def stack(m):
    rows, y = [], 66
    x0 = 24 if m else 150
    for name, chips in STACK:
        if m:
            label_y, y = y + 8, y + 18
        x, placed = x0, []
        for chip in chips:
            width = face("body").width(chip, 12.5) + 20
            if x + width > (396 if m else 800):
                x, y = x0, y + 32
            placed.append((chip, x, y, width))
            x += width + 8
        rows.append((name, label_y if m else placed[0][2] + 17, placed))
        y += 42 if m else 38
    s = Slice(m, round(y + 6), "Toolbox: " + ". ".join(f"{a}: {', '.join(b)}" for a, b in STACK))
    s.prompt(38, "cat toolbox.json")
    count = 0
    for name, label_y, placed in rows:
        learning = name == "Learning"
        s.text(s.pad, label_y, name, 13, BRASS if learning else LEAF, "bold")
        for chip, x, cy, width in placed:
            s.rect(x, cy, width, 25, PANEL, 6, f'stroke="{LINE}"' + (' stroke-dasharray="4 3"' if learning else ""))
            s.rect(x, cy, width, 25, "none", 6, f'stroke="{GREEN}" opacity="0" class="chip" style="animation-delay:{count * .22:.2f}s"')
            s.text(x + 10, cy + 17, chip, 12.5, BONE)
            count += 1
    s.css.append(f".chip{{animation:chip {count * .22 + 1:.1f}s linear infinite}}@keyframes chip{{0%{{opacity:0}}3%{{opacity:1}}12%,100%{{opacity:0}}}}")
    s.save("toolbox")


# ---------------------------------------------------------------- contributions
LEVELS = ("#131d19", "#0f3d2a", "#1d6b46", "#31c980", "#b5f2d0")


def contributions(m):
    data = json.loads(CONTRIBUTIONS.read_text()) if CONTRIBUTIONS.exists() else None
    if not data:
        print("no contribution data yet: heatmap skipped")
        return
    days, total = data["days"], data["total"]
    pitch, cell = (7, 5.6) if m else (14, 11)
    x0, y0 = (24, 82) if m else (62, 84)
    s = Slice(m, 162 if m else 226, f"{total:,} GitHub contributions in the past year")
    s.prompt(38, "git log --since=1.year")
    s.text(s.w - s.pad, 38, f"{total:,} contributions" if not m else f"{total:,}", 13.5, BRASS, "bold", "end")
    offset = (date.fromisoformat(days[0]["date"]).weekday() + 1) % 7
    last_month, last_x = None, -99
    for i, day in enumerate(days):
        week, row = divmod(i + offset, 7)
        x, y = x0 + week * pitch, y0 + row * pitch
        when = date.fromisoformat(day["date"])
        if when.month != last_month and row == 0:
            if last_month is not None and x - last_x > 30 and x < s.w - s.pad - 20:
                s.text(x, y0 - 9, when.strftime("%b"), 11, QUIET)
                last_x = x
            last_month = when.month
        extra = f'class="cell" style="animation-delay:{week * .06:.2f}s"' if day["level"] >= 3 else ""
        s.rect(x, y, cell, cell, LEVELS[day["level"]], 1.5 if m else 2.5, extra)
    if not m:
        for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
            s.text(x0 - 8, y0 + row * pitch + 10, label, 10.5, QUIET, anchor="end")
    ly = y0 + 7 * pitch + (12 if m else 14)
    s.text(s.w - s.pad, ly + 9, "more", 11, QUIET, anchor="end")
    for i, color in enumerate(LEVELS):
        s.rect(s.w - s.pad - 102 + i * 14, ly, 11, 11, color, 2.5)
    s.text(s.w - s.pad - 109, ly + 9, "less", 11, QUIET, anchor="end")
    s.css.append(".cell{animation:cell 6s ease-in-out infinite}@keyframes cell{0%,12%,100%{opacity:1}6%{opacity:.35}}")
    s.save("contributions")


def footer(m):
    s = Slice(m, 74, "mateos@fortress: training on real problems, open to AI and ML roles", "bottom")
    s.prompt(40, "")
    typed(s, s.pad + 16, 40, ("training on real problems", "the gate is open, say hello"), 14)
    s.save("footer")


def main():
    only = sys.argv[1:] or ["all"]
    for m in (False, True):
        if "all" in only:
            hero(m)
            link(m, "portal", "enter fortress" if m else "enter --fortress", "mateossharka.me", "3D portfolio, seven chambers", BRASS)
            link(m, "linkedin", "connect" if m else "connect --linkedin", "Mateos Sharka", "messages welcome", LEAF)
            identity(m)
            for index, item in enumerate(PROJECTS):
                project(m, index == 0, *item)
            awards(m)
            stack(m)
            footer(m)
        if "all" in only or "contributions" in only:
            contributions(m)


if __name__ == "__main__":
    main()
