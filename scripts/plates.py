"""plates: render motion plates with HyperFrames and prove they are usable overlays.

Each plate in plates.json names the HyperFrames project it is built from:

  {"plates": [{"file": "plates/03_inbox.mov", "source": "plates/src/03_inbox",
               "layout": "pip", "position": "top-right",
               "anchor": {"source": "footage/take1.mp4", "time": 14.82, "word": "nightmare"},
               "lead": 0.1, "duration": 3.5}]}

  python scripts/plates.py project/plates.json --stills   # contact sheet for the user's OK
  python scripts/plates.py project/plates.json --fps 30   # render + check every plate

"composition" (default index.html) picks a file inside the project. A plate with no
"source" was made some other way and is only checked. "opaque": true marks a plate
meant to cover the whole picture (a full-screen card), which skips the
transparency check.

HyperFrames clears the html/body background in .mov renders, but any full-frame
element with a fill (a coloured #root, a background div) stays solid. Its snapshots
do keep the page background, so set html/body to `background: transparent` (the
`init` template paints #000) or the --stills sheet can't show what will be see-through.

Why the check: ffmpeg will happily composite a plate whose alpha was dropped. It
covers the speaker for its whole slot and nothing errors (QA later reports it as
frozen picture). Likewise a plate shorter than its slot ends early, and a plate at
the wrong frame rate drifts against the words. Every rendered plate is measured
here, before composite ever sees it. Plates are skipped when the .mov is newer than
everything in its project, so re-running after one change re-renders one plate.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from media import fps as media_fps, probe, run

MIN_CLEAR = 0.05  # at least 5% of the mid frame must be fully transparent
FPS_TOLERANCE = 0.01
DURATION_TOLERANCE = 0.1  # seconds; a plate may run longer than its slot, never shorter


def npx() -> str:
    found = shutil.which("npx")  # npx.cmd on Windows: subprocess won't find it by bare name
    if not found:
        raise SystemExit("npx not found: install Node 22+ (HyperFrames runs through npx)")
    return found


def render_command(plate: dict, fps: float) -> list[str]:
    cmd = [npx(), "--yes", "hyperframes", "render", plate["source"], "--format", "mov",
           "--fps", f"{fps:g}", "--quality", "delivery", "-o", plate["file"]]
    if plate.get("composition"):
        cmd += ["-c", plate["composition"]]
    return cmd


def render(plate: dict, fps: float) -> None:
    """Render one plate, keeping HyperFrames' (very long) progress log out of the console."""
    out = Path(plate["file"])
    out.parent.mkdir(parents=True, exist_ok=True)
    log = out.with_suffix(".render.log")
    with log.open("w", encoding="utf-8", errors="replace") as fh:
        result = subprocess.run(render_command(plate, fps), stdout=fh, stderr=subprocess.STDOUT)
    if result.returncode != 0:
        tail = log.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
        raise SystemExit(f"render failed for {plate['source']} (full log: {log}):\n" + "\n".join(tail))


