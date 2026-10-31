"""a-cut: split a recording at silences, find retakes, keep the best take of each line.

Each speech span between silences gets its own text (from word timestamps),
consecutive spans that start the same way are treated as takes of one line,
and the latest complete take wins unless it's clearly quieter than another.
The chosen takes become the EDL; the reasons go in a table for review.
"""
from __future__ import annotations

import argparse
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

from edl import Clip, Edl, save_edl
from media import duration, filter_log, fps, video_stream
from silence import detect

WORD_RE = re.compile(r"[\w']+")
MEAN_VOLUME_RE = re.compile(r"mean_volume:\s*(-?[\d.]+) dB")


def tokens(text: str) -> list[str]:
    return WORD_RE.findall(text.lower())


def pieces_from_words(words: list[dict], spans: list[tuple[float, float]]) -> list[dict]:
    pieces = []
    for start, end in spans:
        inside = [w["word"] for w in words if start <= (w["start"] + w["end"]) / 2 <= end]
        if inside:
            pieces.append({"start": start, "end": end, "text": " ".join(inside)})
    return pieces


def same_line(a: str, b: str, threshold: float = 0.6, compare: int = 8) -> bool:
    ta, tb = tokens(a), tokens(b)
    n = min(len(ta), len(tb), compare)
    return n >= 2 and SequenceMatcher(None, ta[:n], tb[:n]).ratio() >= threshold


def group_takes(pieces: list[dict]) -> list[list[dict]]:
    groups: list[list[dict]] = []
    for piece in pieces:
        if groups and same_line(groups[-1][-1]["text"], piece["text"]):
            groups[-1].append(piece)
        else:
            groups.append([piece])
    return groups


def pick_best(group: list[dict], completeness: float = 0.85, quieter_db: float = 3.0) -> tuple[int, str]:
    longest = max(len(tokens(p["text"])) for p in group)
    complete = [i for i, p in enumerate(group) if len(tokens(p["text"])) >= completeness * longest]
    if len(group) == 1:
        return 0, "only take"
    loud = [group[i]["loudness"] for i in complete if group[i].get("loudness") is not None]
    if loud:
        complete = [i for i in complete if group[i].get("loudness") is None or group[i]["loudness"] >= max(loud) - quieter_db]
    chosen = complete[-1]
    dropped = len(group) - len(complete)
    reason = f"latest complete take ({chosen + 1} of {len(group)})"
    if dropped:
        reason += f"; {dropped} take(s) incomplete or >{quieter_db:g} dB quieter"
    return chosen, reason


def mean_volume(path: str, start: float, end: float) -> float | None:
    log = filter_log(["-ss", str(start), "-t", str(end - start), "-i", path, "-vn", "-af", "volumedetect"])
    match = MEAN_VOLUME_RE.search(log)
    return float(match.group(1)) if match else None


def table(groups: list[list[dict]], choices: list[tuple[int, str]]) -> str:
    rows = ["| # | Line (chosen take) | Takes | Chosen | Time | Words/s | Reason |", "|---|---|---|---|---|---|---|"]
    for n, (group, (idx, reason)) in enumerate(zip(groups, choices), start=1):
        take = group[idx]
        pace = len(tokens(take["text"])) / max(take["end"] - take["start"], 1e-6)
        rows.append(f"| {n} | {take['text']} | {len(group)} | {idx + 1} | {take['start']:.2f}-{take['end']:.2f} | {pace:.1f} | {reason} |")
    return "\n".join(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript")
    parser.add_argument("source")
    parser.add_argument("--out-edl", default="project/edl.json")
    parser.add_argument("--out-table", default="project/takes.md")
    parser.add_argument("--noise-db", type=float, default=-35)
    parser.add_argument("--min-silence", type=float, default=0.4)
    parser.add_argument("--loudness", action="store_true", help="measure each take's loudness (one ffmpeg pass per take)")
    parser.add_argument("--size", help="output WxH, e.g. 1080x1920 for reels (default: the source's size)")
    parser.add_argument("--fps", type=int, help="output frame rate (default: the source's)")
    args = parser.parse_args()
    stream = video_stream(args.source)
    width, height = map(int, args.size.split("x")) if args.size else (stream["width"], stream["height"])
    out_fps = args.fps or round(fps(args.source))

    files = json.loads(Path(args.transcript).read_text())["files"]
    words = next(f for f in files if f["source"] == args.source)["words"]
    pieces = pieces_from_words(words, detect(args.source, args.noise_db, args.min_silence)["speech"])
    if args.loudness:
        for piece in pieces:
            piece["loudness"] = mean_volume(args.source, piece["start"], piece["end"])

    groups = group_takes(pieces)
    choices = [pick_best(g) for g in groups]
    clips = [Clip(args.source, g[i]["start"], g[i]["end"], note=reason) for g, (i, reason) in zip(groups, choices)]
    edl = Edl(clips, fps=out_fps, width=width, height=height).padded(source_durations={args.source: duration(args.source)})
    save_edl(edl, args.out_edl)
    Path(args.out_table).write_text(table(groups, choices) + "\n")
    print(table(groups, choices))


if __name__ == "__main__":
    main()
