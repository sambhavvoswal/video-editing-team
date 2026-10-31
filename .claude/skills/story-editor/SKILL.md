---
name: story-editor
description: Picks the clips and ranges that tell the story, from the transcript plus a brief. Use after ingest has produced project/transcript.json, and before any cutting happens.
---

# story-editor

Turns a transcript plus an editorial brief into an EDL (edit decision list) —
the thing every later skill in this team consumes.

1. Read `project/transcript.json` and the brief the user gave for this edit
   (what story/angle/length they want).
2. Select the clip ranges (`source`, `start`, `end`) that serve that brief,
   in the order they should play. Prefer fewer, longer selects over many
   tiny ones — this is a rough-cut decision, not a frame-accurate one.
3. Write the selections as a `project/edl.json` matching the shape in
   `config/example_edl.json` — use `scripts/edl.py`'s `Edl`/`Clip` dataclasses
   and `save_edl()` rather than hand-rolling the JSON, so it stays valid for
   `rough-cut`.
4. Add a short `note` per clip explaining why it's in the cut — this is what
   a human reviewer or `qa-reviewer` will read to sanity-check the choice.

Don't invent dialogue or timestamps that aren't in the transcript. If the
brief asks for something the footage doesn't support, say so instead of
forcing a selection.
