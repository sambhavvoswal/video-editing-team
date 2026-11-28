# Locked style: Claude updates series (v1, 2026-11-26)

Change only when the user asks.

## Palette
| token | value | use |
|---|---|---|
| ink | `#111113` | card backgrounds (at 78% opacity), text strokes |
| paper | `#F5F4EF` | caption text, window borders |
| accent | `#C6F432` (electric lime) | current caption word, dividers, underlines, one key number per frame |
| warn | `#FF5A4E` | strikes, limits, "won't do" |
| ok | `#3DDC97` | checks |

Why lime and not orange: Anthropic's own brand uses a warm terracotta/clay orange (around `#D97757`) on cream. Copying it makes the reel look official (trademark and impersonation risk) and blends into the Anthropic footage we show behind. Lime pops against that warm footage and against dark terminals, and reads as "independent creator".

Don't use Anthropic's logo as our own mark; show it only where it appears in their footage or as a small source badge.

## Type
- Display / hook / slam: **Archivo Black** (SIL OFL, Google Fonts), 110–160 px, uppercase.
- Captions: **Segoe UI Black** (`seguibl.ttf`, a Windows system font: not redistributable, so it's not in this repo; elsewhere use Inter Black, SIL OFL), 66 px.
- Labels / credits: Segoe UI Bold (`segoeuib.ttf`), 26–34 px.
- Terminal/code text inside graphics: the screen recording's own font; for drawn code use `JetBrains Mono` via registry/Google Fonts.
- Impact (`impact.ttf`) is allowed only for a single `slam` word.

## Captions (one template, every reel)
- Adapted from `captionated-engaging-edit`: word-by-word timing, **3 words per group**, never across a sentence end.
- Current word in accent lime, scale 1.06, 0.08 em side margin; other words paper `#F5F4EF`, 3 px ink stroke + soft shadow.
- Position: centre at y ≈ 1370 in `face`; y ≈ 1230 in `split`; band 1180–1450 always.
- Lead the audio by 3 frames (fixes the late-caption habit).
- Hide captions during `slam`, `behind` and anything that repeats the spoken words.

## Cards and windows
- Cards: ink at 78%, 2 px paper border at 15%, radius 32, shadow `0 18px 40px rgba(0,0,0,.45)`.
- Floating windows (UI / face): radius 28–36, 4 px paper border at 85% (face) or 1 px at 12% (UI).
- Icons drawn in CSS/SVG (check, cross, numbered circle), no emoji.

## Motion
- Visual change every 1.5–3 s. Alternate jump-cut zoom 1.00 ↔ 1.07, punch-ins 1.10–1.15 on emphasis.
- Entrances 0.3–0.4 s power3.out / back.out; layout switches 0.35 s; no fade-and-slide-up text.
- Underlines draw left to right in 0.3 s.

## Sound
- Whoosh on every layout switch (−16 to −19 dB).
- Keyboard clicks under typed commands (−18 dB).
- Pop on PiP moves and window entrances (−14 dB).
- Impact-bass on the hook word and the payoff (−9 to −12 dB).
- Music: tech/lo-fi bed, ducked under every word (`music.py`), voice over music ≥ 12 dB.
- Master −16 LUFS, −1.5 dBTP. Never the audio from Anthropic's footage.

## End card
Last 2–3 s: face + CTA bubble ("Comment <KEYWORD>" or "Follow for every Claude update"), the user's handle in Archivo Black. Never promise a day or time for the next post.
