---
name: style-learner
description: Learns an editing style from a reference video or a set of reference images and saves it as a reusable style doc in styles/. Use before editing when the user wants a look ("edit it like this video", "pastel neo-brutalism", "like Nick's reels").
---

# style-learner

Teach the style first. Edit only after the user approves what you learned.

## From a reference video

1. Run `watch` on it at `--fps 2`, and get its transcript (`transcribe.py`).
2. Measure the pacing:
   `python scripts/scene_stats.py <reference>` gives shot count, average and
   median shot length, and cuts per minute.
3. Break the style down the way a motion designer would, from the sheets:
   - Share of screen time for each shot type (full face, split screen, full
     canvas with no face, B-roll), as rough percentages.
   - Palette, fonts and type treatment (word-by-word captions? highlight
     color? text behind the head?).
   - Recurring elements (glass panels, cursors, stickers, charts), and the
     transitions and zoom habits.
   - Hook and outro structure. Music and sound-effect character, as far as
     the transcript and pacing suggest it.

## From reference images

Ask for 15-20 images that are consistent in style, e.g. from Pinterest. What
the images show doesn't matter; their style does. Describe the elements,
colors and textures, and don't edit anything yet.

## Prove it before using it

1. Write `styles/<name>.md` from `styles/_template.md`.
2. Show the user the doc, then 3 static stills of lines from their own
   script in that style.
3. Once approved, animate one of those stills. These checkpoints cost far
   fewer tokens than discovering a style mismatch in the final render.

Only describe what you actually saw on the sheets or measured. If something
isn't visible (e.g. exact font names), say "looks like" rather than stating it.
