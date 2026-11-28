# Brand and series formats (template)

> Copy to `content/BRAND.md` and fill in the `<...>` parts. Once you approve a pilot reel, write
> "Style LOCKED v1 (<date>)" at the top: from then on every reel copies the template and changes only the copy.

## Account
- Name: `<YourBrand>`, handle `<@yourhandle>`. Logo: `assets/brand/brand-mark.png`.
- Persona: `<who is talking, e.g. "an engineer learning in public">`. Never claim experience you don't have.
- Language, voice: `<TTS voice + speed>`, the same voice on every reel.
- CTA: "Follow for the series". Never promise a day, date or time for the next post.

## Look A: "Whiteboard Room"
The medium is a real whiteboard. Every look decision comes from it:
- **Board** `#F3F4F1`, ghost-erasure smudges at ~1.5% opacity. No grid, no gradient.
- **Marker ink** `#1C2330` for every line and every word to be read.
- **Accent marker**: red `#D23A2E` or blue `#1F5FD1` (one per series). One accent use per frame.
- **Sticky note** `#FFD84D`, 1.5° tilt, contact shadow `0 10px 18px rgba(28,35,48,.18)`. It carries the question and
  the takeaway; never more than one on screen.
- **Type**: `Kalam` 700 for handwritten labels; `Archivo Black` 96–140 px for hero numbers; captions Archivo Black 58 px.
- **Motion from the medium**: strokes draw on (stroke-dashoffset, 0.35–0.6 s); stickies slap on (scale 1.12→1,
  rotate 4°→1.5°); wrong answers get a red strike drawn left to right in 0.3 s; scene changes are an eraser wipe
  (0.45 s clip-path sweep). Nothing fades and slides up.
- Text reveals left to right with a clip-path starting at `inset(-20% 103% -20% -2%)` (less than 103% leaks ink specks).

## Look B: GitHub dark
A dark, Primer-like UI built by `github-reel`: repo header `<yourbrand> / <series-repo>`, issue cards, timelines,
CI checks, diffs, a terminal, warning banners, a profile card whose Follow button flips to Following.
Never draw the GitHub logo or Octocat. Colours mean what they mean: red for bad news, green only for genuinely good news.

## Shared spec
- 1080×1920, 30 fps, h264/aac, 30–60 s (a news roundup may run to ~75 s).
- Safe zones: nothing in the top 168 px; captions in the 1180–1320 band; nothing right of x = 960.
- Frame 0 is the hook: the question or the headline number is already on screen.
- Every on-screen element is anchored to a spoken phrase (`at("phrase")`), so a new VO re-times the whole reel.
- Audio: VO at full level, music bed ~0.14 under it, a pop on sticky slaps, a whoosh on wipes. Loudnorm −15 LUFS, −1.5 dBTP.
- Cover = frame 0.

## Series formats (examples from the original account)
| Series | Beats |
|---|---|
| Interview room (45–60 s) | hook (the scenario on a sticky) → trap (the common answer, struck) → strong answer as ONE growing diagram → the senior signal → CTA |
| Deep dive (40–50 s) | surprising consequence → mechanism, one object animated step by step → "who uses this today" → CTA |
| Repo of the Day (40–50 s) | About card as the hook ("stats as of <date>") → how it works (from the README) → try it (the README's real commands) → honest notes (the repo's own caveats) → CTA |
| Weekly news (55–75 s) | "<N> stories you missed" → 10–15 s per story: number, one-line mechanism, why it matters → CTA |

## Sourcing rules
- Primary sources only (official docs, RFCs, READMEs, vendor statements). Other creators' posts are leads, never sources.
- News: a vendor statement or ≥ 2 independent reports, paraphrased and attributed, "as of <date>" on each story.
- A claim you can't verify is cut.

## Caption template
```
<hook line, ≤ 125 chars so it shows before "more">

<3–5 short lines of value>

Comment <KEYWORD> and I'll send you <asset>.
#<5–8 hashtags>
```
