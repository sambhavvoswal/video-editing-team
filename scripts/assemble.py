"""a-cut: render an EDL's clips into one timeline with frame-accurate cuts."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from edl import load_edl
from media import duration, has_audio, run
from verify import require

VIDEO_CODEC = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p"]
AUDIO_CODEC = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
# Segments carry PCM, and AAC is encoded once over the joined cut. A per-segment
# AAC encode adds 1024 samples of encoder priming (21.3 ms at 48 kHz), and the
# concat demuxer makes room for them by starting the video at 0.0213 s. That's
# 21 ms off the frame grid every anchor is placed on.
SEGMENT_AUDIO = ["-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2"]


def conform_filter(width: int, height: int, fps: int) -> str:
    return (f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}")


def render_segment(clip, edl, out: Path) -> None:
    # Re-encoding (not -c copy) so cuts land on the exact frame, not the nearest keyframe.
    args = ["-ss", str(clip.start), "-t", str(clip.duration), "-i", clip.source]
    if has_audio(clip.source):
        audio_map = "0:a:0"
    else:
        args += ["-f", "lavfi", "-t", str(clip.duration), "-i", "anullsrc=r=48000:cl=stereo"]
        audio_map = "1:a:0"
    # -t alone sometimes lets one extra frame through (the boundary frame's pts is
    # k/fps in floating point), which shifts every later cut a frame late while the
    # EDL's timeline does not move: moves and plates then flash at those cuts.
    # The video gets exactly the clip's frame count; the audio keeps -t.
    frames = max(1, round(clip.duration * edl.fps))
    run([*args, "-map", "0:v:0", "-map", audio_map, "-vf", conform_filter(edl.width, edl.height, edl.fps),
         *VIDEO_CODEC, *SEGMENT_AUDIO, "-frames:v", str(frames), "-t", str(clip.duration), str(out)])


def assemble(edl_path: str, output_path: str, margin: float = 0.05) -> None:
    edl = load_edl(edl_path)
    require(edl, margin)
    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp)
        segments = []
        for i, clip in enumerate(edl.clips):
            segment = workdir / f"segment_{i:03d}.mkv"
            render_segment(clip, edl, segment)
            segments.append(f"file '{segment.resolve()}'")
        concat = workdir / "concat.txt"
        concat.write_text("\n".join(segments))
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0",
             "-i", str(concat), "-c:v", "copy", *AUDIO_CODEC, "-movflags", "+faststart", output_path],
            check=True,
        )
    # Close the loop: the gate above trusts ffprobe's view of the sources, so
    # confirm the thing on disk is the length the EDL promised downstream.
    rendered, planned = duration(output_path), edl.total_duration
    if abs(rendered - planned) > len(edl.clips) / edl.fps + 0.1:
        raise ValueError(
            f"{output_path} is {rendered:.2f}s but the EDL plans {planned:.2f}s; "
            "every offset taken from this cut would be wrong"
        )


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("usage: assemble.py <edl.json> <output.mp4>", file=sys.stderr)
        raise SystemExit(1)
    assemble(sys.argv[1], sys.argv[2])
