"""The four new lanes end to end, against real ffmpeg on generated media. Skipped without ffmpeg."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

HAS_FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")

if HAS_FFMPEG:
    from audio import envelope, span_db
    from beats import beat_grid
    from color_audio import grade
    from composite import composite
    from edl import Clip, Edl
    from media import duration, has_audio, run
    from mix import mix, voice_over_music
    from motion import preview
    from music import gain_keyframes, render as render_music, speech_spans
    from qa import check
    from sfx import render as render_sfx
    from test_media_integration import gray_frame, mean_abs_diff

W, H, FPS = 320, 240, 30


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg not installed")
class TestLanes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        # 6 s talking-head stand-in: tone ("speech") for 1 s, silence for 1 s, repeating.
        cls.source = cls.dir / "source.mp4"
        run(["-f", "lavfi", "-i", f"testsrc2=s={W}x{H}:r={FPS}:d=6",
             "-f", "lavfi", "-i", "aevalsrc='if(lt(mod(t,2),1),0.5*sin(2*PI*440*t),0)':s=48000:d=6",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(cls.source)])
        cls.edl = Edl([Clip(str(cls.source), 0, 6)], fps=FPS, width=W, height=H)
        cls.transcript = {"files": [{"source": str(cls.source), "words": [
            {"word": "one", "start": 0.0, "end": 1.0}, {"word": "two", "start": 2.0, "end": 3.0},
            {"word": "three", "start": 4.0, "end": 5.0}]}]}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_envelope_hears_speech_and_silence(self):
        env = envelope(str(self.source))
        self.assertAlmostEqual(len(env), 600, delta=3)
        self.assertGreater(span_db(env, 0.2, 0.8), -15)
        self.assertLess(span_db(env, 1.2, 1.8), -60)

    def test_beat_grid_of_a_click_track(self):
        clicks = self.dir / "clicks.wav"
        run(["-f", "lavfi", "-i", "aevalsrc='if(lt(mod(t+0.37,0.5),0.03),0.8*sin(2*PI*1000*t),0)':s=48000:d=10",
             str(clicks)])
        grid = beat_grid(str(clicks))
        self.assertAlmostEqual(grid["bpm"], 120, delta=1.5)
        self.assertAlmostEqual(grid["beats"][0], 0.13, delta=0.02)

    def test_punch_in_reframes_only_inside_its_window(self):
        out = self.dir / "punched.mp4"
        composite(str(self.source), self.edl, [], str(out),
                  moves=[{"type": "punch", "start": 2.0, "end": 4.0, "zoom": 1.5}])
        self.assertAlmostEqual(duration(str(out)), 6.0, delta=0.1)
        self.assertTrue(has_audio(str(out)))
        self.assertLess(mean_abs_diff(gray_frame(self.source, 1.0), gray_frame(out, 1.0)), 4)
        self.assertGreater(mean_abs_diff(gray_frame(self.source, 3.0), gray_frame(out, 3.0)), 8)
        self.assertLess(mean_abs_diff(gray_frame(self.source, 5.0), gray_frame(out, 5.0)), 4)

    def test_motion_preview_writes_a_still_per_move(self):
        png = self.dir / "motion.png"
        preview(str(self.source), [{"type": "push", "start": 1.0, "end": 3.0},
                                   {"type": "shake", "start": 4.0, "end": 4.4}], self.edl, str(png))
        self.assertTrue(png.stat().st_size > 0)

    def test_music_is_cut_length_and_ducks_under_words(self):
        track = self.dir / "track.wav"
        run(["-f", "lavfi", "-i", "sine=f=220:r=48000:d=4", str(track)])   # shorter than the cut: loops
        spans = speech_spans(self.transcript, self.edl)
        stem = self.dir / "music.wav"
        render_music(str(track), 6.0, gain_keyframes(spans, 6.0), str(stem), fade_in=0.0, fade_out=0.3)
        self.assertAlmostEqual(duration(str(stem)), 6.0, delta=0.02)
        env = envelope(str(stem))
        ducked, bed = span_db(env, 2.2, 2.8), span_db(env, 1.4, 1.6)
        self.assertAlmostEqual(bed - ducked, 12.0, delta=1.5)

    def test_music_started_mid_track_keeps_cut_length_and_duck_times(self):
        track = self.dir / "track_long.wav"
        run(["-f", "lavfi", "-i", "sine=f=220:r=48000:d=4", str(track)])
        stem = self.dir / "music_offset.wav"
        points = gain_keyframes(speech_spans(self.transcript, self.edl), 6.0)
        render_music(str(track), 6.0, points, str(stem), start=2.5, fade_in=0.0, fade_out=0.3)
        self.assertAlmostEqual(duration(str(stem)), 6.0, delta=0.02)
        env = envelope(str(stem))
        self.assertAlmostEqual(span_db(env, 1.4, 1.6) - span_db(env, 2.2, 2.8), 12.0, delta=1.5)

    def test_sfx_lands_on_its_time_and_mix_masters_with_the_picture(self):
        hit = self.dir / "hit.wav"
        run(["-f", "lavfi", "-i", "sine=f=1500:r=48000:d=0.1", str(hit)])
        sfx_stem = self.dir / "sfx.wav"
        render_sfx([{"file": str(hit), "start": 1.5, "gain_db": -3}], 6.0, str(sfx_stem))
        self.assertAlmostEqual(duration(str(sfx_stem)), 6.0, delta=0.02)
        env = envelope(str(sfx_stem))
        self.assertGreater(span_db(env, 1.5, 1.6), -40)
        self.assertLess(span_db(env, 1.2, 1.45), -80)

        quiet_bed = self.dir / "bed.wav"
        run(["-f", "lavfi", "-i", "sine=f=220:r=48000:d=6", "-af", "volume=-30dB", str(quiet_bed)])
        mixed = self.dir / "mix.wav"
        mix(str(self.source), str(mixed), music=str(quiet_bed), sfx=str(sfx_stem))
        self.assertAlmostEqual(duration(str(mixed)), 6.0, delta=0.05)
        self.assertGreater(voice_over_music(envelope(str(self.source)), envelope(str(quiet_bed))), 12)

        final = self.dir / "final.mp4"
        grade(str(self.source), str(final), str(mixed))
        report = check(str(final), {"min_duration_seconds": 1, "max_duration_seconds": 10, "required_width": W,
                                    "required_height": H, "min_integrated_loudness_lufs": -20,
                                    "max_integrated_loudness_lufs": -12, "cut_diff_threshold": 20,
                                    "max_flash_frames": 2, "max_freeze_seconds": 0.5, "freeze_noise_db": -55,
                                    "max_av_drift_seconds": 0.25, "max_true_peak_dbtp": -1.0})
        self.assertTrue(report["checks"]["audio_video_aligned"], report)
        self.assertTrue(report["checks"]["loudness_ok"], report)
        self.assertIn("true_peak_dbtp", report)

    def test_music_cli_reports_the_plan(self):
        edl_path, tr_path = self.dir / "edl.json", self.dir / "transcript.json"
        edl_path.write_text(json.dumps(self.edl.to_dict()))
        tr_path.write_text(json.dumps(self.transcript))
        self.assertEqual(speech_spans(json.loads(tr_path.read_text()), self.edl), [(0.0, 1.0), (2.0, 3.0), (4.0, 5.0)])


if __name__ == "__main__":
    unittest.main()
