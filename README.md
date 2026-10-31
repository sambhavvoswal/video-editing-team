# video-edit-team

A video-editing "team" built from Claude Skills, each one a specialist role that
hands its output to the next. The team is orchestrated inside Claude Code (or
any Claude Agent SDK runner) via `.claude/skills/`, and does the actual media
work through external connectors and frameworks: `ffmpeg`/`ffprobe` for
encoding and inspection, a transcription API (OpenAI Whisper by default) for
speech-to-text, and plain JSON for the edit decision list (EDL) that passes
state between roles.

## The team

Each skill below lives in `.claude/skills/<name>/SKILL.md` and is invoked as
`/`-command inside Claude Code, or loaded by name through the Agent SDK.

| Skill | Role | Reads | Writes |
|---|---|---|---|
| `ingest` | Logs raw footage: probes every file with `ffprobe`, transcribes audio | `footage/*.mp4` | `project/metadata.json`, `project/transcript.json` |
| `story-editor` | Picks the clips/ranges that tell the story, from the transcript + a brief | `project/transcript.json` | `project/edl.json` |
| `rough-cut` | Concatenates the EDL's clips into one timeline with `ffmpeg` | `project/edl.json` | `output/rough_cut.mp4` |
| `caption-editor` | Generates an `.srt` from the transcript and burns it into the cut | `project/transcript.json`, `output/rough_cut.mp4` | `output/captioned.mp4` |
| `color-audio` | Applies a basic color/level pass and loudness normalization | `output/captioned.mp4` | `output/final.mp4` |
| `qa-reviewer` | Checks the final file against spec (duration, resolution, loudness) | `output/final.mp4` | `project/qa_report.json` |

The handoff format between skills is the EDL (`project/edl.json`): a list of
`{source, start, end}` clips, built up and annotated as it moves through the
pipeline. See `config/example_edl.json` for the shape.

## External connectors

- **ffmpeg / ffprobe** — must be installed and on `PATH`. Everything that
  touches a video file shells out to one of these.
- **Transcription** — `scripts/transcribe.py` calls OpenAI's
  `audio/transcriptions` endpoint. Set `OPENAI_API_KEY` (see `.env.example`).
  Swap in another provider by replacing `transcribe_audio()`; the rest of the
  pipeline only depends on the `transcript.json` shape it returns.
- **Storage** — footage in/out is local (`footage/`, `output/`) by default.
  To pull from or push to cloud storage, wire a sync step (e.g. `rclone`,
  `aws s3 sync`) before `ingest` and after `qa-reviewer` — not included here
  so the repo stays provider-agnostic.

## Layout

```
.claude/skills/        Claude Skill definitions, one per team role
scripts/                Python implementations the skills call into
config/                 EDL schema/example, pipeline defaults
project/                Working state for a given edit (metadata, transcript, EDL) — gitignored
footage/                Raw input media — gitignored
output/                 Rendered output media — gitignored
tests/                  Unit tests for the non-media logic (EDL, SRT, QA thresholds)
```

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in OPENAI_API_KEY
```

Requires `ffmpeg` and `ffprobe` on `PATH` (`brew install ffmpeg` /
`apt install ffmpeg`).

## Running the pipeline by hand

```bash
python scripts/probe.py footage/*.mp4 > project/metadata.json
python scripts/transcribe.py footage/*.mp4 > project/transcript.json
# story-editor skill produces project/edl.json from the above
python scripts/assemble.py project/edl.json output/rough_cut.mp4
python scripts/captions.py project/transcript.json output/rough_cut.mp4 output/captioned.mp4
python scripts/color_audio.py output/captioned.mp4 output/final.mp4
python scripts/qa.py output/final.mp4 > project/qa_report.json
```

Inside Claude Code, the equivalent is running `/ingest`, `/story-editor`,
`/rough-cut`, `/caption-editor`, `/color-audio`, `/qa-reviewer` in order,
letting each skill call the matching script.

## Tests

```bash
python -m unittest discover -s tests
```
