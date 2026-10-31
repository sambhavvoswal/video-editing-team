"""qa-reviewer: check a final render against config/qa_spec.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from media import filter_log, fps, probe
from scene_stats import find_flash_frames, frame_cuts

DEFAULT_SPEC_PATH = Path(__file__).parent.parent / "config" / "qa_spec.json"


def measure_loudness(path: str) -> float:
    log = filter_log(["-i", path, "-vn", "-af", "loudnorm=print_format=json"])
    stats = json.loads(log[log.rfind("{"): log.rfind("}") + 1])
    return float(stats["input_i"])


def check(path: str, spec: dict) -> dict:
    info = probe(path)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    duration = float(info["format"]["duration"])
    width, height = video["width"], video["height"]
    loudness = measure_loudness(path)
    flash_frames = find_flash_frames(frame_cuts(path, spec["cut_diff_threshold"]), fps(path), spec["max_flash_frames"])

    checks = {
        "duration_ok": spec["min_duration_seconds"] <= duration <= spec["max_duration_seconds"],
        "resolution_ok": width == spec["required_width"] and height == spec["required_height"],
        "loudness_ok": spec["min_integrated_loudness_lufs"] <= loudness <= spec["max_integrated_loudness_lufs"],
        "no_flash_frames": not flash_frames,
    }
    return {
        "file": path,
        "duration_seconds": duration,
        "resolution": f"{width}x{height}",
        "integrated_loudness_lufs": loudness,
        "flash_frames_at": flash_frames,
        "checks": checks,
        "passed": all(checks.values()),
    }


def main(path: str, spec_path: str = str(DEFAULT_SPEC_PATH)) -> None:
    spec = json.loads(Path(spec_path).read_text())
    json.dump(check(path, spec), sys.stdout, indent=2)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: qa.py <final.mp4> [qa_spec.json]", file=sys.stderr)
        raise SystemExit(1)
    main(*sys.argv[1:3])
