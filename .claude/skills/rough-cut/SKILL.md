---
name: rough-cut
description: Assembles the EDL's clips into one timeline with ffmpeg. Use after story-editor has written project/edl.json.
---

# rough-cut

Turns `project/edl.json` into a single assembled video.

1. Run `python scripts/assemble.py project/edl.json output/rough_cut.mp4`.
   This trims each clip with `ffmpeg -ss/-to -c copy` and concatenates them
   via ffmpeg's concat demuxer — no re-encode, so it's fast but cut points
   land on keyframes, not exact frames.
2. Confirm the output exists and report its duration (`scripts/probe.py`
   or `ffprobe`) against the EDL's expected `total_duration` — a large
   mismatch usually means a source path in the EDL is wrong.
3. Hand off `output/rough_cut.mp4` to `caption-editor`.

If a clip's cut point visibly drifts because of keyframe alignment and the
brief needs frame-accurate cuts, say so — fixing that means re-encoding
instead of stream-copying, which is a deliberate tradeoff to flag, not to
silently change.
