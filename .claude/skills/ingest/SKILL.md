---
name: ingest
description: Logs raw footage before editing starts - metadata, a word-timed transcript, and a first look at the frames. Use when new footage lands in footage/.
---

# ingest

1. `python scripts/probe.py footage/*.mp4 > project/metadata.json`: the
   real duration, resolution, frame rate and audio for each file.
2. `python scripts/transcribe.py footage/*.mp4 > project/transcript.json`:
   segments *and* word-level timestamps (OpenAI transcription;
   `OPENAI_API_KEY` must be set). Every later step relies on the word
   timings: retakes, word-by-word captions, plate anchors.
3. Run the `watch` skill on each file at 1 fps so you know what's on screen,
   not just what's said.
4. Report a table: file, duration, resolution/fps, what's said (one line),
   what's on screen (one line), and anything odd (no audio, vertical, very
   long).

If `ffmpeg` is missing or `OPENAI_API_KEY` is unset, stop and say so. Never
guess at metadata or transcript content.
