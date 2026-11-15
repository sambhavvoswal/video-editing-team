"""reframe: cut a 16:9 (or any wide) segment to 9:16, following the speaker's face.

    python scripts/reframe.py footage/talk.mp4 project/face.json output/clip01.mp4 \
        --start 252.4 --end 291.0 [--size 1080x1920]

The crop is as tall as the source and 9:16 wide. It only moves when the face drifts
out of a dead zone (DEAD_ZONE of the crop width around the current centre), then
eases to the new spot over EASE seconds. A crop that chases every head bob reads
as a handheld camera. Where no face is tracked it holds its last position.

face.json must come from face_track.py on the same source file (its times are
source times). Times in, times out: the clip starts at --start.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from media import probe, run

DEAD_ZONE = 0.18  # share of the crop width the face may wander before the crop follows
EASE = 0.6        # seconds to glide to a new centre


def crop_keys(face: dict, start: float, end: float, src_w: int, crop_w: int) -> list[tuple[float, float]]:
    """(clip time, crop left x) keyframes: hold, then glide, only when the face leaves the dead zone."""
    half, lo, hi = crop_w / 2, 0.0, float(src_w - crop_w)
    samples = [s for s in face["samples"] if start <= s["t"] <= end]
    centre = next((s["box"][0] + s["box"][2] / 2 for s in samples if s["box"]), src_w / 2)
    keys = [(0.0, min(max(centre - half, lo), hi))]
    for s in samples:
        if s["box"] is None:
            continue
        fx = s["box"][0] + s["box"][2] / 2
        t = s["t"] - start
        if abs(fx - centre) > DEAD_ZONE * crop_w and t >= keys[-1][0] + EASE:
            keys.append((round(t, 3), keys[-1][1]))                          # hold until now
            centre = fx
            keys.append((round(t + EASE, 3), min(max(centre - half, lo), hi)))  # then glide
    return keys


def x_expression(keys: list[tuple[float, float]]) -> str:
    """Piecewise-linear crop x(t) for ffmpeg's crop filter, which evaluates x per frame."""
    if len(keys) == 1:
        return f"{keys[0][1]:.1f}"
    expr = f"{keys[-1][1]:.1f}"
    for (t0, x0), (t1, x1) in reversed(list(zip(keys, keys[1:]))):
        seg = f"{x0:.1f}" if x0 == x1 else f"{x0:.1f}+({x1 - x0:.1f})*(t-{t0})/{t1 - t0:.3f}"
        expr = f"if(lt(t\\,{t1})\\,{seg}\\,{expr})"
    return expr


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video")
    parser.add_argument("face", help="face.json from face_track.py on this same file")
    parser.add_argument("output")
    parser.add_argument("--start", type=float, required=True)
    parser.add_argument("--end", type=float, required=True)
    parser.add_argument("--size", default="1080x1920")
    args = parser.parse_args()
    video = next(s for s in probe(args.video)["streams"] if s["codec_type"] == "video")
    src_w, src_h = video["width"], video["height"]
    crop_w = min(src_w, round(src_h * 9 / 16 / 2) * 2)
    keys = crop_keys(json.loads(Path(args.face).read_text()), args.start, args.end, src_w, crop_w)
    out_w, out_h = args.size.split("x")
    run(["-ss", f"{args.start}", "-to", f"{args.end}", "-i", args.video,
         "-vf", f"crop={crop_w}:{src_h}:{x_expression(keys)}:0,scale={out_w}:{out_h}:flags=lanczos,setsar=1",
         "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", args.output])
    print(json.dumps({"output": args.output, "crop_width": crop_w, "moves": (len(keys) - 1) // 2, "keys": keys}, indent=1))


if __name__ == "__main__":
    main()
