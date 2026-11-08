"""End-to-end checks against real ffmpeg on generated test media. Skipped without ffmpeg."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

HAS_FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")

if HAS_FFMPEG:
    from assemble import assemble
    from captions import burn_in
    from color_audio import preview
    from composite import composite
    from edl import Clip, Edl, save_edl
    from media import duration, run
    from qa import check
    from scene_stats import av_drift, find_flash_frames, frame_cuts, freeze_spans
    from silence import detect
    from verify import check_edl
    from watch import contact_sheets

W, H, FPS = 320, 240, 30


def gray_frame(path: Path, t: float) -> bytes:
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(path), "-frames:v", "1",
         "-vf", "scale=32:24", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True, check=True,
    ).stdout


def mean_abs_diff(a: bytes, b: bytes) -> float:
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg not installed")
class TestMediaPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        # 6s talking-head stand-in: 1s tone, 1s silence, repeating.
        cls.source = cls.dir / "source.mp4"
        run(["-f", "lavfi", "-i", f"testsrc2=s={W}x{H}:r={FPS}:d=6",
             "-f", "lavfi", "-i", "aevalsrc='if(lt(mod(t,2),1),0.5*sin(2*PI*440*t),0)':s=48000:d=6",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(cls.source)])
        cls.plate = cls.dir / "plate.mp4"
        run(["-f", "lavfi", "-i", f"color=c=red:s=200x150:r={FPS}:d=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(cls.plate)])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_silence_detection_finds_speech_bursts(self):
        spans = detect(str(self.source))["speech"]
        self.assertEqual(len(spans), 3)
        for (start, end), expected in zip(spans, [0, 2, 4]):
            self.assertAlmostEqual(start, expected, delta=0.1)
            self.assertAlmostEqual(end, expected + 1, delta=0.1)

    def test_assemble_is_frame_accurate_and_handles_silent_sources(self):
        silent = self.dir / "silent.mp4"
        run(["-f", "lavfi", "-i", f"testsrc=s=640x360:r=25:d=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(silent)])
        edl = Edl([Clip(str(self.source), 0.5, 1.5), Clip(str(silent), 0.0, 1.0), Clip(str(self.source), 2.0, 3.0)],
                  fps=FPS, width=W, height=H)
        edl_path, out = self.dir / "edl.json", self.dir / "cut.mp4"
        save_edl(edl, edl_path)
        assemble(str(edl_path), str(out))
        self.assertAlmostEqual(duration(str(out)), 3.0, delta=2 / FPS + 0.03)

    def test_assemble_starts_picture_and_sound_together_on_the_frame_grid(self):
        # Per-segment AAC priming used to push the picture to 0.0213s: 21 ms late, off-grid.
        edl = Edl([Clip(str(self.source), 0.5, 1.5), Clip(str(self.source), 2.0, 3.0)], fps=FPS, width=W, height=H)
        edl_path, out = self.dir / "edl_grid.json", self.dir / "cut_grid.mp4"
        save_edl(edl, edl_path)
        assemble(str(edl_path), str(out))
        starts = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,start_time", "-of", "json", str(out)],
            capture_output=True, text=True, check=True,
        ).stdout
        for stream in json.loads(starts)["streams"]:
            self.assertAlmostEqual(float(stream["start_time"]), 0.0, delta=0.001, msg=stream["codec_type"])

    def test_composite_shows_plate_only_in_its_window(self):
        edl = Edl([Clip(str(self.source), 0, 6)], fps=FPS, width=W, height=H)
        out = self.dir / "composited.mp4"
        composite(str(self.source), edl, [{"file": str(self.plate), "start": 2.0, "end": 4.0, "layout": "pip",
                                          "position": "center"}], str(out))
        self.assertAlmostEqual(duration(str(out)), 6.0, delta=0.1)
        self.assertLess(mean_abs_diff(gray_frame(self.source, 1.0), gray_frame(out, 1.0)), 4)
        self.assertGreater(mean_abs_diff(gray_frame(self.source, 3.0), gray_frame(out, 3.0)), 8)
        self.assertLess(mean_abs_diff(gray_frame(self.source, 5.0), gray_frame(out, 5.0)), 4)

    def test_back_to_back_plates_never_flash_the_picture_between_them(self):
        # Off-grid starts, as Edl.place() produces after rounding to the millisecond.
        red, blue = self.dir / "red.mp4", self.dir / "blue.mp4"
        for path, colour in ((red, "red"), (blue, "blue")):
            run(["-f", "lavfi", "-i", f"color=c={colour}:s={W}x{H}:r={FPS}:d=1",
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)])
        edl = Edl([Clip(str(self.source), 0, 4)], fps=FPS, width=W, height=H)
        out = self.dir / "joined_plates.mp4"
        composite(str(self.source), edl, [{"file": str(red), "start": 1.017, "end": 2.017, "layout": "full"},
                                          {"file": str(blue), "start": 2.017, "end": 3.017, "layout": "full"}],
                  str(out))
        rgb = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-vf", "scale=1:1",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        frames = [rgb[i:i + 3] for i in range(0, len(rgb), 3)]
        covered = frames[round(1.017 * FPS) + 1: round(3.017 * FPS)]
        uncovered = [i for i, (r, g, b) in enumerate(covered) if not (r > 200 or b > 200)]
        self.assertEqual(uncovered, [], "picture showed through between the plates")

    def test_flash_frame_is_detected(self):
        flashy = self.dir / "flash.mp4"
        run(["-f", "lavfi", "-i", f"color=c=red:s={W}x{H}:r={FPS}:d=1",
             "-f", "lavfi", "-i", f"color=c=blue:s={W}x{H}:r={FPS}:d={1 / FPS}",
             "-f", "lavfi", "-i", f"color=c=green:s={W}x{H}:r={FPS}:d=1",
             "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]", "-map", "[v]",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", str(flashy)])
        flashes = find_flash_frames(frame_cuts(str(flashy)), FPS)
        self.assertEqual(len(flashes), 1)
        self.assertAlmostEqual(flashes[0], 1.0, delta=0.05)

    def test_qa_report(self):
        report = check(str(self.source), self.spec())
        self.assertTrue(report["checks"]["resolution_ok"])
        self.assertTrue(report["checks"]["duration_ok"])
        self.assertTrue(report["checks"]["no_frozen_frames"])
        self.assertTrue(report["checks"]["audio_video_aligned"])
        self.assertIsInstance(report["integrated_loudness_lufs"], float)

    @staticmethod
    def spec(**overrides):
        return {"min_duration_seconds": 1, "max_duration_seconds": 10, "required_width": W, "required_height": H,
                "min_integrated_loudness_lufs": -40, "max_integrated_loudness_lufs": 0,
                "cut_diff_threshold": 20, "max_flash_frames": 2, "max_freeze_seconds": 0.5,
                "freeze_noise_db": -55, "max_av_drift_seconds": 0.25, **overrides}

    # --- gate 1: the editor checks the EDL against its sources before rendering ---

    def test_verify_rejects_a_clip_that_outruns_its_source(self):
        edl = Edl([Clip(str(self.source), 0.0, 12.0)], fps=FPS, width=W, height=H)  # source is 6s
        problems = check_edl(edl)
        self.assertEqual(len(problems), 1)
        self.assertIn("ends at 6", problems[0])

    def test_verify_passes_a_clip_inside_its_source(self):
        edl = Edl([Clip(str(self.source), 0.5, 4.0)], fps=FPS, width=W, height=H)
        self.assertEqual(check_edl(edl), [])

    def test_assemble_refuses_an_edl_that_does_not_fit(self):
        edl_path = self.dir / "overrun.json"
        save_edl(Edl([Clip(str(self.source), 0.0, 12.0)], fps=FPS, width=W, height=H), edl_path)
        with self.assertRaises(ValueError):
            assemble(str(edl_path), str(self.dir / "never_written.mp4"))

    # --- gate 2: QA catches the same fault in a render it did not produce ---

    def test_qa_catches_a_frozen_picture_over_running_audio(self):
        frozen = self.dir / "frozen.mp4"
        run(["-f", "lavfi", "-i", f"testsrc2=s={W}x{H}:r={FPS}:d=1",
             "-f", "lavfi", "-i", f"color=c=red:s={W}x{H}:r={FPS}:d=3",
             "-f", "lavfi", "-i", "sine=f=440:r=48000:d=4",
             "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]", "-map", "[v]", "-map", "2:a",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(frozen)])
        spans = freeze_spans(str(frozen))
        self.assertEqual(len(spans), 1)
        self.assertAlmostEqual(spans[0][0], 1.0, delta=0.1)
        self.assertAlmostEqual(spans[0][1], 4.0, delta=0.1)
        self.assertFalse(check(str(frozen), self.spec())["checks"]["no_frozen_frames"])

    def test_av_drift_is_zero_on_an_aligned_render(self):
        self.assertLess(abs(av_drift(str(self.source))), 0.25)

    def test_watch_writes_sheets_including_partial_last_sheet(self):
        index = contact_sheets(str(self.source), str(self.dir / "watch"), fps=2, cols=4, rows=2, width=160, grid=True)
        self.assertEqual(index["frames"], 12)
        self.assertEqual(len(index["sheets"]), 2)

    def test_color_preview_and_caption_burn_in(self):
        still = self.dir / "preview.png"
        preview(str(self.source), str(still))
        self.assertTrue(still.stat().st_size > 0)

        srt = self.dir / "c.srt"
        srt.write_text("1\n00:00:00,500 --> 00:00:01,500\nhello\n")
        captioned = self.dir / "captioned.mp4"
        burn_in(str(self.source), str(srt), str(captioned))
        self.assertAlmostEqual(duration(str(captioned)), 6.0, delta=0.1)


if __name__ == "__main__":
    unittest.main()
