# Pack: faceless tech explainers ("Tech-Reels")

A **faceless** reel series: a TTS voice over an animated explainer, no camera at all.
It uses the same ideas as the core team (word-anchored graphics, a locked style,
fact check first, two gates, nothing posted without approval), but the picture is
100% HyperFrames, so it skips the footage lanes (a-cut, take-geometry, composite).

Two looks ship here. Both are built from content files, not hand-animated per reel.

| Look | What it is | Generator | Good for |
|---|---|---|---|
| **Whiteboard Room** | marker strokes draw on, sticky notes slap on, eraser-wipe scene changes | `templates/whiteboard/build.mjs` | concept explainers, interview-style questions, "how X works" |
| **GitHub dark** | a repo header and tabs, issue cards, CI checks, diff rows, a terminal, warning banners, a Follow-button end card | `skills/github-reel/gh-reel.mjs` + a `reel.json` | repo spotlights, weekly tech news |

The Claude-update pack reuses both looks for its `explainer` layout, so a talking-head
reel can drop into a whiteboard diagram and back.

## What's in here
```
tech-reels/
  BRAND.template.md          the look + voice + series-format spec; copy it to your project and fill it in
  skills/
    reel/SKILL.md            /reel <id>: research -> script -> build -> check -> render -> caption -> stop for approval
    github-reel/             the GitHub-look generator, its schema, and one example reel.json
  templates/
    whiteboard/              a full HyperFrames project for the whiteboard look (build.mjs generates every
                             scene and caption from assets/vo/words.json). The VO text and word timings are kept
                             so you can rebuild it as-is; the audio files are not.
```

## Use it
1. Copy `skills/` into your project's `.claude/skills/` and `BRAND.template.md` to `content/BRAND.md`. Fill in your brand.
2. Swap `templates/whiteboard/assets/brand/brand-mark.png` for your logo and `@yourhandle` for your handle.
3. Add a music bed (`assets/bgm/bed.mp3`) and SFX (`assets/sfx/pop.mp3`, `whoosh.mp3`, `whoosh-short.mp3`) that you're
   licensed to use. They're **not** shipped here; the `media-use` skill can fetch free ones.
4. Voice: any TTS. The original series used local Kokoro (free, on-device):
   `npx hyperframes tts assets/vo/vo.txt -v am_michael -s 1.05 -o assets/vo/vo.wav`, then
   `npx hyperframes transcribe assets/vo/vo.wav --json` for word timings.
5. Ask Claude: `/reel <id>`. It stops at "awaiting approval" and never posts.

## What it made
Two of the published episodes are linked from the main README's showcase (a whiteboard
explainer and a GitHub-look repo spotlight). The originals carry the creator's own brand;
this pack ships with placeholders.

## Requirements
Node 18+, `npx hyperframes` (pinned in each `package.json`), ffmpeg. Fonts: Archivo Black and
Kalam (both SIL OFL); Kalam is bundled, Archivo Black is on Google Fonts.
