"""audio expert: fit a music track to the cut and duck it under the voice, as one stem.

    python scripts/music.py music/track.mp3 project/edl.json project/transcript.json project/music.wav \
        --start 3.42 --fade-in 0.5 --fade-out 2.0

- The track is levelled to TRACK_LUFS first, so BED_DB/DUCK_DB mean the same
  thing for every track, then looped if it is shorter than the cut (pick a
  longer track if you can hear the seam).
- Ducking follows the transcript, not a sidechain: every word, mapped through
  the EDL, pulls the music down to DUCK_DB, and it comes back up to BED_DB in
  the gaps between lines. Words are the plan the whole edit is built on, so
  the music breathes exactly where the cut does - and a re-cut re-ducks it.
- The stem is exactly the cut's length, so mix.py lines it up with no offsets.

--start comes from beats.py --align: the track offset that lands the hook and
emphasis words on beats.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from edl import Edl, load_edl
from media import run
from qa import measure_loudness

TRACK_LUFS = -16.0
BED_DB = -8.0      # between lines: present, but not a second voice
DUCK_DB = -20.0    # under speech
RAMP = 0.25        # seconds to duck down or swell back up
MERGE_GAP = 0.6    # shorter gaps stay ducked, or the music pumps between words


def speech_spans(transcript: dict, edl: Edl, merge_gap: float = MERGE_GAP) -> list[tuple[float, float]]:
    words = []
    for f in transcript["files"]:
        words += edl.retime(f["words"], f["source"], min_len=0.0)
    spans: list[list[float]] = []
    for w in sorted(words, key=lambda w: w["start"]):
        if spans and w["start"] - spans[-1][1] < merge_gap:
            spans[-1][1] = max(spans[-1][1], w["end"])
        else:
            spans.append([w["start"], w["end"]])
    return [(round(a, 3), round(b, 3)) for a, b in spans]


def gain_keyframes(spans: list[tuple[float, float]], total: float, bed_db: float = BED_DB,
                   duck_db: float = DUCK_DB, ramp: float = RAMP) -> list[tuple[float, float]]:
    """(time, dB) points: down to duck_db just before each line, back up to bed_db just after."""
    points = [(0.0, bed_db)]
    for start, end in spans:
        for t, db in ((start - ramp, bed_db), (start, duck_db), (end, duck_db), (end + ramp, bed_db)):
            t = round(min(max(t, 0.0), total), 3)
            if t > points[-1][0]:
                points.append((t, db))
            else:
                points[-1] = (points[-1][0], db)
    if points[-1][0] < total:
        points.append((round(total, 3), points[-1][1]))
    return points


def volume_expr(points: list[tuple[float, float]]) -> str:
    """Piecewise-linear gain through the keyframes, as an ffmpeg volume expression."""
    amp = [(t, 10 ** (db / 20)) for t, db in points]
    terms = [f"gte(t,{t0})*lt(t,{t1})*({g0:.5f}+{g1 - g0:.5f}*(t-{t0})/{t1 - t0:.3f})"
             for (t0, g0), (t1, g1) in zip(amp, amp[1:])]
    terms.append(f"gte(t,{amp[-1][0]})*{amp[-1][1]:.5f}")
    return "+".join(terms)


def render(track: str, total: float, points: list[tuple[float, float]], output: str,
           start: float = 0.0, fade_in: float = 0.5, fade_out: float = 2.0) -> float:
    """Write the stem; returns the gain that levelled the track to TRACK_LUFS."""
    level = round(TRACK_LUFS - measure_loudness(track), 2)
    fade_out = min(fade_out, total)
    # -ss with -stream_loop keeps the track's own timestamps, which start at `start`
    # and jump back at every loop, so the ducks, the fade and the trim land late.
    # Count time from the samples instead.
    chain = (f"asetpts=N/SR/TB,volume={level}dB,volume='{volume_expr(points)}':eval=frame,"
             f"afade=t=in:d={fade_in},afade=t=out:st={total - fade_out:.3f}:d={fade_out},"
             f"apad,atrim=0:{total:.3f}")
    run(["-stream_loop", "-1", "-ss", str(start), "-i", track, "-af", chain,
         "-ar", "48000", "-ac", "2", "-t", f"{total:.3f}", output])
    return level


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("track")
    parser.add_argument("edl")
    parser.add_argument("transcript")
    parser.add_argument("output", help="music stem, .wav")
    parser.add_argument("--start", type=float, default=0.0, help="track offset, from beats.py --align")
    parser.add_argument("--fade-in", type=float, default=0.5)
    parser.add_argument("--fade-out", type=float, default=2.0)
    parser.add_argument("--bed-db", type=float, default=BED_DB)
    parser.add_argument("--duck-db", type=float, default=DUCK_DB)
    args = parser.parse_args()

    edl = load_edl(args.edl)
    spans = speech_spans(json.loads(Path(args.transcript).read_text()), edl)
    points = gain_keyframes(spans, edl.total_duration, args.bed_db, args.duck_db)
    level = render(args.track, edl.total_duration, points, args.output, args.start, args.fade_in, args.fade_out)
    json.dump({"track": args.track, "start": args.start, "duration": round(edl.total_duration, 3),
               "levelled_by_db": level, "speech_spans": spans}, sys.stdout, indent=2)


if __name__ == "__main__":
    main()
