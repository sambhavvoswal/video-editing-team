---
name: caption-editor
description: Generates captions from the transcript and burns them into the cut. Use after rough-cut has produced output/rough_cut.mp4.
---

# caption-editor

Adds burned-in captions to the assembled cut.

1. Run:
   ```
   python scripts/captions.py project/transcript.json output/rough_cut.mp4 output/captioned.mp4
   ```
   This builds an `.srt` from the transcript's segments (next to the output
   file) and burns it in via ffmpeg's `subtitles` filter.
2. Note that caption timings come from the *original* transcript, not the
   rough cut's new timeline — if `rough-cut` dropped or reordered footage,
   the captions for the kept segments will still be correct (they're tied to
   absolute source timestamps replayed in sequence), but double check this
   holds when the EDL reorders clips rather than just trimming them.
3. Hand off `output/captioned.mp4` to `color-audio`.

Flag to the user if a transcript segment's text looks garbled or clearly
mistranscribed rather than silently burning it in as-is — that's a signal to
go back to `ingest` and re-run transcription on that file.
