---
name: watch
description: Lets Claude "see" a video by turning it into contact sheets of frames sampled at a fixed rate, optionally with a position grid. Use whenever a decision depends on what is on screen - learning a style, auditing a cut, finding the face, reviewing a render.
---

# watch

Claude can't play video or hear audio. Every visual judgment comes from frames
sampled at a fixed interval, read together with the transcript and loudness.

```
python scripts/watch.py <video> project/watch/<name> --fps 1
```

Then read the `sheet_*.png` images. `index.json` explains how to convert a
cell back to a timestamp.

Pick the rate for the job:
- `--fps 1` to get the gist of footage or a long reference.
- `--fps 2` to learn an editing style from a reference, or to audit cuts.
- `--grid` to locate the face or key objects (a 4x4 grid, columns A-D, rows
  1-4). Used by `take-geometry`.
- For frame-level glitch hunting, sample at the video's own fps over the
  short ranges `qa-reviewer` flags, not the whole video.

When you report what you saw, cite timestamps ("at 00:12, face in B2-C2,
text card top-right") so the user can check.
