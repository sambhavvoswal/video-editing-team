"""watch: let Claude "see" a video as contact sheets of frames sampled at a fixed rate.

Claude can't play video, so every visual decision (style, cut audit, face
position, final review) is made from these sheets plus the transcript.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from media import duration, run

GRID_COLS = "ABCD"
GRID_ROWS = 4


def sheet_filter(fps: float, cols: int, rows: int, width: int, grid: bool) -> str:
    parts = [f"fps={fps}"]
    if grid:
        parts.append(f"drawgrid=w=iw/{len(GRID_COLS)}:h=ih/{GRID_ROWS}:t=3:c=red@0.8")
    parts += [f"scale={width}:-2", f"tile={cols}x{rows}:padding=4:margin=4"]
    return ",".join(parts)


def cell_time(sheet: int, cell: int, fps: float, cols: int, rows: int) -> float:
    """Timestamp of a cell; sheet is 1-based, cell is 0-based, read left-to-right, top-to-bottom."""
    return ((sheet - 1) * cols * rows + cell) / fps


def contact_sheets(video: str, out_dir: str, fps: float = 1.0, cols: int = 5, rows: int = 4,
                   width: int = 384, grid: bool = False) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    run(["-i", video, "-vf", sheet_filter(fps, cols, rows, width, grid), "-fps_mode", "vfr",
         str(out / "sheet_%03d.png")])
    frames = math.floor(duration(video) * fps)
    index = {
        "video": video,
        "fps": fps,
        "cols": cols,
        "rows": rows,
        "grid": f"{len(GRID_COLS)}x{GRID_ROWS} cells, columns {GRID_COLS[0]}-{GRID_COLS[-1]} left to right, rows 1-{GRID_ROWS} top to bottom" if grid else None,
        "sheets": sorted(p.name for p in out.glob("sheet_*.png")),
        "frames": frames,
        "cell_time": "t = ((sheet - 1) * cols * rows + cell) / fps, cells counted from 0 left-to-right, top-to-bottom",
    }
    (out / "index.json").write_text(json.dumps(index, indent=2))
    return index


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video")
    parser.add_argument("out_dir")
    parser.add_argument("--fps", type=float, default=1.0)
    parser.add_argument("--cols", type=int, default=5)
    parser.add_argument("--rows", type=int, default=4)
    parser.add_argument("--width", type=int, default=384)
    parser.add_argument("--grid", action="store_true", help="overlay a 4x4 grid for face/object positions")
    args = parser.parse_args()
    print(json.dumps(contact_sheets(args.video, args.out_dir, args.fps, args.cols, args.rows, args.width, args.grid), indent=2))
