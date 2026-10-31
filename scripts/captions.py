"""caption-editor: build an .srt from a transcript and burn it into the cut."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _srt_timestamp(seconds: float) -> str:
    millis = round(seconds * 1000)
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def segments_to_srt(segments: list[dict]) -> str:
    blocks = []
    for i, seg in enumerate(segments, start=1):
        blocks.append(
            f"{i}\n{_srt_timestamp(seg['start'])} --> {_srt_timestamp(seg['end'])}\n{seg['text']}\n"
        )
    return "\n".join(blocks)


def burn_in(video_path: str, srt_path: str, output_path: str) -> None:
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", video_path,
            "-vf", f"subtitles={srt_path}",
            "-c:a", "copy", output_path,
        ],
        check=True,
    )


def main(transcript_path: str, video_path: str, output_path: str) -> None:
    transcript = json.loads(Path(transcript_path).read_text())
    segments = [seg for file in transcript["files"] for seg in file["segments"]]
    srt_path = Path(output_path).with_suffix(".srt")
    srt_path.write_text(segments_to_srt(segments))
    burn_in(video_path, str(srt_path), output_path)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("usage: captions.py <transcript.json> <input.mp4> <output.mp4>", file=sys.stderr)
        raise SystemExit(1)
    main(sys.argv[1], sys.argv[2], sys.argv[3])
