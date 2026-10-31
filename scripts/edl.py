"""EDL (edit decision list) model shared by every stage of the pipeline."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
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

    @property
    def total_duration(self) -> float:
        return sum(clip.duration for clip in self.clips)

    def to_dict(self) -> dict:
        return {"fps": self.fps, "clips": [asdict(c) for c in self.clips]}


def load_edl(path: str | Path) -> Edl:
    data = json.loads(Path(path).read_text())
    clips = [Clip(**c) for c in data["clips"]]
    return Edl(clips=clips, fps=data.get("fps", 30))


def save_edl(edl: Edl, path: str | Path) -> None:
    Path(path).write_text(json.dumps(edl.to_dict(), indent=2))
