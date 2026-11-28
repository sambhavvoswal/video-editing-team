# <Series name>: AI feature-update reels

Short vertical reels about new AI product features: you talk to camera and show the feature on screen; Claude edits
it into a reel with split screen, floating windows, UI zooms, explainer animations and (briefly) the vendor's
official footage in the background.

Edit with the skill `claude-update-reel`. It runs on the core pipeline in this repo (`scripts/`,
`styles/captionated-engaging-edit.md`) and the explainer looks in `examples/tech-reels`.

## Layout
```
<series>/
  <episode>/
    raw/        original recordings (never edited or deleted)
    research.md sources + every claim, "as of <date>"
    script.md   timed beat table (VO, on-screen text, layout)
    project/    metadata, transcript, edl, face.json, storyboard.json, qa_report
    hf/         HyperFrames project (clip.mp4, assets/, fonts/)
    output/     a_cut.mp4, composited.mp4, final.mp4, cover.jpg
    caption.md  post caption + hashtags + sources
```

## Hard rules
1. Facts only from primary docs (the vendor's docs, news, support pages, release notes). Hedge where the docs hedge. Say "as of <date>".
2. Nothing is posted anywhere without your explicit approval of that exact reel.
3. Vendor footage: short (≤ 3–4 s per use, ≤ ~20% of runtime), blurred/dimmed background only, never its audio,
   always credited on screen ("Video: <vendor>"). Don't make the reel look like an official vendor post
   (no vendor logo as your mark, no vendor colours as your palette).
4. Output 1080×1920, 30 fps, h264/aac, 30–60 s, −16 LUFS.
5. Never letterbox a face; no "Okay/So" opener; one caption template (style.md); captions never late.
