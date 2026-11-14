---
name: caption-editor
description: Generates captions on the edited timeline (retimed through the EDL) and burns them in, either as full lines or word-by-word. Use after composite.
---

# caption-editor

```
python scripts/captions.py project/transcript.json project/edl.json \
  output/composited.mp4 output/captioned.mp4 --words 3 \
  --style "FontName=Inter,FontSize=20,Outline=2,Alignment=2"
```

- Captions are mapped through the EDL, so cut retakes never show up and
  timing matches the A-cut. A caption that spanned a cut is trimmed to the
  part that survived.
- `--words N` gives short, punchy cues for reels (2-3 words). Leave it off
  for full-sentence subtitles on long-form.
- Take font, size and position from the style doc. Keep captions out of the
  face cells in `project/safe_zones.json`. `--style` (ffmpeg's
  `force_style`) takes **legacy SSA** `Alignment`, not numpad: 1-3 bottom,
  5-7 top, 9-11 middle, so 2 is bottom centre, 6 top centre, 10 centre.
  (`8` lands middle-left, not top centre; `ui_zones.py` measures where a
  style really renders, so use it to check.)
- On a reel, keep captions clear of each app's UI too, and keep lines short:
  a long cue runs under the like/comment rail on the right. Check before
  burning in, with the same style string:
  `python scripts/ui_zones.py project/edl.json --captions output/captioned.srt --caption-style "<style>"`.
  Add `--plates project/plates.json --spec config/qa_spec.reel.json` to also
  catch captions landing on a plate and captions too small, long or faint to
  read (the same limits QA fails on). Give the text a stroke of 2 px or more
  (`Outline` 0.3+ at 1920 tall) or a box so it reads over any footage.

Before burning in, check the transcript of the kept takes for obviously
wrong words (names, brands, jargon). Fix them in `project/transcript.json`
rather than burning in an error, and mention the fixes to the user.
