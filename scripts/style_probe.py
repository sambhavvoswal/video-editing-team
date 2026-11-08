"""style_probe: measure a creator's editing style as numbers, so styles can be compared and mixed.

style-learner reads contact sheets to describe a look in words. That prose
can't be averaged, diffed or blended. This produces the measured half of a
style profile: pacing, grade, loudness and motion as plain scalars, per clip
and aggregated per creator.

Usage:
    style_probe.py <video>                      one clip  -> JSON
    style_probe.py <dir> --creator <name>         a folder  -> aggregated profile
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
from pathlib import Path

from media import duration, filter_log, probe, video_stream
from scene_stats import scene_times, shot_stats

SIGNAL_KEYS = ("YAVG", "SATAVG", "HUEAVG", "YMIN", "YMAX")
SIGNAL_RE = {k: re.compile(rf"lavfi\.signalstats\.{k}=(-?[\d.]+)") for k in SIGNAL_KEYS}
EBUR_RE = {
    "lufs_integrated": re.compile(r"I:\s*(-?[\d.]+)\s*LUFS"),
    "loudness_range_lu": re.compile(r"LRA:\s*(-?[\d.]+)\s*LU"),
    "true_peak_dbfs": re.compile(r"Peak:\s*(-?[\d.]+)\s*dBFS"),
}
YAVG_RE = SIGNAL_RE["YAVG"]

# Analysis is sampled, not exhaustive: style lives in aggregate, and a full-rate
# signalstats pass on every clip of every creator would dominate runtime.
GRADE_FPS = 4.0
MOTION_FPS = 8.0
ANALYSIS_WIDTH = 240


def _spread(values: list[float]) -> dict:
    """Mean plus the percentiles that matter for judging consistency of a look."""
    ordered = sorted(values)
    return {
        "mean": round(statistics.mean(ordered), 2),
        "sd": round(statistics.pstdev(ordered), 2) if len(ordered) > 1 else 0.0,
        "p10": round(ordered[int(0.10 * (len(ordered) - 1))], 2),
        "p50": round(statistics.median(ordered), 2),
        "p90": round(ordered[int(0.90 * (len(ordered) - 1))], 2),
    }


CROP_RE = re.compile(r"crop=(\d+):(\d+):(\d+):(\d+)")


def dominant_crop(log: str) -> str | None:
    """The crop cropdetect reported most often, or None when nothing was detected."""
    found = CROP_RE.findall(log)
    if not found:
        return None
    w, h, x, y = max(set(found), key=found.count)
    return f"{w}:{h}:{x}:{y}"


def active_area(path: str) -> str | None:
    """Picture area inside any letterbox/pillarbox bars, as a crop=W:H:X:Y argument.

    Bars are composition, not grade. Measured with them, a letterboxed reel reads
    as dark and high-contrast (black bands pull YAVG down and pin YMIN at 0), and
    a clone built from those numbers crushes its blacks.
    """
    return dominant_crop(filter_log(["-i", path, "-an", "-vf",
                                     f"fps={GRADE_FPS},cropdetect=limit=24:round=2:reset=1"]))


def grade_stats(path: str) -> dict:
    """Luma, saturation and hue over time, inside the active picture area.

    YAVG/SATAVG are 0-255 and 0-~180 in ffmpeg's scale, not nits or percent.
    Treat them as relative between creators, never as absolute targets.
    """
    crop = active_area(path)
    crop_filter = f"crop={crop}," if crop else ""
    log = filter_log(["-i", path, "-an", "-vf",
                      f"fps={GRADE_FPS},{crop_filter}scale={ANALYSIS_WIDTH}:-2,signalstats,metadata=print"])
    series = {k: [float(v) for v in rx.findall(log)] for k, rx in SIGNAL_RE.items()}
    if not series["YAVG"]:
        return {}
    contrast = [hi - lo for hi, lo in zip(series["YMAX"], series["YMIN"])]
    return {
        "active_area": crop,
        "luma": _spread(series["YAVG"]),
        "saturation": _spread(series["SATAVG"]),
        "hue": _spread(series["HUEAVG"]),
        "contrast_range": _spread(contrast),
    }


def motion_energy(path: str) -> dict:
    """Mean inter-frame luma difference: low is tripod/static, high is handheld or fast cutting.

    This counts cuts as motion too, so read it alongside cuts_per_min rather
    than as camera movement on its own.
    """
    log = filter_log(["-i", path, "-an", "-vf",
                      f"fps={MOTION_FPS},scale={ANALYSIS_WIDTH}:-2,format=gray,"
                      "tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG"])
    values = [float(v) for v in YAVG_RE.findall(log)]
    return _spread(values) if values else {}


def loudness(path: str) -> dict:
    """Integrated LUFS, loudness range and true peak from one ebur128 pass."""
    if not any(s["codec_type"] == "audio" for s in probe(path)["streams"]):
        return {}
    log = filter_log(["-i", path, "-vn", "-af", "ebur128=peak=true"])
    out = {}
    for name, rx in EBUR_RE.items():
        if (found := rx.findall(log)):
            out[name] = float(found[-1])
    return out


def profile_clip(path: str, threshold: float = 0.3) -> dict:
    total = duration(path)
    cuts = scene_times(path, threshold)
    stream = video_stream(path)
    num, den = stream["r_frame_rate"].split("/")
    shots = shot_stats(cuts, total)
    lengths = [b - a for a, b in zip([0.0, *cuts], [*cuts, total]) if b - a > 0]
    return {
        "file": Path(path).name,
        "duration_s": round(total, 2),
        "width": stream["width"],
        "height": stream["height"],
        "fps": round(float(num) / float(den), 3),
        "pacing": {
            **shots,
            # How fast the first cut lands - the measurable half of "hook speed".
            "first_cut_s": round(cuts[0], 2) if cuts else None,
            "shot_len": _spread(lengths),
        },
        "grade": grade_stats(path),
        "motion": motion_energy(path),
        "loudness": loudness(path),
        "cut_times": [round(t, 3) for t in cuts],
    }


def _collect(clips: list[dict], *path: str) -> list[float]:
    """Pull one nested numeric field out of every clip that has it."""
    out = []
    for clip in clips:
        node = clip
        for key in path:
            node = node.get(key) if isinstance(node, dict) else None
            if node is None:
                break
        if isinstance(node, (int, float)):
            out.append(float(node))
    return out


AGGREGATE_FIELDS = {
    "duration_s": ("duration_s",),
    "cuts_per_min": ("pacing", "cuts_per_min"),
    "avg_shot_s": ("pacing", "avg_shot_s"),
    "median_shot_s": ("pacing", "median_shot_s"),
    "min_shot_s": ("pacing", "min_shot_s"),
    "first_cut_s": ("pacing", "first_cut_s"),
    "luma_mean": ("grade", "luma", "mean"),
    "saturation_mean": ("grade", "saturation", "mean"),
    "hue_mean": ("grade", "hue", "mean"),
    "contrast_range_mean": ("grade", "contrast_range", "mean"),
    "motion_mean": ("motion", "mean"),
    "lufs_integrated": ("loudness", "lufs_integrated"),
    "loudness_range_lu": ("loudness", "loudness_range_lu"),
}


# Editors don't have one tempo, they have a few they switch between. Averaging a
# 4 cuts/min hold with a 240 cuts/min montage yields ~120, a tempo the creator
# never once used. Profiles are therefore grouped into modes and mixed mode for
# mode. Bands are fixed rather than clustered so the same label means the same
# thing across every creator, which is what makes two profiles comparable.
PACING_MODES = (
    ("contemplative", 0.0, 15.0),
    ("narrative", 15.0, 60.0),
    ("montage", 60.0, 150.0),
    ("strobe", 150.0, float("inf")),
)


def mode_of(cuts_per_min: float) -> str:
    return next(name for name, lo, hi in PACING_MODES if lo <= cuts_per_min < hi)


def profile_creator(name: str, clips: list[dict]) -> dict:
    """Aggregate per-clip measurements into one mixable fingerprint.

    Every entry is mean/sd/p10/p50/p90 so a later mix can weight by the
    creator's own consistency: a tight sd is a signature, a wide one is noise.
    """
    summary = {}
    for field, keys in AGGREGATE_FIELDS.items():
        if (values := _collect(clips, *keys)):
            summary[field] = _spread(values)
    all_shots = [length for clip in clips for length in _shot_lengths(clip)]

    total_runtime = sum(c.get("duration_s") or 0.0 for c in clips)
    modes = {}
    for label, _, _ in PACING_MODES:
        members = [c for c in clips if mode_of(c["pacing"]["cuts_per_min"]) == label]
        if not members:
            continue
        runtime = sum(c["duration_s"] for c in members)
        modes[label] = {
            "clips": [c["file"] for c in members],
            "share_of_clips": round(len(members) / len(clips), 3),
            "share_of_runtime": round(runtime / total_runtime, 3) if total_runtime else 0.0,
            "measured": {field: _spread(values)
                         for field, keys in AGGREGATE_FIELDS.items()
                         if (values := _collect(members, *keys))},
        }
    return {
        "creator": name,
        "clips": len(clips),
        "modes": modes,
        "measured": summary,
        "shot_length_pool": _spread(all_shots) if all_shots else {},
        "caveats": _caveats(clips),
        "per_clip": clips,
    }


def _caveats(clips: list[dict]) -> list[str]:
    """Flag measurements that reflect the platform rather than the creator."""
    notes = []
    lufs = _collect(clips, "loudness", "lufs_integrated")
    if len(lufs) > 2 and statistics.pstdev(lufs) < 0.3:
        notes.append(
            f"integrated loudness is identical across clips ({statistics.mean(lufs):.1f} LUFS) - "
            "this is the platform's normalisation, not a style choice. "
            "Use loudness_range_lu and true_peak_dbfs instead."
        )
    shapes = {f"{c['width']}x{c['height']}" for c in clips}
    if len(shapes) > 2:
        notes.append(
            f"{len(shapes)} different frame sizes in the sample ({', '.join(sorted(shapes))}) - "
            "aspect ratio is itself part of this creator's style, do not normalise it away."
        )
    return notes


def _shot_lengths(clip: dict) -> list[float]:
    cuts = clip.get("cut_times") or []
    total = clip.get("duration_s") or 0.0
    return [b - a for a, b in zip([0.0, *cuts], [*cuts, total]) if b - a > 0]


def _videos(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    return sorted(p for p in target.iterdir() if p.suffix.lower() in {".mp4", ".mov", ".mkv", ".webm"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="a video file, or a directory of them")
    parser.add_argument("--creator", help="name for the aggregated profile")
    parser.add_argument("--threshold", type=float, default=0.3, help="scene-change sensitivity")
    parser.add_argument("--out", help="write JSON here instead of stdout")
    args = parser.parse_args()

    paths = _videos(Path(args.target))
    if not paths:
        raise SystemExit(f"no video files in {args.target}")
    clips = [profile_clip(str(p), args.threshold) for p in paths]
    result = (profile_creator(args.creator, clips) if args.creator or len(clips) > 1
              else clips[0])
    text = json.dumps(result, indent=2)
    if args.out:
        Path(args.out).write_text(text)
        print(f"wrote {args.out}")
    else:
        print(text)
