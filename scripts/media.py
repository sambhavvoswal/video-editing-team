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
