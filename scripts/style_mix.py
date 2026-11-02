"""style_mix: blend measured style profiles from several creators into one target spec.

Mixing happens mode for mode. Blending a creator's strobe montage with another
creator's contemplative hold produces a tempo neither of them uses, so the mode
must match before the numbers are allowed to meet.

Only the measured half mixes. Typography, palette names and recurring motifs
live in the prose docs and are chosen, not averaged - there is no meaningful
midpoint between a condensed sans and a serif italic.

Usage:
    style_mix.py styles/a.json:0.7 styles/b.json:0.3 --mode strobe
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

# A field is contested when the two creators' means sit further apart than their
# own spreads can explain. Averaging those produces a number that imitates
# nobody, so they are surfaced for a human to pick instead of being silently
# blended.
CONFLICT_TOLERANCE = 1.0


def _parse_source(spec: str) -> tuple[Path, float]:
    path, _, weight = spec.rpartition(":")
    # Bare paths and Windows drive letters ("E:/x.json") have no weight suffix.
    if not path or not weight.replace(".", "", 1).isdigit():
        return Path(spec), 1.0
    return Path(path), float(weight)


def _measured(profile: dict, mode: str | None) -> dict:
    if mode is None:
        return profile.get("measured", {})
    available = profile.get("modes", {})
    if mode not in available:
        raise SystemExit(
            f"{profile.get('creator')} has no '{mode}' mode "
            f"(has: {', '.join(available) or 'none'})"
        )
    return available[mode]["measured"]


def mix(sources: list[tuple[dict, float]], mode: str | None = None) -> dict:
    total = sum(w for _, w in sources)
    if total <= 0:
        raise SystemExit("weights must sum to more than zero")

    tables = [(p.get("creator") or "?", _measured(p, mode), w / total) for p, w in sources]
    fields = sorted({f for _, table, _ in tables for f in table})

    blended, contested = {}, []
    for field in fields:
        present = [(name, table[field], w) for name, table, w in tables if field in table]
        if len(present) < len(tables):
            continue
        share = sum(w for _, _, w in present)
        value = sum(stat["mean"] * w for _, stat, w in present) / share
        spread = sum(stat.get("sd", 0.0) * w for _, stat, w in present) / share

        means = [stat["mean"] for _, stat, _ in present]
        sds = [stat.get("sd", 0.0) for _, stat, _ in present]
        gap = max(means) - min(means)
        if gap > CONFLICT_TOLERANCE * (sum(sds) / len(sds) + 1e-9):
            contested.append({
                "field": field,
                "blended": round(value, 2),
                "by_creator": {name: round(stat["mean"], 2) for name, stat, _ in present},
            })
        blended[field] = {"target": round(value, 2), "tolerance": round(spread, 2)}

    return {
        # A list, not a dict: two profiles from the same creator (different
        # eras, different accounts) must not collapse onto one key.
        "mix_of": [{"creator": name, "weight": round(w, 3)} for name, _, w in tables],
        "mode": mode,
        "target": blended,
        "contested": contested,
        "note": "Numbers are blended. Type, palette and motifs must be picked from "
                "one creator's prose doc - averaging those is meaningless.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", nargs="+", metavar="PROFILE[:WEIGHT]",
                        help="style JSON files, optionally weighted (default 1.0 each)")
    parser.add_argument("--mode", help="pacing mode to mix (contemplative/narrative/montage/strobe)")
    parser.add_argument("--out", help="write JSON here instead of stdout")
    args = parser.parse_args()

    loaded = []
    for spec in args.sources:
        path, weight = _parse_source(spec)
        loaded.append((json.loads(path.read_text()), weight))

    result = mix(loaded, args.mode)
    text = json.dumps(result, indent=2)
    if args.out:
        Path(args.out).write_text(text)
        print(f"wrote {args.out}")
    else:
        print(text)
