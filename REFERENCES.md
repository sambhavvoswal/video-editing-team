# References

The five videos this project's workflow is built from, what was taken from
each, and where it lives in the repo. Creator and title come from YouTube's
oEmbed metadata. Content and timestamps come from the videos' transcripts
(video 5's is Hindi, translated here).

## The videos

| # | Creator | Video | In one line |
|---|---|---|---|
| 1 | Nishant Chahar | [I Fully Automated My Video Editing Using Claude Code (Full Walkthrough) in 16 MINS](https://youtu.be/X1M61eZtYL8) | A pipeline of many small skills (asset planning → rough cut → cut audit → take geometry → assets → captions → sound → render → review gate), plus a "watch" skill for learning styles from reference videos. |
| 2 | Aasil Khan | [Is it over for Video Editors?](https://youtu.be/BbwOD26x-74) | Claude vs. his agency team: best-take selection from transcript + loudness + frames, word-anchored animation, frame-by-frame glitch hunting, Remotion. |
| 3 | 100x Engineers | [Claude Edited This Video (And I'll Teach You How)](https://youtu.be/Ct5_C2xC-oo) | A six-step process with checkpoints: style training → style test → animation test → storyboard → edit. |
| 4 | Ali Abdaal | [I Tried Fully Automating My Video Editing With AI (RAW RESULTS)](https://youtu.be/C0jOKDJtK9s) | A day comparing DaVinci Resolve, HyperFrames and Remotion against his human editor, ending with an "A-cut + motion plates + composite" architecture and five learnings. |
| 5 | Damini Tripathi | [Claude Opus 5.5 EDITED my reels in Mins](https://youtu.be/g7tlWqEduN8) | Five methods of increasing quality for reels: plain Claude → connectors → reference style → Claude-written editor brief → pre-built skills + connectors. |

## What this repo takes from each

| Idea | From | Where (timestamp) | Used in this repo |
|---|---|---|---|
| Claude can't watch or hear video, so decisions come from transcript, audio loudness and sampled frames | Aasil Khan; Nishant Chahar | #2 2:05–2:30; #1 5:43–6:06 | `watch` skill + `scripts/watch.py`; `--loudness` in `scripts/takes.py` |
| A "watch" step: screenshots at a fixed interval, read visually, used by many other steps | Nishant Chahar | #1 5:43–6:06, 10:47–11:18 | `watch` skill (contact sheets + `index.json` mapping cells to times) |
| Split the recording at silences, transcribe each piece, and that reveals every retake | Aasil Khan | #2 2:30–2:38 | `scripts/silence.py` + `pieces_from_words()` in `scripts/takes.py` (uses word timestamps, so no extra transcription calls) |
| Remove dead air, silences and fumbles in the rough cut | Nishant Chahar; Ali Abdaal | #1 6:27–6:40; #4 1:42–1:48 | `a-cut` skill, `scripts/takes.py` |
| Pick the best take on completeness, pace, loudness and eye-line, and show a table of what was picked and why | Aasil Khan | #2 2:44–3:02 | `pick_best()` + `project/takes.md` table; eye-line and delivery checked visually in the `a-cut` skill |
| Tiny gap before the first word, extra frames after each sentence | Aasil Khan | #2 3:22–3:31 | `Edl.padded()` (0.08 s before, 0.25 s after) |
| Hide jump cuts under full-screen graphics | Aasil Khan | #2 3:31–3:34 | `a-cut` audit lists jump cuts → `story-editor` uses `full` layout to cover them |
| Nail the A-cut first; everything else depends on it | Ali Abdaal | #4 2:37–3:01 | `a-cut` comes before any graphics; frame-accurate re-encode in `scripts/assemble.py` |
| Audit the cut after cutting | Nishant Chahar | #1 6:40–6:48 | `a-cut` skill step 4 |
| Animations tied to a spoken word, not a timestamp, so re-cuts move them | Aasil Khan | #2 3:35–3:43 | Plate `anchor` (source + word time) resolved through the EDL in `scripts/composite.py` |
| Two "factories" (A-cut, motion plates) plus a third step that only composites; "motion plate" as the term | Ali Abdaal | #4 25:01–27:22 | `motion-plates` and `composite` skills; `scripts/composite.py` |
| Picture-in-picture over full-screen graphics so the speaker stays on screen | Ali Abdaal | #4 38:44–38:51 | `pip` is the default layout in `story-editor` and `composite.py` |
| Take geometry: grid the frame, find face/hands/objects, keep graphics off them | Nishant Chahar; Damini Tripathi (face covered by a half-screen animation) | #1 6:48–7:08; #5 7:57–8:11 | `take-geometry` skill, `watch.py --grid`, `project/safe_zones.json` |
| Learn a style from a reference video: frames at 2 fps, transcript, a "reference style" doc with shot-type shares, saved as a reusable skill | Nishant Chahar | #1 10:09–12:31 | `style-learner` skill, `styles/_template.md` |
| Break a reference down like a motion designer: palette, fonts, word-by-word captions, glass elements, pacing ("scene change every 1.5–3 s") | Aasil Khan | #2 5:45–6:15 | `style-learner`; `scripts/scene_stats.py` measures the pacing |
| "Decode this editor's style, then edit mine the same way", including picking music and colors from the reference | Damini Tripathi | #5 5:30–7:55 | `style-learner` skill |
| Style training from 15–20 consistent reference images (Pinterest/Cosmos), describe-only first, then approve | 100x Engineers | #3 2:07–3:21 | `style-learner` "from reference images" |
| Checkpoints: 3 test stills, then one test animation, before the token-heavy edit | 100x Engineers | #3 3:23–4:33 | `style-learner` "prove it before using it" |
| Storyboard first: Claude drafts it, or you write it and Claude critiques | 100x Engineers; Ali Abdaal | #3 4:41–5:47; #4 13:51–14:15 | `story-editor` skill, `project/storyboard.md` |
| Show the plan (storyboard/contact sheet) before building anything; "don't render, give me screenshots of each frame" | Ali Abdaal; Nishant Chahar | #4 29:20–29:34; #1 12:38–12:47 | Contact-sheet checkpoint in `motion-plates`; grade stills in `color-audio` |
| Have Claude watch your video and write the editor's brief, then edit from that brief | Damini Tripathi | #5 9:09–10:10 | `director` offers to draft `project/brief.md` |
| A detailed brief: role, footage, style, text specs, output, step-by-step method, script | Aasil Khan | #2 1:39–2:05 | `config/edit_brief.template.md` |
| Treat the AI like a human editor: same scope and instructions you'd give a person | Ali Abdaal | #4 24:46–24:56 | `director` scope check |
| Want a short video? Film a tight script; don't ask for 45 s out of 5 min | Ali Abdaal | #4 31:25–32:08 | `director` scope check, brief template |
| Edit in chunks of 1–2 minutes, not long videos at once | 100x Engineers | #3 6:41–6:52 | `director` scope check |
| Code-based video makes changes cheap (a rebrand mid-edit = new logo → re-render) | Ali Abdaal | #4 40:39–41:55 | `director` "Changing your mind is cheap" |
| HyperFrames (HeyGen) and Remotion as the motion-graphics frameworks; HyperFrames' asset catalog; Remotion Studio preview | Nishant Chahar; Ali Abdaal; Aasil Khan; Damini Tripathi | #1 2:12–3:20, 13:12–13:45; #4 21:03–22:23; #2 11:05–11:11; #5 10:45–11:43 | `motion-plates` skill |
| Plates as transparent, frame-rate-matched clips | Ali Abdaal | #4 28:00–28:12 | ProRes 4444 alpha in `motion-plates`; `format=yuva420p` overlay in `composite.py` |
| Final review gate: a reviewer watches each clip to check placement | Nishant Chahar | #1 8:29–8:37 | `qa-reviewer` visual review, ideally in a fresh session |
| Frame-by-frame glitch hunt ("14 glitches across 844 frames") | Aasil Khan | #2 8:35–8:52 | `qa.py` `flash_frames_at` via `frame_cuts()`; `qa-reviewer` inspects each |
| Flash frames and bugs at plate edges | Ali Abdaal | #4 39:38–39:45, 43:17 | Same as above |
| Automatic grades drift (too green); correct toward natural | Damini Tripathi | #5 4:03–4:16, 6:28–6:43 | Mild `COLOR_FILTER` + before/after `--preview` in `color_audio.py` |
| Emphasis lines and words get a beat (gray-out, zoom) | Damini Tripathi | #5 4:56–5:11, 8:25–8:30 | `motion-plates` "emphasis words get a beat"; `styles/_template.md` Motion section |
| Claude's generated sound design sounds synthetic; use a licensed library (Epidemic Sound) | Aasil Khan; Ali Abdaal | #2 9:02–10:20; #4 17:21–17:47 | `color-audio` "Music and sound effects" |
| Default output looks "Claude-ish"; taste, design vocabulary and references fix it | Aasil Khan; Ali Abdaal | #2 3:49–3:56, 12:24–12:48; #4 26:51–27:28 | `director` closing note |
| Iterate: the first draft is only a draft | 100x Engineers; Ali Abdaal | #3 6:55–7:19; #4 45:01–45:13 | `director` |
| Word-by-word captions with highlight | Aasil Khan; Nishant Chahar | #2 6:03–6:06; #1 5:16 | `captions.py --words N` |

## Seen but not built (yet)

| Idea | From | Where | Why not yet |
|---|---|---|---|
| B-roll library: index ~500 clips into an `index.md` with the watch skill, auto-select per line | Nishant Chahar | #1 7:17–7:41 | Needs your B-roll library; easy to add as a `b-roll-select` skill on top of `watch` |
| Screen-capture skill for when you mention a product | Nishant Chahar | #1 7:17 | Depends on which apps and sites you record |
| AI-generated B-roll (Sora 2, Gemini Omni, plus one more model the auto-captions garbled) | Nishant Chahar | #1 7:41–7:51 | Paid APIs; add as a connector when you pick a provider |
| Text behind the head via Gemini Omni video-to-video restyle | Nishant Chahar | #1 7:51–8:20 | Paid; it's a per-clip restyle the plate overlay can't do |
| DaVinci Resolve Studio via its AI/MCP connection | Nishant Chahar; Ali Abdaal | #1 2:12; #4 9:58–10:54 | Ali rated it 3/10 for the A-cut, and Studio costs about $295 |
| "AEU" skill: MP4 → editable After Effects project | 100x Engineers | #3 7:20–7:38 | Third-party skill linked in their description; install separately if you finish in After Effects |
| Custom MCP that drives Premiere Pro | 100x Engineers | #3 7:40–8:26 | Useful if you finish in Premiere; out of scope for an ffmpeg pipeline |
| Higgsfield "Katana" paid connector to recreate an edit | Damini Tripathi | #5 14:14–15:07 | Paid connector; an alternative pipeline, not a step in this one |
| FireCut for the A-cut | Ali Abdaal | #4 32:26–32:42 | A Premiere/Resolve plugin; `a-cut` covers the same job in code |

## Transcript caveats

- Some names are garbled in the auto-captions and haven't been guessed at:
  the free Mac editor Nishant names at 2:20 ("Palmare/Palmir Pro"), two of
  his edit-style names at 5:11–5:20 ("paper drawer", "guard list"), and one
  video model at 7:41 ("our flow 3").
- Aasil says best takes were judged on "five things" at 2:44 but lists four
  (complete, pace, loudness, eye-line).
- Video 2's transcript never says the creator's name; it's matched by the
  YouTube metadata for that link.
