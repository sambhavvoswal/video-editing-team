# Packs: the core team, customised

Each folder is a **pack**: series rules, one orchestrating skill, a layout/style spec and a template, layered on the
core team in this repo. They're real: both were used to make published reels (see the showcase in the main README).

| Pack | Format | Uses from the core | Adds |
|---|---|---|---|
| [`claude-update-reel/`](claude-update-reel/) | talking head + screen recording, 30–60 s | prep, transcribe, a-cut + verify, face_track, face_check, captions style, pipeline runner, master, QA | fact-check rules, hook formulas, 8 layouts (split, PiP, floating UI, zoom-follow, brand background, explainer…), a locked style, a reference builder |
| [`tech-reels/`](tech-reels/) | faceless: TTS voice + animated explainer, 40–75 s | the same principles (word anchors, locked style, two gates, approval), HyperFrames | two looks (Whiteboard Room, GitHub dark), a `/reel` skill, a content-file generator, a template |

The Claude-update pack also borrows the Tech-Reels looks for its explainer layout, so packs can build on each other.

Want your own? See [`docs/make-your-own-pack.md`](../docs/make-your-own-pack.md).
