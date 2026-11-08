---
name: ingest
description: Logs raw footage before editing starts - metadata and a first look at the frames. Use when new footage lands in footage/, in parallel with transcript-reader.
---

# ingest

1. `python scripts/probe.py footage/*.mp4 > project/metadata.json`: the
   real duration, resolution, frame rate and audio for each file.
2. Run the `watch` skill on each file at 1 fps so you know what's on screen,
   not just what's said.
3. Report a table: file, duration, resolution/fps, what's on screen (one
   line), and anything odd (no audio, vertical, very long). Add what's said
   (one line) once `transcript-reader` finishes; it runs at the same time.

The transcript is `transcript-reader`'s job: it works from the audio, and
every later step relies on its word timings.

If `ffmpeg` is missing, stop and say so. Never guess at metadata.
