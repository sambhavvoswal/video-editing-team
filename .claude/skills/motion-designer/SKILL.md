---
name: motion-designer
description: Designs camera moves on the cut itself - punch-ins on emphasis words, slow pushes through a build, shakes on impacts - as an anchored motion.json that composite applies under the plates. Use after the storyboard, in parallel with motion-plates, audio-expert and sound-designer.
---

# motion-designer

`motion-plates` builds graphics that sit *on* the video. This role moves the
video itself: the punch-in on the word that matters, the slow push while an
idea builds, the hit when something lands. Moves only reframe; they never
change timing, so the voice, music and every other lane stay in sync.

## Inputs

- `project/storyboard.md` - the plan, including its Move column
- `project/reading.json` - emphasis words, the hook, pauses
- `project/safe_zones.json` - where the face is, for each move's `focus`
- the style doc - how often it moves, and how hard

You don't need the plates, the music or the SFX. Anchor to the same words
they do and everything lines up on its own.

## Build

1. Write `project/motion.json`, one move per storyboard row that has one:
   ```json
   {"moves": [{"type": "punch", "anchor": {"source": "footage/a.mp4", "time": 14.82, "word": "nightmare"},
               "duration": 1.6, "zoom": 1.18, "focus": [0.5, 0.35]},
              {"type": "push", "anchor": {"source": "footage/a.mp4", "time": 3.1, "word": "imagine"},
               "duration": 4.0, "zoom": 1.08},
              {"type": "shake", "anchor": {"source": "footage/a.mp4", "time": 14.82, "word": "nightmare"},
               "duration": 0.3, "amplitude": 10}]}
   ```
   - `punch` cuts straight in to `zoom`, holds for `duration`, cuts back.
     1.12-1.25 for a talking head; more reads as a different shot.
   - `push` eases in over `ease` seconds (default the whole move). 1.05-1.10.
   - `shake` is a decaying wobble of `amplitude` px. Put it on top of a punch
     for an impact; on its own it looks like a camera bump.
   - `focus` is the point that stays still while zooming, as fractions of
     width and height. Take it from the face cells in `safe_zones.json`, or
     a punch zooms into the wall.
2. Check the plan and preview the framing before any render:
   ```
   python scripts/motion.py project/edl.json project/motion.json \
     --preview output/a_cut.mp4 project/motion_preview.png
   ```
   It lists every placed move, warns about moves whose word was cut and
   punches/pushes that overlap (their zooms add up), and writes one still
   per move. Show the user the still sheet; fix focus and zoom there.

## Taste

- Restraint. Punch on the few words the reading flags as emphasis and the
  storyboard agrees with, not on every sentence. A punch every 4-8 s is
  plenty for most talking heads unless the style doc says faster.
- Hide jump cuts: a punch that starts exactly on a cut makes it look
  deliberate.
- Don't zoom a plate's region away. If a `pip` plate sits top-right, keep
  `focus` so the face stays clear of it at full zoom.
- Speed ramps change the cut's length, so they belong in the EDL (`a-cut`),
  not here.

`composite --motion project/motion.json` renders the moves under the plates.
