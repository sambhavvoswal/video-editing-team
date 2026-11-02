"""The editor's own gate: check an EDL against its sources before rendering.

ffmpeg does not complain when a clip runs past the end of its source. It gives
back whatever footage exists - a short segment, or the last frame held while
the audio carries on. Either way the render stops matching the EDL, and every
offset computed from `Edl.timeline()` after that clip (plates, captions) is
silently wrong.

Nothing downstream can tell this happened: the only evidence is the length of a
file nobody re-reads. So ask the sources first.
"""
from __future__ import annotations

import json
import sys

from edl import Edl, load_edl
from media import probe


def source_info(path: str) -> dict | None:
    """Length and stream make-up of a source, or None if it can't be read."""
    try:
        info = probe(path)
    except Exception:
        return None
    return {
        "duration": float(info["format"]["duration"]),
        "has_video": any(s["codec_type"] == "video" for s in info["streams"]),
    }


def check_edl(edl: Edl, margin: float = 0.05) -> list[str]:
    """Problems that would make the render differ from the EDL. Empty means go."""
    problems: list[str] = []
    sources: dict[str, dict | None] = {}
    for i, clip in enumerate(edl.clips):
        info = sources.setdefault(clip.source, source_info(clip.source))
        if info is None:
            problems.append(f"clip {i}: cannot read source {clip.source}")
            continue
        if clip.end > info["duration"] - margin:
            problems.append(
                f"clip {i} {clip.source}: wants footage to {clip.end:.2f}s but the source "
                f"ends at {info['duration']:.2f}s - the render will fall short of the EDL"
            )
        if clip.duration < 1.0 / edl.fps:
            problems.append(
                f"clip {i} {clip.source}: {clip.duration:.3f}s is shorter than one frame "
                f"at {edl.fps} fps"
            )
        if not info["has_video"]:
            problems.append(f"clip {i} {clip.source}: no video stream")
    return problems


def require(edl: Edl, margin: float = 0.05) -> None:
    """Raise before a frame is encoded, rather than ship a quiet mismatch."""
    if problems := check_edl(edl, margin):
        raise ValueError("EDL does not fit its sources:\n  " + "\n  ".join(problems))


def report(edl: Edl, margin: float = 0.05) -> dict:
    infos = {c.source: source_info(c.source) for c in edl.clips}
    problems = check_edl(edl, margin)
    return {
        "clips": len(edl.clips),
        "edl_duration_seconds": round(edl.total_duration, 3),
        "source_duration_seconds": {
            path: round(info["duration"], 3) for path, info in infos.items() if info
        },
        "problems": problems,
        "passed": not problems,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: verify.py <edl.json> [margin_seconds]", file=sys.stderr)
        raise SystemExit(1)
    margin = float(sys.argv[2]) if len(sys.argv) > 2 else 0.05
    result = report(load_edl(sys.argv[1]), margin)
    json.dump(result, sys.stdout, indent=2)
    print()
    raise SystemExit(0 if result["passed"] else 1)
