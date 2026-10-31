"""qa-reviewer: check a final render against config/qa_spec.json."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

DEFAULT_SPEC_PATH = Path(__file__).parent.parent / "config" / "qa_spec.json"


def probe(path: str) -> dict:
    result = subprocess.run(
        [
            "ffprobe", "-v", "quiet", "-print_format", "json",
            "-show_format", "-show_streams", path,
        ],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def measure_loudness(path: str) -> float:
    result = subprocess.run(
        [
            "ffmpeg", "-i", path, "-af", "loudnorm=print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True,
    )
    # loudnorm writes its json block to stderr, after a line of just "{"
    start = result.stderr.rfind("{")
    end = result.stderr.rfind("}") + 1
    stats = json.loads(result.stderr[start:end])
    return float(stats["input_i"])


def check(path: str, spec: dict) -> dict:
    info = probe(path)
    video_stream = next(s for s in info["streams"] if s["codec_type"] == "video")
    duration = float(info["format"]["duration"])
    width, height = video_stream["width"], video_stream["height"]
    loudness = measure_loudness(path)

    checks = {
        "duration_ok": spec["min_duration_seconds"] <= duration <= spec["max_duration_seconds"],
        "resolution_ok": width == spec["required_width"] and height == spec["required_height"],
        "loudness_ok": spec["min_integrated_loudness_lufs"] <= loudness <= spec["max_integrated_loudness_lufs"],
    }
    return {
        "file": path,
        "duration_seconds": duration,
        "resolution": f"{width}x{height}",
        "integrated_loudness_lufs": loudness,
        "checks": checks,
        "passed": all(checks.values()),
    }


def main(path: str, spec_path: str = str(DEFAULT_SPEC_PATH)) -> None:
    spec = json.loads(Path(spec_path).read_text())
    report = check(path, spec)
    json.dump(report, sys.stdout, indent=2)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: qa.py <final.mp4> [qa_spec.json]", file=sys.stderr)
        raise SystemExit(1)
    main(*sys.argv[1:3])
