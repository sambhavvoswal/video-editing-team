"""face_track: follow the speaker's face through a video, so graphics can stay off it.

    python scripts/face_track.py output/a_cut.mp4 project/face.json [--fps 5]

Writes {"width", "height", "fps", "samples": [{"t", "box": [x, y, w, h] | null, "score"}]}
in the video's own pixels. Boxes are median-smoothed over 5 samples, so one missed or
jumpy detection doesn't move a caption. A sample with no face nearby keeps null.

Needs OpenCV (`pip install opencv-python-headless`, optional like Whisper) and the
YuNet model (MIT, opencv_zoo) at models/face_detection_yunet_2023mar.onnx:
  curl -L -o models/face_detection_yunet_2023mar.onnx \
    https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx

The pure helpers (smooth, face_at, chin_y, top_y) need no OpenCV; layout and QA use them.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

MODEL = Path(__file__).parent.parent / "models" / "face_detection_yunet_2023mar.onnx"
DETECT_WIDTH = 540  # detect on a half-size frame: plenty for a face that fills a reel
MIN_SCORE = 0.6


def smooth(samples: list[dict], window: int = 5) -> list[dict]:
    """Median of each box edge over `window` samples; gaps stay gaps."""
    half = window // 2
    out = []
    for i, s in enumerate(samples):
        if s["box"] is None:
            out.append(dict(s))
            continue
        near = [n["box"] for n in samples[max(0, i - half): i + half + 1] if n["box"] is not None]
        box = [round(statistics.median(b[k] for b in near), 1) for k in range(4)]
        out.append({**s, "box": box})
    return out


def centre(box: list[float]) -> tuple[float, float]:
    return box[0] + box[2] / 2, box[1] + box[3] / 2


def pick_speaker(candidates: list[list[list[float]]]) -> list[list[float] | None]:
    """One box per sample: the candidate nearest the speaker's usual position.

    Neither the biggest nor the most confident face is safe: clasped hands scored
    0.95 and out-sized the real face on a talking head. The speaker is wherever the
    face usually is, so anchor on the median centre of every sample's best guess,
    then drop any pick more than one face-height from it.
    """
    firsts = [c[0] for c in candidates if c]
    if not firsts:
        return [None] * len(candidates)
    ref_x = statistics.median(centre(b)[0] for b in firsts)
    ref_y = statistics.median(centre(b)[1] for b in firsts)
    ref_h = statistics.median(b[3] for b in firsts)
    picks = []
    for cands in candidates:
        if not cands:
            picks.append(None)
            continue
        best = min(cands, key=lambda b: (centre(b)[0] - ref_x) ** 2 + (centre(b)[1] - ref_y) ** 2)
        far = abs(centre(best)[1] - ref_y) > ref_h or abs(centre(best)[0] - ref_x) > ref_h
        picks.append(None if far else best)
    return picks


def faces_in(track: dict, t0: float, t1: float) -> list[list[float]]:
    return [s["box"] for s in track["samples"] if s["box"] is not None and t0 <= s["t"] <= t1]


def face_at(track: dict, t: float) -> list[float] | None:
    """The sample nearest t (within one sample interval), or None."""
    step = 1.0 / track["fps"]
    best = min(track["samples"], key=lambda s: abs(s["t"] - t), default=None)
    if best is None or abs(best["t"] - t) > step or best["box"] is None:
        return None
    return best["box"]


def chin_y(track: dict, t0: float, t1: float) -> float | None:
    """Lowest face edge (largest y) over [t0, t1], in source pixels."""
    boxes = faces_in(track, t0, t1)
    return max(b[1] + b[3] for b in boxes) if boxes else None


def top_y(track: dict, t0: float, t1: float) -> float | None:
    """Highest face edge (smallest y) over [t0, t1]."""
    boxes = faces_in(track, t0, t1)
    return min(b[1] for b in boxes) if boxes else None


def track(path: str, sample_fps: float = 5.0, model: Path = MODEL) -> dict:
    try:
        import cv2
    except ImportError:
        raise SystemExit("face_track needs OpenCV: pip install opencv-python-headless")
    if not model.exists():
        raise SystemExit(f"YuNet model missing at {model}; see the docstring for the download")
    cap = cv2.VideoCapture(path)
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    scale = DETECT_WIDTH / width
    dw, dh = DETECT_WIDTH, round(height * scale)
    detector = cv2.FaceDetectorYN.create(str(model), "", (dw, dh), MIN_SCORE)
    every = max(1, round(src_fps / sample_fps))
    times, candidates, n = [], [], 0
    while True:
        ok = cap.grab()
        if not ok:
            break
        if n % every == 0:
            _, frame = cap.retrieve()
            _, faces = detector.detect(cv2.resize(frame, (dw, dh)))
            times.append(round(n / src_fps, 3))
            ranked = sorted(faces if faces is not None else [], key=lambda f: -float(f[14]))
            candidates.append([[round(float(v) / scale, 1) for v in f[:4]] for f in ranked])
        n += 1
    cap.release()
    samples = [{"t": t, "box": b} for t, b in zip(times, pick_speaker(candidates))]
    return {"source": path, "width": width, "height": height, "fps": sample_fps,
            "samples": smooth(samples)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video")
    parser.add_argument("output", help="face.json")
    parser.add_argument("--fps", type=float, default=5.0, help="samples per second (default 5)")
    args = parser.parse_args()
    result = track(args.video, args.fps)
    Path(args.output).write_text(json.dumps(result), encoding="utf-8")
    found = [s for s in result["samples"] if s["box"]]
    print(json.dumps({"samples": len(result["samples"]), "with_face": len(found),
                      "chin_y_max": chin_y(result, 0, 1e9), "top_y_min": top_y(result, 0, 1e9)}, indent=2))
    if not found:
        sys.exit("no face found: nothing to keep graphics off")


if __name__ == "__main__":
    main()
