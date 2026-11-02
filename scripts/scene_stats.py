"""Frame-level analysis: pacing stats for style-learner, flash and freeze checks for qa."""
from __future__ import annotations

import json
import re
import statistics
import sys

from media import duration, filter_log, probe

PTS_RE = re.compile(r"pts_time:\s*([\d.]+)")
YAVG_RE = re.compile(r"lavfi\.signalstats\.YAVG=([\d.]+)")
FREEZE_RE = re.compile(r"lavfi\.freezedetect\.freeze_(start|end):\s*([\d.]+)")


def scene_times(path: str, threshold: float = 0.3) -> list[float]:
    """Robust shot changes for pacing stats. Misses one-frame shots; use frame_cuts for those."""
    log = filter_log(["-i", path, "-an", "-vf", f"select='gt(scene,{threshold})',showinfo"])
    return [float(t) for t in PTS_RE.findall(log)]


def frame_cuts(path: str, threshold: float = 20.0) -> list[float]:
    """Every frame whose mean luma jumps from the previous frame by more than threshold (0-255).

    Unlike ffmpeg's scene score, this doesn't suppress back-to-back changes,
    so a single stray frame shows up as two cuts one frame apart.
    """
    log = filter_log(["-i", path, "-an", "-vf",
                      "format=gray,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG"])
    cuts, t = [], None
    for line in log.splitlines():
        if (pts := PTS_RE.search(line)) is not None:
            t = float(pts.group(1))
        elif (yavg := YAVG_RE.search(line)) is not None and t is not None and float(yavg.group(1)) > threshold:
            cuts.append(t)
    return cuts


def freeze_spans(path: str, noise_db: float = -55.0, min_seconds: float = 0.4) -> list[tuple[float, float]]:
    """Spans where the picture stops while the file keeps playing.

    This is how a clip that outran its source looks once rendered: the last
    frame is held and the audio carries on. A freeze that reaches the end of
    the file never logs freeze_end, so it is closed off at the duration.
    """
    log = filter_log(["-i", path, "-an", "-vf", f"freezedetect=n={noise_db}dB:d={min_seconds}"])
    spans, start = [], None
    for key, value in FREEZE_RE.findall(log):
        if key == "start":
            start = float(value)
        elif start is not None:
            spans.append((start, float(value)))
            start = None
    if start is not None:
        spans.append((start, duration(path)))
    return [(round(a, 3), round(b, 3)) for a, b in spans]


def av_drift(path: str) -> float:
    """How much longer the audio runs than the picture, in seconds.

    Positive drift is sound over a dead image - the complaint that reads as
    "the frame stopped but the audio kept going".
    """
    streams = {s["codec_type"]: s for s in probe(path)["streams"]}
    if "video" not in streams or "audio" not in streams:
        return 0.0
    lengths = {kind: float(s["duration"]) for kind, s in streams.items() if "duration" in s}
    if len(lengths) < 2:
        return 0.0
    return round(lengths["audio"] - lengths["video"], 3)


def shot_stats(cut_times: list[float], total: float) -> dict:
    bounds = [0.0, *sorted(cut_times), total]
    shots = [b - a for a, b in zip(bounds, bounds[1:]) if b - a > 0]
    return {
        "cuts": len(cut_times),
        "shots": len(shots),
        "avg_shot_s": round(statistics.mean(shots), 2),
        "median_shot_s": round(statistics.median(shots), 2),
        "min_shot_s": round(min(shots), 2),
        "cuts_per_min": round(len(cut_times) / total * 60, 1) if total else 0.0,
    }


def find_flash_frames(cut_times: list[float], fps: float, max_frames: int = 2) -> list[float]:
    """Cuts that come back-to-back within max_frames: a shot too short to be intentional."""
    limit = max_frames / fps + 1e-6
    times = sorted(cut_times)
    return [round(a, 3) for a, b in zip(times, times[1:]) if b - a <= limit]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: scene_stats.py <video> [threshold]", file=sys.stderr)
        raise SystemExit(1)
    path = sys.argv[1]
    threshold = float(sys.argv[2]) if len(sys.argv) > 2 else 0.3
    times = scene_times(path, threshold)
    json.dump({"cut_times": times, **shot_stats(times, duration(path))}, sys.stdout, indent=2)
