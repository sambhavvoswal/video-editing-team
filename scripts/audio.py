"""Loudness envelope of a file's audio, read straight from ffmpeg, plus helpers on it.

Pure Python on purpose: the venv carries no numpy, and at 8 kHz a few minutes of
speech is a couple of million samples - quick enough to sum by hand.
"""
from __future__ import annotations

import math
import subprocess
import sys
from array import array

HOP = 0.01
RATE = 8000
FLOOR_DB = -100.0


def envelope(path: str, hop: float = HOP, rate: int = RATE) -> list[float]:
    """RMS level in dBFS of every hop-long slice of the audio, mono-summed."""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"],
        capture_output=True, check=True,
    ).stdout
    samples = array("h")
    samples.frombytes(raw[: len(raw) // 2 * 2])
    if sys.byteorder == "big":
        samples.byteswap()
    n = max(1, round(hop * rate))
    levels = []
    for i in range(0, len(samples) - n + 1, n):
        power = sum(x * x for x in samples[i:i + n]) / n
        levels.append(10 * math.log10(power / 32768 ** 2) if power > 0 else FLOOR_DB)
    return levels


def mean_db(levels: list[float]) -> float:
    """Average levels as power, so one loud slice counts like it sounds."""
    if not levels:
        return FLOOR_DB
    power = sum(10 ** (db / 10) for db in levels) / len(levels)
    return 10 * math.log10(power) if power > 0 else FLOOR_DB


def span_db(env: list[float], start: float, end: float, hop: float = HOP) -> float:
    """Mean level over [start, end)."""
    return mean_db(env[max(0, int(start / hop)): max(int(start / hop) + 1, int(end / hop))])


def snap_onsets(words: list[dict], env: list[float], hop: float = HOP,
                max_shift: float = 0.4, rise_db: float = 10.0) -> list[dict]:
    """Move each word's start forward to where its sound actually begins.

    Whisper tends to start a word up to ~0.3 s early, inside the silence before
    it. A cut or a beat placed there lands on nothing. A word only moves if the
    level climbs rise_db over the quiet just before it; words in running
    speech, with no quiet to climb from, stay put.
    """
    snapped = []
    for w in words:
        first = int(w["start"] / hop)
        floor = min(env[max(0, first - 20): first + 1] or [FLOOR_DB])
        last = min(int((w["start"] + max_shift) / hop), int((w["end"] - 0.02) / hop), len(env) - 1)
        start = w["start"]
        for i in range(first, last + 1):
            if env[i] >= floor + rise_db:
                start = max(w["start"], round(i * hop, 3))
                break
        snapped.append({**w, "start": start})
    return snapped
