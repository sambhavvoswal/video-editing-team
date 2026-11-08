---
name: transcript-reader
description: Transcribes the footage's audio with word timings (local Whisper by default) and reads it like an editor - hook, sentences, pauses, fillers, emphasis words and words Whisper wasn't sure of. Use when new footage lands, alongside ingest; every later lane anchors to its output.
---

# transcript-reader

The transcript comes from the **audio**, never from the frames. Everything
downstream - retakes, captions, plates, moves, music ducking, sound effects -
is anchored to the word timings this skill produces, so get them right first.

1. Transcribe:
   `python scripts/transcribe.py footage/*.mp4 --language en > project/transcript.json`
   - Uses local Whisper (`pip install openai-whisper`, model `small`) when it
     is installed - free and offline - and falls back to the OpenAI API if
     `OPENAI_API_KEY` is set. Force one with `--engine local|openai`.
   - Run it with the Python that has Whisper installed (on this machine, the
     system `python`, not the venv).
   - Every word's start is snapped to where its sound actually begins:
     Whisper starts words up to ~0.3 s early, inside the silence before them,
     and a cut or a beat placed there lands on nothing. `--no-snap` keeps
     Whisper's own times.
2. Read it:
   `python scripts/read_transcript.py project/transcript.json > project/reading.json`
   For each file: the `hook` (first sentence), every sentence's first and
   last word, `pauses` of 0.35 s or more, `fillers` (um, uh, "you know"...),
   `emphasis` words said louder or slower than the speaker's norm (with why),
   and `check` - words Whisper gave a probability under 0.5.
3. Confirm every `check` word against the audio (play the moment, or read
   the surrounding sentence). Fix misheard words in `transcript.json` before
   anyone builds on them - a caption or plate on a misheard word is wrong
   everywhere at once.
4. Report: the full text, the hook, the emphasis list, and the corrections
   you made.

Every item in `reading.json` is already an anchor (`source`, `time`, `word`),
the shape plates, moves and sound effects use. `a-cut` takes the fillers and
pauses, `story-editor` the hook and emphasis, `audio-expert` the hits to land
on beats.

If neither Whisper nor an API key is available, stop and say so. Never guess
at what was said.
