"""Thin wrappers around ffmpeg/ffprobe shared by the pipeline scripts."""
from __future__ import annotations

import json
import subprocess


def probe(path: str) -> dict:
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", path],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def duration(path: str) -> float:
    return float(probe(path)["format"]["duration"])


def has_audio(path: str) -> bool:
    return any(s["codec_type"] == "audio" for s in probe(path)["streams"])


def video_stream(path: str) -> dict:
    return next(s for s in probe(path)["streams"] if s["codec_type"] == "video")


def fps(path: str) -> float:
    num, den = video_stream(path)["r_frame_rate"].split("/")
    return float(num) / float(den)


def is_vfr(stream: dict, tolerance: float = 0.01) -> bool:
    """Variable frame rate: the nominal rate and the measured average disagree.

    Phone and screen recordings are often VFR. Cut at a timestamp on one and the
    frame you get drifts from the frame you asked for, so every word-anchored
    graphic lands a little off. Conform to a constant rate before cutting.
    """
    def rate(text: str) -> float:
        num, _, den = text.partition("/")
        return float(num) / float(den or 1) if float(den or 1) else 0.0
    r, avg = rate(stream.get("r_frame_rate", "0/1")), rate(stream.get("avg_frame_rate", "0/1"))
    return bool(r and avg) and abs(r - avg) / r > tolerance


def filter_log(args: list[str]) -> str:
    """Run an analysis-only ffmpeg pass and return its stderr, where filters log results."""
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", *args, "-f", "null", "-"],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-2000:])
    return result.stderr


def run(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], check=True)
