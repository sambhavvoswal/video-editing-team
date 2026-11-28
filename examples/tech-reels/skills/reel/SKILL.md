---
name: reel
description: Produce one faceless explainer reel end to end (research, script, TTS, HyperFrames build from the locked template, check, render, caption) and stop for approval. Use for "/reel <id>", "/reel next", or "make today's reel".
---

# /reel: from an idea to an approval-ready MP4

Arguments: a reel id from `content/calendar.json`, `next` (the earliest `planned` item), or an ad-hoc topic.

## Steps
1. **Load.** Read `CLAUDE.md`, `content/BRAND.md` and the calendar item.
2. **Research.** Verify the mechanism against primary sources (official docs, RFCs, READMEs, engineering blogs).
   Write `reels/<id>/research.md` with 3–6 links and every number you'll show. Can't verify it → cut it.
3. **Script.** `reels/<id>/script.md`: a timed beat table (start, end, VO, on-screen text, visual) in the series format
   from BRAND.md. VO ≤ 2.5 words/s, on-screen text ≤ 5 words per line. Pick a comment KEYWORD.
4. **Build.** Load the `hyperframes` skill and follow its contract, with these house overrides:
   - Copy the locked template (`templates/whiteboard/` → `reels/<id>/`), or for the GitHub look follow `github-reel`.
     Change only the copy, the `at("…")` anchors and the diagram.
   - Search `hyperframes-registry` before hand-building captions, code blocks or transitions.
   - VO: write `assets/vo/vo.txt`, run TTS, then transcribe for word timings (`npx hyperframes transcribe … --json`).
     When the word counts match, swap the transcript's words for the script's words by position (ASR mishears
     jargon: "auth" → "off").
   - `node build.mjs` regenerates every scene and caption from `assets/vo/words.json`.
5. **Check.** `npx hyperframes check --json` (fix every error), `npx hyperframes snapshot --review`, write `REVIEW.md`.
   Confirm the hook is on frame 0 and nothing breaks the safe zones.
6. **Render.** `npx hyperframes render` → `reels/<id>/out/<id>.mp4`, then
   `ffmpeg -i X.mp4 -c:v copy -af loudnorm=I=-15:TP=-1.5:LRA=7 -c:a aac -b:a 192k <id>.mp4` (raw renders land near −21 LUFS).
   Cover: frame 0 → `out/<id>-cover.jpg`.
7. **Caption.** `reels/<id>/caption.md` from the BRAND.md template.
8. **Hand off.** Set the calendar status to `awaiting_approval`, send the MP4 + caption to the user, ask
   "Approve <id>?". **Never post** without an explicit yes for that exact reel.
