# Make your own pack

The core team (`.claude/skills/` + `scripts/`) knows how to edit: cut, track the face, place graphics on words,
mix, master, QA. It doesn't know what *your* series looks like. A pack is the small layer that teaches it.
The two packs in `examples/` are each well under 1,000 lines of Markdown plus one generator.

## What a pack contains
| Piece | Question it answers | Example |
|---|---|---|
| **Series rules** (`CLAUDE.md`) | What must always or never happen? | facts only from primary docs; vendor footage ≤ 4 s and credited; never post without approval |
| **Orchestrating skill** (`SKILL.md`) | In what order, calling which core scripts? | `claude-update-reel`: fact check → script → ingest → storyboard → build → finish → QA → caption |
| **Script rules** | What makes a hook work in this niche? | outcome in the first 3 words; ≤ 2.7 words/s; open loop paid off within 10 s |
| **Layout menu** | Which screen layouts exist, with exact pixel boxes? | split at y 1056, PiP 380 px bottom-left, captions in the 1180–1450 band |
| **Locked style** | Palette, type, captions, motion, sound | lime accent (not the vendor's colours), 3-word captions, whoosh on every layout switch |
| **Template / generator** | What's copied per episode? | `builder/build_example.py`, `templates/whiteboard/`, `gh-reel.mjs` |

## Steps
1. **Make one episode by hand with Claude**, using the core team. Don't write a pack before something works.
2. **Write down what you corrected.** Every "no, not like that" becomes a rule in the series `CLAUDE.md` or style doc.
3. **Freeze the look.** When you approve an episode, copy its project as the template and write "Style LOCKED v1 (<date>)".
   From then on, episodes change only the copy, the anchors and the diagram.
4. **Write the orchestrating skill** as numbered steps that call core scripts by path. Put a human gate after the
   storyboard and after the render.
5. **Episode two is the test.** If it needed you to explain something again, that explanation belongs in the pack.

## Rules worth copying into any pack
- Anchor every graphic, cut, sound and caption to a **spoken word**, never to a timestamp. Re-cuts then move everything with its word.
- Claude can't watch video: give it contact sheets, a word-timed transcript and loudness numbers, and make it look before it renders.
- Two gates (before render, after render). When a gate fails, fix the render; never loosen the spec.
- Nothing is published without an explicit yes for that exact file.
- Keep personal data out: raw footage, client work, cloned creator styles and brand assets stay local (`.gitignore`).
