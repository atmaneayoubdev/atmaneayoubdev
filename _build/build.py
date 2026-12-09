#!/usr/bin/env python3
"""
Generates every image in ../assets for the profile README, in a light and a dark variant.

    pip install fonttools brotli
    python3 _build/build.py

Text stays real SVG text. Each file embeds only the glyphs it uses (WOFF2 subsets),
so the images stay small and look the same on every OS.
Fonts (SIL OFL, fetched from google/fonts on first run):
Instrument Serif, Inter, JetBrains Mono, IBM Plex Sans Arabic.

Edit the content blocks below (CARDS, LOG, PATH, TOOLKIT, ...) and re-run.
"""
from __future__ import annotations

import base64
import io
import re
import urllib.request
from collections import defaultdict
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
FONTS = HERE / "fonts"
GF = "https://raw.githubusercontent.com/google/fonts/main/ofl/"

# --------------------------------------------------------------------------- fonts

FACES = {
    # key: (css family, weight, style, local file, google/fonts path, variable axes to pin)
    "serif": ("aaSerif", 400, "normal", "InstrumentSerif-Regular.ttf", "instrumentserif/InstrumentSerif-Regular.ttf", None),
    "serifi": ("aaSerif", 400, "italic", "InstrumentSerif-Italic.ttf", "instrumentserif/InstrumentSerif-Italic.ttf", None),
    "s4": ("aaSans", 400, "normal", "Inter.ttf", "inter/Inter%5Bopsz,wght%5D.ttf", {"wght": 400, "opsz": 14}),
    "s5": ("aaSans", 500, "normal", "Inter.ttf", "inter/Inter%5Bopsz,wght%5D.ttf", {"wght": 500, "opsz": 14}),
    "s6": ("aaSans", 600, "normal", "Inter.ttf", "inter/Inter%5Bopsz,wght%5D.ttf", {"wght": 600, "opsz": 14}),
    "m4": ("aaMono", 400, "normal", "JetBrainsMono.ttf", "jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf", {"wght": 400}),
    "m6": ("aaMono", 600, "normal", "JetBrainsMono.ttf", "jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf", {"wght": 600}),
    "ar": ("aaAr", 400, "normal", "IBMPlexSansArabic-Regular.ttf", "ibmplexsansarabic/IBMPlexSansArabic-Regular.ttf", None),
}
FONT_CLASSES = {"serif", "serifi", "s4", "s5", "s6", "m4", "m6"}
ARABIC = re.compile(r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")

_static: dict[str, TTFont] = {}
_bytes: dict[str, bytes] = {}


def static_font(key: str) -> TTFont:
    if key not in _static:
        _fam, _w, _st, fname, gpath, axes = FACES[key]
        src = FONTS / fname
        if not src.exists():
            FONTS.mkdir(parents=True, exist_ok=True)
            print("  downloading", fname)
            urllib.request.urlretrieve(GF + gpath, src)
        font = TTFont(src)
        if axes:
            font = instancer.instantiateVariableFont(font, axes)
        buf = io.BytesIO()
        font.save(buf)
        _bytes[key] = buf.getvalue()
        _static[key] = TTFont(io.BytesIO(_bytes[key]))
    return _static[key]


def measure(key: str, s: str, size: float, ls: float = 0) -> float:
    """Advance width of s in px (no kerning; good enough for layout)."""
    font = static_font(key)
    cmap, hmtx, upm = font.getBestCmap(), font["hmtx"], font["head"].unitsPerEm
    ar = static_font("ar")
    total = 0.0
    for ch in s:
        f, cm = (ar, ar.getBestCmap()) if ARABIC.match(ch) else (font, cmap)
        g = cm.get(ord(ch)) or ".notdef"
        total += f["hmtx"][g][0] / f["head"].unitsPerEm * size
    return total + ls * len(s)


def woff2_b64(key: str, text: str) -> str:
    static_font(key)
    font = TTFont(io.BytesIO(_bytes[key]))
    cmap = font.getBestCmap()
    missing = sorted({c for c in text if ord(c) not in cmap and not c.isspace()})
    if missing:
        print(f"  ! {key} has no glyph for {missing}")
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["*"]
    opts.hinting = False
    opts.desubroutinize = True
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(text=text)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


# --------------------------------------------------------------------------- theme

PAL = {
    "dark": dict(
        bg="#0B0E13", panel="#0E1218", border="#1F2630", border2="#2C3542", grid="#1C232D", track="#1A2029",
        text="#ECE7DC", text2="#B4BBC5", muted="#7C8592", accent="#E9B44C", teal="#58C4A8", coral="#E5786B",
    ),
    "light": dict(
        bg="#FBF8F2", panel="#FDFBF7", border="#E4DCCD", border2="#CFC5B3", grid="#E7DFD0", track="#EFE9DD",
        text="#16191E", text2="#3E4550", muted="#6A7280", accent="#A5600B", teal="#11806A", coral="#B8473A",
    ),
}


def base_css(p: dict) -> str:
    serif = "aaSerif,aaAr,'Iowan Old Style','Palatino Linotype',Georgia,serif"
    sans = "aaSans,aaAr,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
    mono = "aaMono,aaAr,ui-monospace,'SF Mono',Menlo,Consolas,monospace"
    colors = "".join(
        f".c-{k}{{fill:{p[k]}}}.f-{k}{{fill:{p[k]}}}.s-{k}{{stroke:{p[k]}}}"
        for k in ("bg", "panel", "border", "border2", "track", "text", "text2", "muted", "accent", "teal", "coral")
    )
    return (
        "text{font-kerning:normal;text-rendering:geometricPrecision}"
        f".serif{{font-family:{serif}}}.serifi{{font-family:{serif};font-style:italic}}"
        f".s4,.s5,.s6{{font-family:{sans}}}.s4{{font-weight:400}}.s5{{font-weight:500}}.s6{{font-weight:600}}"
        f".m4,.m6{{font-family:{mono}}}.m4{{font-weight:400}}.m6{{font-weight:600}}"
        f"{colors}.dot{{fill:{p['grid']}}}"
        # visible by default; the animation only plays where it is supported ("backwards" fill)
        ".fu{animation:fu .9s cubic-bezier(.2,.7,.2,1) backwards}"
        "@keyframes fu{from{opacity:0;transform:translateY(7px)}to{opacity:1;transform:none}}"
        ".grow{transform-box:fill-box;transform-origin:0 50%;animation:grow 1.2s cubic-bezier(.2,.7,.2,1) backwards}"
        "@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
        ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-out infinite}"
        "@keyframes pulse{0%{transform:scale(1);opacity:.55}100%{transform:scale(3.4);opacity:0}}"
        ".blink{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
        "@media (prefers-reduced-motion:reduce){.fu,.grow{animation:none}"
        ".pulse,.blink{animation:none}}"
    )


