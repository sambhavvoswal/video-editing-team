"""blur_faces: blur every face in a finished video, for privacy-safe demos.

    python scripts/blur_faces.py output/final.mp4 output/final_faceblur.mp4 [--strength 0.08]
    python scripts/blur_faces.py hf/assets/footage/face.mp4 face_blur.mp4 --detect-width 540 --every 2   # big face: ~5x faster

Detects faces on every frame (YuNet, the same model as face_track.py) at full
resolution, so a small picture-in-picture face is caught too. Each frame blurs the
union of the faces found within +/- `--hold` frames, which covers one-frame misses and
layout switches without flicker. The blur is a pixelate + Gaussian inside a padded
ellipse: strong enough that the face can't be recognised, soft-edged so it doesn't
look like a glitch. Audio is copied untouched.

This is for sharing a reel publicly without showing who made it. It is a demo tool,
not an anonymiser you should trust blindly: always look at the contact sheet it writes
(`<output>_sheet.png`) before you share the file.

Needs OpenCV (`pip install opencv-python-headless`) and models/face_detection_yunet_2023mar.onnx
(see face_track.py for the download).
"""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

MODEL = Path(__file__).parent.parent / "models" / "face_detection_yunet_2023mar.onnx"


def detect_all(path: str, min_score: float, detect_width: int = 0, every: int = 1
               ) -> tuple[list[list[list[float]]], float, int, int]:
    """Face boxes per frame, in the video's own pixels.

    detect_width > 0 runs the detector on a frame scaled to that width (faster; fine when the
    face is large, e.g. a raw camera layer). 0 = full resolution, which a small PiP face needs.
    every > 1 detects on every Nth frame only; the others get no boxes of their own and rely on
    the --hold window, which main() widens to cover the gap.
    """
    import cv2
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    scale = detect_width / w if 0 < detect_width < w else 1.0
    dw, dh = round(w * scale), round(h * scale)
    det = cv2.FaceDetectorYN.create(str(MODEL), "", (dw, dh), min_score)
    boxes, n = [], 0
    while True:
        if n % every:
            if not cap.grab():
                break
            boxes.append([])
        else:
            ok, frame = cap.read()
            if not ok:
                break
            if scale != 1.0:
                frame = cv2.resize(frame, (dw, dh), interpolation=cv2.INTER_AREA)
            _, faces = det.detect(frame)
            boxes.append([[float(v) / scale for v in f[:4]] for f in (faces if faces is not None else [])])
        n += 1
    cap.release()
    return boxes, fps, w, h


def blur_region(frame, box, pad_x: float, pad_y: float, strength: float):
    import cv2
    import numpy as np
    H, W = frame.shape[:2]
    x, y, bw, bh = box
    cx, cy = x + bw / 2, y + bh / 2 - bh * 0.05
    rx, ry = bw * (0.5 + pad_x), bh * (0.5 + pad_y)
    x0, y0 = max(0, int(cx - rx)), max(0, int(cy - ry))
    x1, y1 = min(W, int(cx + rx)), min(H, int(cy + ry))
    if x1 - x0 < 4 or y1 - y0 < 4:
        return
    roi = frame[y0:y1, x0:x1]
    # pixelate to ~1/strength blocks across the face, then soften the blocks
    blocks = max(4, int(round(1 / strength)))
    small = cv2.resize(roi, (blocks, max(4, int(blocks * roi.shape[0] / roi.shape[1]))), interpolation=cv2.INTER_AREA)
    pix = cv2.resize(small, (roi.shape[1], roi.shape[0]), interpolation=cv2.INTER_LINEAR)
    k = max(3, (min(roi.shape[:2]) // 6) | 1)
    pix = cv2.GaussianBlur(pix, (k, k), 0)
    mask = np.zeros(roi.shape[:2], np.float32)
    cv2.ellipse(mask, (int(cx - x0), int(cy - y0)), (int(rx), int(ry)), 0, 0, 360, 1.0, -1)
    feather = max(3, (min(roi.shape[:2]) // 10) | 1)
    mask = cv2.GaussianBlur(mask, (feather, feather), 0)[..., None]
    frame[y0:y1, x0:x1] = (pix * mask + roi * (1 - mask)).astype(frame.dtype)


def contact_sheet(path: str, out: str, n: int = 12) -> None:
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", path]).decode().strip())
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-vf",
                    f"fps={n / dur:.4f},scale=270:-1,tile=6x{(n + 5) // 6}", "-frames:v", "1", out], check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("output")
    ap.add_argument("--strength", type=float, default=0.08, help="block size as a fraction of the face (bigger = blurrier)")
    ap.add_argument("--hold", type=int, default=6, help="frames a detection is kept either side (default 6)")
    ap.add_argument("--min-score", type=float, default=0.5)
    ap.add_argument("--pad-x", type=float, default=0.35, help="extra width around the box, per side, as a fraction")
    ap.add_argument("--pad-y", type=float, default=0.45, help="extra height around the box, per side")
    ap.add_argument("--detect-width", type=int, default=0,
                    help="detect on frames scaled to this width (e.g. 540) for speed; 0 = full size (default, "
                         "needed for a small picture-in-picture face)")
    ap.add_argument("--every", type=int, default=1, help="detect on every Nth frame only (default 1 = every frame)")
    a = ap.parse_args()
    if a.every < 1:
        ap.error("--every must be 1 or more")
    # a frame between two detections must still see one inside its hold window
    a.hold = max(a.hold, a.every)

    import cv2
    if not MODEL.exists():
        raise SystemExit(f"YuNet model missing at {MODEL}; see face_track.py for the download")
    boxes, fps, w, h = detect_all(a.video, a.min_score, a.detect_width, a.every)
    sampled = [b for i, b in enumerate(boxes) if i % a.every == 0]
    print(f"{len(boxes)} frames, detected on {len(sampled)}, faces found on {sum(1 for b in sampled if b)}")

    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                            "-r", f"{fps}", "-i", "-", "-i", a.video, "-map", "0:v", "-map", "1:a?",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                            "-c:a", "copy", "-movflags", "+faststart", a.output], stdin=subprocess.PIPE)
    cap = cv2.VideoCapture(a.video)
    i = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        for j in range(max(0, i - a.hold), min(len(boxes), i + a.hold + 1)):
            for b in boxes[j]:
                blur_region(frame, b, a.pad_x, a.pad_y, a.strength)
        enc.stdin.write(frame.tobytes())
        i += 1
    cap.release()
    enc.stdin.close()
    enc.wait()
    sheet = str(Path(a.output).with_suffix("")) + "_sheet.png"
    contact_sheet(a.output, sheet)
    print(f"wrote {a.output}\ncheck {sheet} before sharing")


if __name__ == "__main__":
    main()
