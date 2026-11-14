---
name: motion-plates
description: Builds each storyboard graphic as a self-contained 3-8 second motion plate in HyperFrames, renders and checks it with scripts/plates.py, and lists them in project/plates.json anchored to their words. Use after the storyboard and take-geometry are approved.
---

# motion-plates

A motion plate is a finished, already-animated clip that drops onto the
timeline over the talking head. Plates never edit the cut; `composite` places
them. Moving the footage itself (punch-ins, pushes, shakes) is
`motion-designer`'s job, and sounds for plate entrances are
`sound-designer`'s - both anchor to the same storyboard words as you, in
parallel.

## Framework: HyperFrames

Build plates in **HyperFrames** (HTML + GSAP rendered to video; skills
`/hyperframes`, `/hyperframes-cli`, `/hyperframes-registry`). Check the
registry (~450 blocks: kinetic type, charts, transitions, captions) before
hand-building a named effect. Local renders are free.

Why not the others (measured 2026-11, same plate and same 15 s edit in each):
- **Remotion** produced the same picture (SSIM 0.990) at the same speed
  (27-30 s for a 15 s 1080x1920 edit), but costs a ~780 MB install per project
  and a company licence above 3 people, and has no lint step. Use it only
  when the user asks, or for many data-driven variants of one React template.
- **ffmpeg `drawtext`** is fine for a plain line of text, nothing more:
  `drawbox` on a transparent canvas draws nothing visible and can't animate
  its size, and there are no rounded corners, springs or shadows. A plate
  with a card, bar or chip belongs in HyperFrames.

## Build

1. One HyperFrames project per storyboard row in `plates/src/<id>/`
   (`npx hyperframes init plates/src/<id> --non-interactive`, `--resolution
   portrait` for reels), sized for its layout (e.g. 730 px wide for a 1080p
   `pip`), using the style doc's palette, fonts and elements. Use real
   product UI and screenshots from the user when the brief has them.
   - Change the template's `html, body { background: #000 }` to
     `transparent`. The `.mov` render clears it anyway, but snapshots keep it,
     and the stills sheet in step 2 then shows black where the plate is
     actually see-through.
   - Leave `#root` and any full-frame layer unfilled: a filled `#root` stays
     solid in the render and the plate covers the speaker.
   - `backdrop-filter: blur` does nothing in a plate rendered on its own
     (there is nothing behind it). A frosted card has to be a translucent
     fill, or the blur done in `composite`.
   - Run `npx hyperframes check` in the project. Its warnings about how long
     text stays readable are worth fixing; the ones about sub-compositions
     are about Studio's timeline view and can be left.
2. Add each plate to `project/plates.json` with its `source` project (step 4
   shows the format), then get the user's OK on stills before rendering:
   ```bash
   python scripts/plates.py project/plates.json --stills   # project/watch/plates/sheet.png
   ```
   One row per plate, over grey so the transparency shows. Fix layout, copy
   and color at this stage.
3. Render and check every plate at the cut's frame rate:
   ```bash
   python scripts/plates.py project/plates.json --match output/a_cut.mp4
   ```
   It renders each `source` to a ProRes 4444 `.mov` with alpha in `plates/`
   (skipping plates whose project hasn't changed) and fails, exit 1, on a
   plate with no alpha, one that is mostly solid, one shorter than its
   `duration`, or one at the wrong frame rate. Fix the plate; don't work
   around it in composite. A full-screen card meant to cover the picture
   takes `"opaque": true`. The report's `lint` list holds HyperFrames lint
   errors, which don't block a render. The usual one is a font with no
   `@font-face`. The compiler fetches common fonts like Impact on its own;
   anything else falls back to a generic face, so declare every font with
   `@font-face` from the brand's font files. The full render log is
   `plates/<name>.render.log`.
   For a one-line text plate made in ffmpeg instead, put `format=rgba`
   *inside* the `-f lavfi` colour source (`color=c=black@0.0:...,format=rgba`)
   or the alpha is dropped. Leave out `source` and `plates.py --check-only`
   still checks it.
4. `project/plates.json` timing comes from the anchor word's *source*
   timestamp in the transcript, not a timeline position:
   ```json
   {"plates": [{"file": "plates/03_inbox.mov", "source": "plates/src/03_inbox",
                "layout": "pip", "position": "top-right",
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
