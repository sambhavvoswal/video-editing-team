"""motion-designer: camera moves on the cut itself - punch-ins, pushes, shakes.

motion.json:
  {"moves": [{"type": "punch", "anchor": {"source": "footage/a.mp4", "time": 14.82, "word": "nightmare"},
              "duration": 1.6, "zoom": 1.18, "focus": [0.5, 0.35]},
             {"type": "push", "start": 4.0, "end": 9.0, "zoom": 1.08},
             {"type": "shake", "anchor": {...}, "duration": 0.3, "amplitude": 10}]}

- punch  cut straight in to `zoom` on the word, hold, cut back out
- push   ease in from 1.0 to `zoom` over `ease` seconds (default: the whole move), hold
- shake  decaying wobble of `amplitude` px - an impact, usually on top of a punch

`focus` is the point that stays put while zooming, as fractions of width and
height - put it on the face from take-geometry so a punch closes in on the
speaker, not on the wall. Moves are anchored like plates and only reframe the
picture; they never change timing, so the audio and every other lane stay in sync.

    python scripts/motion.py project/edl.json project/motion.json              # placed moves + warnings
    python scripts/motion.py project/edl.json project/motion.json --preview output/a_cut.mp4 project/motion_preview.png
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from edl import Edl, load_edl
from media import run

DEFAULT_ZOOM = {"punch": 1.15, "push": 1.08, "shake": 1.0}
SHAKE_HZ = 18
SHAKE_AMPLITUDE = 10


def _window(m: dict) -> str:
    return f"gte(t,{m['start']})*lt(t,{m['end']})"


def _check(m: dict) -> None:
    if m["type"] not in DEFAULT_ZOOM:
        raise ValueError(f"unknown move {m['type']!r}; use punch, push or shake")
    if m.get("zoom", DEFAULT_ZOOM[m["type"]]) < 1.0:
        raise ValueError(f"{m['type']} at {m['start']}s: zoom below 1.0 would show the frame edge")


def zoom_expr(moves: list[dict], width: int) -> str:
    terms = []
    for m in moves:
        _check(m)
        extra, win = m.get("zoom", DEFAULT_ZOOM[m["type"]]) - 1, _window(m)
        if m["type"] == "punch":
            terms.append(f"{extra:.4f}*{win}")
        elif m["type"] == "push":
            p = f"min(1,(t-{m['start']})/{m.get('ease', m['end'] - m['start'])})"
            terms.append(f"{extra:.4f}*{p}*{p}*(3-2*{p})*{win}")
        else:
            # A shake needs a margin to move in, or it drags the frame edge into shot.
            margin = extra + 2 * m.get("amplitude", SHAKE_AMPLITUDE) / width
            terms.append(f"{margin:.4f}*{win}")
    return "1" + "".join(f"+{t}" for t in terms)


def offset_expr(moves: list[dict], axis: int) -> str:
    """Crop offset along x (axis 0) or y (axis 1): keep the focus point fixed, then add any shake."""
    size, out = ("iw", "ow") if axis == 0 else ("ih", "oh")
    focus, shake = [], []
    for m in moves:
        win = _window(m)
        if "focus" in m:
            focus.append(f"{m['focus'][axis] - 0.5:.4f}*{win}")
        if m["type"] == "shake":
            wave = "sin" if axis == 0 else "cos"
            decay = f"(1-(t-{m['start']})/{max(m['end'] - m['start'], 0.01)})"
            shake.append(f"{m.get('amplitude', SHAKE_AMPLITUDE)}*{wave}(2*PI*{SHAKE_HZ}*(t-{m['start']}))*{decay}*{win}")
    centre = "0.5" + "".join(f"+{f}" for f in focus)
    return f"clip(({size}-{out})*({centre}){''.join('+' + s for s in shake)},0,{size}-{out})"


def motion_filter(moves: list[dict], width: int, height: int) -> str:
    z = zoom_expr(moves, width)
    return (f"scale=w='trunc(iw*({z})/2)*2':h='trunc(ih*({z})/2)*2':eval=frame,"
            f"crop={width}:{height}:x='{offset_expr(moves, 0)}':y='{offset_expr(moves, 1)}'")


def overlaps(moves: list[dict]) -> list[str]:
    """Punches and pushes that overlap fight over the zoom; a shake on top of either is fine."""
    framing = sorted((m for m in moves if m["type"] != "shake"), key=lambda m: m["start"])
    return [f"{a['type']} at {a['start']}s overlaps {b['type']} at {b['start']}s; zooms add up"
            for a, b in zip(framing, framing[1:]) if b["start"] < a["end"]]


def preview(cut: str, moves: list[dict], edl: Edl, out_png: str) -> None:
    """One still per move, at its middle, so framing gets approved before a full render."""
    times = [round((m["start"] + m["end"]) / 2, 3) for m in moves]
    pick = "+".join(f"between(t,{t},{t + 1 / edl.fps})" for t in times)
    run(["-i", cut, "-vf", f"{motion_filter(moves, edl.width, edl.height)},select='{pick}',"
         f"scale=360:-2,tile={len(times)}x1", "-frames:v", "1", "-fps_mode", "passthrough", out_png])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("edl")
    parser.add_argument("motion")
    parser.add_argument("--preview", nargs=2, metavar=("CUT", "PNG"), help="write a still per move")
    args = parser.parse_args()

    edl = load_edl(args.edl)
    moves, warnings = edl.place(json.loads(Path(args.motion).read_text())["moves"])
    warnings += overlaps(moves)
    for m in moves:
        _check(m)
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    if args.preview and moves:
        preview(args.preview[0], moves, edl, args.preview[1])
    print(json.dumps({"placed": moves, "warnings": warnings}, indent=2))


if __name__ == "__main__":
    main()
