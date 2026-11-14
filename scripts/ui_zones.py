"""ui-zones: catch text and graphics that sit under the app's own UI.

On a 9:16 reel every app paints over the edges: a status/search bar on top,
the username, caption and audio line at the bottom, and on Instagram, YouTube
and TikTok a like/comment/share rail down the right. Anything placed there is
on screen in the file and hidden on the phone.

Each overlay is measured by its own visible pixels, placed exactly as
composite places it: a plate by its alpha channel (a full-frame transparent
plate with one title near the bottom counts as that title, not the frame),
captions by rendering them with their libass style onto a blank canvas.
Plates without alpha are footage, not graphics, and are skipped.

The same measurements also catch a caption landing on a plate, a hook with
no text on screen in time, and (readability.py, given a spec) captions too
small, too long or too faint to read on a phone.

    ui_zones.py project/edl.json --plates project/plates.json \
        --captions output/captioned.srt --caption-style "FontName=...,MarginV=82" \
        --platforms instagram,youtube,tiktok [--spec config/qa_spec.reel.json]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from captions import _filter_path
from composite import plate_geometry
from edl import Edl, load_edl
from media import probe
from readability import check_captions

DEFAULT_ZONES_PATH = Path(__file__).parent.parent / "config" / "ui_zones.json"
DEFAULT_PLATFORMS = ("instagram", "youtube", "tiktok")
GRID_WIDTH = 108          # 10 px cells on a 1080-wide frame
RATE = 4                  # samples per second
LIT_DELTA = 40            # a cell this far from the blank canvas holds part of the item
FULL_FRAME = 0.85         # an item lighting more of the frame than this is a background card
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
SEVERITY = {"warn": 1, "fail": 2}

Cells = set[tuple[int, int]]


def load_zones(platforms=DEFAULT_PLATFORMS, path: str | Path = DEFAULT_ZONES_PATH) -> list[dict]:
    spec = json.loads(Path(path).read_text())
    zones = []
    for platform in platforms:
        if platform not in spec:
            raise ValueError(f"no UI zones for {platform!r} in {path}")
        for side, levels in spec[platform].items():
            for severity, rect in levels.items():
                zones.append({"platform": platform, "side": side, "severity": severity, "rect": rect})
    return zones


def grid_size(width: int, height: int) -> tuple[int, int]:
    return GRID_WIDTH, round(GRID_WIDTH * height / width)


def lit_cells(frame: bytes, gw: int, gh: int, base: int | None = None) -> Cells:
    """Cells that differ from the blank canvas: base, or else the commonest value in the frame."""
    if base is None:
        base = Counter(frame).most_common(1)[0][0]
    return {(i % gw, i // gw) for i, v in enumerate(frame[:gw * gh]) if abs(v - base) > LIT_DELTA}


def rect_cells(rect: list[float], gw: int, gh: int) -> tuple[int, int, int, int]:
    x0, y0, x1, y1 = rect
    return round(x0 * gw), round(y0 * gh), round(x1 * gw), round(y1 * gh)


def zone_hits(cells: Cells, zones: list[dict], gw: int, gh: int, min_cells: int) -> dict:
    """Worst zone each side of the frame is hit by, with the platforms that put UI there."""
    hits: dict[str, dict] = {}
    for zone in zones:
        x0, y0, x1, y1 = rect_cells(zone["rect"], gw, gh)
        inside = [(x, y) for x, y in cells if x0 <= x < x1 and y0 <= y < y1]
        if len(inside) < min_cells:
            continue
        hit = hits.get(zone["side"])
        if hit is None or SEVERITY[zone["severity"]] > SEVERITY[hit["severity"]]:
            hits[zone["side"]] = hit = {"severity": zone["severity"], "platforms": set(), "cells": set()}
        if hit["severity"] == zone["severity"]:
            hit["platforms"].add(zone["platform"])
            hit["cells"].update(inside)
    return hits


def frames(args: list[str], gw: int, gh: int) -> list[bytes]:
    out = subprocess.run(["ffmpeg", "-v", "error", *args, "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, check=True).stdout
    size = gw * gh
    return [out[i:i + size] for i in range(0, len(out) - size + 1, size)]


def has_alpha(path: str) -> bool:
    video = next(s for s in probe(path)["streams"] if s["codec_type"] == "video")
    fmt = video.get("pix_fmt", "")
    return any(tag in fmt for tag in ("yuva", "rgba", "argb", "bgra", "abgr", "gbrap", "ya"))


def plate_frames(plate: dict, width: int, height: int) -> list[bytes]:
    """The plate's alpha, placed on the output frame the way composite places it."""
    gw, gh = grid_size(width, height)
    seconds = plate["end"] - plate["start"]
    scale, x, y = plate_geometry(plate, width, height)
    loop = ["-loop", "1"] if Path(plate["file"]).suffix.lower() in IMAGE_EXTS else []
    graph = (f"[1:v]fps={RATE},{scale},format=yuva420p,alphaextract[m];"
             f"[0:v][m]overlay=x={x}:y={y}:eof_action=repeat,scale={gw}:{gh}:flags=area,format=gray")
    return frames(["-f", "lavfi", "-i", f"color=c=black:s={width}x{height}:r={RATE}:d={seconds}",
                   *loop, "-t", str(seconds), "-i", plate["file"],
                   "-filter_complex", graph, "-t", str(seconds)], gw, gh)


