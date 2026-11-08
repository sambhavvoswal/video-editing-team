"""composite: lay motion plates over the A-cut. Composites only; never edits the cut.

plates.json:
  {"plates": [{"file": "plates/01.mov", "layout": "pip", "position": "top-right",
               "anchor": {"source": "footage/a.mp4", "time": 12.34, "word": "nightmare"},
               "lead": 0.1, "duration": 3.5}]}

A plate is anchored to the source time of the word it illustrates, so when the
cut changes, re-running composite moves every graphic with its word. Plates
can use explicit timeline "start"/"end" instead of an anchor.

--motion project/motion.json applies motion-designer's camera moves to the cut
first, so plates sit steady on top of a punch-in rather than zooming with it.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from edl import Edl, load_edl
from media import run
from motion import motion_filter

PIP_SCALE = 0.38
MARGIN = 48
POSITIONS = {
    "top-left": (f"{MARGIN}", f"{MARGIN}"),
    "top-right": (f"W-w-{MARGIN}", f"{MARGIN}"),
    "bottom-left": (f"{MARGIN}", f"H-h-{MARGIN}"),
    "bottom-right": (f"W-w-{MARGIN}", f"H-h-{MARGIN}"),
    "center": ("(W-w)/2", "(H-h)/2"),
}
SPLITS = {
    "split-left": ("W/2", "H", "(W/2-w)/2", "(H-h)/2"),
    "split-right": ("W/2", "H", "W/2+(W/2-w)/2", "(H-h)/2"),
    "split-top": ("W", "H/2", "(W-w)/2", "(H/2-h)/2"),
    "split-bottom": ("W", "H/2", "(W-w)/2", "H/2+(H/2-h)/2"),
}


def resolve_timing(plates: list[dict], edl: Edl) -> tuple[list[dict], list[str]]:
    return edl.place(plates)


def plate_geometry(plate: dict, width: int, height: int) -> tuple[str, str, str]:
    """Return (scale filter, overlay x, overlay y) for a plate's layout."""
    layout = plate.get("layout", "pip")
    if layout == "full":
        return f"scale={width}:{height}:force_original_aspect_ratio=decrease", "(W-w)/2", "(H-h)/2"
    if layout in SPLITS:
        sw, sh, x, y = SPLITS[layout]
        sw = sw.replace("W", str(width)).replace("H", str(height))
        sh = sh.replace("W", str(width)).replace("H", str(height))
        return f"scale={sw}:{sh}:force_original_aspect_ratio=decrease", x, y
    if layout == "pip":
        x, y = POSITIONS[plate.get("position", "top-right")]
        return f"scale={round(width * PIP_SCALE)}:-2", x, y
    raise ValueError(f"unknown layout {layout!r}")


def build_filter(plates: list[dict], width: int, height: int, moves: list[dict] | None = None) -> tuple[str, str]:
    chains, base = [], "0:v"
    if moves:
        chains.append(f"[0:v]{motion_filter(moves, width, height)}[mv]")
        base = "mv"
    for i, plate in enumerate(plates, start=1):
        scale, x, y = plate_geometry(plate, width, height)
        chains.append(f"[{i}:v]setpts=PTS-STARTPTS+{plate['start']}/TB,{scale},format=yuva420p[p{i}]")
        # The window, not the plate's own length, decides what's on screen: a plate's
        # stream ends at its last frame, which can fall a frame short of an off-grid
        # end, so hold that frame (repeat) rather than flash the picture underneath
        # (pass). Half-open so a plate starting where another ends takes that frame.
        chains.append(f"[{base}][p{i}]overlay=x={x}:y={y}:eof_action=repeat:"
                      f"enable='gte(t,{plate['start']})*lt(t,{plate['end']})'[v{i}]")
        base = f"v{i}"
    return ";".join(chains), f"[{base}]"


def composite(cut: str, edl: Edl, plates: list[dict], output: str, moves: list[dict] | None = None) -> None:
    if not plates and not moves:
        run(["-i", cut, "-c", "copy", output])
        return
    graph, out_label = build_filter(plates, edl.width, edl.height, moves)
    inputs = ["-i", cut]
    for plate in plates:
        inputs += ["-i", plate["file"]]
    run([*inputs, "-filter_complex", graph, "-map", out_label, "-map", "0:a?",
         "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "copy", output])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cut")
    parser.add_argument("edl")
    parser.add_argument("plates")
    parser.add_argument("output")
    parser.add_argument("--motion", help="motion.json from motion-designer")
    args = parser.parse_args()

    edl = load_edl(args.edl)
    plates, warnings = resolve_timing(json.loads(Path(args.plates).read_text())["plates"], edl)
    moves = []
    if args.motion:
        moves, move_warnings = edl.place(json.loads(Path(args.motion).read_text())["moves"])
        warnings += move_warnings
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    composite(args.cut, edl, plates, args.output, moves)
    print(json.dumps({"placed": plates, "moves": moves, "warnings": warnings}, indent=2))


if __name__ == "__main__":
    main()
