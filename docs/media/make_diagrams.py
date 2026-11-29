"""Draw the README diagrams as standalone SVGs, one light and one dark version each.

    python docs/media/make_diagrams.py

Writes docs/media/{base-pipeline,pack-tech-reels,pack-claude-updates}-{light,dark}.svg.
The README shows the right one per GitHub theme with <picture>. Colours are fixed hex
(GitHub renders SVGs as images, so no CSS variables), one ramp per meaning:
purple = the base pipeline, coral = checks / the Claude-update pack, teal = Tech-Reels.
"""
from __future__ import annotations

from html import escape
from pathlib import Path

OUT = Path(__file__).parent
FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

# 7-stop ramps: 50, 100, 200, 400, 600, 800, 900
RAMPS = {
    "purple": ["#EEEDFE", "#CECBF6", "#AFA9EC", "#7F77DD", "#534AB7", "#3C3489", "#26215C"],
    "teal": ["#E1F5EE", "#9FE1CB", "#5DCAA5", "#1D9E75", "#0F6E56", "#085041", "#04342C"],
    "coral": ["#FAECE7", "#F5C4B3", "#F0997B", "#D85A30", "#993C1D", "#712B13", "#4A1B0C"],
    "gray": ["#F1EFE8", "#D3D1C7", "#B4B2A9", "#888780", "#5F5E5A", "#444441", "#2C2C2A"],
}
THEME = {
    # bg/edge: each diagram sits on its own card, so it stays readable even when GitHub shows the
    # "wrong" variant (the visitor's OS theme and GitHub theme differ)
    "light": dict(fill=1, stroke=4, text=5, body="#444441", muted="#888780", line="#888780",
                  bg="#FFFFFF", edge="#D3D1C7"),
    "dark": dict(fill=5, stroke=2, text=0, body="#D3D1C7", muted="#B4B2A9", line="#B4B2A9",
                 bg="#161B22", edge="#30363D"),
}


class Svg:
    def __init__(self, h: int, theme: str, title: str, desc: str):
        self.t, self.h = THEME[theme], h
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="680" height="{h}" viewBox="0 0 680 {h}" '
            f'role="img" font-family="{FONT}">',
            f"<title>{escape(title)}</title><desc>{escape(desc)}</desc>",
            '<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" '
            'orient="auto-start-reverse"><path d="M2 1L8 5L2 9" fill="none" stroke="context-stroke" '
            'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></marker>'
            f'<pattern id="h" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            f'<line x1="0" y1="0" x2="0" y2="6" stroke="{self.t["muted"]}" stroke-width="0.7" opacity="0.6"/>'
            "</pattern></defs>",
            f'<rect x="0.5" y="0.5" width="679" height="{h - 1}" rx="12" fill="{self.t["bg"]}" '
            f'stroke="{self.t["edge"]}"/>',
        ]

    def box(self, x, y, w, h, title, ramp, sub=None, hatch=False, size=15, weight=600):
        r = RAMPS[ramp]
        fill = "url(#h)" if hatch else r[self.t["fill"]]
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" '
                          f'stroke="{r[self.t["stroke"]]}" stroke-width="0.8"/>')
        cx = x + w / 2
        if sub:
            self.text(cx, y + h / 2 - 9, title, r[self.t["text"]], 15, 600, "middle")
            self.text(cx, y + h / 2 + 11, sub, r[self.t["stroke"]], 12.5, 400, "middle")
        else:
            self.text(cx, y + h / 2, title, r[self.t["text"]], size, weight, "middle")

    def text(self, x, y, s, color=None, size=13.5, weight=400, anchor="start"):
        self.parts.append(f'<text x="{x}" y="{y}" fill="{color or self.t["body"]}" font-size="{size}" '
                          f'font-weight="{weight}" text-anchor="{anchor}" dominant-baseline="central">'
                          f"{escape(s)}</text>")

    def note(self, x, y, s):
        self.text(x, y, s, self.t["body"], 13.5)

    def arrow(self, x1, y1, x2, y2):
        self.parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{self.t["line"]}" '
                          'stroke-width="1.5" marker-end="url(#a)"/>')

    def group(self, x, y, w, h, label):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="none" '
                          f'stroke="{self.t["muted"]}" stroke-width="0.8" stroke-dasharray="5 4"/>')
        self.text(x + 20, y + 24, label, self.t["body"], 15, 600)

    def legend(self, items, y):
        x = 40
        for ramp, label in items:
            r = RAMPS[ramp]
            self.parts.append(f'<rect x="{x}" y="{y - 7}" width="14" height="14" rx="3" '
                              f'fill="{r[self.t["fill"]]}" stroke="{r[self.t["stroke"]]}" stroke-width="0.8"/>')
            self.text(x + 22, y, label, self.t["muted"], 12.5)
            x += 40 + len(label) * 7

    def save(self, name):
        (OUT / name).write_text("\n".join(self.parts + ["</svg>"]), encoding="utf-8")


