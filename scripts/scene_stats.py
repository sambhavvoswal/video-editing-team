"""Scene-change detection: pacing stats for style-learner, flash-frame checks for qa."""
from __future__ import annotations

import json
import re
import statistics
import sys

from media import duration, filter_log

PTS_RE = re.compile(r"pts_time:\s*([\d.]+)")
YAVG_RE = re.compile(r"lavfi\.signalstats\.YAVG=([\d.]+)")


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
