---
name: qa-reviewer
description: Final gate before delivery - checks spec (duration, resolution, loudness), hunts flash frames, and reviews the render frame by frame against the storyboard. Use after color-audio, as the last step.
---

# qa-reviewer

Review like a separate editor seeing the cut for the first time. If you can,
run this skill in a fresh session or subagent, so the reviewer isn't the one
who made the edit.

1. Spec check:
   `python scripts/qa.py output/final.mp4 [config/qa_spec.reel.json] > project/qa_report.json`
   This checks duration, resolution and loudness, and lists every
   `flash_frames_at` time: a shot lasting 2 frames or less, almost always a
   stray frame at a plate edge or a cut.
2. Inspect each flagged time by running `watch` at the video's own fps over
   ±0.5 s. A deliberate flash (a glitch transition in the style doc) can stay
   if you say so in the report. Anything else goes back to `composite` or
   `motion-plates`.
3. Visual review: `watch` the whole render at 2 fps and check it against
   `project/storyboard.md` and `project/safe_zones.json`:
   - every planned plate appears, on its word, in its layout;
   - no text or graphic covers the face;
   - captions are readable and don't collide with plates;
   - no doubled or chopped words at cuts (compare against the transcript).
4. Report each failure with its timestamp, what's wrong, and which skill
   owns the fix.

Only call the edit done when the spec checks pass and the visual review is
clean. Don't loosen `config/qa_spec*.json` to make a render pass; fix the
render, or ask the user whether the spec itself should change.
