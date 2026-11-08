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
3. Ask which style to use: an existing `styles/<name>.md`, learn a new one
   with `style-learner`, or profile and blend creators with `creator-clone`.

## The pipeline: four phases, parallel inside each

Skills in the same phase don't read each other's output, so run them at the
same time - one subagent per skill, each told which files it owns. Wait for
the whole phase, then show the user that phase's checkpoints together.

| Phase | Skills, in parallel | Checkpoint the user approves |
|---|---|---|
| 1 Prep | `style-learner` / `creator-clone` (if needed) | Style doc, 3 test stills, 1 test animation |
| | `ingest` | Footage table: what's on screen, anything odd |
| | `transcript-reader` | Transcript, hook, emphasis list, corrected words |
| 2 Plan | `a-cut` | Takes table and the clean A-cut (**gate 1**: EDL verified against the sources) |
| | `story-editor` | Storyboard: visual, move and sound per line |
| | `audio-expert` (pick) | Track choice and its beat grid |
| 3 Build | `take-geometry` then `motion-plates` | Contact sheet of every plate *before* rendering |
| | `motion-designer` | Still per move (framing, focus) |
| | `audio-expert` (fit) | Music stem; beats the hits land on |
| | `sound-designer` | Cue sheet; SFX stem |
| 4 Merge | `composite` then `caption-editor` | Review render with moves, plates and captions |
| | `mix.py` (voice + music + SFX) | `voice_over_music_db` of 12 dB or more |
| | `color-audio`, then `qa-reviewer` | Grade stills, final render, **gate 2** |

Why it holds together: every plate, move, music duck and sound effect is
anchored to a *word's source time*, and `edl.json` maps words to the
timeline. Gate 1 locks the picture, so all four build lanes work from the
same map without waiting on each other, and they meet in phase 4.

Running the phases:
- Ownership is the rule that makes parallel safe. Each lane writes only its
  own files: `plates/` + `plates.json`, `motion.json`, `music.json` +
  `beats.json` + `music.wav`, `sfx/` + `sfx.json` + `sfx.wav`. Nobody edits
  `edl.json` or `storyboard.md` in phase 3. If a lane needs either changed,
  it stops and asks you.
- `story-editor` in phase 2 needs the cut's lines but not its render, so it
  starts from `takes.md` while `a-cut` renders. Re-check anchors once gate 1
  passes.
- Picture and sound finish separately in phase 4: `composite` and
  `caption-editor` render the picture while `mix.py` builds the track from
  the A-cut's voice. `color-audio --audio project/mix.wav` joins them.
- After any re-cut, run `verify.py project/edl.json --cues project/plates.json project/motion.json project/sfx.json`
  before re-rendering; a cue whose word was cut fails the gate instead of
  quietly disappearing.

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
- A re-cut means re-running `composite`, `music.py` and `sfx.py`. Plates,
  moves, the music's ducking and every sound effect follow their words.

Keep the user's taste in charge. If a result looks generic (stock icons,
default gradients, the usual "AI look"), ask for references or use
professional terms (match cut, J/L cut, motion plate, ease-in) rather than
accepting it.
