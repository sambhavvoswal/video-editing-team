"""qa-reviewer: check a final render against config/qa_spec.json.

For a reel, also pass the overlay layers (--edl, --plates, --captions) so
text and graphics are checked against each app's UI zones (ui_zones.py).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from edl import load_edl
from media import filter_log, fps, probe
from scene_stats import av_drift, find_flash_frames, frame_cuts, freeze_spans
from ui_zones import check_layers, load_plates

DEFAULT_SPEC_PATH = Path(__file__).parent.parent / "config" / "qa_spec.json"


def loudness_stats(path: str) -> dict:
    log = filter_log(["-i", path, "-vn", "-af", "loudnorm=print_format=json"])
    return json.loads(log[log.rfind("{"): log.rfind("}") + 1])


def measure_loudness(path: str) -> float:
    return float(loudness_stats(path)["input_i"])


def check(path: str, spec: dict, layers: dict | None = None) -> dict:
    info = probe(path)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    duration = float(info["format"]["duration"])
    width, height = video["width"], video["height"]
    stats = loudness_stats(path)
    loudness, true_peak = float(stats["input_i"]), float(stats["input_tp"])
    flash_frames = find_flash_frames(frame_cuts(path, spec["cut_diff_threshold"]), fps(path), spec["max_flash_frames"])
    max_freeze = spec["max_freeze_seconds"]
    freezes = [s for s in freeze_spans(path, spec["freeze_noise_db"], max_freeze) if s[1] - s[0] > max_freeze]
    drift = av_drift(path)

    checks = {
        "duration_ok": spec["min_duration_seconds"] <= duration <= spec["max_duration_seconds"],
        "resolution_ok": width == spec["required_width"] and height == spec["required_height"],
        "loudness_ok": spec["min_integrated_loudness_lufs"] <= loudness <= spec["max_integrated_loudness_lufs"],
        # A music swell or a stacked SFX hit that clips survives loudnorm's average; the peak doesn't.
        "true_peak_ok": true_peak <= spec.get("max_true_peak_dbtp", -1.0),
        "no_flash_frames": not flash_frames,
        "no_frozen_frames": not freezes,
        "audio_video_aligned": abs(drift) <= spec["max_av_drift_seconds"],
    }
    warnings = []
    ui = None
    if spec.get("ui_platforms"):
        if layers:
            ui = check_layers(layers["edl"], layers.get("plates"), layers.get("captions"),
                              layers.get("caption_style"), spec["ui_platforms"],
                              min_cells=spec.get("ui_zone_min_cells", 4), video=path, caption_spec=spec)
            checks["ui_zones_clear"] = ui["clear"]
            if "hook_text_by_seconds" in spec:
                # The hook has to be read as well as heard: viewers scroll with the sound off.
                first = ui["first_text_at"]
                checks["hook_text_ok"] = first is not None and first <= spec["hook_text_by_seconds"]
            if layers.get("captions"):
                checks["no_caption_plate_collisions"] = not ui["collisions"]
                checks["captions_readable"] = ui["captions"]["readable"]
            else:
                warnings.append("captions not checked: pass --captions with --caption-style")
        else:
            # Never a silent pass: the render alone can't say which pixels are overlays.
            warnings.append("UI zones, hook text and captions not checked: pass --edl with --plates/--captions")
    return {
        "file": path,
        "duration_seconds": duration,
        "resolution": f"{width}x{height}",
        "integrated_loudness_lufs": loudness,
        "true_peak_dbtp": true_peak,
        "flash_frames_at": flash_frames,
        "frozen_spans": [{"start": a, "end": b, "seconds": round(b - a, 3)} for a, b in freezes],
        "audio_minus_video_seconds": drift,
        "ui_zones": ui,
        "warnings": warnings,
        "checks": checks,
        "passed": all(checks.values()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video")
    parser.add_argument("spec", nargs="?", default=str(DEFAULT_SPEC_PATH))
    parser.add_argument("--edl", help="the EDL whose size and timeline the overlays are placed on")
    parser.add_argument("--plates", action="append", default=[], help="plates.json (repeatable)")
    parser.add_argument("--captions", help="the .srt that was burned in")
    parser.add_argument("--caption-style", help="the libass force_style it was burned in with")
    args = parser.parse_args()
    spec = json.loads(Path(args.spec).read_text())
    layers = None
    if args.edl:
        layers = {"edl": load_edl(args.edl), "plates": load_plates(args.plates),
                  "captions": args.captions, "caption_style": args.caption_style}
    json.dump(check(args.video, spec, layers), sys.stdout, indent=2)


if __name__ == "__main__":
    main()
