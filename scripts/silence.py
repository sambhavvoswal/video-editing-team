"""a-cut: find silences and the speech spans between them."""
from __future__ import annotations

import json
import re
import sys

from media import duration, filter_log

SILENCE_RE = re.compile(r"silence_(start|end):\s*(-?[\d.]+)")


def parse_silencedetect(log: str, total: float) -> list[tuple[float, float]]:
    silences, start = [], None
    for kind, value in SILENCE_RE.findall(log):
        if kind == "start":
            start = max(0.0, float(value))
        elif start is not None:
            silences.append((start, float(value)))
            start = None
    if start is not None:
        silences.append((start, total))
    return silences


def speech_spans(silences: list[tuple[float, float]], total: float, min_len: float = 0.15) -> list[tuple[float, float]]:
    spans, cursor = [], 0.0
    for start, end in silences:
        if start - cursor >= min_len:
            spans.append((round(cursor, 3), round(start, 3)))
        cursor = end
    if total - cursor >= min_len:
        spans.append((round(cursor, 3), round(total, 3)))
    return spans


def detect(path: str, noise_db: float = -35, min_silence: float = 0.4) -> dict:
    total = duration(path)
    log = filter_log(["-i", path, "-vn", "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}"])
    silences = parse_silencedetect(log, total)
    return {"source": path, "duration": total, "silences": silences, "speech": speech_spans(silences, total)}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: silence.py <file> [more files...]", file=sys.stderr)
        raise SystemExit(1)
    json.dump([detect(p) for p in sys.argv[1:]], sys.stdout, indent=2)
