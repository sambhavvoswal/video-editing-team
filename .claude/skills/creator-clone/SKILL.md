---
name: creator-clone
description: Builds a measurable, mixable style profile for a creator from their Instagram or YouTube link, asks which parts of the style the user actually likes (grade, pacing, typography, sound and so on), then edits with only those parts, from one creator or a blend of several. Use for "edit like @handle", "copy this creator's style", "mix creator A's pacing with creator B's grade", or when given a social profile/reel URL as a style reference.
---

# creator-clone

Turn a creator's public feed into a profile you can measure, argue with, and
blend with other creators'. `style-learner` describes one reference in prose;
this builds a corpus and reduces it to numbers so profiles can be compared and
mixed as the library grows.

Never present a profile built from fewer than ~8 clips as settled.

## 1. Collect the corpus

Individual Instagram reels download fine with **no login and no cookies**. Only
the profile/user extractor is broken - a failure there says nothing about
whether the reels are reachable, so go straight to per-reel URLs.

Get the shortcodes from the browser, on `instagram.com/<handle>/reels/`:

```js
JSON.stringify([...document.querySelectorAll('a[href*="/reel/"]')]
  .map(a => ({u: a.getAttribute('href'), v: (a.innerText||'').trim()})))
```

That returns the view count per tile too. Keep it - outliers are the whole
point of step 5. Scroll to load more than ~12. Skip shortcodes longer than ~30
characters; those are collab/share IDs and fail.

```bash
yt-dlp --write-info-json -o "%(id)s.%(ext)s" "https://www.instagram.com/reel/<CODE>/"
```

Do not try `--cookies-from-browser chrome` (app-bound encryption since Chrome
127), and do not try to read signed CDN URLs out of the page - the browser tool
blocks them by design, `fetch()` fails CORS, and a reel page holds ~30 `.mp4`
URLs because the viewer preloads its neighbours, so the first match is rarely
the reel you want.

## 2. Measure

```bash
python scripts/style_probe.py reference/<creator>/ --creator <handle> \
    --threshold 0.15 --out styles/<creator>.json
```

**Check the threshold before trusting any pacing number.** The 0.3 default is
tuned for hard cuts and silently reports *zero* cuts on editors who favour
dissolves, whip-pans and speed ramps. Sweep it first:

```bash
for th in 0.3 0.15 0.08 0.04; do \
  echo -n "$th: "; ffmpeg -nostats -i clip.mp4 -an \
    -vf "select='gt(scene,$th)',showinfo" -f null - 2>&1 | grep -c pts_time; done
```

If the count moves sharply between 0.3 and 0.15, the editor is using soft
transitions - use 0.15 and record that you did. Confirm against a contact sheet
rather than picking the number that looks nicest.

## 3. See it

Contact sheets per clip (`scripts/watch.py --fps 2`) are for detail. For the
corpus, build one overview where **each row is one clip** - 8 evenly spaced
frames per clip, padded to a common size, then `tile=8xN`. One image tells you
the subject range, palette and aspect habits at a glance.

Title cards must be read from single frames at full size. Tiled text is
unreadable, and typography is usually the most imitable thing a creator has.

## 4. Find the modes, and refuse to average them

`style_probe` groups clips into contemplative / narrative / montage / strobe by
cuts per minute. Editors switch between a few tempos; the mean of those tempos
is one the creator never used. Report the modes and their share of runtime, and
make the user pick one before editing.

Watch for a split between share-of-clips and share-of-runtime - "most of the
runtime is held shots, but the fast cutting is all front-loaded in the hooks"
is a real finding and a common one.

## 5. Read the outliers, not just the average

Pull the view counts from step 1. A post that outperforms the baseline by 50x
is worth isolating - but check what it actually is before crediting the edit.
In the one corpus profiled so far the top post by views was the *least* edited
thing in the sample: event coverage that travelled on the event's reach, not
the cutting. Say so when that is the case.

## 6. Ask what the user actually likes

Nobody likes everything about a creator, and cloning all of it just makes a
copy. Before writing up or editing, find out which parts the user wants to
borrow. Only the parts they pick get cloned.

**The aspect list.** 16 aspects in four groups of four. This matches
`AskUserQuestion` exactly: up to 4 questions, up to 4 options each.

| Group | Aspects |
|---|---|
| Look | Colour grade · Lighting & exposure · Framing & aspect ratio · Camera movement |
| Cut | Pacing & cut rhythm · Transitions · The hook (first 3s) · Structure & story arc |
| Text & graphics | Typography · Text placement & layout · Captions / subtitles · Motion graphics & overlays |
| Sound | Music choice · Sound effects · Voice & delivery · Audio mix & dynamics |

