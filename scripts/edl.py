"""EDL (edit decision list) model shared by every stage of the pipeline."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path


@dataclass
class Clip:
    source: str
    start: float
    end: float
    note: str = ""

    def __post_init__(self) -> None:
        if self.end <= self.start:
            raise ValueError(f"clip end ({self.end}) must be after start ({self.start}) for {self.source}")

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass
class Edl:
    clips: list[Clip]
    fps: int = 30
    width: int = 1920
    height: int = 1080

    @property
    def total_duration(self) -> float:
        return sum(clip.duration for clip in self.clips)

    def timeline(self):
        """Yield (clip, offset) where offset is the clip's start on the output timeline."""
        offset = 0.0
        for clip in self.clips:
            yield clip, offset
            offset += clip.duration

    def to_timeline(self, source: str, t: float) -> float | None:
        """Map a source timestamp to the output timeline, or None if that moment was cut."""
        for clip, offset in self.timeline():
            if clip.source == source and clip.start <= t <= clip.end:
                return offset + (t - clip.start)
        return None

    def retime(self, items: list[dict], source: str, min_len: float = 0.05) -> list[dict]:
        """Move timed items (segments, words) from source time onto the output timeline.

        Items are clipped to the parts of the source that survived the cut, so a
        caption spanning a removed retake only shows for the kept part.
        """
        out = []
        for clip, offset in self.timeline():
            if clip.source != source:
                continue
            for item in items:
                start, end = max(item["start"], clip.start), min(item["end"], clip.end)
                if end - start >= min_len:
                    out.append({**item, "start": offset + start - clip.start, "end": offset + end - clip.start})
        return sorted(out, key=lambda i: i["start"])

    def padded(self, pre: float = 0.08, post: float = 0.25, source_durations: dict[str, float] | None = None) -> Edl:
        """Add handles around each clip so first words aren't clipped and sentences can breathe.

        Consecutive clips from the same source whose padded ranges touch are merged,
        so padding never plays the same audio twice.
        """
        source_durations = source_durations or {}
        merged: list[Clip] = []
        for clip in self.clips:
            start = max(0.0, clip.start - pre)
            end = clip.end + post
            if clip.source in source_durations:
                end = min(end, source_durations[clip.source])
            prev = merged[-1] if merged else None
            if prev and prev.source == clip.source and prev.start <= start <= prev.end:
                merged[-1] = replace(prev, end=max(prev.end, end))
            else:
                merged.append(replace(clip, start=start, end=end))
        return replace(self, clips=merged)

    def to_dict(self) -> dict:
        return {
            "fps": self.fps,
            "width": self.width,
            "height": self.height,
            "clips": [asdict(c) for c in self.clips],
        }


def load_edl(path: str | Path) -> Edl:
    data = json.loads(Path(path).read_text())
    return Edl(
        clips=[Clip(**c) for c in data["clips"]],
        fps=data.get("fps", 30),
        width=data.get("width", 1920),
        height=data.get("height", 1080),
    )


def save_edl(edl: Edl, path: str | Path) -> None:
    Path(path).write_text(json.dumps(edl.to_dict(), indent=2))