# --------------------------------------------------------------------------- svg doc


class Svg:
    def __init__(self, w: float, h: float, theme: str, title: str):
        self.w, self.h, self.theme, self.title = w, h, theme, title
        self.p = PAL[theme]
        self.body: list[str] = []
        self.used: dict[str, set[str]] = defaultdict(set)

    def add(self, s: str) -> None:
        self.body.append(s)

    def _use(self, cls: str, s: str) -> None:
        latin = {c for c in s if not ARABIC.match(c)}
        for c in cls.split():
            if c in FONT_CLASSES:
                self.used[c] |= latin
        ar = set(ARABIC.findall(s))
        if ar:
            self.used["ar"] |= ar

    def text(self, x, y, s, cls, size, anchor=None, ls=None, extra=""):
        self._use(cls, s)
        a = f' text-anchor="{anchor}"' if anchor else ""
        l = f' letter-spacing="{ls}"' if ls is not None else ""
        self.add(f'<text x="{x:g}" y="{y:g}" class="{cls}" font-size="{size:g}"{a}{l}{extra}>{escape(s, quote=False)}</text>')

    def rich(self, x, y, runs, size, anchor=None, ls=None):
        """runs: [(text, classes)], every run names its own font + colour class."""
        spans = []
        for s, cls in runs:
            self._use(cls, s)
            spans.append(f'<tspan class="{cls}">{escape(s, quote=False)}</tspan>')
        a = f' text-anchor="{anchor}"' if anchor else ""
        l = f' letter-spacing="{ls}"' if ls is not None else ""
        self.add(f'<text x="{x:g}" y="{y:g}" font-size="{size:g}"{a}{l} xml:space="preserve">{"".join(spans)}</text>')

    def fu(self, delay: float) -> None:
        self.add(f'<g class="fu" style="animation-delay:{delay:.2f}s">')

    def end(self) -> None:
        self.add("</g>")

    def render(self) -> str:
        faces = []
        for key in sorted(self.used):
            chars = self.used[key] | {" "}
            fam, w, st, *_ = FACES[key]
            b64 = woff2_b64(key, "".join(sorted(chars)))
            faces.append(
                f"@font-face{{font-family:{fam};font-weight:{w};font-style:{st};"
                f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
            )
        css = "".join(faces) + base_css(self.p)
        t = escape(self.title)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w:g}" height="{self.h:g}" '
            f'viewBox="0 0 {self.w:g} {self.h:g}" role="img" aria-label="{t}">'
            f"<title>{t}</title><style>{css}</style>{''.join(self.body)}</svg>\n"
        )


