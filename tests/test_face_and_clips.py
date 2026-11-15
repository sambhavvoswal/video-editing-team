import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import clips  # noqa: E402
import face_check  # noqa: E402
import face_track  # noqa: E402
import reframe  # noqa: E402
from media import is_vfr  # noqa: E402

HAS_FFMPEG = shutil.which("ffmpeg") is not None


def track_of(boxes, fps=5.0):
    return {"fps": fps, "samples": [{"t": i / fps, "box": b} for i, b in enumerate(boxes)]}


class TestFaceTrack(unittest.TestCase):
    FACE = [360, 300, 360, 520]

    def test_hands_are_not_the_speaker(self):
        # Clasped hands below the face: bigger box, high score, listed first. The speaker is
        # wherever the face usually is, so the face wins every sample it appears in.
        hands = [370, 1290, 400, 500]
        picks = face_track.pick_speaker([[self.FACE], [hands, self.FACE], [self.FACE], [self.FACE]])
        self.assertEqual(picks, [self.FACE] * 4)

    def test_a_lone_far_detection_is_dropped(self):
        picks = face_track.pick_speaker([[self.FACE], [[370, 1290, 400, 500]], [self.FACE]])
        self.assertIsNone(picks[1])

    def test_no_faces_anywhere(self):
        self.assertEqual(face_track.pick_speaker([[], []]), [None, None])

    def test_smoothing_removes_a_one_sample_jump(self):
        boxes = [self.FACE, self.FACE, [360, 380, 360, 520], self.FACE, self.FACE]
        smoothed = face_track.smooth([{"t": i, "box": b} for i, b in enumerate(boxes)])
        self.assertEqual(smoothed[2]["box"][1], 300)

    def test_gaps_stay_gaps(self):
        smoothed = face_track.smooth([{"t": 0, "box": self.FACE}, {"t": 1, "box": None}])
        self.assertIsNone(smoothed[1]["box"])

    def test_chin_and_top_over_a_window(self):
        tr = track_of([[0, 300, 100, 500], [0, 320, 100, 520], None])
        self.assertEqual(face_track.chin_y(tr, 0, 1), 840)
        self.assertEqual(face_track.top_y(tr, 0, 1), 300)
        self.assertIsNone(face_track.chin_y(tr, 5, 6))

    def test_face_at_needs_a_nearby_sample(self):
        tr = track_of([self.FACE, None])
        self.assertEqual(face_track.face_at(tr, 0.05), self.FACE)
        self.assertIsNone(face_track.face_at(tr, 0.2))   # nearest sample has no face
        self.assertIsNone(face_track.face_at(tr, 3.0))   # nothing within one interval


class TestFaceCheckMaths(unittest.TestCase):
    def test_zoom_moves_the_chin_down(self):
        camera = {"origin": [490, 520], "samples": [[0.0, 1.0], [1.0, 1.2]]}
        x, y, w, h = face_check.zoomed_box([340, 300, 300, 580], camera, 1.0)
        self.assertAlmostEqual(y + h, 520 + (880 - 520) * 1.2)
        self.assertEqual(face_check.zoomed_box([1, 2, 3, 4], None, 1.0), [1, 2, 3, 4])

    def test_covered_fraction(self):
        w, h = 10, 10
        alpha = bytearray(w * h)
        for y in range(5, 10):          # bottom half of the frame is a graphic
            for x in range(w):
                alpha[y * w + x] = 255
        self.assertAlmostEqual(face_check.covered_fraction(bytes(alpha), w, h, [0, 0, 10, 10], 1.0), 0.5)
        self.assertEqual(face_check.covered_fraction(bytes(alpha), w, h, [0, 0, 10, 4], 1.0), 0.0)

    def test_spans_merge_neighbouring_samples(self):
        self.assertEqual(face_check.spans([1.0, 1.2, 1.4, 3.0], 0.2), [[1.0, 1.6], [3.0, 3.2]])


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg not installed")
class TestFaceCheckOnPixels(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        # A 1 s overlay at 5 fps: a white card at y 900-1100 on a transparent 1080x1920 canvas.
        self.overlay = self.tmp / "overlay.mov"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                        "color=c=black@0.0:s=1080x1920:r=5:d=1,format=rgba",
                        "-f", "lavfi", "-i", "color=c=white:s=800x200:r=5:d=1,format=rgba",
                        "-filter_complex", "[0][1]overlay=140:900", "-c:v", "prores_ks", "-profile:v", "4444",
                        "-pix_fmt", "yuva444p10le", str(self.overlay)], check=True)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_card_below_the_chin_is_clear(self):
        face = track_of([[360, 300, 360, 540]] * 5)  # chin at 840
        self.assertTrue(face_check.check(str(self.overlay), face)["clear"])

    def test_card_on_the_chin_fails(self):
        face = track_of([[360, 400, 360, 600]] * 5)  # chin at 1000: the card covers its bottom
        report = face_check.check(str(self.overlay), face)
        self.assertFalse(report["clear"])
        self.assertTrue(report["face_covered"])

    def test_zoom_pushes_a_clear_chin_into_the_card(self):
        face = track_of([[360, 300, 360, 540]] * 5)
        camera = {"origin": [490, 520], "samples": [[0.0, 1.3], [1.0, 1.3]]}  # chin -> 520 + 320*1.3 = 936
        self.assertFalse(face_check.check(str(self.overlay), face, camera)["clear"])

    def test_untracked_time_is_listed_not_passed(self):
        report = face_check.check(str(self.overlay), track_of([None] * 5))
        self.assertTrue(report["unchecked_no_face"])


