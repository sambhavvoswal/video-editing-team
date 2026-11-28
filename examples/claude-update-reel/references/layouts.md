# Layout menu (1080×1920, 30 fps)

Safe zones for every layout: nothing in the top 168 px; captions in the band y 1180–1450; no text or UI detail under the right action rail (x > 960); nothing important below y 1536 (app caption/username UI). Read `config/ui_zones.json` for the full per-app zones.

Switch layouts on a spoken word. A switch counts as the "visual change" for the 1.5–3 s rhythm. Each switch gets a whoosh (style.md).

| id | name | use it for |
|---|---|---|
| `face` | (a) full-face talking head | hook, opinion, the catch, CTA |
| `split` | (b) split screen | demoing while talking: command + reaction |
| `pip` | (c) floating face window | UI is the star, face stays present |
| `float_ui` | (d) floating UI window | one key UI moment over your face |
| `zoom_follow` | (e) UI zoom-follow | a typed command or a result line |
| `brand_bg` | (f) official Anthropic footage behind | the "Anthropic just launched…" line |
| `explainer` | (g) animated explainer plate | how it works: a pipeline or diagram |
| `behind` | (h) text-behind-head hook | frame-0 hook word/number |

## (a) `face`: full-face talking head
- Face shot filled to 1080×1920. Landscape source → crop to 9:16 centred on `face.json`, eyes at ~1/3 height (y ≈ 640). **Never letterbox a face** (the #1 mistake in the creator audit).
- Jump cuts alternate zoom 1.00 ↔ 1.07; punch-in 1.10–1.15 on emphasis words; slow +4% push over the beat.
- Word captions at y ≈ 1370.

## (b) `split`: screen top, face bottom
- Top panel: y 0–1056 (55%), screen recording scaled to cover, cropped to the `screen_marks` box of the moment (keep text ≥ 28 px on the final frame; zoom in if smaller).
- Divider: 6 px accent bar at y 1056–1062.
- Bottom panel: y 1062–1920 (858 px), face crop from `face.json`, eyes at 1/3 of the panel (y ≈ 1350). Captions stay in the band, at y ≈ 1200–1260 just under the divider, with a dark text stroke so they read over the face panel.
- Top 168 px of the screen panel is covered by app UI: put no needed UI there, shift the crop down.
- Enter: panels slide in from top/bottom (0.35 s, power3.out). Exit: hard cut.

## (c) `pip`: screen full-bleed, face in a floating window
- Screen recording full-bleed, scaled/zoomed so the relevant UI fills the frame (vertical crop of a landscape recording; zoom 1.3–2.2× typical).
- Face window: 380×380 circle or 380×480 rounded rect (radius 36), 4 px white border at 85%, shadow `0 18px 40px rgba(0,0,0,.45)`.
- Default spot: bottom-left, x 48, top y 1180 − height − 24 (sits above the caption band). Alternate spot: top-left at y 200.
- If the window would cover the `screen_marks` box, slide it to the other corner (0.4 s, power2.inOut) with a pop SFX.
- Captions stay in the band, to the right of the window if it's at bottom-left (x 460–940) or full width if it's at the top.

## (d) `float_ui`: lifted UI window over the face shot
- Background: the face shot, blurred 18 px and darkened 45%, OR `brand_bg` footage.
- Window: crop of the screen recording (`box` from `screen_marks.json`), width 920–960, centred at x 540, top ≥ 300, radius 28, 1 px border white 12%, shadow `0 30px 60px rgba(0,0,0,.5)`. Optional fake title bar (36 px, three dots) only for terminals.
- Motion: pops in (scale 0.92→1, 0.35 s, back.out), then a slow push 1.00→1.08 for the rest of the beat.
- Good for: the one command (`/ship`), the PR page, the "Esc to cancel" line.

## (e) `zoom_follow`: zoom onto the cursor / typed command
- Crop-zoom inside the screen recording to the `box`, 1.6–2.5×, eased 0.5 s, held while the line is spoken, then ease back or cut.
- Pair with keyboard-click SFX while text is being typed. Highlight the key token with an accent underline drawn left to right (0.3 s).
- Never zoom so far that text is blurrier than the source; if the recording is 1080p, cap at ~2×.

## (f) `brand_bg`: official Anthropic footage as background
- Source: Anthropic's own launch video or launch page (YouTube channel @anthropic-ai, anthropic.com/news). Download only what's needed, keep the file in `<ep>/hf/assets/brand/`, note the URL in `research.md`.
- Treatment: blur 12–20 px, darken 40–55%, desaturate ~20%. It sits **behind** a `float_ui` window or behind the creator cutout (`behind` style). Never the main picture.
- Limits: ≤ 3–4 s per use, ≤ ~20% of the runtime in total, **never its audio**.
- Credit: "Video: Anthropic" in 26 px Segoe UI, white 70%, top-left at x 60, y 180 (inside the safe zone), visible for as long as the footage is.
- Why the limits: copyright and Instagram/YouTube originality checks (reposted footage gets less reach). Transformative use (blurred, under your commentary, short, credited) is the safe pattern; if a platform flags it, swap to a screenshot of the launch page.

## (g) `explainer`: animated explainer plate
- Full-screen HyperFrames plate in one of the Tech-Reels looks: whiteboard (`examples/tech-reels/BRAND.template.md` "Whiteboard Room") or GitHub-dark (`examples/tech-reels/skills/github-reel`). Pick one look per episode.
- One diagram that grows step by step, each step on its spoken word (e.g. /ship: Commit → PR → Review → Watch → you merge).
- Face stays in a `pip` circle (300 px) bottom-left so the speaker never disappears.
- Diagram lives in y 260–1150; captions in the band below.

## (h) `behind`: text behind the head
- From `captionated-engaging-edit` (`behind` beat): background footage → huge word/number → speaker cutout on top (`npx hyperframes remove-background` on the first ~3 s → `hf/<name>.webm`).
- `"split": ["CLAUDE", "SHIP"]` puts the halves either side of the head, using `face.json` for the gap.
- Impact-bass SFX as the word lands. Use it for frame 0 only.
