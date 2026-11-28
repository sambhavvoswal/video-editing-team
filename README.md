# video-edit-team

A video-editing team built from Claude Skills. Each skill is one specialist
role; a `director` skill runs them in order and stops at review checkpoints.
The media work happens in external tools: `ffmpeg`/`ffprobe` for cutting,
compositing, mixing, analysis and rendering; local Whisper (or OpenAI's API)
for word-timed transcripts from the audio; and HyperFrames for
motion graphics.

The workflow is distilled from five creators' videos on editing with Claude.
[REFERENCES.md](REFERENCES.md) shows which idea came from whom, with
timestamps, and where it lives in this repo.

## Showcase: one base, two series

The team is a base, not a finished product. Each series it edits is a small **pack** in [`examples/`](examples/):
series rules, one orchestrating skill, a layout/style spec and a template. Two packs ship, and both made published reels.

```mermaid
flowchart TB
  subgraph CORE["Core team: .claude/skills + scripts/"]
    direction LR
    P1["1 prep<br/>probe · watch · prep · transcribe"] --> P2["2 plan<br/>a-cut · verify (gate 1) · storyboard"]
    P2 --> P3["3 build<br/>face track · plates · motion · music · SFX"]
    P3 --> P4["4 merge<br/>composite · captions · mix · master"]
    P4 --> QA["QA (gate 2)<br/>then human approval"]
  end
  CU["Pack: claude-update-reel<br/>talking head + screen recording<br/>fact check · hooks · 8 layouts · locked style"]
  TR["Pack: tech-reels<br/>faceless TTS explainers<br/>Whiteboard + GitHub looks · /reel · generator"]
  CORE -- "cut, face, captions, master, QA" --> CU
  CORE -- "word anchors, gates, HyperFrames" --> TR
  TR -- "explainer looks" --> CU
  CU --> V1(["Claude update reel"])
  TR --> V2(["Whiteboard explainer"])
  TR --> V3(["Repo spotlight"])
```

[![Three demo reels](docs/media/showcase.png)](https://github.com/sambhavvoswal/video-editing-team/releases/tag/showcase-v1)

| Demo | Pack | What to look for |
|---|---|---|
| [AI feature update, EP02](https://github.com/sambhavvoswal/video-editing-team/releases/download/showcase-v1/claude-update_EP02_advisor_faceblur.mp4) | `claude-update-reel` | split screen, PiP, floating UI, explainer plate, word-timed captions. **The creator's face is blurred for privacy reasons**; the reel was edited with it visible. |
| [Whiteboard explainer](https://github.com/sambhavvoswal/video-editing-team/releases/download/showcase-v1/tech-reels_whiteboard_DD001.mp4) | `tech-reels` | marker strokes drawing on, sticky slaps and eraser wipes, all on the voice's words |
| [Repo spotlight](https://github.com/sambhavvoswal/video-editing-team/releases/download/showcase-v1/tech-reels_github-look_ROTD001.mp4) | `tech-reels` | the GitHub-look generator built from one `reel.json` |

Want a pack for your own series? [`docs/make-your-own-pack.md`](docs/make-your-own-pack.md).
An independent project: not made, endorsed or reviewed by Anthropic, and no Anthropic footage ships in this repo.

## How it works

Claude can't watch video, so it sees through **contact sheets** of sampled
frames (`watch`) plus a **word-timed transcript** and **loudness**. The edit
runs in four phases; everything inside a phase runs in parallel:

```
1 prep    style-learner / creator-clone  ║  ingest  ║  transcript-reader
2 plan    a-cut + gate 1 (picture lock)  ║  story-editor  ║  audio-expert: pick track, beats
3 build   take-geometry → motion-plates  ║  motion-designer  ║  audio-expert: fit + duck  ║  sound-designer
4 merge   composite → caption-editor     ║  mix.py (voice + music + SFX)
          └──────────► color-audio (grade + master) ► qa-reviewer (gate 2)
```

Plates, camera moves, music ducking and sound effects are all anchored to the
**spoken word** (its source timestamp), not to a timeline position. That is
what lets the four build lanes run at once without waiting on each other -
they share one map, `edl.json` - and it means re-cutting and re-running the
renders moves every graphic, move and sound with its word.

## The team

| Skill | Role | Main output |
|---|---|---|
| `director` | Runs the pipeline, scopes the job, owns the checkpoints | `project/brief.md` |
| `ingest` | Metadata, first look at frames | `project/metadata.json` |
| `transcript-reader` | Word-timed transcript from the audio (local Whisper), onsets snapped; reads hook, pauses, fillers, emphasis | `project/transcript.json`, `project/reading.json` |
| `watch` | Contact sheets (optionally gridded) so Claude can see | `project/watch/<name>/sheet_*.png` |
| `style-learner` | Learns a style from a reference video or images, proves it with test stills | `styles/<name>.md` |
| `creator-clone` | Builds a measured, mixable profile from a creator's feed, asks which parts you like, then clones only those; can blend several creators | `styles/<name>.json`, `styles/<name>.picks.json` |
| `a-cut` | Silences, false starts, retakes out; best take per line; handles. Verifies the EDL against the sources before rendering | `project/edl.json`, `project/takes.md`, `output/a_cut.mp4` |
| `story-editor` | Line-by-line storyboard: anchor word, visual, layout | `project/storyboard.md` |
| `take-geometry` | Where the face is: a measured face track plus a 4x4 grid for hands and objects | `project/face.json`, `project/safe_zones.json` |
| `motion-plates` | 3–8 s transparent plates built in HyperFrames, previewed as stills, rendered and alpha-checked by `plates.py` | `plates/*.mov`, `project/plates.json` |
| `motion-designer` | Punch-ins, pushes and shakes on the cut itself, anchored to words | `project/motion.json` |
| `audio-expert` | Picks the music, finds its beats, starts it so emphasis lands on beats, ducks it under the voice | `project/beats.json`, `project/music.wav` |
| `sound-designer` | SFX cue sheet anchored to the storyboard's words, one SFX stem | `project/sfx.json`, `project/sfx.wav` |
| `composite` | Applies the moves, then places plates over the A-cut at their words | `output/composited.mp4` |
| `caption-editor` | Captions retimed through the cut, sentence or word-by-word | `output/captioned.mp4` |
| `color-audio` | Mixes voice + music + SFX (`mix.py`), previewed restrained grade, -16 LUFS master | `project/mix.wav`, `output/final.mp4` |
| `qa-reviewer` | Spec, true peak, flash frames, frozen picture, A/V drift, graphics off the face, what it did *not* check, frame-by-frame visual review | `project/qa_report.json` |
| `clip-finder` | Long video in: scored short-form candidates, then the picks cut to 9:16 with the crop following the face | `project/clips.json`, `output/clip_*.mp4` |

## Two gates

An edit is checked twice, by the two stages that can see different things:

1. **The editor, before rendering.** `a-cut` runs `scripts/verify.py` over the
   EDL. Asking ffmpeg for footage past the end of a source is not an error — it
   returns a short segment, or holds the last frame while the audio runs on. The
   cut then stops matching the EDL, and since `composite` and `caption-editor`
   take their offsets from `Edl.timeline()`, every graphic after that clip lands
   in the wrong place with nothing to flag it. `a-cut` is the last stage holding
   the sources, so it is the only one that can catch this. `assemble` enforces
   the check itself and confirms the rendered file is the planned length.
   After a re-cut, `verify.py --cues` also fails any plate, move or sound
   effect whose anchor word was cut, rather than letting it drop quietly.
2. **QA, after rendering.** `scripts/qa.py` measures the finished file cold, with
   no reference to the plan: duration, resolution, loudness, true peak, flash frames,
   `frozen_spans` (picture stopped while the file plays on) and
   `audio_minus_video_seconds`.

Neither substitutes for the other. Fix the render when a gate fails; don't
loosen `config/qa_spec*.json` or the verify margin to get a pass.

## Setup

macOS / Linux:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # only for --engine openai: fill in OPENAI_API_KEY
```

Transcription runs locally with Whisper: `pip install openai-whisper` (it
pulls in PyTorch, so it lives outside `requirements.txt`). Run
`transcribe.py` with whichever Python has it. Without Whisper, set
`OPENAI_API_KEY` and it uses the API instead.

Windows (PowerShell). A venv puts its activate script in `Scripts\`, not
`bin\`, so the line above fails with "No such file or directory":

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # only for --engine openai
```

On Git Bash use `source .venv/Scripts/activate` instead.

You also need:
- `ffmpeg`/`ffprobe` on `PATH` — `brew install ffmpeg` (macOS),
  `apt install ffmpeg` (Debian/Ubuntu), `winget install Gyan.FFmpeg`
  (Windows). Open a new shell afterwards so the updated `PATH` is picked up;
  check with `ffmpeg -version`. Without it every script fails and the
  integration tests silently skip.
- Node 22+ for HyperFrames, which renders the motion plates
  (`npx hyperframes doctor` checks it; add its skills with
  `npx skills add heygen-com/hyperframes`). Remotion produced identical
  plates in a side-by-side test but isn't wired in; see the `motion-plates` skill.
- Optional, for face tracking (`face_track.py`, `face_check.py`, `reframe.py`):
  `pip install opencv-python-headless` and OpenCV's YuNet model (MIT):
  ```bash
  curl -L -o models/face_detection_yunet_2023mar.onnx \n    https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx
  ```

## Running it

In Claude Code, put footage in `footage/` and ask for an edit; `director`
takes it from there. To run steps by hand:

```bash
# 1 prep
python scripts/probe.py footage/take1.mp4 > project/metadata.json
python scripts/watch.py footage/take1.mp4 project/watch/raw --fps 1
python scripts/transcribe.py footage/take1.mp4 --language en > project/transcript.json
python scripts/read_transcript.py project/transcript.json > project/reading.json
# 2 plan
python scripts/takes.py project/transcript.json footage/take1.mp4 --loudness
python scripts/verify.py project/edl.json              # gate 1, exits non-zero on a bad EDL
python scripts/assemble.py project/edl.json output/a_cut.mp4
python scripts/beats.py music/track.mp3 > project/beats.json
# 3 build (four lanes, in parallel)
python scripts/face_track.py output/a_cut.mp4 project/face.json
python scripts/watch.py output/a_cut.mp4 project/watch/geometry --grid
# motion-plates: one HyperFrames project per plate in plates/src/, listed in project/plates.json
python scripts/plates.py project/plates.json --stills                    # contact sheet for approval
python scripts/plates.py project/plates.json --match output/a_cut.mp4   # render + alpha/length/fps check
python scripts/motion.py project/edl.json project/motion.json --preview output/a_cut.mp4 project/motion_preview.png
python scripts/beats.py music/track.mp3 --align project/edl.json project/reading.json > project/beats.json
python scripts/music.py music/track.mp3 project/edl.json project/transcript.json project/music.wav --start <suggested_start>
python scripts/sfx.py project/edl.json project/sfx.json project/sfx.wav
# 4 merge (picture and sound in parallel)
python scripts/composite.py output/a_cut.mp4 project/edl.json project/plates.json output/composited.mp4 --motion project/motion.json
python scripts/captions.py project/transcript.json project/edl.json output/composited.mp4 output/captioned.mp4 --words 3
python scripts/mix.py output/a_cut.mp4 project/mix.wav --music project/music.wav --sfx project/sfx.wav
python scripts/color_audio.py output/captioned.mp4 project/grade_preview.png --preview
python scripts/color_audio.py output/captioned.mp4 output/final.mp4 --audio project/mix.wav
python scripts/face_check.py output/overlay.mov project/face.json --camera project/camera.json > project/face_report.json
python scripts/qa.py output/final.mp4 --face-report project/face_report.json > project/qa_report.json   # config/qa_spec.reel.json for 1080x1920
# then the flavour menu: offer upgrades from the skills and styles, build only what the user picks
```

Long recording instead of a scripted take? `clip-finder` first:

```bash
python scripts/clips.py project/transcript.json --min 20 --max 60 > project/clips.json   # Claude scores, the user picks
python scripts/reframe.py footage/long.mp4 project/face.json output/clip_01.mp4 --start <s> --end <e>
```

## Layout

```
.claude/skills/   one SKILL.md per team role
scripts/          the tools the skills call (edl, media, audio, watch, silence, takes, verify,
                  assemble, scene_stats, composite, motion, captions, beats, music, sfx,
                  mix, color_audio, qa, probe, transcribe, read_transcript, style_probe,
                  style_mix, plates, ui_zones, readability, face_track, face_check, clips, reframe)
config/           brief template, QA specs (16:9 and reel), example EDL
styles/           learned style docs, local only (gitignored); _template.md ships
footage/ project/ plates/ output/   working media and state; dirs are tracked, contents gitignored
models/           downloaded models (YuNet face detector), gitignored; see Setup
tests/            unit tests + ffmpeg integration tests on generated media
examples/         packs: the core customised for a series (claude-update-reel, tech-reels)
docs/             make-your-own-pack guide, showcase media
```

`scripts/blur_faces.py` blurs every face in a finished video, for sharing a demo without showing who's in it
(the showcase's EP02 demo was made with it). Check the contact sheet it writes before you share the file.

## Tests

```bash
python -m unittest discover -s tests
```

The integration tests generate their own media with ffmpeg and are skipped if
ffmpeg isn't installed.

Rendering real plates through HyperFrames takes about 30 s, so those tests are
opt-in: `RUN_HYPERFRAMES=1 python -m unittest tests.test_plates`.
