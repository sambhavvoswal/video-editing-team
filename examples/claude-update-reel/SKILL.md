---
name: claude-update-reel
description: Edit one AI-feature-update reel end to end (fact check, script with hook, raw talking-head + screen-recording footage in, HyperFrames build with split screen, floating window and explainer layouts, mix, QA, caption) and stop for approval. Use for "edit a Claude update reel", "feature update reel", "make the reel for <feature>", "/claude-update-reel <episode>".
---

# /claude-update-reel <episode>

A pack on top of the core team: the core does the cut, face track, QA and master; this pack adds the
series' fact-check rules, hook formulas, a layout menu (split, PiP, floating UI, zoom-follow, brand
background, explainer) and a locked style.

One episode = one folder `<series>/<episode>/`. The raw recording goes in `<episode>/raw/` (never edit or delete it).
Read first: the series `CLAUDE.md` (copy `series-CLAUDE.template.md`), `references/style.md`, `references/layouts.md`,
`references/hooks-and-script.md`, `references/research-notes.md`.

`VET` below = this repo's root. Run its scripts as `python $VET/scripts/<x>.py`.

## 1. Fact check (before anything else)
- Read the primary docs for the feature (the vendor's docs, news page, support site, release notes). Blogs and
  other creators' videos are leads only.
- Write `<episode>/research.md`: 3–6 source links, every claim you'll say or show, versions, plan/platform limits,
  and the date checked ("as of <date>").
- A claim the docs don't make doesn't go in the reel. Hedge what the docs hedge ("designed not to merge", not "never merges").

## 2. Script
- Already recorded? Transcribe first (step 3) and judge the take against `references/hooks-and-script.md`. Write
  `<episode>/script.md` as a timed beat table: `start | end | VO | on-screen text | layout | visual/asset`. Mark which
  lines can be cut and which need a pickup (≤ 3 short lines).
- Hook in the first 3 s, result or claim on frame 0. ≤ 2.7 spoken words/s. On-screen text ≤ 5 words per line.
- Pick a comment KEYWORD for the CTA.

## 3. Ingest + prep (parallel)
```bash
python $VET/scripts/pipeline.py ingest <ep> [--resume]
```
For every file in `<ep>/raw/`: probe, contact sheets, **prep** (voice + picture checks, a bounded clean-up render to
`footage/<take>_clean.mp4`), transcribe → reading, takes. All takes run side by side. **Look at the prep still and
read the warnings**: clipping or a very noisy take means a re-record, not a fix.
```bash
#  write <ep>/project/edl.json from the word timings (best take per line, no "Okay"/"So" opener,
#  handles ~0.10 s before / 0.22 s after)
python $VET/scripts/verify.py <ep>/project/edl.json        # gate 1, must pass
python $VET/scripts/assemble.py <ep>/project/edl.json <ep>/output/a_cut.mp4
python $VET/scripts/face_track.py <ep>/output/a_cut.mp4 <ep>/project/face.json &
python $VET/scripts/watch.py <ep>/output/a_cut.mp4 <ep>/project/watch/acut --fps 1 & wait
```
- Map the source words through the EDL to `project/acut_words.json` (A-cut time). Don't re-transcribe the cut.
- Screen recordings: note each key UI moment in `<ep>/project/screen_marks.json`
  (`{"file", "t", "what", "box": [x, y, w, h]}`); `box` drives zoom-follow and floating-window crops.

## 4. Storyboard
`<ep>/project/storyboard.json`: one beat per spoken line, anchored to a word, with a `layout` from `references/layouts.md`.
- A visual change every 1.5–3 s. No static stretch over 3 s.
- Order that works: hook on full face or text-behind-head → split or PiP for the demo → explainer plate for the
  mechanism → back to the face for the catch and CTA.
- Graphics beats come from the core style `styles/captionated-engaging-edit.md` (`hook`, `slam`, `strike`,
  `checklist`, `counter`, `versus`, `kinetic`, `behind`, `cta`, `punch`…), restyled per `references/style.md`.
- Show the user the storyboard (or snapshot stills) before rendering.

## 5. Build (HyperFrames)
- Load the `hyperframes` skill; search `hyperframes-registry` before hand-building captions, transitions or window chrome.
- Canvas 1080×1920, 30 fps. Start from `builder/build_example.py` (a real episode's builder: full/split/pip camera
  layouts, scene compositions, captions, SFX and music, all anchored to word indices). Set `VET_SCRIPTS` to `$VET/scripts`.
- Explainer plates use the Tech-Reels looks (`examples/tech-reels`) as a full-screen insert with the face in a PiP bubble.
```bash
cd <ep>/hf && python build.py && npx --yes hyperframes@<pin> lint . && npx --yes hyperframes@<pin> snapshot . --at <times>
```
- Render an overlay-only alpha pass and check it against the face:
  `python $VET/scripts/face_check.py <ep>/output/overlay.mov <ep>/project/face.json --camera <ep>/project/camera.json`

## 6. Render, master, QA
```bash
python $VET/scripts/pipeline.py finish <ep>
```
lint → render `composited.mp4` → master `final.mp4` (`color_audio.py --no-grade`, −16 LUFS / −1.5 dBTP) → QA, cover and
contact sheet in parallel. Never use the vendor footage's audio.

## 7. QA (gate 2)
`qa.py` runs inside `finish`. Then look frame by frame: hook readable on frame 0; captions never late; nothing under
the right rail or bottom UI; the footage credit is visible whenever vendor footage is on screen; every on-screen claim
matches `research.md`. Fix the render, never loosen the spec.

## 8. Caption + hand-off
- `<episode>/caption.md`: hook ≤ 125 chars, 3–5 value lines, "Comment <KEYWORD> …", 5–8 hashtags, sources, "as of <date>".
- Send `final.mp4` + caption to the user and ask for approval. **Never post** without an explicit yes for this exact reel.
- Sharing a demo without your face: `python $VET/scripts/blur_faces.py <ep>/output/final.mp4 <ep>/output/final_faceblur.mp4`,
  then check the contact sheet it writes.
