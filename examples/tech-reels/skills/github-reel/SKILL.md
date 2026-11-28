---
name: github-reel
description: Build a reel in the GitHub-style look (dark Primer-like UI, repo header and tabs, issue cards, timelines, CI checks, diff lines, terminal blocks, warning banners, Follow-button end card) from a reel.json content file. The house look for This Week in Tech (TWT) and usable for Repo of the Day/Week. Use when the user asks for the GitHub look/style/UI, or when building a TWT or repo episode.
---

# github-reel: the GitHub-style look

One generator (`gh-reel.mjs`) turns a `reel.json` content file plus the project's VO word timings into a HyperFrames project. It was the house look for a weekly tech-news series and for repo spotlights.

Branding is yours: the repo header reads `<yourbrand> / <series-repo>`, and no GitHub logo or Octocat is ever drawn. Covered repos appear as a repo card (`owner/name`, description, ★, licence) with the real values from the repo page.

## Workflow (inside `/reel`)
1. **Research and script** as usual (`research.md`, `script.md`). Every number, star count and command comes from a primary source.
2. **Project folder:** start a HyperFrames project in `reels/<id>/` (`npx hyperframes init`) with `assets/brand/brand-mark.png`, `assets/fonts/`, and your own `assets/bgm/bed.mp3` + `assets/sfx/` (`pop.mp3`, `whoosh-short.mp3`); the generator skips the music bed when `bed.mp3` is missing.
3. **VO:** write `assets/vo/vo.txt` → Kokoro TTS → Parakeet transcribe → `words.json` + `duration.txt` (the commands are in the `/reel` skill). Fix misheard words by position and split merged words.
4. **Content:** write `reels/<id>/reel.json` (schema below). Start from `examples/rotd001.json` (a repo episode).
5. **Build:** `cd reels/<id> && node ../../.claude/skills/github-reel/gh-reel.mjs reel.json`. A warning `card … runs to y=…` means the card hits the captions band, so cut or shorten items.
6. **Check:** `npx hyperframes check --json` must show 0 errors and 0 warnings. Then `npx hyperframes snapshot --at …` at every card and read the frames.
7. **Render + loudnorm + cover** as in `/reel`, then hand off for approval. Never post without "approve <id>".

## reel.json
```jsonc
{
  "chrome": { "owner": "yourbrand", "repo": "this-week-in-tech", "badge": "#02",
              "tabs": [ { "name": "Code", "icon": "code" }, { "name": "Issues", "icon": "issues", "count": 4, "active": true }, { "name": "Pull requests", "icon": "pr" } ] },
              // tabs optional: default is Code / Issues (count = number of scenes, active) / Pull requests
  "hook": { "title": "4 tech stories you missed this week", "accent": "4",       // complete on frame 0
            "list": [ { "text": "GitHub hack", "label": "security" } ],         // an issue list, or:
            "repo": { "owner": "google", "name": "…", "desc": "…", "stars": "19.3k", "license": "Apache-2.0", "lang": "Go", "langColor": "#00ADD8", "note": "stars as of 15 Nov 2026" },
            "line": "one-line promise under the repo card" },
  "scenes": [ {
      "at": "One",                                                              // phrase the scene starts on
      "header": { "state": "Open", "label": "security", "meta": "#1 · this week" }, // every field optional
      "cards": [ { "at": "One", "items": [ … ] } ]                             // cards hard-cut on their "at"
  } ],
  "cta": { "at": "Which", "followAt": "Follow", "question": "Which one got you?", "accent": "got you?",
           "name": "YourBrand", "handle": "@yourhandle", "line": "Follow for more tech news" },
  "labels": { "kubernetes": "#4493f8" },         // optional extra label colours
  "captionHighlight": "^\\d|^(breach|outage)"    // optional regex for blue caption words
}
```
**Anchors:** `"at"` is a phrase from the VO, matched forward from the previous anchor (the same phrase again resolves to the same word), or a number in seconds. `"dt"` adds an offset. List items in speaking order: an anchor earlier than the last one resolved fails with `phrase not found`.

**Card items (`k`)**, stacked top to bottom from y≈450:
| k | fields | looks like |
|---|---|---|
| `big` | text, at, size? | hero number (210–250 px) |
| `title` | text, at, size? | bold headline |
| `sub` | text, at | mono muted line (dates, "as of") |
| `timeline` | lines: [{text, at, kind: dot·x·check·open, small?}] | issue timeline with badges; the line grows item by item |
| `checks` | rows: [{name, meta?, status: fail·pass, at}], title? | CI checks box |
| `diff` | file, lines: [{op: "-"·"+"·" ", text, at}] | red/green diff rows |
| `banner` | text, tone: warn·danger·success·info, at | coloured callout (the takeaway) |
| `repo` | owner, name, desc, stars, license, lang?, langColor?, at | repo card |
| `code` | title, lines: [{text, at, prompt?, cont?, comment?}], size? | terminal; lines type on |
| `quote` | text, cite?, at | README excerpt |
| `source` | text, at | "● source: …" pinned near y=1070 |

Use colour meaning honestly: `x`/red for bad news, `check`/green only for genuinely good news (e.g. "no breach confirmed").

## Layout rules
- Content runs from y=330 to y≈1150. Captions own 1180–1320, and nothing goes right of x=960.
- At most about 4 timeline lines, or 2 check rows plus a banner, per card. Split anything bigger into another card.
- Text at 28 px or larger (the checker's phone floor). Each line stays on screen ≥ 0.5 s + 0.3 s per word.
- The hook is complete on frame 0. The CTA never names a day or time; it uses logo + @yourhandle.

## Files
- `gh-reel.mjs`: the generator (no dependencies; Node 18+).
- `examples/rotd001.json`: Repo of the Day #01 in this look, built on that episode's VO (needs your own `assets/vo/words.json`).
