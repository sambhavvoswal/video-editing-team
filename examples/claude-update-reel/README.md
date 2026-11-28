# Pack: AI feature-update reels ("Claude updates")

A **talking-head + screen-recording** series: you film yourself explaining a new feature and record the screen;
Claude fact-checks, scripts the hook, cuts, lays out and masters the reel, then stops for your approval.

This pack is a thin layer over the core team. It reuses the core's A-cut, face tracking, prep, QA, mastering and the
`captionated-engaging-edit` caption/beat style, and borrows the explainer looks from the Tech-Reels pack. What it adds:

| Adds | File |
|---|---|
| Series rules (primary-docs-only facts, vendor-footage limits, approval) | `series-CLAUDE.template.md` |
| The orchestrating skill (8 steps, two gates) | `SKILL.md` |
| Hook formulas from a Shorts scan + a 30–60 s script template | `references/hooks-and-script.md` |
| 8 layouts: `face`, `split`, `pip`, `float_ui`, `zoom_follow`, `brand_bg`, `explainer`, `behind` | `references/layouts.md` |
| A locked palette, type, captions, motion and sound spec | `references/style.md` |
| A real episode's HyperFrames builder to copy | `builder/build_example.py` |

## Use it
1. Copy `SKILL.md` + `references/` to `<your-series>/.claude/skills/claude-update-reel/`, and
   `series-CLAUDE.template.md` to `<your-series>/CLAUDE.md`.
2. Drop your recording in `<your-series>/<episode>/raw/` and ask Claude: `/claude-update-reel <episode>`.
3. Review the storyboard at gate 1 and the final reel at gate 2. Nothing is posted for you.

## Fonts
Archivo Black (SIL OFL) for display type. The captions were designed in **Segoe UI Black/Bold**, Microsoft's
Windows system fonts: they're **not** in this repo because they can't be redistributed. The builder loads them
from the system on Windows and falls back to `assets/fonts/Inter-Black.ttf` / `Inter-Bold.ttf` (SIL OFL) if you add those.

## Privacy note on the demo
The demo video for this pack (linked from the main README) has the **creator's face blurred for privacy reasons**.
The reel itself was edited with the face visible; the blur was added afterwards with `scripts/blur_faces.py`
so the pipeline's layouts (split screen, PiP, floating windows) still show.

## Not affiliated
This is an independent creator's workflow. It isn't made, endorsed or reviewed by Anthropic. No Anthropic footage,
logos or audio are included in this repo; the layout rules explain how to use a vendor's footage briefly and credited.
