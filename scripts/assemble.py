"""rough-cut: concatenate an EDL's clips into one timeline with ffmpeg."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from edl import load_edl


def build_concat_file(edl, workdir: Path) -> Path:
    concat_path = workdir / "concat.txt"
    lines = []
    for i, clip in enumerate(edl.clips):
        segment = workdir / f"segment_{i:03d}.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y", "-ss", str(clip.start), "-to", str(clip.end),
                "-i", clip.source, "-c", "copy", str(segment),
            ],
            check=True, capture_output=True,
        )
        lines.append(f"file '{segment.resolve()}'")
    concat_path.write_text("\n".join(lines))
    return concat_path


def assemble(edl_path: str, output_path: str) -> None:
    edl = load_edl(edl_path)
    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp)
        concat_file = build_concat_file(edl, workdir)
        subprocess.run(
            [
                "ffmpeg", "-y", "-f", "concat", "-safe", "0",
                "-i", str(concat_file), "-c", "copy", output_path,
            ],
            check=True,
        )


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("usage: assemble.py <edl.json> <output.mp4>", file=sys.stderr)
        raise SystemExit(1)
    assemble(sys.argv[1], sys.argv[2])
