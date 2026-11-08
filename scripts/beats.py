"""audio expert: find a music track's beat grid, and where to start it so the edit hits the beats.

    python scripts/beats.py music/track.mp3 > project/beats.json
    python scripts/beats.py music/track.mp3 --align project/edl.json project/reading.json > project/beats.json

The cut is never bent to the music. Instead, --align slides the track's start
until the most emphasis words (and the hook) land on a beat, and reports that
offset as `suggested_start` for music.py. Everything stays anchored to words,
so the music lane runs alongside motion and SFX without waiting on them.

Tempo is the autocorrelation peak of the onset envelope, weighted towards
120 BPM so a steady track isn't read at half or double time.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from bisect import bisect_left
from pathlib import Path

from audio import HOP, envelope
from edl import load_edl
from media import duration

ON_BEAT = 0.06   # a hit within 60 ms of a beat reads as on the beat


def onset_strength(env: list[float], floor_db: float = -60.0) -> list[float]:
    levels = [max(db, floor_db) for db in env]
    return [0.0] + [max(0.0, b - a) for a, b in zip(levels, levels[1:])]


def tempo(onsets: list[float], hop: float = HOP, lo: float = 70, hi: float = 180) -> float:
    def score(lag: int) -> float:
        n = len(onsets) - lag
        if n <= 0:
            return 0.0
        bpm = 60 / (lag * hop)
        prior = math.exp(-0.5 * (math.log2(bpm / 120) / 0.9) ** 2)
        return prior * sum(onsets[i] * onsets[i + lag] for i in range(n)) / n

    lags = range(max(1, round(60 / hi / hop)), round(60 / lo / hop) + 1)
    scores = {lag: score(lag) for lag in lags}
    best = max(scores, key=scores.get)
    # Parabolic interpolation between neighbouring lags for sub-hop accuracy.
    a, b, c = scores.get(best - 1, 0.0), scores[best], scores.get(best + 1, 0.0)
    shift = 0.5 * (a - c) / (a - 2 * b + c) if a - 2 * b + c else 0.0
    return round(60 / ((best + shift) * hop), 2)


def beat_times(onsets: list[float], bpm: float, hop: float = HOP) -> list[float]:
    """Steady grid at bpm, phased to sit on the strongest onsets."""
    period = 60 / bpm / hop

    def hits(phase: int) -> float:
        total, k = 0.0, 0
        while (i := round(phase + k * period)) < len(onsets):
            total += max(onsets[max(0, i - 1): i + 2])
            k += 1
        return total

    phase = max(range(max(1, int(period))), key=hits)
    count = int((len(onsets) - 1 - phase) / period) + 1
    return [round((phase + k * period) * hop, 3) for k in range(count)]


def best_start(beats: list[float], hits: list[float], search: float, step: float = 0.01) -> tuple[float, int]:
    """Track offset in [0, search) that puts the most hit times on a beat: (start, hits on beat)."""
    def on_beat(start: float) -> tuple[int, float]:
        """(hits within ON_BEAT of a beat, minus their total miss) - more hits first, then tighter."""
        count, miss = 0, 0.0
        for h in hits:
            i = bisect_left(beats, h + start)
            gap = min((abs(h + start - b) for b in beats[max(0, i - 1): i + 1]), default=ON_BEAT + 1)
            if gap <= ON_BEAT:
                count, miss = count + 1, miss + gap
        return count, -miss

    candidates = [round(i * step, 3) for i in range(int(search / step))]
    start = max(candidates, key=lambda s: (*on_beat(s), -s))
    return start, on_beat(start)[0]


def hit_times(edl_path: str, reading_path: str) -> list[float]:
    """Timeline times of the hook and every emphasis word that survived the cut."""
    edl = load_edl(edl_path)
    anchors = []
    for f in json.loads(Path(reading_path).read_text())["files"]:
        if f.get("hook"):
            anchors.append(f["hook"])
        anchors += f.get("emphasis", [])
    placed, _ = edl.place([{"anchor": a} for a in anchors])
    return sorted(p["start"] for p in placed)


def beat_grid(path: str) -> dict:
    onsets = onset_strength(envelope(path))
    bpm = tempo(onsets)
    return {"source": path, "duration": round(duration(path), 3), "bpm": bpm, "beats": beat_times(onsets, bpm)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("track")
    parser.add_argument("--align", nargs=2, metavar=("EDL", "READING"), help="pick a start that lands hits on beats")
    parser.add_argument("--search", type=float, default=16.0, help="seconds of track to try as a start")
    args = parser.parse_args()

    grid = beat_grid(args.track)
    if args.align:
        hits = hit_times(*args.align)
        start, on = best_start(grid["beats"], hits, min(args.search, grid["duration"]))
        grid.update({"suggested_start": start, "hits": len(hits), "hits_on_beat": on})
    json.dump(grid, sys.stdout, indent=2)


if __name__ == "__main__":
    main()
