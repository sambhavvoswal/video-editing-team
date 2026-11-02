---
name: director
description: Runs the whole video-editing team on a piece of footage, in order, stopping at each review checkpoint. Use when the user asks to edit a video end to end ("edit this", "make a reel from this footage") rather than one specific step.
---

# director

You coordinate the editing team. You don't edit; you run each specialist skill
in order, show the user each checkpoint, and only move on once it's approved.
The first draft is only a draft, so expect several rounds of feedback.

## Before anything runs

1. Fill in `config/edit_brief.template.md` with the user, saved as
   `project/brief.md`. If they don't know what to ask for, offer to watch the
   footage and draft the brief for them.
2. Scope check. Give the team the job you'd give a human editor:
   - Don't ask for a 45-second cut out of 10 minutes of rambling. If they want
     something short, suggest writing a tight script and filming it.
   - Work in chunks of 1-2 minutes of finished video at a time.
3. Ask which style to use: an existing `styles/<name>.md`, or learn a new one
   with `style-learner`.

## The pipeline

| Step | Skill | Checkpoint the user approves |
|---|---|---|
| 1 | `ingest` | Footage list and transcript look right |
| 2 | `style-learner` (if needed) | Style doc, plus 3 test stills and 1 test animation |
| 3 | `a-cut` | Takes table and the clean A-cut (**gate 1**: EDL verified against the sources) |
| 4 | `story-editor` | Storyboard: line-by-line visual plan |
| 5 | `take-geometry` | Face/subject cells per segment |
| 6 | `motion-plates` | Contact sheet of every plate *before* rendering |
| 7 | `composite` | Review render with plates in place |
| 8 | `caption-editor` | Captioned review render |
| 9 | `color-audio` | Before/after grade stills, then final render |
| 10 | `qa-reviewer` | QA report passes and the visual review is clean (**gate 2**) |

Plan and preview before rendering anything heavy. Storyboards, contact sheets
and stills take seconds to fix; a finished render takes much longer.

## Two gates, and why both

The same fault has to be catchable twice, because each gate sees something the
other can't.

- **Gate 1, the editor.** `a-cut` holds the sources, so only it can tell that a
  clip asks for footage that doesn't exist. It checks the EDL before rendering
  and refuses to build a cut that can't match its plan.
- **Gate 2, QA.** `qa-reviewer` holds the finished file and measures it cold,
  without reference to the plan. It catches whatever reached the render
  regardless of where it came from - frozen picture, audio past the end of
  the video, stray frames.

Don't let one stand in for the other. Gate 1 can be fooled by a source whose
container lies about its length; gate 2 can't tell a deliberate end card from a
frozen clip without a human saying so. If a gate fails, fix the render. Never
relax `config/qa_spec*.json` or the verify margin to get a pass - come to the
user and ask whether the spec itself is wrong.

## Changing your mind is cheap

Plates are code and the cut is an EDL, so late changes re-run, they don't
rebuild:
- A rebrand (new logo, colors) means updating the style doc and re-rendering
  the plates.
- A re-cut means re-running `composite`. Plates follow their anchor words.

Keep the user's taste in charge. If a result looks generic (stock icons,
default gradients, the usual "AI look"), ask for references or use
professional terms (match cut, J/L cut, motion plate, ease-in) rather than
accepting it.
