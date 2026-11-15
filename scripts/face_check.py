"""face_check: fail any frame where a graphic or caption covers the speaker's face.

    python scripts/face_check.py output/overlay.mov project/face.json [--camera project/camera.json]

overlay.mov is the edit's overlays alone, rendered with alpha (the captionated
builder writes hf/overlay.html for this; any plate or caption layer works the same
way). face.json comes from face_track.py on the footage under the overlays. When the
picture was zoomed under the overlays (punch-ins, pushes), camera.json gives the
scale about its origin at each time, so the face box is moved the same way.

A frame fails when more than MAX_COVER of the face box is under overlay pixels
(alpha > ALPHA_ON). Exit 1 with the failing spans. The check only measures what it
is given: a face the tracker missed (profile, hand over mouth) is listed as unchecked
time, never as a pass.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from face_track import face_at
from media import probe

ALPHA_ON = 32        # 0-255: anything less is a soft shadow edge, not a graphic
MAX_COVER = 0.02     # share of the face box that may sit under overlay pixels
SAMPLE_W = 270       # alpha is read at 1/4 size (1080 -> 270): plenty to see a card


def scale_at(camera: dict | None, t: float) -> float:
    if not camera:
        return 1.0
    return min(camera["samples"], key=lambda s: abs(s[0] - t))[1]


def zoomed_box(box: list[float], camera: dict | None, t: float) -> list[float]:
    """Move a source-pixel face box the way the camera scaled the picture at t."""
    if not camera:
        return box
    s, (ox, oy) = scale_at(camera, t), camera["origin"]
    x, y, w, h = box
    return [ox + (x - ox) * s, oy + (y - oy) * s, w * s, h * s]


def covered_fraction(alpha: bytes, width: int, height: int, box: list[float], factor: float) -> float:
    """Share of `box` (full-size pixels) where the downscaled alpha plane is on."""
    x0, y0 = max(0, int(box[0] * factor)), max(0, int(box[1] * factor))
    x1, y1 = min(width, int((box[0] + box[2]) * factor) + 1), min(height, int((box[1] + box[3]) * factor) + 1)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    on = sum(1 for y in range(y0, y1) for v in alpha[y * width + x0: y * width + x1] if v > ALPHA_ON)
    return on / ((x1 - x0) * (y1 - y0))


def spans(times: list[float], step: float) -> list[list[float]]:
    """Merge sample times into [start, end] runs."""
    out: list[list[float]] = []
    for t in times:
        if out and t - out[-1][1] <= step * 1.5:
            out[-1][1] = t
        else:
            out.append([t, t])
    return [[round(a, 2), round(b + step, 2)] for a, b in out]


def check(overlay: str, face: dict, camera: dict | None = None) -> dict:
    video = next(s for s in probe(overlay)["streams"] if s["codec_type"] == "video")
    full_w, full_h = video["width"], video["height"]
    num, den = video["r_frame_rate"].split("/")
    rate = float(num) / float(den)
    factor = SAMPLE_W / full_w
    w, h = SAMPLE_W, round(full_h * factor)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", overlay, "-vf", f"scale={w}:{h}:flags=area,format=rgba,alphaextract",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    frame_bytes = w * h
    covered, unchecked, worst = [], [], 0.0
    for n in range(len(raw) // frame_bytes):
        t = n / rate
        box = face_at(face, t)
        if box is None:
            unchecked.append(t)
            continue
        frac = covered_fraction(raw[n * frame_bytes:(n + 1) * frame_bytes], w, h, zoomed_box(box, camera, t), factor)
        worst = max(worst, frac)
        if frac > MAX_COVER:
            covered.append(t)
    return {"overlay": overlay, "frames": len(raw) // frame_bytes, "worst_cover": round(worst, 3),
            "face_covered": spans(covered, 1 / rate), "unchecked_no_face": spans(unchecked, 1 / rate),
            "clear": not covered}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("overlay", help="overlays alone, with alpha (.mov/.webm)")
    parser.add_argument("face", help="face.json from face_track.py")
    parser.add_argument("--camera", help="camera.json: picture scale over time, if it was zoomed under the overlays")
    args = parser.parse_args()
    face = json.loads(Path(args.face).read_text())
    camera = json.loads(Path(args.camera).read_text()) if args.camera else None
    report = check(args.overlay, face, camera)
    print(json.dumps(report, indent=2))
    if not report["clear"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