class TestClips(unittest.TestCase):
    def words(self, spec):
        """spec: list of (word, start, end)."""
        return [{"word": w, "start": s, "end": e} for w, s, e in spec]

    def transcript(self):
        return {"files": [{"source": "a.mp4", "words": self.words([
            ("Hook", 1.0, 1.5), ("line.", 1.6, 2.0),
            ("Middle", 3.0, 3.5), ("part.", 3.6, 9.0),
            ("Payoff", 10.0, 10.5), ("here.", 10.6, 20.0),
        ])}]}

    def test_sentences_split_on_end_punctuation(self):
        self.assertEqual(len(clips.sentences(self.transcript()["files"][0]["words"])), 3)

    def test_snap_pads_into_silence_but_not_into_words(self):
        self.assertEqual(clips.snap(None, 1.0, 2.0, 3.0), (0.85, 2.35))
        self.assertEqual(clips.snap(0.95, 1.0, 2.0, 2.1), (1.0, 2.05))

    def test_candidates_are_whole_sentences_within_bounds(self):
        found = clips.candidates(self.transcript(), 5, 12)
        self.assertTrue(found)
        for c in found:
            self.assertTrue(5 <= c["duration"] <= 12)
            self.assertTrue(c["text"].endswith("."))
        self.assertEqual(found[0]["hook"], "Hook line.")

    def test_nothing_fits(self):
        self.assertEqual(clips.candidates(self.transcript(), 100, 200), [])


class TestReframe(unittest.TestCase):
    def test_steady_face_gives_one_key(self):
        face = track_of([[900, 200, 120, 160]] * 20)
        keys = reframe.crop_keys(face, 0, 4, 1920, 608)
        self.assertEqual(len(keys), 1)
        self.assertAlmostEqual(keys[0][1], 960 - 304)

    def test_small_drift_stays_inside_the_dead_zone(self):
        face = track_of([[900 + (i % 2) * 40, 200, 120, 160] for i in range(20)])
        self.assertEqual(len(reframe.crop_keys(face, 0, 4, 1920, 608)), 1)

    def test_a_real_move_holds_then_glides(self):
        face = track_of([[900, 200, 120, 160]] * 10 + [[1400, 200, 120, 160]] * 10)
        keys = reframe.crop_keys(face, 0, 4, 1920, 608)
        self.assertEqual(len(keys), 3)
        (t0, x0), (t1, x1), (t2, x2) = keys
        self.assertEqual(x1, x0)                     # hold up to the move
        self.assertAlmostEqual(t2 - t1, reframe.EASE)
        self.assertAlmostEqual(x2, 1460 - 304)       # then centre the face

    def test_crop_never_leaves_the_frame(self):
        face = track_of([[1850, 200, 60, 160]] * 5)
        self.assertEqual(reframe.crop_keys(face, 0, 1, 1920, 608)[0][1], 1920 - 608)

    def test_expression(self):
        self.assertEqual(reframe.x_expression([(0.0, 100.0)]), "100.0")
        expr = reframe.x_expression([(0.0, 100.0), (1.0, 100.0), (1.6, 400.0)])
        self.assertTrue(expr.startswith("if(lt(t\\,1.0)\\,100.0\\,"))
        self.assertIn("400.0", expr)


class TestVfr(unittest.TestCase):
    def test_constant_and_variable(self):
        self.assertFalse(is_vfr({"r_frame_rate": "30/1", "avg_frame_rate": "30/1"}))
        self.assertFalse(is_vfr({"r_frame_rate": "30000/1001", "avg_frame_rate": "30000/1001"}))
        self.assertTrue(is_vfr({"r_frame_rate": "60/1", "avg_frame_rate": "28743/1000"}))
        self.assertFalse(is_vfr({"r_frame_rate": "0/0", "avg_frame_rate": "0/0"}))


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg not installed")
class TestQaUnverified(unittest.TestCase):
    def test_end_card_and_face_are_listed(self):
        import qa
        tmp = Path(tempfile.mkdtemp())
        try:
            video = tmp / "v.mp4"
            # 3 s of grey, then a hard cut to white for the last second: a baked end card.
            subprocess.run(["ffmpeg", "-v", "error", "-y",
                            "-f", "lavfi", "-i", "color=c=gray:s=320x240:r=30:d=3",
                            "-f", "lavfi", "-i", "color=c=white:s=320x240:r=30:d=1",
                            "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
                            "-filter_complex", "[0][1]concat=n=2:v=1:a=0[v]", "-map", "[v]", "-map", "2:a",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(video)], check=True)
            spec = json.loads((Path(__file__).parent.parent / "config/qa_spec.json").read_text())
            report = qa.check(str(video), spec)
            joined = " ".join(report["unverified"])
            self.assertIn("near the end", joined)
            self.assertIn("face", joined)
            self.assertNotIn("face_clear", report["checks"])
            report = qa.check(str(video), spec, face_report={"clear": False, "unchecked_no_face": []})
            self.assertFalse(report["checks"]["face_clear"])
        finally:
            shutil.rmtree(tmp)
