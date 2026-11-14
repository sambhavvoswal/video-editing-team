---
name: motion-plates
description: Builds each storyboard graphic as a self-contained 3-8 second motion plate with HyperFrames or Remotion, then lists them in project/plates.json anchored to their words. Use after the storyboard and take-geometry are approved.
---

# motion-plates

A motion plate is a finished, already-animated clip that drops onto the
timeline over the talking head. Plates never edit the cut; `composite` places
them. Moving the footage itself (punch-ins, pushes, shakes) is
`motion-designer`'s job, and sounds for plate entrances are
`sound-designer`'s - both anchor to the same storyboard words as you, in
parallel.

## Framework

Use whichever the user has installed:
- **HyperFrames (HeyGen)**: a Claude Code plugin (Manage plugins, then
  Discover, then search "hyperframes"). It comes with a catalog of ready-made
  captions, charts and text effects.
- **Remotion**: React-based (`npx create-video@latest`). Remotion Studio
  gives a browser preview with a timeline.

## Build

1. One composition per storyboard row, sized and timed for its layout
   (e.g. 730 px wide for a 1080p `pip`), at the A-cut's frame rate, using
   the style doc's palette, fonts and elements. Use real product UI and
   screenshots from the user when the brief has them.
2. Before rendering, render one still per plate into a contact sheet and get
   the user's OK. Fix layout, copy and color at this stage.
3. Render each plate with transparency so the speaker shows through:
   ProRes 4444 `.mov` (`-c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le`
   when converting a PNG sequence with ffmpeg). Save to `plates/`.
   For a plate drawn in ffmpeg itself (typed text, a button, a title), put
   `format=rgba` *inside* the `-f lavfi` colour source, or the plate comes
   out opaque and covers the whole picture (QA then reports it as frozen
   frames). The source defaults to yuv420p, which drops the alpha before any
   later `-vf format=rgba` sees it:
   ```bash
   ffmpeg -f lavfi -i "color=c=black@0.0:s=1080x1920:r=30:d=3,format=rgba" \
     -vf "drawtext=..." -c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le plates/04_title.mov
   ```
   Check one frame's corner alpha is 0 before compositing.
4. Write `project/plates.json`, with timing taken from the anchor word's
   *source* timestamp in the transcript, not a timeline position:
   ```json
   {"plates": [{"file": "plates/03_inbox.mov", "layout": "pip", "position": "top-right",
                "anchor": {"source": "footage/take1.mp4", "time": 14.82, "word": "nightmare"},
                "lead": 0.1, "duration": 3.5}]}
   ```
   Re-cutting later moves the plate with its word automatically.
5. For a reel, check the plates against the apps' UI before compositing:
   `python scripts/ui_zones.py project/edl.json --plates project/plates.json`.
   Titles and type belong below the top bar (about 11% of the height), above
   the caption block (bottom 20%) and left of the button rail (right 11-14%,
   lower half). `config/ui_zones.json` has the exact zones per app.

Keep animation tied to speech: entrances land on the anchor word, and
emphasis words get a beat (a zoom, highlight or scale pop).
