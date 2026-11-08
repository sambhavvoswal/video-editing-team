---
name: color-audio
description: Applies a restrained color pass, swaps in the mixed track (voice + music + SFX) and masters its loudness, previewing the grade as stills before the full render. Use after caption-editor and mix.py, right before QA.
---

# color-audio

1. Preview the grade first:
   `python scripts/color_audio.py output/captioned.mp4 project/grade_preview.png --preview`
   This writes before/after stills from three points in the video. Look at
   skin tones and whites. Automatic grades tend to drift, e.g. too green or
   too dark. Change `COLOR_FILTER` in `scripts/color_audio.py` if the style
   doc asks for a different look, and re-preview until the user approves.
2. Mix the sound, if `audio-expert` or `sound-designer` made stems. This
   only needs the A-cut, so run it while the picture is still rendering:
   ```
   python scripts/mix.py output/a_cut.mp4 project/mix.wav --music project/music.wav --sfx project/sfx.wav
   ```
   It exits non-zero if the voice sits less than 12 dB above the music while
   someone is talking; send that back to `audio-expert`.
3. Render: `python scripts/color_audio.py output/captioned.mp4 output/final.mp4 --audio project/mix.wav`.
   This applies the grade, swaps the mix in for the picture's own track and
   normalizes loudness to -16 LUFS (`LOUDNESS_FILTER`). Leave `--audio` off
   when there's no music or SFX.

## Music and sound effects

Choosing and fitting music is `audio-expert`'s job; effects are
`sound-designer`'s. This step only masters what they made. If the user would
rather do sound design in Premiere or Resolve, export without `--audio` and
say so in the handoff.

Keep any grade or loudness change in the script constants, not a one-off
command, so later runs reproduce it.
