"""readability: can a caption be read on a phone, in the time it's up?

Called by ui_zones with the captions' rendered cells, so size and line count
are what libass actually drew, not what the style hopes for. Contrast is the
caption's text colour against the render around it; a box or a stroke of 2 px
or more carries its own contrast, so then the text is measured against that.

Limits (qa_spec keys, defaults in LIMITS). fail: too small, too many lines,
too faint. warn: long lines, fast reading, a cue up too briefly to read.
"""
from __future__ import annotations

import re
import statistics
from pathlib import Path

# ffmpeg converts SRT with this default style, on a 384x288 script canvas.
SCRIPT_HEIGHT = 288
DEFAULT_STYLE = {"FontSize": "16", "PrimaryColour": "&H00FFFFFF", "OutlineColour": "&H00000000",
                 "BackColour": "&H00000000", "BorderStyle": "1", "Outline": "1"}
LIMITS = {
    "caption_min_font_ratio": 0.025,      # of frame height: 48 px on 1920
    "caption_max_lines": 2,
    "caption_min_contrast": 3.0,          # WCAG ratio for large text
    "caption_max_chars_per_line": 32,
    "caption_max_cps": 25,                # characters per second
    "caption_min_seconds": 0.3,
}
LINE_HEIGHT = 1.25                        # rendered line pitch per font px, outline included
TAG = re.compile(r"<[^>]+>|\{[^}]*\}")
TIME = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)")


def parse_style(style: str | None) -> dict:
    parsed = dict(DEFAULT_STYLE)
    for part in (style or "").split(","):
        if "=" in part:
            key, value = part.split("=", 1)
            parsed[key.strip()] = value.strip()
    return parsed


def ass_colour(value: str) -> tuple[int, int, int]:
    """&HAABBGGRR (or &HBBGGRR) to (r, g, b)."""
    v = int(value.strip().lstrip("&Hh").rstrip("&") or "0", 16)
    return v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF


def luminance(level: float) -> float:
    """WCAG relative luminance of one sRGB level (0-255)."""
    c = level / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def rgb_luminance(rgb: tuple[int, int, int]) -> float:
    r, g, b = (luminance(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: float, b: float) -> float:
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def parse_srt(path: str) -> list[dict]:
    cues = []
    for block in re.split(r"\n\s*\n", Path(path).read_text(encoding="utf-8-sig").strip()):
        lines = block.strip().splitlines()
        timing = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if timing is None:
            continue
        start, end = (_seconds(t) for t in lines[timing].split("-->"))
        text = [TAG.sub("", line).strip() for line in lines[timing + 1:]]
        cues.append({"start": start, "end": end, "lines": [t for t in text if t]})
    return cues


def _seconds(stamp: str) -> float:
    h, m, s, ms = TIME.search(stamp).groups()
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")[:3]) / 1000


def check_captions(srt: str, style: str | None, height: int, grid: tuple[int, int], spec: dict,
                   cells: list[set], rate: float, background: list[bytes] | None = None) -> dict:
    """cells and background are per-sample, at rate per second, on a grid of (columns, rows)."""
    limits = {k: spec.get(k, v) for k, v in LIMITS.items()}
    gw, gh = grid
    cell_h = height / gh
    s = parse_style(style)
    font_px = float(s["FontSize"]) * height / SCRIPT_HEIGHT
    stroke_px = float(s["Outline"]) * height / SCRIPT_HEIGHT
    text_l = rgb_luminance(ass_colour(s["PrimaryColour"]))
    boxed = s["BorderStyle"] == "3"
    # A box or a solid stroke is the text's own background, whatever is behind it.
    carrier = ass_colour(s["BackColour"] if boxed else s["OutlineColour"]) if boxed or stroke_px >= 2 else None
    issues = []
    if font_px < limits["caption_min_font_ratio"] * height:
        issues.append({"check": "font_size", "severity": "fail", "value": round(font_px, 1),
                       "limit": round(limits["caption_min_font_ratio"] * height, 1)})
    for n, cue in enumerate(parse_srt(srt), start=1):
        seconds = cue["end"] - cue["start"]
        text = " ".join(cue["lines"])
        where = {"cue": n, "start": cue["start"], "text": text}
        tick = round((cue["start"] + seconds / 2) * rate)
        drawn = cells[tick] if 0 <= tick < len(cells) else set()
        lines = len(cue["lines"])
        if drawn:
            ys = [y for _, y in drawn]
            lines = max(lines, round((max(ys) - min(ys) + 1) * cell_h / (font_px * LINE_HEIGHT)))
        if lines > limits["caption_max_lines"]:
            issues.append({**where, "check": "lines", "severity": "fail", "value": lines,
                           "limit": limits["caption_max_lines"]})
        longest = max((len(line) for line in cue["lines"]), default=0)
        if lines > len(cue["lines"]):            # libass wrapped it: the text shares the drawn lines
            longest = -(-len(text) // lines)
        if longest > limits["caption_max_chars_per_line"]:
            issues.append({**where, "check": "chars_per_line", "severity": "warn", "value": longest,
                           "limit": limits["caption_max_chars_per_line"]})
        if seconds > 0 and len(text) / seconds > limits["caption_max_cps"]:
            issues.append({**where, "check": "reading_speed", "severity": "warn",
                           "value": round(len(text) / seconds, 1), "limit": limits["caption_max_cps"]})
        if seconds < limits["caption_min_seconds"]:
            issues.append({**where, "check": "on_screen", "severity": "warn", "value": round(seconds, 3),
                           "limit": limits["caption_min_seconds"]})
        ratio = None
        if carrier is not None:
            ratio = contrast(text_l, rgb_luminance(carrier))
        elif background and drawn and 0 <= tick < len(background):
            ratio = _background_contrast(background[tick], drawn, gw, gh, text_l)
        if ratio is not None and ratio < limits["caption_min_contrast"]:
            issues.append({**where, "check": "contrast", "severity": "fail", "value": round(ratio, 2),
                           "limit": limits["caption_min_contrast"]})
    return {
        "font_px": round(font_px, 1),
        "contrast_from": "box" if boxed else "stroke" if carrier else "background" if background else "not measured",
        "issues": issues,
        "readable": not any(i["severity"] == "fail" for i in issues),
    }


def _background_contrast(frame: bytes, drawn: set, gw: int, gh: int, text_l: float, pad: int = 2) -> float | None:
    """Text colour against the render just around the caption (its own pixels left out)."""
    xs, ys = [x for x, _ in drawn], [y for _, y in drawn]
    ring = [frame[y * gw + x]
            for y in range(max(min(ys) - pad, 0), min(max(ys) + pad + 1, gh))
            for x in range(max(min(xs) - pad, 0), min(max(xs) + pad + 1, gw))
            if (x, y) not in drawn]
    if not ring:
        return None
    level = min(max((statistics.median(ring) - 16) * 255 / 219, 0), 255)   # limited-range luma to full
    return contrast(text_l, luminance(level))
