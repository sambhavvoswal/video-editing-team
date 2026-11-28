# Hooks and script

## What the Shorts scan showed (YouTube, 2026-11-26)
| Title | Views | Pattern |
|---|---|---|
| Claude Ship: AI That Takes Your PR to Merge | 45k | outcome promise, plain words |
| Claude Can Now Build And Install Your App In One Click. | 44k | "Claude can now ___" + concrete result |
| Claude Ship: Claude Now Reviews, Fixes and Approves Your Pull Requests | 2.3k | verb list (weaker than one outcome) |
| Claude can now get your code through review: Claude Ship | 1.1k | "can now" but abstract |
| Claude Ship Explained: 3 Agents Review, Fix & Approve Code | 4 | "Explained" = no hook |
| Claude Ship Approvals Start Observe-Only | 10 | jargon first |

Takeaway: one concrete outcome the viewer wants ("PR to merge", "in one click") beats a feature name, a verb list or "explained". Put the outcome in the first 3 words.

## Hook formulas (pick one, frame 0 = the hook already on screen)
1. **"Claude can now ___"** + the concrete result: "Claude can now take your code all the way to a pull request."
2. **Pain first**: name the chore, then the fix. "You write the code. Then commit, push, open a PR, wait for review, fix CI… Claude does that now."
3. **"Stop doing X"**: "Stop opening pull requests by hand."
4. **Demo first (result on frame 0)**: open on the finished thing (the PR page with review comments resolved), then "I typed one command to get here."
5. **Number + time**: "One command. Four jobs." / "From code to PR in 30 seconds."
6. **Contrarian/curiosity**: "Claude now reviews its own code. Here's the catch." (only if the catch is real and in the docs)

Rules for the hook: no "Okay/So/Hey guys" opener; the spoken hook and the on-screen text say the same idea in different words (text ≤ 5 words); a visual jolt (punch-in, layout switch, behind-text) inside 1.5 s.

## Script template (30–60 s)
| Part | Time | What | Layout |
|---|---|---|---|
| Hook | 0–3 s | outcome or pain, one sentence | `behind` / `face` / `float_ui` |
| What it is | 3–8 s | name + one line, "as of <date>" if it's new | `brand_bg` + `float_ui`, or `face` |
| Demo steps | 8–35 s | 3–4 steps, one visual per step, change every 1.5–3 s | `split`, `pip`, `zoom_follow`, `explainer` |
| The catch | 35–45 s | 1–2 limits straight from the docs (plan, platform, what it won't do) | `face` + `checklist`/`strike` |
| CTA | last 3–5 s | "Comment <KEYWORD> for the setup" or "Follow for every Claude update" | `face` + `cta` |

## Writing rules
- ≤ 2.7 spoken words per second (≈ 120–135 words for 50 s).
- On-screen text ≤ 5 words per line, never a copy of the caption.
- Every claim is in `research.md` from a primary doc. Hedge where the docs hedge.
- Say "as of <date>" for anything that can change (versions, plans, beta status).
- One idea per sentence; open loops ("here's the catch" → pay it off within 10 s).
- End on a reason to comment (a question or keyword), not "that's it".
