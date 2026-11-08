---
name: creator-clone
description: Builds a measurable, mixable style profile for a creator from their Instagram or YouTube link, then edits in that style or in a blend of several. Use for "edit like @handle", "copy this creator's style", "mix creator A's pacing with creator B's grade", or when given a social profile/reel URL as a style reference.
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

## 6. Write it up

- `styles/<creator>.json` - measured, mixable, from `style_probe`.
- `styles/<creator>.md` - prose, from `styles/_template.md` conventions.
  State the scene threshold used and what is a guess.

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

## 7. Mix

```bash
python scripts/style_mix.py styles/a.json:0.7 styles/b.json:0.3 --mode strobe
```

Mixing is always mode for mode. Only numbers blend - type, palette and motifs
are **picked** from one creator, never averaged, because there is no midpoint
between a condensed sans and a serif italic. Say which creator each borrowed
element came from.

`contested` lists fields where the creators disagree by more than their own
spread explains. Those are the interesting ones: take them to the user as a
choice rather than shipping a blended number that imitates nobody.

## 8. Prove it before rendering

Same checkpoints as `style-learner`: show the profile, then 3 stills from the
user's own footage in that style, then animate one. Then edit.

When working in strobe mode, `qa.py` will flag the one- and two-frame cuts as
flash frames. They are intentional there - override deliberately and note it,
rather than letting QA sand the style off.
