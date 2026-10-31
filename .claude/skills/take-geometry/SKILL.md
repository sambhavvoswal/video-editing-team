---
name: take-geometry
description: Finds where the face, hands and key objects sit in each part of the A-cut so text and graphics never cover them. Use after the storyboard, before plates are positioned.
---

# take-geometry

1. `python scripts/watch.py output/a_cut.mp4 project/watch/geometry --fps 1 --grid`
2. From the grid sheets, write `project/safe_zones.json`:
   ```json
   {"grid": "4x4, columns A-D, rows 1-4",
    "segments": [{"start": 0.0, "end": 12.4, "face": ["B1", "B2", "C1", "C2"],
                  "keep_clear": ["C3"], "free": ["A3", "A4", "D3", "D4", "D1"]}]}
   ```
   Start a new segment whenever the framing changes (a punch-in, a
   reframe, a different camera).
3. For every storyboard row, choose a plate position that only covers
   `free` cells, and write it into the storyboard. For `split-*` layouts,
   pick the side away from the face, and check the face still has room in
   its half.

If the face moves around a lot inside a segment, say so and recommend `pip`
in the corner farthest from the face's path, or `full` to cover it
entirely.
