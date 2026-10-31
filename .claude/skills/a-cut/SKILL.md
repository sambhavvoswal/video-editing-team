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
2. Check what the script can't hear or see. Run `watch` over the chosen
   takes and override a pick in `project/edl.json` when a take:
   - has the eyes off camera (e.g. reading the laptop),
   - is noticeably rushed or flat compared with another take,
   - has a stumble mid-sentence that the transcript smoothed over.
   Add your reason to that row of `project/takes.md`.
3. Render: `python scripts/assemble.py project/edl.json output/a_cut.mp4`.
   Every segment is re-encoded so cuts land on the exact frame, and every
   clip already has handles (0.08 s before the first word, 0.25 s after the
   last) so words aren't clipped and sentences breathe.
4. Audit the cut: `watch` it at 2 fps and read the transcript of the result.
   Look for doubled words, chopped words and jump cuts that need a plate to
   cover them. List the jump cuts for `story-editor`.

Show the user `project/takes.md` and the A-cut before moving on.

The silence threshold defaults to -35 dB for 0.4 s. In noisy rooms, raise
`--noise-db` (e.g. -30); for fast talkers who barely pause, lower
`--min-silence`.
