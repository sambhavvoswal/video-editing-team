"""composite: lay motion plates over the A-cut. Composites only; never edits the cut.

plates.json:
  {"plates": [{"file": "plates/01.mov", "layout": "pip", "position": "top-right",
               "anchor": {"source": "footage/a.mp4", "time": 12.34, "word": "nightmare"},
               "lead": 0.1, "duration": 3.5}]}

A plate is anchored to the source time of the word it illustrates, so when the
cut changes, re-running composite moves every graphic with its word. Plates
can use explicit timeline "start"/"end" instead of an anchor.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from edl import Edl, load_edl
from media import run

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
    resolved, warnings = [], []
    for plate in plates:
        if "anchor" in plate:
            anchor = plate["anchor"]
            t = edl.to_timeline(anchor["source"], anchor["time"])
            if t is None:
                warnings.append(f"{plate['file']}: anchor word {anchor.get('word', anchor['time'])!r} was cut; plate dropped")
                continue
            start = max(0.0, t - plate.get("lead", 0.0))
            end = min(start + plate["duration"], edl.total_duration)
        else:
            start, end = plate["start"], plate["end"]
        resolved.append({**plate, "start": round(start, 3), "end": round(end, 3)})
    return resolved, warnings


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


def build_filter(plates: list[dict], width: int, height: int) -> tuple[str, str]:
    chains, base = [], "0:v"
    for i, plate in enumerate(plates, start=1):
        scale, x, y = plate_geometry(plate, width, height)
        chains.append(f"[{i}:v]setpts=PTS-STARTPTS+{plate['start']}/TB,{scale},format=yuva420p[p{i}]")
        chains.append(f"[{base}][p{i}]overlay=x={x}:y={y}:eof_action=pass:"
                      f"enable='between(t,{plate['start']},{plate['end']})'[v{i}]")
        base = f"v{i}"
    return ";".join(chains), f"[{base}]"


def composite(cut: str, edl: Edl, plates: list[dict], output: str) -> None:
    if not plates:
        run(["-i", cut, "-c", "copy", output])
        return
    graph, out_label = build_filter(plates, edl.width, edl.height)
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
    args = parser.parse_args()

    edl = load_edl(args.edl)
    plates, warnings = resolve_timing(json.loads(Path(args.plates).read_text())["plates"], edl)
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    composite(args.cut, edl, plates, args.output)
    print(json.dumps({"placed": plates, "warnings": warnings}, indent=2))


if __name__ == "__main__":
    main()
