---
name: clip-finder
description: Finds the best short-form clips in a long recording (podcast, talk, long YouTube video), scores them, and cuts the chosen ones to vertical 9:16 with the crop following the speaker's face. Use for "make shorts/reels from this long video", "find the best moments", "clip this podcast".
---

# clip-finder

Long video in, a ranked table of candidate clips out. The user picks, and each
pick becomes a vertical clip ready for the normal pipeline (captions, plates,
the flavour menu).

## 1. Transcribe and track
```bash
python scripts/transcribe.py footage/long.mp4 --language en > project/transcript.json   # system Python (Whisper)
python scripts/face_track.py footage/long.mp4 project/face.json                         # on the SOURCE: times must match
```

## 2. Candidates
```bash
python scripts/clips.py project/transcript.json --min 20 --max 60 > project/clips.json
```
Each candidate is a run of whole sentences, so it never opens or closes
mid-thought, with both edges padded into the surrounding silence. `hook` is
its first sentence; `lead_silence` / `tail_silence` show how clean the edges
are (under 0.15 s means the cut sits tight against speech, so listen).

## 3. Score them yourself (the script doesn't)
Read every candidate's `text` and score each 1-10 on:

| criterion | weight | the question |
|---|---|---|
| hook | 30% | Would the first sentence stop a scroll on its own? |
| payoff | 25% | Does it land something (a number, a twist, a verdict) before it ends? |
| coherence | 20% | Does it make sense with no context from the rest of the video? |
| value density | 15% | Is there a takeaway in every few seconds, or is it padding? |
| emotion | 10% | Is there stakes, humour or surprise in the delivery? |

Drop near-duplicates (overlapping windows that tell the same story; keep
the better-scored one). Show the user a table: rank, time, duration, score,
hook, and one line of why. **Let them pick.** Don't render anything yet.

## 4. Cut the picks to vertical
```bash
python scripts/reframe.py footage/long.mp4 project/face.json output/clip_01.mp4 --start <s> --end <e>
```
The crop is source-height by 9:16 and only moves when the face leaves a dead
zone, then glides there in 0.6 s, so it never jitters with every head bob.
Check each clip with `watch.py --fps 1` before going further: two people in
frame or a screen recording need a different crop (say so; don't guess).

Each clip then goes through the director as its own edit: a-cut (pauses and
fillers out), the user's chosen style, captions, QA, then the flavour menu.

Adapted from the idea in AgriciDaniel/claude-shorts (MIT): rubric scoring by
the model plus boundary snapping. Written for this pipeline; no Remotion or
WSL needed.
