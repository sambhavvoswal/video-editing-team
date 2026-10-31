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
  face cells in `project/safe_zones.json`. libass `Alignment` uses numpad
  positions: 2 is bottom center, 8 is top center.

Before burning in, check the transcript of the kept takes for obviously
wrong words (names, brands, jargon). Fix them in `project/transcript.json`
rather than burning in an error, and mention the fixes to the user.
