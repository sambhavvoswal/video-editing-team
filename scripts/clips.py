"""clips: candidate short-form segments from a long recording's transcript.

    python scripts/clips.py project/transcript.json --min 20 --max 60 > project/clips.json

Every candidate starts at a sentence start and ends at a sentence end, so no clip
opens or closes mid-thought, and both edges are snapped into the silence around
them (never into the neighbouring word). The script only proposes: the clip-finder
skill has Claude score each one on hook, coherence, emotion, value density and
payoff, because a keyword heuristic can't tell a story from a list of words.

Output: {"candidates": [{"id", "source", "start", "end", "duration", "hook", "text",
"words_per_second", "lead_silence", "tail_silence"}]}, one per sentence start, the
longest run of whole sentences that fits [min, max].
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PRE_ROLL = 0.15   # breath before the first word
POST_ROLL = 0.35  # room after the last word, so the line lands
GUARD = 0.05      # never closer than this to a neighbouring word


def sentences(words: list[dict]) -> list[list[dict]]:
    out, cur = [], []
    for w in words:
        cur.append(w)
        if w["word"].strip().endswith((".", "?", "!")):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def snap(prev_end: float | None, first_start: float, last_end: float, next_start: float | None) -> tuple[float, float]:
    """Pad into the silences on either side, stopping short of the neighbouring words."""
    start = first_start - PRE_ROLL
    if prev_end is not None:
        start = max(start, prev_end + GUARD)
    end = last_end + POST_ROLL
    if next_start is not None:
        end = min(end, next_start - GUARD)
    return round(max(0.0, start), 3), round(end, 3)


def candidates(transcript: dict, min_s: float, max_s: float) -> list[dict]:
    found = []
    for f in transcript["files"]:
        sents = sentences(f["words"])
        for i in range(len(sents)):
            best = None
            for j in range(i, len(sents)):
                prev_end = sents[i - 1][-1]["end"] if i > 0 else None
                next_start = sents[j + 1][0]["start"] if j + 1 < len(sents) else None
                start, end = snap(prev_end, sents[i][0]["start"], sents[j][-1]["end"], next_start)
                if end - start > max_s:
                    break
                if end - start >= min_s:
                    best = (j, start, end, prev_end, next_start)
            if best is None:
                continue
            j, start, end, prev_end, next_start = best
            words = [w for s in sents[i:j + 1] for w in s]
            found.append({
                "id": len(found) + 1, "source": f["source"], "start": start, "end": end,
                "duration": round(end - start, 2),
                "hook": " ".join(w["word"].strip() for w in sents[i]),
                "text": " ".join(w["word"].strip() for w in words),
                "words_per_second": round(len(words) / (end - start), 2),
                "lead_silence": round(sents[i][0]["start"] - prev_end, 2) if prev_end is not None else None,
                "tail_silence": round(next_start - sents[j][-1]["end"], 2) if next_start is not None else None,
            })
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("transcript")
    parser.add_argument("--min", type=float, default=20.0, help="shortest clip, seconds")
    parser.add_argument("--max", type=float, default=60.0, help="longest clip, seconds")
    args = parser.parse_args()
    found = candidates(json.loads(Path(args.transcript).read_text(encoding="utf-8")), args.min, args.max)
    json.dump({"candidates": found}, sys.stdout, indent=1)
    if not found:
        sys.exit(f"no run of whole sentences fits {args.min}-{args.max} s")


if __name__ == "__main__":
    main()
