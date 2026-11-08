---
name: composite
description: Places the motion plates over the A-cut at their anchor words and renders a review cut. Use after motion-plates, and re-run after any change to the cut or plates.
---

# composite

```
python scripts/composite.py output/a_cut.mp4 project/edl.json project/plates.json output/composited.mp4 \
  --motion project/motion.json
```

`--motion` applies `motion-designer`'s punch-ins, pushes and shakes to the
cut first, so plates stay steady on top of a zoom. Leave it off if there are
no moves.

- Each plate's anchor (source file plus word time) is mapped through the
  EDL to the timeline. If an anchor word was cut, the plate is dropped and a
  warning is printed. The same goes for moves. Tell the user which plates
  and moves were dropped; don't silently re-anchor them.
- Layouts: `pip` (38% width, in a corner or the center), `full`, and
  `split-left`, `split-right`, `split-top`, `split-bottom`.
- This step only composites. If a plate looks wrong, fix it in
  `motion-plates`. If the timing is wrong, fix the anchor or the cut.

Review the result with `watch` at 2 fps around each plate's window. Check
that the face is clear, entrances land on their words, and nothing flashes
at plate edges. Then hand `output/composited.mp4` to `caption-editor`.
