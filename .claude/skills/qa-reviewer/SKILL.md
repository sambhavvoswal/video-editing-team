---
name: qa-reviewer
description: Final gate before delivery - checks spec (duration, resolution, loudness), hunts flash frames, and reviews the render frame by frame against the storyboard. Use after color-audio, as the last step.
---

# qa-reviewer

Review like a separate editor seeing the cut for the first time. If you can,
run this skill in a fresh session or subagent, so the reviewer isn't the one
who made the edit.

You are the second gate. `a-cut` already checked its EDL against the sources
before rendering; your job is to check the file itself, assuming nothing
upstream was done right. Measure the render, don't re-read the plan.

1. Spec check:
   `python scripts/qa.py output/final.mp4 [config/qa_spec.reel.json] > project/qa_report.json`
   This checks duration, resolution, loudness and true peak (a music swell
   or stacked SFX hit that clips), and reports three ways the
   picture can be structurally wrong:
   - `flash_frames_at` - a shot lasting 2 frames or less, almost always a
     stray frame at a plate edge or a cut.
   - `frozen_spans` - the picture stops while the file plays on. This is what
     a clip that outran its source looks like once rendered. A held end card
     is the one legitimate cause; anything mid-film is a fault.
   - `audio_minus_video_seconds` - sound running past the end of the picture.

   For a reel, also pass the overlay layers so `ui_zones_clear` is checked:
   ```
   python scripts/qa.py output/final.mp4 config/qa_spec.reel.json \
     --edl project/edl.json --plates project/plates.json \
     --captions output/captioned.srt --caption-style "<the burn-in style>"
   ```
   It fails any text or graphic that sits where Instagram, YouTube or TikTok
   paint their own UI: the top bar, the username/caption/audio block at the
   bottom, and the like/comment/share rail on the right. Items are measured
   by their visible pixels (plate alpha, captions rendered with their style),
   so a full-frame transparent plate counts only where its type is. `warn`
   hits sit in the conservative margin; mention them, don't fail on them.
   The same layers drive three more checks:
   - `no_caption_plate_collisions` - a caption's pixels land on a plate's
     (`ui_zones.collisions` gives the span and box). One of the two is
     unreadable there; move the caption or the plate.
   - `hook_text_ok` - some title, type or caption is on screen by
     `hook_text_by_seconds`. Most viewers scroll with the sound off.
   - `captions_readable` - `ui_zones.captions.issues`. Fails: font under
     2.5% of the frame height, more than 2 drawn lines, contrast under 3:1
     (against the box or a 2 px+ stroke if the style has one, else the
     render around the caption). Warns: over 32 characters a line, over 25
     characters a second, a cue up under 0.3 s.
   Without the layers the report says what was "not checked" in `warnings`;
   that is not a pass.

   **Face.** Render the overlays alone, with alpha (for a captionated build:
   `npx hyperframes render hf_overlay --format mov --fps 5 -o output/overlay.mov`; the
   builder writes the overlay page as its own project, because a second root
   composition next to `index.html` can double the audio; for plates,
   the plates and captions over a transparent canvas), then:
   ```
   python scripts/face_check.py output/overlay.mov project/face.json --camera project/camera.json > project/face_report.json
   python scripts/qa.py ... --face-report project/face_report.json
   ```
   `face_clear` fails when any graphic or caption covers more than 2% of the
   face box, with the box moved the way the camera zoomed the picture. Times
   with no tracked face are listed under `unchecked_no_face`, not passed.

   **Read `unverified` every time.** It names what this run did not measure:
   always the picture content and legibility over busy footage, plus whatever
   wasn't passed in. In particular, a hard picture change in the last 3 s is
   flagged as a likely **baked end card** (a logo or outro from the source).
   Look at that span yourself. On the guarantee reel the comment card sat on
   the brand's logo card and every measured check passed.
2. Inspect each flagged time by running `watch` at the video's own fps over
   ±0.5 s. A deliberate flash (a glitch transition in the style doc) or a
   held end card can stay if you say so in the report. Anything else goes
   back to the skill that owns it: a frozen span to `a-cut`, a stray frame to
   `composite` or `motion-plates`, a clipped peak to `audio-expert` or
   `sound-designer`, a UI-zone hit to `motion-plates` (a plate) or
   `caption-editor` (captions).
3. Visual review: `watch` the whole render at 2 fps (with
   `--zones instagram,youtube,tiktok` for a reel: red is always under the
   app's UI, yellow is the conservative margin) and check it against
   `project/storyboard.md` and `project/safe_zones.json`:
   - every planned plate appears, on its word, in its layout;
   - no text or graphic covers the face (measured by `face_check.py`; look
     anyway where it says `unchecked_no_face`);
   - nothing sits on a baked end card or logo in the source's last seconds;
   - captions are readable and don't collide with plates;
   - no doubled or chopped words at cuts (compare against the transcript);
   - every planned move lands on its word and keeps the face in frame;
   - every cue in `project/sfx.json` sits on its plate, move or word, and the
     music swells between lines rather than over them.
4. Length check: compare the render's duration against
   `project/edl.json`. If they disagree by more than a frame or two per cut,
   the cut doesn't match its plan and every graphic after the gap is in the
   wrong place. Send it back to `a-cut`, not `composite`.
5. Report each failure with its timestamp, what's wrong, and which skill
   owns the fix.

Only call the edit done when the spec checks pass and the visual review is
clean. Don't loosen `config/qa_spec*.json` to make a render pass; fix the
render, or ask the user whether the spec itself should change.