def panel(d: Svg, rx: float = 16) -> None:
    d.add(f'<rect x=".5" y=".5" width="{d.w - 1:g}" height="{d.h - 1:g}" rx="{rx}" class="f-panel s-border"/>')


def fit(key, s, size, maxw, what):
    w = measure(key, s, size)
    if w > maxw:
        print(f"  ! overflow ({w:.0f} > {maxw:.0f}px): {what}: {s!r}")


# --------------------------------------------------------------------------- hero

HERO_TITLE = (
    "Atmane Ayoub, Senior AI/ML Engineer in Abu Dhabi. "
    "Small, specialized models + smart orchestration beat one giant model for everything."
)


def hero(theme: str) -> Svg:
    d = Svg(880, 340, theme, HERO_TITLE)
    p = d.p
    glow = 0.11 if theme == "dark" else 0.09
    d.add(
        "<defs>"
        '<pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse">'
        '<circle cx="1.2" cy="1.2" r="1.15" class="dot"/></pattern>'
        '<linearGradient id="fade" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset=".42" stop-color="#fff" stop-opacity="0"/><stop offset=".8" stop-color="#fff" stop-opacity="1"/></linearGradient>'
        '<mask id="m"><rect width="880" height="340" fill="url(#fade)"/></mask>'
        f'<radialGradient id="glow"><stop offset="0" stop-color="{p["accent"]}" stop-opacity="{glow}"/>'
        f'<stop offset="1" stop-color="{p["accent"]}" stop-opacity="0"/></radialGradient>'
        '<clipPath id="clip"><rect x="1" y="1" width="878" height="338" rx="17"/></clipPath>'
        "</defs>"
    )
    d.add('<rect x=".5" y=".5" width="879" height="339" rx="18" class="f-bg s-border"/>')
    d.add(
        '<g clip-path="url(#clip)"><rect width="880" height="340" fill="url(#dots)" mask="url(#m)"/>'
        '<ellipse cx="700" cy="175" rx="250" ry="165" fill="url(#glow)"/></g>'
    )

    # ---- left: identity
    d.fu(0.05)
    d.add('<circle cx="51" cy="60" r="3.5" class="f-accent pulse"/><circle cx="51" cy="60" r="3.5" class="f-accent"/>')
    d.text(64, 64, "SENIOR AI/ML ENGINEER  ·  ABU DHABI, UAE", "m4 c-text2", 11.5, ls=2)
    d.end()
    d.fu(0.15)
    d.text(45, 140, "Atmane Ayoub", "serif c-text", 80, ls=-0.5)
    d.end()
    d.fu(0.32)
    line1 = "Small, specialized models + smart orchestration"
    fit("s4", line1, 19, 470, "hero tagline")
    d.text(48, 190, line1, "s4 c-text2", 19)
    d.end()
    d.fu(0.42)
    d.text(47, 226, "beat one giant model for everything.", "serifi c-accent", 28)
    d.end()
    d.fu(0.6)
    d.text(48, 296, "llm systems · rag & agents · arabic nlp · document ai · evals", "m4 c-muted", 11.5)
    d.end()

    # ---- right: fig. 1, a decision cascade (cheap deciders first, the LLM only if unsure)
    x0, lane = 532, 150
    gates = [
        (582, "rules", "free", "c-text2", "f-text2", "s-text2"),
        (687, "system one", "milliseconds", "c-teal", "f-teal", "s-teal"),
        (792, "system two", "only if unsure", "c-accent", "f-accent", "s-accent"),
    ]
    d.fu(0.5)
    d.text(x0, 72, "FIG. 1 — DECISION CASCADE", "m4 c-muted", 10, ls=1.6)
    d.text(x0, 138, "input", "m4 c-muted", 10)
    for gx, *_ in gates:
        d.add(
            f'<path d="M{gx},{lane} C{gx + 12},{lane} {gx + 22},{lane + 12} {gx + 22},{lane + 34} L{gx + 22},{lane + 76}" '
            'fill="none" class="s-border2" stroke-width="1.4" stroke-dasharray="2 4" stroke-linecap="round"/>'
        )
    d.add(f'<line x1="{x0}" y1="{lane}" x2="{gates[-1][0]}" y2="{lane}" class="s-border2" stroke-width="1.4"/>')
    d.add(f'<circle cx="{x0}" cy="{lane}" r="3" class="f-muted"/>')
    for gx, label, cost, ccls, fcls, scls in gates:
        d.add(f'<rect x="{gx - 3}" y="{lane - 28}" width="6" height="56" rx="3" class="{fcls}"/>')
        d.text(gx, lane - 40, label, f"m6 {ccls}", 11, anchor="middle")
        d.add(f'<circle cx="{gx + 22}" cy="{lane + 82}" r="4.2" class="f-bg {scls}" stroke-width="1.5"/>')
        d.text(gx + 22, lane + 108, cost, "m4 c-muted", 10, anchor="middle")
    d.end()

    # particles: most queries are settled early, a few reach the LLM
    seq = [0, 1, 0, 2, 1, 1, 0, 1, 2, 1]
    cycle, speed = 6.5, 115
    for i, g in enumerate(seq):
        gx, *_rest = gates[g]
        fcls = gates[g][4]
        path = f"M{x0},{lane} H{gx} C{gx + 12},{lane} {gx + 22},{lane + 12} {gx + 22},{lane + 34} L{gx + 22},{lane + 82}"
        f = ((gx - x0) + 94) / speed / cycle
        begin = 0.9 + i * cycle / len(seq)
        d.add(
            f'<circle r="3.2" class="{fcls}" opacity="0">'
            f'<animateMotion path="{path}" dur="{cycle}s" begin="{begin:.2f}s" repeatCount="indefinite" '
            f'keyPoints="0;1;1" keyTimes="0;{f:.3f};1" calcMode="linear"/>'
            f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;0.02;{f - 0.02:.3f};{f + 0.03:.3f};1" '
            f'dur="{cycle}s" begin="{begin:.2f}s" repeatCount="indefinite"/></circle>'
        )
    return d


