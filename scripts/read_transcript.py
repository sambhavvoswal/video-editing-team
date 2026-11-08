"""transcript-reader: read the transcript the way an editor would, and mark it up.

    python scripts/read_transcript.py project/transcript.json > project/reading.json

For each file it lists, as anchors ({"source", "time", "word"} - the same shape
plates use, so any lane can drop one straight into its cue sheet):

- hook        the first sentence, the line the edit has to win on
- sentences   start/end and the first and last word of every sentence
- pauses      gaps between words of 0.35 s or more (breaths, beats, cut points)
- fillers     um, uh, "you know"... candidates for a-cut to remove
- emphasis    words said louder or slower than the speaker's norm - where a
              punch-in, a pop or a caption highlight belongs
- check       words whisper wasn't sure of (probability < 0.5); confirm them
              against the audio before anything is built on them

Loudness comes from the source's own audio, so this is a reading of how the
words were *said*, not just what was said.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

from audio import envelope, span_db

PAUSE_S = 0.35
EMPHASIS_MIN = 3.0       # dB-equivalent score over the speaker's median word
EMPHASIS_SPACING = 2.0   # keep the strongest emphasis in any 2 s
LOW_CONFIDENCE = 0.5
FILLERS = {"um", "uh", "umm", "uhh", "erm", "er", "ah", "hmm", "mm", "mhm"}
FILLER_PAIRS = {("you", "know"), ("i", "mean"), ("kind", "of"), ("sort", "of")}
STOPWORDS = set("""a an and are as at be but by for from has have he her his i if in into is it its
me my no not of on or our she so that the their them then there they this to was we were what when
which who will with you your just like do does did can could would should i'm it's that's don't""".split())


def norm(word: str) -> str:
    return re.sub(r"[^\w']", "", word.lower())


def anchor(source: str, w: dict) -> dict:
    return {"source": source, "time": round(w["start"], 3), "word": w["word"]}


def sentences(words: list[dict]) -> list[list[dict]]:
    out, current = [], []
    for w in words:
        current.append(w)
        if re.search(r"[.?!]['\"]?$", w["word"]):
            out.append(current)
            current = []
    return out + ([current] if current else [])


def fillers(words: list[dict]) -> list[int]:
    hits = []
    for i, w in enumerate(words):
        if norm(w["word"]) in FILLERS:
            hits.append(i)
        elif i + 1 < len(words) and (norm(w["word"]), norm(words[i + 1]["word"])) in FILLER_PAIRS:
            hits.append(i)
    return hits


def emphasis(words: list[dict], levels: list[float] | None) -> list[tuple[int, float, list[str]]]:
    """(index, score, reasons) for words that stand out from how this speaker usually sounds."""
    content = [i for i, w in enumerate(words) if len(norm(w["word"])) >= 3 and norm(w["word"]) not in STOPWORDS]
    if not content:
        return []
    per_char = statistics.median((words[i]["end"] - words[i]["start"]) / len(norm(words[i]["word"])) for i in content)
    median_db = statistics.median(levels[i] for i in content) if levels else 0.0
    scored = []
    for i in content:
        w, reasons, score = words[i], [], 0.0
        if levels:
            louder = levels[i] - median_db
            if louder >= 2:
                score += louder
                reasons.append(f"+{louder:.1f} dB")
        stretch = (w["end"] - w["start"]) / (len(norm(w["word"])) * per_char) if per_char else 1.0
        if stretch >= 1.5:
            score += 4 * (stretch - 1)
            reasons.append(f"held x{stretch:.1f}")
        if re.search(r"\d", w["word"]):
            score += 3
            reasons.append("number")
        if score >= EMPHASIS_MIN:
            scored.append((i, round(score, 1), reasons))
    kept: list[tuple[int, float, list[str]]] = []
    for item in sorted(scored, key=lambda s: -s[1]):
        if all(abs(words[item[0]]["start"] - words[k[0]]["start"]) >= EMPHASIS_SPACING for k in kept):
            kept.append(item)
    return sorted(kept, key=lambda s: words[s[0]]["start"])


def read_file(f: dict, env: list[float] | None = None) -> dict:
    source, words = f["source"], f["words"]
    levels = [span_db(env, w["start"], w["end"]) for w in words] if env else None
    sents = sentences(words)
    return {
        "source": source,
        "hook": {"text": " ".join(w["word"] for w in sents[0]), **anchor(source, sents[0][0])} if sents else None,
        "sentences": [{"start": round(s[0]["start"], 3), "end": round(s[-1]["end"], 3),
                       "text": " ".join(w["word"] for w in s),
                       "first": anchor(source, s[0]), "last": anchor(source, s[-1])} for s in sents],
        "pauses": [{"source": source, "time": round(a["end"], 3), "seconds": round(b["start"] - a["end"], 3),
                    "after": a["word"]}
                   for a, b in zip(words, words[1:]) if b["start"] - a["end"] >= PAUSE_S],
        "fillers": [anchor(source, words[i]) for i in fillers(words)],
        "emphasis": [{**anchor(source, words[i]), "score": score, "why": reasons}
                     for i, score, reasons in emphasis(words, levels)],
        "check": [{**anchor(source, w), "probability": w["probability"]}
                  for w in words if w.get("probability", 1.0) < LOW_CONFIDENCE],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("transcript")
    parser.add_argument("--no-audio", action="store_true", help="skip loudness; emphasis from timing only")
    args = parser.parse_args()
    files = json.loads(Path(args.transcript).read_text())["files"]
    json.dump({"files": [read_file(f, None if args.no_audio else envelope(f["source"])) for f in files]},
              sys.stdout, indent=2)


if __name__ == "__main__":
    main()
