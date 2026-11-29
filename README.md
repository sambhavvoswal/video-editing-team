# video-edit-team

**An AI video-editing team made of Claude Skills.** You drop in raw footage; a team of
specialist "editors" (each one a Claude Skill) cuts it, adds graphics, captions and sound,
checks its own work, and hands you a finished vertical reel to approve.

- Works from **your** footage: a talking head, screen recordings, or no camera at all
- Every graphic, caption and sound effect is timed to a **spoken word**, so a re-cut never breaks it
- **Two checks** stop a bad edit, and nothing is posted without your OK

## How the base pipeline works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/base-pipeline-dark.svg">
  <img alt="The base pipeline: raw footage, prep, plan, gate 1, build, merge, gate 2, final reel, each with a one-line explanation" src="docs/media/base-pipeline-light.svg">
</picture>

Each box is a group of Claude Skills (one per editing role: cutter, story editor, motion designer,
sound designer, QA…) calling plain Python + ffmpeg scripts. The [full reference](docs/REFERENCE.md)
lists every skill and script.

## Three reels it made

### AI feature update: talking head + screen recording
Split screen, a floating face window, UI zooms and an explainer scene, all timed to the voice.
*The creator's face is blurred for privacy reasons; the reel was edited with it visible.*

<!-- VIDEO: drag claude-update_EP02_advisor_faceblur_github.mp4 into this file on github.com and paste the link it gives on the next line -->

[Download the file](https://github.com/sambhavvoswal/video-editing-team/releases/download/showcase-v1/claude-update_EP02_advisor_faceblur.mp4)

### Whiteboard explainer: faceless, AI voice
Marker strokes draw on, sticky notes slap on and scenes change with an eraser wipe, each on a spoken word.

<!-- VIDEO: drag tech-reels_whiteboard_DD001.mp4 into this file on github.com and paste the link it gives on the next line -->

[Download the file](https://github.com/sambhavvoswal/video-editing-team/releases/download/showcase-v1/tech-reels_whiteboard_DD001.mp4)

### Repo spotlight: faceless, GitHub-style screen
A whole reel generated from one content file: repo card, how it works, the install commands, honest notes.

<!-- VIDEO: drag tech-reels_github-look_ROTD001.mp4 into this file on github.com and paste the link it gives on the next line -->

[Download the file](https://github.com/sambhavvoswal/video-editing-team/releases/download/showcase-v1/tech-reels_github-look_ROTD001.mp4)

## One base, customised for each series

The base doesn't know what *your* series looks like. A **pack** teaches it: the series' rules,
look, layouts and a template, layered on top. Two packs ship in [`examples/`](examples/), and they
made the reels above.

### Tech-Reels: faceless explainers

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/pack-tech-reels-dark.svg">
  <img alt="The Tech-Reels pack adds research, an AI voice script, two looks and a generator, and takes word anchors, a locked style and the two gates from the base pipeline, skipping the footage steps" src="docs/media/pack-tech-reels-light.svg">
</picture>

→ [`examples/tech-reels/`](examples/tech-reels/)

### Claude updates: talking-head reels

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/pack-claude-updates-dark.svg">
  <img alt="The Claude-update pack adds fact checking, hook and script rules, 8 layouts, a locked style and explainer scenes borrowed from Tech-Reels, and uses the full base pipeline" src="docs/media/pack-claude-updates-light.svg">
</picture>

→ [`examples/claude-update-reel/`](examples/claude-update-reel/)

Want one for your own series? → [Make your own pack](docs/make-your-own-pack.md)

## Quick start

You need [Claude Code](https://claude.com/claude-code), Python 3, `ffmpeg` and Node 22+.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install openai-whisper                          # local transcription
```

Put a recording in `footage/`, open Claude Code in this folder and ask: *"edit this into a reel"*.
The `director` skill takes it from there and stops at both checks for you.
Platform notes and every command are in the [setup guide](docs/REFERENCE.md#setup).

## Learn more

- [Full reference](docs/REFERENCE.md): every skill, script, gate and command
- [Where the ideas came from](REFERENCES.md): the workflow is distilled from five creators' videos on editing with Claude
- [`scripts/blur_faces.py`](scripts/blur_faces.py): blur every face in a video before you share it

An independent project: not made, endorsed or reviewed by Anthropic, and no Anthropic footage ships in this repo.
