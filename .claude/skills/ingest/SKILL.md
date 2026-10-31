---
name: ingest
description: Logs raw footage before editing starts. Use when new footage lands in footage/ and needs metadata and a transcript before the story-editor can work from it.
---

# ingest

Prepares raw footage for the rest of the editing team.

1. Run `python scripts/probe.py footage/*.mp4` and save the result to
   `project/metadata.json`. This gives every downstream skill the real
   duration, resolution, codec, and frame rate of each source file.
2. Run `python scripts/transcribe.py footage/*.mp4` and save the result to
   `project/transcript.json`. This calls the OpenAI transcription API
   (`OPENAI_API_KEY` must be set) and returns per-file timed segments.
3. Report back: list each file with its duration and a one-line summary of
   what's said in it, so `story-editor` has enough to pick clips from.

If `ffprobe`/`ffmpeg` are missing, or `OPENAI_API_KEY` is unset, stop and say
so rather than guessing at metadata or transcript content.
