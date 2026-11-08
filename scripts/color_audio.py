"""color-audio: a restrained color pass plus loudness normalization.

With --audio project/mix.wav the picture's own track is swapped for the mix
(voice + music + SFX from mix.py) and that is what gets mastered. Both share
the cut's timeline, so this is where picture and sound meet again.
"""
from __future__ import annotations

import argparse

from media import duration, run

# Deliberately mild: heavy automatic grades drift (e.g. too green) and are hard to spot until render.
COLOR_FILTER = "eq=contrast=1.05:saturation=1.08"
# EBU R128 target for online delivery.
LOUDNESS_FILTER = "loudnorm=I=-16:TP=-1.5:LRA=11"


def preview(input_path: str, out_png: str, at: list[float] | None = None) -> None:
    """Before | after stills side by side, so the grade gets approved before a full render."""
    at = at or [duration(input_path) * f for f in (0.2, 0.5, 0.8)]
    inputs, rows = [], []
    for i, t in enumerate(at):
        inputs += ["-ss", str(t), "-i", input_path]
        rows.append(f"[{i}:v]scale=640:-2,split[a{i}][b{i}];[b{i}]{COLOR_FILTER}[g{i}];[a{i}][g{i}]hstack[r{i}]")
    stack = "".join(f"[r{i}]" for i in range(len(at)))
    graph = ";".join(rows) + (f";{stack}vstack=inputs={len(at)}[out]" if len(at) > 1 else ";[r0]copy[out]")
    run([*inputs, "-filter_complex", graph, "-map", "[out]", "-frames:v", "1", out_png])


def grade(input_path: str, output_path: str, audio_path: str | None = None) -> None:
    inputs, audio_map = ["-i", input_path], "0:a?"
    if audio_path:
        inputs += ["-i", audio_path]
        audio_map = "1:a"
    run([*inputs, "-map", "0:v", "-map", audio_map, "-vf", COLOR_FILTER, "-af", LOUDNESS_FILTER,
         "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", output_path])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("output", help="final .mp4, or a .png when --preview is set")
    parser.add_argument("--preview", action="store_true", help="write before/after stills instead of rendering")
    parser.add_argument("--audio", help="mixed track from mix.py to master in place of the picture's own")
    args = parser.parse_args()
    if args.preview:
        preview(args.input, args.output)
    else:
        grade(args.input, args.output, args.audio)