def lint_errors(plate: dict) -> list[str]:
    """HyperFrames lint errors (it renders anyway). A missing @font-face is the usual one."""
    result = subprocess.run([npx(), "--yes", "hyperframes", "lint", plate["source"], "--json"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        report = json.loads(result.stdout)
    except json.JSONDecodeError:
        return [f"{plate['source']}: lint output unreadable"]
    return [f"{plate['source']}: {f.get('code')}: {f.get('message', '')[:200]}"
            for f in report.get("findings", []) if f.get("severity") == "error"]


def is_stale(plate: dict) -> bool:
    out = Path(plate["file"])
    if not out.exists():
        return True
    built = out.stat().st_mtime
    ignored = {".hyperframes", "node_modules", "renders"}
    return any(f.stat().st_mtime > built for f in Path(plate["source"]).rglob("*")
               if f.is_file() and not ignored.intersection(f.parts))


def clear_fraction(path: str, at: float) -> float:
    """Share of pixels with alpha 0 in the frame at `at` seconds (sampled at 1/10 size)."""
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{at:.3f}", "-i", path, "-frames:v", "1",
         "-vf", "scale=iw/10:ih/10:flags=neighbor,format=rgba,alphaextract",
         "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True, check=True,
    )
    alpha = result.stdout
    return alpha.count(0) / len(alpha) if alpha else 0.0


def check_plate(plate: dict, fps: float | None) -> list[str]:
    """Return what is wrong with a rendered plate; empty when it is safe to composite."""
    path = plate["file"]
    if not Path(path).exists():
        return [f"{path}: missing"]
    stream = next(s for s in probe(path)["streams"] if s["codec_type"] == "video")
    length = float(probe(path)["format"]["duration"])
    problems = []
    if not plate.get("opaque"):
        if "a" not in stream.get("pix_fmt", "").replace("gray", ""):
            problems.append(f"{path}: no alpha channel ({stream.get('pix_fmt')}), it would cover the picture")
        else:
            clear = clear_fraction(path, length / 2)
            if clear < MIN_CLEAR:
                problems.append(f"{path}: only {clear:.0%} transparent mid-plate; something full-frame "
                                f"(a filled #root or background layer) is solid. Remove its fill, or mark "
                                f"the plate \"opaque\": true if covering the picture is intended")
    want = plate.get("duration")
    if want is not None and length + DURATION_TOLERANCE < float(want):
        problems.append(f"{path}: {length:.2f}s long but its slot is {float(want):.2f}s")
    if fps is not None and abs(media_fps(path) - fps) > FPS_TOLERANCE:
        problems.append(f"{path}: {media_fps(path):g} fps, the cut is {fps:g} fps")
    return problems


def tile_filter(n: int, w: int = 270, h: int = 480) -> str:
    """Filtergraph laying n RGBA stills side by side over mid-grey, output label [row]."""
    parts = [f"color=c=0x808080:s={w}x{h}:d=1[g{k}];"
             f"[{k}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,format=rgba[t{k}];"
             f"[g{k}][t{k}]overlay=(W-w)/2:(H-h)/2[o{k}]" for k in range(n)]
    joined = "".join(f"[o{k}]" for k in range(n))
    tail = f"{joined}hstack=inputs={n}[row]" if n > 1 else "[o0]null[row]"
    return ";".join(parts + [tail])


def stills(plates: list[dict], out_dir: Path, frames: int = 3) -> Path:
    """Snapshot each plate's project and tile them, one row per plate, over grey so alpha shows."""
    rows = []
    for i, plate in enumerate(p for p in plates if p.get("source")):
        shots = out_dir / f"{i:02d}"
        shutil.rmtree(shots, ignore_errors=True)
        # One extra frame, then drop t=0: plates animate in, so the first frame is usually empty.
        cmd = [npx(), "--yes", "hyperframes", "snapshot", plate["source"], "--frames", str(frames + 1),
               "--output", str(shots)]
        subprocess.run(cmd, check=True, capture_output=True)
        pngs = sorted(shots.rglob("frame-*.png"))[1:frames + 1]
        if not pngs:
            raise RuntimeError(f"no snapshots for {plate['source']}")
        row = out_dir / f"row_{i:02d}.png"
        run([a for p in pngs for a in ("-i", str(p))] +
            ["-filter_complex", tile_filter(len(pngs)), "-map", "[row]", "-frames:v", "1", str(row)])
        rows.append(row)
    sheet = out_dir / "sheet.png"
    if len(rows) == 1:
        shutil.copy(rows[0], sheet)
    elif rows:
        run([a for r in rows for a in ("-i", str(r))] + ["-filter_complex",
            "".join(f"[{k}:v]" for k in range(len(rows))) + f"vstack=inputs={len(rows)}",
            "-frames:v", "1", str(sheet)])
    return sheet


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("plates", help="project/plates.json")
    parser.add_argument("--fps", type=float, help="the cut's frame rate (default: read from --match)")
    parser.add_argument("--match", help="a video whose frame rate the plates must match, e.g. output/a_cut.mp4")
    parser.add_argument("--stills", action="store_true", help="only write a contact sheet, render nothing")
    parser.add_argument("--sheet-dir", default="project/watch/plates")
    parser.add_argument("--force", action="store_true", help="re-render even if a plate is up to date")
    parser.add_argument("--check-only", action="store_true", help="check existing plates, render nothing")
    args = parser.parse_args()

    plates = json.loads(Path(args.plates).read_text())["plates"]
    if args.stills:
        out = Path(args.sheet_dir)
        out.mkdir(parents=True, exist_ok=True)
        print(stills(plates, out))
        return

    fps = args.fps or (media_fps(args.match) if args.match else None)
    report = []
    for plate in plates:
        rendered, warnings = False, []
        if plate.get("source") and not args.check_only and (args.force or is_stale(plate)):
            if fps is None:
                raise SystemExit("pass --fps or --match so plates render at the cut's frame rate")
            warnings = lint_errors(plate)
            render(plate, fps)
            rendered = True
        report.append({"file": plate["file"], "rendered": rendered,
                       "problems": check_plate(plate, fps), "lint": warnings})
    print(json.dumps(report, indent=2))
    if any(r["problems"] for r in report):
        sys.exit(1)


if __name__ == "__main__":
    main()
