"""caption-editor: build captions on the cut's timeline and burn them in."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from edl import Edl, load_edl
from media import run


def _srt_timestamp(seconds: float) -> str:
    millis = round(seconds * 1000)
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def segments_to_srt(segments: list[dict]) -> str:
    return "\n".join(
        f"{i}\n{_srt_timestamp(s['start'])} --> {_srt_timestamp(s['end'])}\n{s['text']}\n"
        for i, s in enumerate(segments, start=1)
    )


def segment_cues(transcript: dict, edl: Edl) -> list[dict]:
    cues = []
    for f in transcript["files"]:
        cues += edl.retime(f["segments"], f["source"])
    return sorted(cues, key=lambda c: c["start"])


SENTENCE_END = (".", "?", "!", "…")


def word_cues(transcript: dict, edl: Edl, max_words: int = 3, max_gap: float = 0.35) -> list[dict]:
    """Short punchy cues of a few words, broken early at pauses, cut points or sentence ends."""
    words = []
    for f in transcript["files"]:
        words += edl.retime(f["words"], f["source"], min_len=0.0)
    words.sort(key=lambda w: w["start"])
    cues: list[dict] = []
    for w in words:
        cue = cues[-1] if cues else None
        # Timing alone runs a cue across a full stop ("do things. But"), when a fast talker leaves no pause.
        if cue and not cue["closed"] and cue["count"] < max_words and w["start"] - cue["end"] <= max_gap:
            cue["text"] += " " + w["word"]
            cue["end"] = w["end"]
            cue["count"] += 1
        else:
            cue = {"start": w["start"], "end": w["end"], "text": w["word"], "count": 1}
            cues.append(cue)
        cue["closed"] = w["word"].strip().endswith(SENTENCE_END)
    return [{k: v for k, v in c.items() if k not in ("count", "closed")} for c in cues]


def _filter_path(path: str) -> str:
    return path.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def burn_in(video_path: str, srt_path: str, output_path: str, style: str | None = None) -> None:
    vf = f"subtitles='{_filter_path(srt_path)}'"
    if style:
        vf += f":force_style='{style}'"
    run(["-i", video_path, "-vf", vf, "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
         "-c:a", "copy", output_path])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript")
    parser.add_argument("edl")
    parser.add_argument("video")
    parser.add_argument("output")
    parser.add_argument("--words", type=int, default=0, help="word-by-word captions, N words per cue")
    parser.add_argument("--style", help="libass force_style, e.g. 'FontName=Inter,FontSize=20,Outline=2'")
    args = parser.parse_args()

    transcript = json.loads(Path(args.transcript).read_text())
    edl = load_edl(args.edl)
    cues = word_cues(transcript, edl, args.words) if args.words else segment_cues(transcript, edl)
    srt_path = Path(args.output).with_suffix(".srt")
    srt_path.write_text(segments_to_srt(cues))
    burn_in(args.video, str(srt_path), args.output, args.style)


if __name__ == "__main__":
    main()
