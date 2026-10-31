---
name: color-audio
description: Applies a restrained color pass and loudness normalization, previewing the grade as stills before the full render. Use after caption-editor, right before QA.
---

# color-audio

1. Preview the grade first:
   `python scripts/color_audio.py output/captioned.mp4 project/grade_preview.png --preview`
   This writes before/after stills from three points in the video. Look at
   skin tones and whites. Automatic grades tend to drift, e.g. too green or
   too dark. Change `COLOR_FILTER` in `scripts/color_audio.py` if the style
   doc asks for a different look, and re-preview until the user approves.
2. Render: `python scripts/color_audio.py output/captioned.mp4 output/final.mp4`.
   This applies the grade and normalizes loudness to -16 LUFS
   (`LOUDNESS_FILTER`).

## Music and sound effects

Generated sound design tends to sound synthetic. Prefer:
- Music and sound effects from a licensed library the user has, such as
  Epidemic Sound. Ask which track; don't pick copyrighted music they can't
  license.
- If they'd rather do sound design themselves in Premiere or Resolve, export
  the cut without music and say so in the handoff.

Keep any grade or loudness change in the script constants, not a one-off
command, so later runs reproduce it.