# --------------------------------------------------------------------------- pills

PILLS = [
    ("linkedin", "LinkedIn"),
    ("huggingface", "Hugging Face"),
    ("portfolio", "Portfolio"),
    ("email", "Email"),
]


def pill(theme: str, label: str) -> Svg:
    size = 13
    tw = measure("m4", label, size)
    aw = measure("m4", "↗", size)
    w = round(18 + tw + 9 + aw + 17)
    d = Svg(w, 40, theme, label)
    d.add(f'<rect x=".5" y=".5" width="{w - 1}" height="39" rx="19.5" class="f-panel s-border"/>')
    d.text(18, 25, label, "m4 c-text", size)
    d.text(18 + tw + 9, 25, "↗", "m4 c-accent", size)
    return d


# --------------------------------------------------------------------------- section headers

SECTIONS = [
    ("work", "01", "Selected work", "code · weights · benchmarks"),
    ("log", "02", "Lab log", "updated dec 2026"),
    ("path", "03", "Path", "2018 → now"),
    ("toolkit", "04", "Toolkit", "what I actually reach for"),
    ("principles", "05", "How I work", "four rules"),
]


def header(theme: str, num: str, title: str, meta: str) -> Svg:
    d = Svg(880, 54, theme, f"{num} {title}")
    d.text(1, 36, num, "m6 c-accent", 13)
    d.text(32, 38, title, "serif c-text", 31)
    tw = measure("serif", title, 31)
    mw = measure("m4", meta, 11.5)
    d.add(f'<line x1="{32 + tw + 18:.0f}" y1="31" x2="{879 - mw - 16:.0f}" y2="31" class="s-border2" stroke-width="1"/>')
    d.text(879, 35, meta, "m4 c-muted", 11.5, anchor="end")
    return d


# --------------------------------------------------------------------------- project cards