def rows(s: Svg, x, y0, pitch, h, items):
    """A column of stages, each with its one-line explanation to the right."""
    for i, (title, ramp, line) in enumerate(items):
        y = y0 + i * pitch
        hatch = ramp == "hatch"
        s.box(x, y, 170, h, title, "gray" if hatch else ramp, hatch=hatch)
        s.note(x + 190, y + h / 2, line)
    return y0 + (len(items) - 1) * pitch + h


def base(theme):
    steps = [
        ("Your raw footage", "gray", "You film yourself talking and record the demo"),
        ("Prep", "purple", "Claude can't watch video, so it reads frames + a transcript"),
        ("Plan", "purple", "Cuts pauses and retakes, then plans a visual for each line"),
        ("Gate 1: cut check", "coral", "Checks the cut matches the plan before anything renders"),
        ("Build", "purple", "Graphics, zooms, music and sound effects, each on a word"),
        ("Merge", "purple", "Layers it all, adds captions, sets the volume to a standard"),
        ("Gate 2: QA", "coral", "Measures the file: loudness, flash frames, sound in sync"),
        ("Final reel", "gray", "Nothing is posted until you approve this exact file"),
    ]
    s = Svg(560, theme, "Base pipeline, stage by stage",
            "Eight steps from raw footage to an approved reel, each with a one-line explanation.")
    bottom = 0
    for i, (title, ramp, line) in enumerate(steps):
        y = 20 + i * 62
        s.box(40, y, 170, 44, title, ramp)
        s.note(232, y + 22, line)
        if i:
            s.arrow(125, y - 16, 125, y - 4)
        bottom = y + 44
    s.legend([("purple", "Claude Skills + scripts"), ("coral", "Checks that block a bad edit")], bottom + 28)
    s.save(f"base-pipeline-{theme}.svg")


def tech(theme):
    s = Svg(578, theme, "Tech-Reels pack on the base pipeline",
            "The Tech-Reels pack adds research, a TTS script, two looks and a generator, reuses the base's "
            "word anchors, locked style and two gates, skips the footage steps, and outputs a faceless explainer.")
    s.group(40, 16, 600, 252, "Tech-Reels pack adds")
    rows(s, 60, 58, 50, 40, [
        ("Research", "teal", "Facts from primary sources; unverified claims are cut"),
        ("Script + AI voice", "teal", "A narrated script, timed word by word"),
        ("Two looks", "teal", "Whiteboard drawings, or a GitHub-style dark screen"),
        ("Generator", "teal", "Builds every scene from one content file"),
    ])
    s.arrow(340, 270, 340, 292)
    s.group(40, 296, 600, 202, "Takes from the base pipeline")
    s.box(444, 308, 176, 30, "Footage steps: skipped", "gray", hatch=True, size=12.5, weight=400)
    rows(s, 60, 348, 50, 40, [
        ("Word anchors", "purple", "Every drawing and caption lands on a spoken word"),
        ("Locked style", "purple", "Same look every episode; only the words change"),
        ("Two gates", "purple", "Automatic checks, then your approval before posting"),
    ])
    s.arrow(340, 500, 340, 528)
    s.box(220, 532, 240, 40, "Faceless explainer reel", "gray")
    s.save(f"pack-tech-reels-{theme}.svg")


def claude(theme):
    s = Svg(672, theme, "Claude-update pack on the base pipeline",
            "The Claude-update pack adds fact checking, hook and script rules, eight layouts, a locked style and "
            "explainer scenes borrowed from Tech-Reels, uses the full base pipeline, and outputs a talking-head reel.")
    s.group(40, 16, 600, 302, "Claude-update pack adds")
    rows(s, 60, 58, 50, 40, [
        ("Fact check", "coral", 'Every claim from official docs, dated "as of"'),
        ("Hook + script", "coral", "The payoff in the first 3 seconds, then a tight script"),
        ("8 layouts", "coral", "Split screen, floating face, UI zooms, text behind head"),
        ("Locked style", "coral", "One caption style and palette, so every reel matches"),
        ("Explainer scenes", "teal", "Whiteboard or GitHub look, borrowed from Tech-Reels"),
    ])
    s.arrow(340, 320, 340, 342)
    s.group(40, 346, 600, 252, "Uses the full base pipeline")
    rows(s, 60, 388, 50, 40, [
        ("Prep + transcript", "purple", "Cleans the audio and gets a word-timed transcript"),
        ("Cut + gate 1", "purple", "Best take of each line, checked before rendering"),
        ("Face tracking", "purple", "Keeps graphics and captions off your face"),
        ("Master + gate 2", "purple", "Standard volume, then QA measures the final file"),
    ])
    s.arrow(340, 600, 340, 626)
    s.box(200, 630, 280, 40, "Talking-head update reel", "gray")
    s.save(f"pack-claude-updates-{theme}.svg")


if __name__ == "__main__":
    for th in THEME:
        base(th); tech(th); claude(th)
    print("wrote", sorted(p.name for p in OUT.glob("*.svg")))
