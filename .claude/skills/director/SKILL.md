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
| 3 | `a-cut` | Takes table and the clean A-cut |
| 4 | `story-editor` | Storyboard: line-by-line visual plan |
| 5 | `take-geometry` | Face/subject cells per segment |
| 6 | `motion-plates` | Contact sheet of every plate *before* rendering |
| 7 | `composite` | Review render with plates in place |
| 8 | `caption-editor` | Captioned review render |
| 9 | `color-audio` | Before/after grade stills, then final render |
| 10 | `qa-reviewer` | QA report passes and the visual review is clean |

Plan and preview before rendering anything heavy. Storyboards, contact sheets
and stills take seconds to fix; a finished render takes much longer.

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