CARDS = [
    dict(
        slug="jev-ar",
        kicker="ARABIC NLP · العربية",
        title="Jev-AR",
        desc=["A 322M decision model for Arabic intent routing:", "MSA, Gulf dialects, code-switched. ~10 ms a query."],
        metric="83.4%",
        mlabel="60-way routing accuracy",
        viz=("bars", "accuracy, 60 routes", [("laya base", 42.0, "f-border2", "42.0%"), ("jev-ar", 83.4, "f-accent", "83.4%")], 100),
        alt="Jev-AR: a 322M Arabic intent-routing model. 83.4% accuracy on 60-way Gulf-Arabic routing, up from 42.0% for the base model.",
    ),
    dict(
        slug="jevmem",
        kicker="AGENT MEMORY · RESEARCH",
        title="JevMem",
        desc=["Long-term memory for agents that judges every", "memory before it is allowed to reach the model."],
        metric="+11.6 pp",
        mlabel="accuracy vs dense top-10",
        viz=("bars", "stale or poisoned in context", [("dense top-10", 31.8, "f-coral", "31.8%"), ("jevmem", 3.3, "f-teal", "3.3%")], 35),
        alt="JevMem: decision-native agent memory. +11.6 points answer accuracy over dense top-10 retrieval; stale or poisoned memory in context drops from 31.8% to 3.3%.",
    ),
    dict(
        slug="evalcascade",
        kicker="LLM EVALUATION · OPEN SOURCE",
        title="EvalCascade",
        desc=["Rules first, a calibrated System One judge next,", "an LLM judge only when confidence is low."],
        metric="~1/22",
        mlabel="judge cost, same accuracy",
        viz=("bars", "median latency, relative", [("llm judge", 1.0, "f-border2", "1×"), ("system one", 0.25, "f-teal", "0.25×")], 1.0),
        alt="EvalCascade: adaptive evaluation for LLM, RAG and agents. About 1/22 the per-case cost of an LLM judge and about 1/4 of its median latency, at the same accuracy.",
    ),
    dict(
        slug="arabic-dialect-steer",
        kicker="INTERPRETABILITY · NEGATIVE RESULT",
        title="arabic-dialect-steer",
        desc=["Can one vector make Qwen3.5 write Emirati Arabic?", "No. Why not turned out to be the finding."],
        metric="8%",
        mlabel="emirati, target was 60%",
        viz=("target", "emirati share of outputs", 8, 60, "steers to generic colloquial:", "عايز · باش · هيك"),
        alt="arabic-dialect-steer: activation steering of Qwen3.5 toward Emirati Arabic. Only 8% Emirati output against a 60% target; the direction encodes generic informal Arabic.",
    ),
]


def card(theme: str, c: dict) -> Svg:
    d = Svg(400, 250, theme, c["alt"])
    panel(d, 14)
    d.fu(0.05)
    d.text(24, 36, c["kicker"], "m4 c-accent", 10.5, ls=1.4)
    d.text(376, 38, "↗", "m4 c-muted", 15, anchor="end")
    d.text(23, 78, c["title"], "serif c-text", 33)
    for i, line in enumerate(c["desc"]):
        fit("s4", line, 13.5, 352, c["slug"] + " desc")
        d.text(24, 104 + i * 19, line, "s4 c-text2", 13.5)
    d.add('<line x1="24" y1="148" x2="376" y2="148" class="s-border" stroke-width="1"/>')
    fit("serif", c["metric"], 46, 160, c["slug"] + " metric")
    d.text(23, 200, c["metric"], "serif c-text", 46)
    fit("m4", c["mlabel"], 10.5, 164, c["slug"] + " metric label")
    d.text(24, 224, c["mlabel"], "m4 c-muted", 10.5)
    d.end()

    x, y, w = 196, 172, 180
    v = c["viz"]
    d.fu(0.2)
    if v[0] == "bars":
        _, title, rows, vmax = v
        d.text(x, y, title, "m4 c-muted", 9.5)
        for i, (label, val, fcls, vtxt) in enumerate(rows):
            ry = y + 22 + i * 26
            d.text(x, ry, label, "m4 c-text2", 10.5)
            d.text(x + w, ry, vtxt, "m6 c-text", 10.5, anchor="end")
            d.add(f'<rect x="{x}" y="{ry + 6}" width="{w}" height="6" rx="3" class="f-track"/>')
            bw = max(w * val / vmax, 4)
            d.add(
                f'<rect x="{x}" y="{ry + 6}" width="{bw:.1f}" height="6" rx="3" class="{fcls} grow" '
                f'style="animation-delay:{0.45 + i * 0.18:.2f}s"/>'
            )
    else:
        _, title, got, target, cap, tokens = v
        d.text(x, y, title, "m4 c-muted", 9.5)
        ty = y + 16
        tx = x + w * target / 100
        d.add(f'<rect x="{x}" y="{ty}" width="{w}" height="6" rx="3" class="f-track"/>')
        d.add(f'<rect x="{x}" y="{ty}" width="{w * got / 100:.1f}" height="6" rx="3" class="f-coral grow" style="animation-delay:.5s"/>')
        d.add(f'<line x1="{tx:.1f}" y1="{ty - 7}" x2="{tx:.1f}" y2="{ty + 13}" class="s-text2" stroke-width="1.2" stroke-dasharray="2 2"/>')
        d.text(tx + 5, ty + 15, "target", "m4 c-text2", 9)
        d.text(x, ty + 30, cap, "m4 c-text2", 9.5)
        d.text(x, ty + 50, tokens, "m4 c-accent", 13.5)
    d.end()
    return d


