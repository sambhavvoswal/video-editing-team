---
name: a-cut
description: Builds the clean A-cut of talking-head footage - removes silences, false starts and retakes, keeps the best take of each line, with breathing room around every cut. Use after ingest, before any graphics.
---

# a-cut

Get the A-cut right first. If it's wrong, every later step feels disjointed.

1. Pick the best takes:
   ```
   python scripts/takes.py project/transcript.json footage/<file>.mp4 \
     --out-edl project/edl.json --out-table project/takes.md --loudness
   ```
   This splits the audio at silences, gives each piece its own text from the
   word timestamps, groups pieces that start the same way as takes of one
   line, and keeps the latest complete take unless it's more than 3 dB
   quieter. Add `--size 1080x1920` for a vertical deliverable.
2. Take out what `transcript-reader` flagged in `project/reading.json`:
   `fillers` (um, uh, "you know") and over-long `pauses`, where removing
   them doesn't chop a word or the speaker's rhythm.
3. Check what the script can't hear or see. Run `watch` over the chosen
   takes and override a pick in `project/edl.json` when a take:
   - has the eyes off camera (e.g. reading the laptop),
   - is noticeably rushed or flat compared with another take,
   - has a stumble mid-sentence that the transcript smoothed over.
   Add your reason to that row of `project/takes.md`.
4. Check the EDL against the footage before rendering:
   `python scripts/verify.py project/edl.json`
   It exits non-zero and names the clip if one runs past the end of its
   source. Fix the in/out points; never widen the margin to get a pass.
5. Render: `python scripts/assemble.py project/edl.json output/a_cut.mp4`.
   Every segment is re-encoded so cuts land on the exact frame, and every
   clip already has handles (0.08 s before the first word, 0.25 s after the
   last) so words aren't clipped and sentences breathe. `assemble` re-runs
   the step-4 check itself and refuses a bad EDL, then confirms the rendered
   file is the length the EDL planned.
6. Audit the cut: `watch` it at 2 fps and read the transcript of the result.
   Look for doubled words, chopped words and jump cuts that need a plate to
   cover them. List the jump cuts for `story-editor`.

Show the user `project/takes.md` and the A-cut before moving on.

## Why the check exists

Asking for footage that isn't there is not an error in ffmpeg. It returns a
short segment, or holds the last frame while the audio keeps running. The cut
then stops matching the EDL, and because `composite` and `caption-editor` take
their offsets from `Edl.timeline()`, every plate and caption after that clip
lands in the wrong place. Nothing downstream can detect it. You are the only
stage that still has the sources in hand, so it is yours to catch.

The silence threshold defaults to -35 dB for 0.4 s. In noisy rooms, raise
`--noise-db` (e.g. -30); for fast talkers who barely pause, lower
`--min-silence`.
