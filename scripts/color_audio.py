"""color-audio: a basic color pass plus loudness normalization."""
from __future__ import annotations

import subprocess
import sys

# Mild contrast/saturation lift; tune per project.
COLOR_FILTER = "eq=contrast=1.05:saturation=1.1"
# EBU R128 target for online delivery.
LOUDNESS_FILTER = "loudnorm=I=-16:TP=-1.5:LRA=11"


def grade(input_path: str, output_path: str) -> None:
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", input_path,
            "-vf", COLOR_FILTER,
            "-af", LOUDNESS_FILTER,
            output_path,
        ],
        check=True,
    )


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("usage: color_audio.py <input.mp4> <output.mp4>", file=sys.stderr)
        raise SystemExit(1)
    grade(sys.argv[1], sys.argv[2])