def caption_frames(srt: str, style: str | None, width: int, height: int, seconds: float) -> list[bytes]:
    """Captions rendered by libass with their burn-in style, on a blank grey canvas."""
    gw, gh = grid_size(width, height)
    vf = f"subtitles='{_filter_path(srt)}'" + (f":force_style='{style}'" if style else "")
    return frames(["-f", "lavfi", "-i", f"color=c=0x808080:s={width}x{height}:r={RATE}:d={seconds}",
                   "-vf", f"{vf},scale={gw}:{gh}:flags=area,format=gray"], gw, gh)


def video_frames(video: str, width: int, height: int) -> list[bytes]:
    """The render itself on the same grid and clock as the overlays, for contrast."""
    gw, gh = grid_size(width, height)
    return frames(["-i", video, "-vf", f"fps={RATE},scale={gw}:{gh}:flags=area,format=gray"], gw, gh)


def layer(item: str, kind: str, start: float, samples: list[bytes], width: int, height: int,
          base: int | None = None) -> dict:
    """An overlay's lit cells at every sample, with the timeline time of the first."""
    gw, gh = grid_size(width, height)
    return {"item": item, "kind": kind, "start": start, "cells": [lit_cells(f, gw, gh, base) for f in samples]}


def sample_times(lay: dict) -> list[float]:
    return [round(lay["start"] + k / RATE, 3) for k in range(len(lay["cells"]))]


def box_px(cells: Cells, width: int, height: int) -> list[int]:
    gw, gh = grid_size(width, height)
    xs, ys = [c[0] for c in cells], [c[1] for c in cells]
    return [round(min(xs) * width / gw), round(min(ys) * height / gh),
            round((max(xs) + 1) * width / gw), round((max(ys) + 1) * height / gh)]


def merge(a: list[int], b: list[int]) -> list[int]:
    return [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]


def is_full(cells: Cells, width: int, height: int) -> bool:
    gw, gh = grid_size(width, height)
    return len(cells) > FULL_FRAME * gw * gh


def spans(lay: dict, zones: list[dict], width: int, height: int, min_cells: int) -> tuple[list[dict], list[float]]:
    """Merge per-sample zone hits into time spans per side; also return times skipped as full-frame cards."""
    gw, gh = grid_size(width, height)
    open_spans: dict[str, dict] = {}
    done, full = [], []
    for t, cells in zip(sample_times(lay), lay["cells"]):
        hits = {}
        if is_full(cells, width, height):
            full.append(t)
        else:
            hits = zone_hits(cells, zones, gw, gh, min_cells)
        for side in list(open_spans):
            if side not in hits or hits[side]["severity"] != open_spans[side]["severity"]:
                done.append(open_spans.pop(side))
        for side, hit in hits.items():
            box = box_px(hit["cells"], width, height)
            span = open_spans.setdefault(side, {"item": lay["item"], "kind": lay["kind"], "side": side,
                                                "severity": hit["severity"], "start": t,
                                                "platforms": set(), "box_px": box})
            span["end"] = round(t + 1 / RATE, 3)
            span["platforms"] |= hit["platforms"]
            span["box_px"] = merge(span["box_px"], box)
    done += open_spans.values()
    for span in done:
        span["platforms"] = sorted(span["platforms"])
    return sorted(done, key=lambda s: (s["start"], s["side"])), full


