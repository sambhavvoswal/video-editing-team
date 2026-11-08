"""audio mix: voice + music stem + SFX stem into the one track color-audio masters.

    python scripts/mix.py output/a_cut.mp4 project/mix.wav --music project/music.wav --sfx project/sfx.wav

The voice comes from the A-cut, so the mix can run while composite and
captions are still rendering the picture - all three share the cut's
timeline, and color-audio swaps this track in for the picture's own.

Loudness is left to color-audio (one loudnorm, in one place). This step only
sums and catches peaks, then measures how far the voice sits above the music
while someone is talking. Below MIN_VOICE_OVER_MUSIC_DB it exits non-zero:
music fighting the voice is a fault, not a taste call.
"""
from __future__ import annotations

import argparse
import json
import sys

from audio import envelope, mean_db
from media import run

MIN_VOICE_OVER_MUSIC_DB = 12.0
SPEECH_DB = -35.0  # same threshold silence detection uses to tell speech from room tone


def mix(voice: str, output: str, music: str | None = None, sfx: str | None = None) -> None:
    stems = [s for s in (music, sfx) if s]
    inputs = ["-i", voice]
    for stem in stems:
        inputs += ["-i", stem]
    sources = "".join(f"[{i}:a]" for i in range(len(stems) + 1))
    graph = (f"{sources}amix=inputs={len(stems) + 1}:normalize=0:duration=first,"
             "alimiter=limit=0.89:level=disabled[out]")
    run([*inputs, "-filter_complex", graph, "-map", "[out]", "-ar", "48000", "-ac", "2", output])


def voice_over_music(voice_env: list[float], music_env: list[float]) -> float | None:
    """Mean voice level minus mean music level, over the moments someone is speaking."""
    frames = [i for i, db in enumerate(voice_env[: len(music_env)]) if db > SPEECH_DB]
    if not frames:
        return None
    return round(mean_db([voice_env[i] for i in frames]) - mean_db([music_env[i] for i in frames]), 1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("voice", help="the A-cut (its audio is the voice)")
    parser.add_argument("output", help="mixed track, .wav")
    parser.add_argument("--music")
    parser.add_argument("--sfx")
    parser.add_argument("--min-gap", type=float, default=MIN_VOICE_OVER_MUSIC_DB)
    args = parser.parse_args()

    mix(args.voice, args.output, args.music, args.sfx)
    report = {"output": args.output, "stems": [s for s in (args.music, args.sfx) if s]}
    if args.music:
        gap = voice_over_music(envelope(args.voice), envelope(args.music))
        report.update({"voice_over_music_db": gap, "voice_over_music_ok": gap is None or gap >= args.min_gap})
    json.dump(report, sys.stdout, indent=2)
    print()
    raise SystemExit(0 if report.get("voice_over_music_ok", True) else 1)


if __name__ == "__main__":
    main()
