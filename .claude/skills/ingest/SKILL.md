---
name: ingest
description: Logs raw footage before editing starts - metadata and a first look at the frames. Use when new footage lands in footage/, in parallel with transcript-reader.
---

# ingest

1. `python scripts/probe.py footage/*.mp4 > project/metadata.json`: the
   real duration, resolution, frame rate and audio for each file.
   Each file also gets `"vfr"`. A variable-frame-rate file (most phone and
   screen recordings) is conformed to a constant rate before anything is cut,
   or word-anchored cuts and graphics drift:
   `ffmpeg -i in.mp4 -fps_mode cfr -r 30 -c:a copy footage/in_cfr.mp4`.
2. Run the `watch` skill on each file at 1 fps so you know what's on screen,
   not just what's said. Look at the last few seconds too: footage cut from a
   finished video often ends on a baked logo or end card, which no graphic
   may cover (`end_card_at` in a captionated storyboard).
3. Report a table: file, duration, resolution/fps, what's on screen (one
   line), and anything odd (no audio, vertical, very long). Add what's said
   (one line) once `transcript-reader` finishes; it runs at the same time.

The transcript is `transcript-reader`'s job: it works from the audio, and
every later step relies on its word timings.

If `ffmpeg` is missing, stop and say so. Never guess at metadata.