# --------------------------------------------------------------------------- lab log

LOG = [
    ("dec 2026", "next", "c-accent", "LoRA on the same 460 MSA → Emirati pairs. Same eval, weights this time."),
    ("dec 2026", "shipped", "c-teal", "arabic-dialect-steer: code, vectors, demo, all 1,650 generations."),
    ("dec 2026", "bench", "c-text2", "Qwen4-35B-A3B fully local on an M5 Pro: 56 tok/s, 256K context."),
    ("sep 2026", "shipped", "c-teal", "jev-ar weights + benchmark: 436 benchmark downloads in week one."),
    ("sep 2026", "shipped", "c-teal", "jevmem and evalcascade, each with a public benchmark."),
]


def lablog(theme: str) -> Svg:
    d = Svg(880, 262, theme, "Lab log: " + " / ".join(f"{a} {b}: {m}" for a, b, _, m in LOG))
    panel(d)
    d.text(24, 34, "~/lab.log", "m4 c-muted", 11.5)
    d.text(856, 34, "tail -n 5", "m4 c-muted", 11.5, anchor="end")
    d.add('<line x1="1" y1="52" x2="879" y2="52" class="s-border" stroke-width="1"/>')
    for i, (date, tag, tcls, msg) in enumerate(LOG):
        y = 88 + i * 31
        d.fu(0.1 + i * 0.09)
        d.text(24, y, date, "m4 c-muted", 12.5)
        d.text(116, y, tag, f"m6 {tcls}", 12.5)
        fit("m4", msg, 12.5, 650, "log")
        d.text(204, y, msg, "m4 c-text", 12.5)
        d.end()
    y = 88 + len(LOG) * 31
    d.fu(0.6)
    d.text(24, y, "❯", "m6 c-accent", 12.5)
    d.add(f'<rect x="40" y="{y - 11}" width="8" height="14" class="f-text2 blink"/>')
    d.end()
    return d


# --------------------------------------------------------------------------- path / timeline

PATH = [
    ("2018", "Full-stack & mobile", "freelance · oran", ["Flutter apps with Django and", "Node backends for clients", "in Saudi Arabia and Algeria."]),
    ("2021", "ML & data science", "freelance · remote", ["Data pipelines, predictive", "models and FastAPI serving", "for startups and SMEs."]),
    ("2023", "AI/ML Engineer", "eData · dubai", ["Real-time vehicle pricing,", "VIN decoding, insurance RAG", "and multi-agent workflows."]),
    ("2025 — now", "Senior AI/ML Engineer", "first.tech group · abu dhabi", ["Enterprise LLM & RAG,", "multi-agent systems, OCR", "and document AI."]),
]
EDUCATION = "MSc Artificial Intelligence  ·  BSc Computer Science  ·  USTO-MB, Oran"


