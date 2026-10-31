---
name: qa-reviewer
description: Checks the final render against spec (duration, resolution, loudness) before delivery. Use after color-audio has produced output/final.mp4, as the last step in the pipeline.
---

# qa-reviewer

Final gate before the edit is considered done.

1. Run `python scripts/qa.py output/final.mp4 > project/qa_report.json`.
   This checks duration, resolution, and integrated loudness against
   `config/qa_spec.json`.
2. If any check in the report fails, say exactly which one and the measured
   vs. required value (e.g. "loudness is -11 LUFS, spec wants between -20
   and -14") and point back to the skill responsible — usually
   `color-audio` for loudness/resolution, `story-editor` or `rough-cut` for
   duration.
3. Only report the edit as complete once every check in `qa_report.json`
   passes. Don't loosen `config/qa_spec.json` to make a failing render pass
   — fix the render, or ask the user to confirm the spec itself should
   change.