def collisions(captions: dict, plates: list[dict], width: int, height: int, min_cells: int) -> list[dict]:
    """Spans where a caption's pixels land on a plate's: one of the two is unreadable."""
    by_tick = dict(enumerate(captions["cells"]))
    found = []
    for plate in plates:
        span = None
        for t, cells in zip(sample_times(plate), plate["cells"]):
            # Captions over a background card are a design choice, not a collision.
            overlap = set() if is_full(cells, width, height) else cells & by_tick.get(round(t * RATE), set())
            if len(overlap) < min_cells:
                span = None
                continue
            box = box_px(overlap, width, height)
            if span is None:
                span = {"plate": plate["item"], "captions": captions["item"], "start": t, "box_px": box}
                found.append(span)
            span["end"] = round(t + 1 / RATE, 3)
            span["box_px"] = merge(span["box_px"], box)
    return sorted(found, key=lambda c: c["start"])


def first_text_at(layers: list[dict]) -> float | None:
    """When the first overlay (title, type or caption) is on screen."""
    times = [t for lay in layers for t, cells in zip(sample_times(lay), lay["cells"]) if cells]
    return min(times) if times else None


def check_layers(edl: Edl, plates: list[dict] | None = None, captions: str | None = None,
                 caption_style: str | None = None, platforms=DEFAULT_PLATFORMS,
                 zones_path: str | Path = DEFAULT_ZONES_PATH, min_cells: int = 4,
                 video: str | None = None, caption_spec: dict | None = None) -> dict:
    """UI zones, caption/plate collisions and hook timing; caption readability too, given a caption_spec."""
    zones = load_zones(platforms, zones_path)
    width, height = edl.width, edl.height
    skipped, notes = [], []
    placed, warnings = edl.place(plates or [])
    notes += warnings
    plate_layers = []
    for plate in placed:
        if not has_alpha(plate["file"]):
            skipped.append({"item": plate["file"], "reason": "no alpha channel: footage, not a graphic"})
            continue
        # An alpha mask: 0 is empty, so an opaque full-frame card still reads as lit.
        plate_layers.append(layer(plate["file"], "plate", plate["start"], plate_frames(plate, width, height),
                                  width, height, base=0))
    caption_layer = None
    if captions:
        caption_layer = layer(captions, "captions", 0.0,
                              caption_frames(captions, caption_style, width, height, edl.total_duration),
                              width, height)
    layers = plate_layers + ([caption_layer] if caption_layer else [])
    hits = []
    for lay in layers:
        found, full = spans(lay, zones, width, height, min_cells)
        hits += found
        if full:
            notes.append(f"{lay['item']}: fills the frame at {full[0]}-{full[-1]}s (a background card), "
                         "so its edges weren't checked; look at it on a contact sheet")
    report = {
        "platforms": list(platforms),
        "checked": [lay["item"] for lay in layers],
        "skipped": skipped,
        "hits": sorted(hits, key=lambda h: (h["start"], h["item"])),
        "clear": not any(h["severity"] == "fail" for h in hits),
        "collisions": collisions(caption_layer, plate_layers, width, height, min_cells) if caption_layer else [],
        "first_text_at": first_text_at(layers),
        "notes": notes,
    }
    if caption_layer and caption_spec is not None:
        background = video_frames(video, width, height) if video else None
        report["captions"] = check_captions(captions, caption_style, height, grid_size(width, height),
                                            caption_spec, caption_layer["cells"], RATE, background)
    return report


def load_plates(paths: list[str]) -> list[dict]:
    plates = []
    for path in paths:
        plates += json.loads(Path(path).read_text())["plates"]
    return plates


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("edl")
    parser.add_argument("--plates", action="append", default=[], help="plates.json (repeatable)")
    parser.add_argument("--captions", help="the .srt that gets burned in")
    parser.add_argument("--caption-style", help="the same libass force_style the burn-in uses")
    parser.add_argument("--platforms", default=",".join(DEFAULT_PLATFORMS))
    parser.add_argument("--min-cells", type=int, default=4, help="10 px cells an item may graze before it counts")
    parser.add_argument("--spec", help="a qa_spec with caption_* limits, to check readability too")
    parser.add_argument("--video", help="a render with the captions burned in, for the contrast check")
    args = parser.parse_args()
    spec = json.loads(Path(args.spec).read_text()) if args.spec else None
    report = check_layers(load_edl(args.edl), load_plates(args.plates), args.captions, args.caption_style,
                          args.platforms.split(","), min_cells=args.min_cells, video=args.video, caption_spec=spec)
    json.dump(report, sys.stdout, indent=2)
    ok = report["clear"] and not report["collisions"] and report.get("captions", {}).get("readable", True)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
