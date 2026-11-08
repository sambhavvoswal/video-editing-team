"""sound-designer: put each sound effect on its word and render one SFX stem.

sfx.json:
  {"cues": [{"file": "sfx/whoosh.wav", "role": "plate-in",
             "anchor": {"source": "footage/a.mp4", "time": 14.82, "word": "nightmare"},
             "lead": 0.15, "gain_db": -6},
            {"file": "sfx/riser.wav", "role": "hook", "start": 0.0, "gain_db": -10, "duration": 1.2}]}

Cues are anchored exactly like plates and moves - usually to the *same* words,
taken from the storyboard - so a whoosh lands with its plate and a hit with its
punch-in without this lane ever waiting for theirs. `lead` starts the sound
early so its peak, not its start, meets the word. `duration` trims a long sample.

    python scripts/sfx.py project/edl.json project/sfx.json project/sfx.wav
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from edl import load_edl
from media import run

MIN_SPACING = 0.12  # two hits closer than this smear into one


def crowding(cues: list[dict]) -> list[str]:
    ordered = sorted(cues, key=lambda c: c["start"])
    return [f"{b['file']} at {b['start']}s is {b['start'] - a['start']:.2f}s after {a['file']}; they'll smear"
            for a, b in zip(ordered, ordered[1:]) if b["start"] - a["start"] < MIN_SPACING]


def build_filter(cues: list[dict], total: float) -> str:
    chains = []
    for i, cue in enumerate(cues):
        trim = f"atrim=0:{cue['duration']}," if cue.get("duration") else ""
        delay = round(cue["start"] * 1000)
        chains.append(f"[{i}:a]{trim}aformat=sample_rates=48000:channel_layouts=stereo,"
                      f"volume={cue.get('gain_db', 0)}dB,adelay={delay}:all=1[s{i}]")
    mixed = "".join(f"[s{i}]" for i in range(len(cues)))
    chains.append(f"{mixed}amix=inputs={len(cues)}:normalize=0:duration=longest,apad,atrim=0:{total:.3f}[out]")
    return ";".join(chains)


def render(cues: list[dict], total: float, output: str) -> None:
    if not cues:
        run(["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{total:.3f}", output])
        return
    inputs = []
    for cue in cues:
        inputs += ["-i", cue["file"]]
    run([*inputs, "-filter_complex", build_filter(cues, total), "-map", "[out]",
         "-ar", "48000", "-ac", "2", "-t", f"{total:.3f}", output])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("edl")
    parser.add_argument("sfx")
    parser.add_argument("output", help="SFX stem, .wav")
    args = parser.parse_args()

    edl = load_edl(args.edl)
    cues, warnings = edl.place(json.loads(Path(args.sfx).read_text())["cues"])
    warnings += crowding(cues)
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    render(cues, edl.total_duration, args.output)
    print(json.dumps({"placed": cues, "warnings": warnings}, indent=2))


if __name__ == "__main__":
    main()
