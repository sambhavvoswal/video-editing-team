---
name: color-audio
description: Applies a basic color pass and loudness normalization to the captioned cut. Use after caption-editor has produced output/captioned.mp4, right before QA.
---

# color-audio

Applies the team's default grade and levels pass.

1. Run `python scripts/color_audio.py output/captioned.mp4 output/final.mp4`.
   This applies a mild contrast/saturation lift (`scripts/color_audio.py`'s
   `COLOR_FILTER`) and normalizes loudness to EBU R128 (`LOUDNESS_FILTER`,
   currently targeting -16 LUFS).
2. If the brief calls for a stronger or different look (e.g. a specific
   LUT, black-and-white, a louder broadcast target), edit the filter
   constants at the top of `scripts/color_audio.py` rather than
   hand-writing a one-off ffmpeg command — keep the change in the script so
   later runs stay reproducible.
3. Hand off `output/final.mp4` to `qa-reviewer`.
