---
name: story-editor
description: Turns the A-cut and brief into a storyboard - which lines stay, in what order, and exactly what appears on screen for each. Use after a-cut and before any plates are built.
---

# story-editor

1. Read `project/brief.md`, `project/takes.md`, the transcript, and the
   chosen style doc.
2. Trim or reorder lines in `project/edl.json` only where the brief needs it.
   Use `scripts/edl.py` (`load_edl`/`save_edl`) so the file stays valid.
3. Write `project/storyboard.md` with one row per line:

   | # | Line (as spoken) | Anchor word | On screen | Layout | Duration |
   |---|---|---|---|---|---|
   | 3 | "...it's a total nightmare" | nightmare | inbox flooding with DMs | pip, top-right | 3.5 s |

   - **Anchor word**: the word the graphic lands on. Its source timestamp
     from the transcript becomes the plate's anchor.
   - **Layout**: `pip` by default, which keeps the speaker on screen. Use
     `full` mainly to cover a jump cut from the A-cut audit, and `split-*`
     for side-by-side explainers.
   - Follow the style doc's shot-type mix and pacing (e.g. "a new visual
     every 1.5-3 s").
4. If the user wrote their own storyboard, critique it instead of replacing
   it.

Iterate until the user approves. Don't invent claims, numbers or logos that
aren't in the script or brief; ask for them.
