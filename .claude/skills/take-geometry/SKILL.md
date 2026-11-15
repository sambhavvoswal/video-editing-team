---
name: take-geometry
description: Finds where the face, hands and key objects sit in each part of the A-cut so text and graphics never cover them - a measured face track (face_track.py) plus a gridded contact sheet for everything else. Use after the storyboard, before plates are positioned.
---

# take-geometry

1. Track the face (needs `opencv-python-headless` and the YuNet model; see
   `scripts/face_track.py`):
   ```bash
   python scripts/face_track.py output/a_cut.mp4 project/face.json
   ```
   It prints the highest and lowest face edge over the whole cut. It follows
   the face nearest the speaker's usual position, never "the biggest face":
   on a talking head, clasped hands scored 0.95 as a face and were bigger
   than the real one.
2. For hands, products and anything else a box shouldn't cover:
   `python scripts/watch.py output/a_cut.mp4 project/watch/geometry --fps 1 --grid`
3. Write `project/safe_zones.json` from both:
   ```json
   {"grid": "4x4, columns A-D, rows 1-4",
    "segments": [{"start": 0.0, "end": 12.4, "face": ["B1", "B2", "C1", "C2"],
                  "keep_clear": ["C3"], "free": ["A3", "A4", "D3", "D4", "D1"]}]}
   ```
   Start a new segment whenever the framing changes (a punch-in, a
   reframe, a different camera).
4. For every storyboard row, choose a plate position that only covers
   `free` cells, and write it into the storyboard. For `split-*` layouts,
   pick the side away from the face, and check the face still has room in
   its half.

**Zoom moves the face.** A punch-in or a jump-cut zoom scales the picture
about its origin, so the chin drops. On the guarantee reel a chin at y 884
reached y 916 under a 1.11x zoom, and cards placed at a fixed y 880 sat on
it. Place graphics against the *zoomed* chin. The captionated builder does
this per beat from `face.json`; for plates, check against `motion.json`'s
largest scale in each plate's window.

After rendering, `face_check.py` measures it: the overlays rendered alone
(with alpha) against the zoomed face box. See `qa-reviewer`.

If the face moves around a lot inside a segment, say so and recommend `pip`
in the corner farthest from the face's path, or `full` to cover it
entirely.