def timeline(theme: str) -> Svg:
    title = "Path: " + "; ".join(f"{y} {r}, {o}" for y, r, o, _ in PATH) + ". Education: " + EDUCATION
    d = Svg(880, 236, theme, title)
    xs = [2, 222, 442, 662]
    ly = 44
    d.add(f'<line x1="2" y1="{ly}" x2="878" y2="{ly}" class="s-border2" stroke-width="1"/>')
    d.add(f'<line x1="2" y1="{ly}" x2="{xs[-1]}" y2="{ly}" class="s-accent grow" stroke-width="1.5" style="animation-delay:.2s"/>')
    for i, (x, (year, role, org, lines)) in enumerate(zip(xs, PATH)):
        last = i == len(PATH) - 1
        cx = x + 5
        if last:
            d.add(f'<circle cx="{cx}" cy="{ly}" r="5" class="f-accent pulse"/><circle cx="{cx}" cy="{ly}" r="5" class="f-accent"/>')
        else:
            d.add(f'<circle cx="{cx}" cy="{ly}" r="4.5" class="f-bg s-accent" stroke-width="1.5"/>')
        d.fu(0.15 + i * 0.12)
        d.text(x, 24, year, "m6 c-accent", 12)
        fit("s6", role, 16, 205, "path role")
        d.text(x, 80, role, "s6 c-text", 16)
        fit("m4", org, 11, 205, "path org")
        d.text(x, 101, org, "m4 c-muted", 11)
        for j, line in enumerate(lines):
            fit("s4", line, 13, 205, "path detail")
            d.text(x, 128 + j * 19, line, "s4 c-text2", 13)
        d.end()
    d.add('<line x1="2" y1="192" x2="878" y2="192" class="s-border" stroke-width="1" stroke-dasharray="2 4"/>')
    d.fu(0.7)
    d.rich(2, 222, [("EDUCATION", "m6 c-accent"), ("   " + EDUCATION, "m4 c-text2")], 11.5)
    d.end()
    return d


# --------------------------------------------------------------------------- toolkit

TOOLKIT = [
    ("models", ["pytorch", "tensorflow", "transformers", "peft / lora", "llama.cpp", "vllm", "ollama"]),
    ("llm", ["rag", "agents", "tool calling", "langgraph", "llamaindex", "qdrant", "pgvector"]),
    ("vision", ["opencv", "ocr", "detection", "segmentation", "document understanding"]),
    ("ml", ["scikit-learn", "xgboost", "lightgbm", "catboost", "shap"]),
    ("serving", ["fastapi", "docker", "kubernetes", "mlflow", "aws", "azure", "gcp"]),
    ("product", ["typescript", "next.js", "react", "flutter", "postgres"]),
]


def toolkit(theme: str) -> Svg:
    d = Svg(880, 262, theme, "Toolkit: " + "; ".join(f"{k}: {', '.join(v)}" for k, v in TOOLKIT))
    panel(d)
    d.text(24, 34, "~/toolkit", "m4 c-muted", 11.5)
    d.text(856, 34, f"{sum(len(v) for _, v in TOOLKIT)} tools · 6 layers", "m4 c-muted", 11.5, anchor="end")
    d.add('<line x1="1" y1="52" x2="879" y2="52" class="s-border" stroke-width="1"/>')
    for i, (k, items) in enumerate(TOOLKIT):
        y = 88 + i * 31
        runs = []
        for j, it in enumerate(items):
            if j:
                runs.append(("  ·  ", "m4 c-muted"))
            runs.append((it, "m4 c-text"))
        d.fu(0.1 + i * 0.08)
        d.text(24, y, k, "m6 c-accent", 12.5)
        d.rich(116, y, runs, 12.5)
        d.end()
    return d


# --------------------------------------------------------------------------- footer


def footer(theme: str) -> Svg:
    d = Svg(880, 56, theme, "Atmane Ayoub, Abu Dhabi")
    d.add('<line x1="1" y1="10" x2="879" y2="10" class="s-border2" stroke-width="1"/>')
    d.text(1, 40, "atmane ayoub — abu dhabi, uae", "m4 c-muted", 11)
    d.text(879, 40, "every image on this page is generated by _build/build.py", "m4 c-muted", 11, anchor="end")
    return d


# --------------------------------------------------------------------------- main


def write(name: str, make) -> None:
    for theme in ("light", "dark"):
        out = ASSETS / f"{name}-{theme}.svg"
        out.write_text(make(theme).render(), encoding="utf-8")
    print(f"  {name:<28} {out.stat().st_size / 1024:6.1f} KB")


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    write("hero", hero)
    for slug, label in PILLS:
        write(f"pill-{slug}", lambda t, label=label: pill(t, label))
    for slug, num, title, meta in SECTIONS:
        write(f"h-{slug}", lambda t, n=num, ti=title, m=meta: header(t, n, ti, m))
    for c in CARDS:
        write(f"card-{c['slug']}", lambda t, c=c: card(t, c))
    write("lab-log", lablog)
    write("path", timeline)
    write("toolkit", toolkit)
    write("footer", footer)


if __name__ == "__main__":
    main()
