---
name: story-editor
description: Turns the A-cut and brief into a storyboard - which lines stay, in what order, and exactly what appears on screen for each. Use after a-cut and before any plates are built.
---

# story-editor

1. Read `project/brief.md`, `project/takes.md`, the transcript,
   `project/reading.json` (hook, emphasis words, pauses) and the chosen
   style doc.
2. Trim or reorder lines in `project/edl.json` only where the brief needs it.
   Use `scripts/edl.py` (`load_edl`/`save_edl`) so the file stays valid.
3. Write `project/storyboard.md` with one row per line:

   | # | Line (as spoken) | Anchor word | On screen | Layout | Duration | Move | Sound |
   |---|---|---|---|---|---|---|---|
   | 3 | "...it's a total nightmare" | nightmare | inbox flooding with DMs | pip, top-right | 3.5 s | punch 1.18 | whoosh in, low hit |

   - **Anchor word**: the word the graphic lands on. Its source timestamp
     from the transcript becomes the plate's anchor.
   - **Layout**: `pip` by default, which keeps the speaker on screen. Use
     `full` mainly to cover a jump cut from the A-cut audit, and `split-*`
     for side-by-side explainers.
   - Follow the style doc's shot-type mix and pacing (e.g. "a new visual
     every 1.5-3 s").
   - **Move** and **Sound** are briefs for `motion-designer` and
     `sound-designer`, who build in parallel with the plates. Because all
     three anchor to the same word, the plate, the punch-in and the whoosh
     land together without anyone waiting on anyone. Leave a cell empty
     when nothing should happen; most rows should be quiet.
   - Start from `reading.json`'s emphasis words when choosing anchors - they
     are where the speaker actually leans in.
4. If the user wrote their own storyboard, critique it instead of replacing
   it.

Iterate until the user approves. Don't invent claims, numbers or logos that
aren't in the script or brief; ask for them.