**Filter before asking.** Use what steps 2-5 found to rank the aspects:

- Drop any aspect the creator doesn't really use (no on-screen text means no
  Typography option; no voice means no Voice option). If a group then has
  fewer than 2 options, merge it into another question or skip it.
- Mark the 3-5 strongest aspects with `(stands out)` at the end of the label,
  and put them first in their group.
- Give every option a one-line description with the evidence, for example
  "Warm golden-hour, low saturation (sat ~18)" or "Strobe cuts at ~190/min in
  hooks". The user should be able to choose without opening the profile.

**Ask.** One `AskUserQuestion` call with `multiSelect: true` on every
question, phrased like "Which parts of @handle's look do you want to borrow?".
The built-in "Other" box is where the user adds anything not on the list or
explains what they mean. Say so in the first question, for example: "Pick
any, or use Other to describe something else you like." Then ask in plain
text whether they want to add more detail about anything they picked ("the
grade, but not that dark") before you go on.

If the user picks nothing at all, ask what drew them to this creator before
going further. Don't clone everything by default.

**Record the picks** in `styles/<creator>.picks.json`:

```json
{
  "creator": "<handle>",
  "asked": "YYYY-MM-DD",
  "picked": ["colour_grade", "pacing", "typography"],
  "not_picked": ["camera_movement", "sound_effects"],
  "notes": {
    "colour_grade": "warm, but keep shadows lifted",
    "other": "the way he holds on faces before a cut"
  }
}
```

Picks are the user's taste, not a property of the creator, so they live in
their own file. Re-running `style_probe` overwrites `<creator>.json`; it never
touches the picks. If the picks may differ for a new project, ask whether the
saved picks still apply instead of reusing them silently.

**Aspects not picked** come from the user's own defaults (clean, minimal, real
music, frame filled, no black bars), not from the creator.

## 7. Write it up

- `styles/<creator>.json` - measured, mixable, from `style_probe`.
- `styles/<creator>.md` - prose, from `styles/_template.md` conventions.
  State the scene threshold used and what is a guess. Open it with a short
  "Borrowing" section listing the picked aspects and the user's notes, and
  describe the picked aspects in the most detail.
- `styles/<creator>.picks.json` - from step 6.

Profiles and the reels they were measured from stay local: `styles/` (except
the template) and `reference/` are gitignored. Never commit or push a
creator's profile; it's their style, not the repo's.

Honour `caveats` in the JSON. Two recur:
- **Integrated LUFS is identical on every Instagram clip** (-14.1). That is the
  platform's normalisation, not the creator's mix. Use loudness range and true
  peak instead.
- **Mixed frame sizes are a style choice**, not mess to clean up. Letterboxing
  widescreen inside a vertical frame on black is a deliberate composition -
  record it, but don't reproduce the black bars by default: this user reads
  them as "a lot of blacks", not cinematic. Fill the frame (face-aware crop or
  a window over a blurred fill) and ask before letterboxing.
- **Grade numbers are measured inside the picture area.** `style_probe` runs
  `cropdetect` first (`grade.active_area`), because letterbox bars pull luma
  down and pin YMIN at 0. A profile measured before this fix reports its
  letterboxed modes darker and harsher than the creator's actual grade;
  re-probe it before trusting `luma_mean` / `contrast_range_mean`.

Close the doc with "what to avoid when imitating". It is the section that stops
a clone drifting into generic.

## 8. Mix

```bash
python scripts/style_mix.py styles/a.json:0.7 styles/b.json:0.3 --mode strobe
```

Start from the picks files. If the user picked typography from A and colour
grade from B, that is the mix: take each aspect from the creator it was
picked from. Blend numbers only when both creators were picked for the same
aspect. If both were picked for typography or palette, ask which one to use
(see below).

Mixing is always mode for mode. Only numbers blend - type, palette and motifs
are **picked** from one creator, never averaged, because there is no midpoint
between a condensed sans and a serif italic. Say which creator each borrowed
element came from.

`contested` lists fields where the creators disagree by more than their own
spread explains. Those are the interesting ones: take them to the user as a
choice rather than shipping a blended number that imitates nobody.

## 9. Prove it before rendering

Same checkpoints as `style-learner`: show the profile, then 3 stills from the
user's own footage in that style, then animate one. Then edit. Label each
still with the picked aspects it shows, so the user can check that they got
what they asked for and nothing they didn't.

When working in strobe mode, `qa.py` will flag the one- and two-frame cuts as
flash frames. They are intentional there - override deliberately and note it,
rather than letting QA sand the style off.
