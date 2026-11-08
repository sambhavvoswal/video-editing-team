"""The four build lanes - transcript-reader, motion-designer, audio expert, sound-designer - without ffmpeg."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from audio import mean_db, snap_onsets, span_db  # noqa: E402
from beats import beat_times, best_start, onset_strength, tempo  # noqa: E402
from composite import build_filter  # noqa: E402
from edl import Clip, Edl  # noqa: E402
from mix import voice_over_music  # noqa: E402
from motion import motion_filter, offset_expr, overlaps, zoom_expr  # noqa: E402
from music import gain_keyframes, speech_spans, volume_expr  # noqa: E402
from read_transcript import read_file  # noqa: E402
from sfx import build_filter as sfx_filter, crowding  # noqa: E402
from verify import check_cues  # noqa: E402


def w(word, start, end, probability=0.9):
    return {"word": word, "start": start, "end": end, "probability": probability}


class TestPlace(unittest.TestCase):
    def setUp(self):
        self.edl = Edl(clips=[Clip("a.mp4", 10, 20), Clip("a.mp4", 30, 40)])

    def test_cue_without_duration_is_a_point(self):
        placed, _ = self.edl.place([{"type": "shake", "anchor": {"source": "a.mp4", "time": 31.0}, "lead": 0.2}])
        self.assertEqual((placed[0]["start"], placed[0]["end"]), (10.8, 10.8))

    def test_cut_word_names_the_cue(self):
        _, warnings = self.edl.place([{"type": "punch", "anchor": {"source": "a.mp4", "time": 25.0, "word": "gone"}}])
        self.assertIn("punch", warnings[0])
        self.assertIn("gone", warnings[0])


class TestTranscriptReader(unittest.TestCase):
    def test_snap_moves_an_early_word_to_its_onset_only(self):
        env = [-80.0] * 50 + [-20.0] * 100       # quiet until 0.5 s, then speech
        words = [w("early", 0.2, 1.0), w("running", 0.6, 0.9)]
        snapped = snap_onsets(words, env)
        self.assertAlmostEqual(snapped[0]["start"], 0.5)
        self.assertEqual(snapped[1]["start"], 0.6)

    def test_mean_db_averages_power(self):
        self.assertAlmostEqual(mean_db([-20.0, -20.0]), -20.0)
        self.assertGreater(mean_db([-20.0, -80.0]), -24.0)   # the loud half dominates
        self.assertAlmostEqual(span_db([-30.0] * 10, 0.0, 0.1), -30.0)

    def test_reading_marks_hook_pauses_fillers_emphasis_and_doubts(self):
        words = [w("Um,", 0.0, 0.2), w("this", 0.3, 0.5), w("changes", 0.5, 0.9), w("everything.", 0.9, 1.4),
                 w("You", 2.0, 2.1), w("know", 2.1, 2.3), w("the", 2.3, 2.4), w("price", 2.4, 2.7),
                 w("dropped", 2.7, 3.0), w("massively.", 3.0, 3.4, probability=0.3)]
        env = [-25.0] * 400
        for i in range(300, 340):    # "massively" said 9 dB louder
            env[i] = -16.0
        reading = read_file({"source": "a.mp4", "words": words}, env)
        self.assertEqual(reading["hook"]["text"], "Um, this changes everything.")
        self.assertEqual(len(reading["sentences"]), 2)
        self.assertEqual([p["after"] for p in reading["pauses"]], ["everything."])
        self.assertEqual([f["word"] for f in reading["fillers"]], ["Um,", "You"])
        self.assertIn("massively.", [e["word"] for e in reading["emphasis"]])
        self.assertEqual(reading["check"][0]["word"], "massively.")
        self.assertEqual(set(reading["emphasis"][0]), {"source", "time", "word", "score", "why"})


class TestBeats(unittest.TestCase):
    def test_tempo_and_phase_of_a_click_track(self):
        onsets = [0.0] * 1000
        for i in range(13, 1000, 50):    # a click every 0.5 s from 0.13 s: 120 BPM
            onsets[i] = 30.0
        bpm = tempo(onsets)
        self.assertAlmostEqual(bpm, 120, delta=1)
        beats = beat_times(onsets, bpm)
        self.assertAlmostEqual(beats[0], 0.13, delta=0.011)
        self.assertAlmostEqual(beats[1] - beats[0], 0.5, delta=0.011)

    def test_onsets_only_count_rises(self):
        self.assertEqual(onset_strength([-90.0, -20.0, -30.0]), [0.0, 40.0, 0.0])

    def test_best_start_lands_hits_on_beats(self):
        beats = [round(i * 0.5, 2) for i in range(40)]
        start, on = best_start(beats, [1.2, 2.2, 3.7], search=2.0)
        self.assertAlmostEqual(start, 0.3)
        self.assertEqual(on, 3)


class TestMusic(unittest.TestCase):
    def test_words_merge_into_lines_across_short_gaps(self):
        transcript = {"files": [{"source": "a.mp4", "words": [w("a", 1.0, 1.2), w("b", 1.4, 1.6), w("c", 3.0, 3.5)]}]}
        self.assertEqual(speech_spans(transcript, Edl([Clip("a.mp4", 0, 5)])), [(1.0, 1.6), (3.0, 3.5)])

    def test_ducks_under_each_line_and_swells_between(self):
        points = gain_keyframes([(1.0, 2.0), (4.0, 5.0)], 6.0, bed_db=-8, duck_db=-20, ramp=0.25)
        self.assertEqual(points, [(0.0, -8), (0.75, -8), (1.0, -20), (2.0, -20), (2.25, -8),
                                  (3.75, -8), (4.0, -20), (5.0, -20), (5.25, -8), (6.0, -8)])

    def test_line_at_the_very_start_starts_ducked(self):
        points = gain_keyframes([(0.1, 1.0)], 2.0, bed_db=-8, duck_db=-20, ramp=0.25)
        self.assertEqual(points[0], (0.0, -8))
        self.assertEqual(points[1], (0.1, -20))

    def test_volume_expression_has_one_term_per_segment(self):
        expr = volume_expr([(0.0, -8), (1.0, -20), (2.0, -20)])
        self.assertEqual(expr.count("gte(t,"), 3)


class TestMotion(unittest.TestCase):
    def test_punch_push_and_shake_terms(self):
        moves = [{"type": "punch", "start": 1, "end": 2, "zoom": 1.2},
                 {"type": "push", "start": 3, "end": 5},
                 {"type": "shake", "start": 1.5, "end": 1.8, "amplitude": 10}]
        z = zoom_expr(moves, 1000)
        self.assertIn("0.2000*gte(t,1)*lt(t,2)", z)
        self.assertIn("(3-2*min(1,(t-3)/2))", z)
        self.assertIn("0.0200*gte(t,1.5)*lt(t,1.8)", z)   # shake margin: 2 x 10 px of 1000
        self.assertIn("sin(2*PI*18", offset_expr(moves, 0))
        self.assertIn("cos(2*PI*18", offset_expr(moves, 1))

    def test_focus_holds_the_face_still(self):
        x = offset_expr([{"type": "punch", "start": 0, "end": 1, "focus": [0.7, 0.3]}], 0)
        self.assertEqual(x, "clip((iw-ow)*(0.5+0.2000*gte(t,0)*lt(t,1)),0,iw-ow)")

    def test_filter_scales_per_frame_then_crops_back(self):
        f = motion_filter([{"type": "punch", "start": 0, "end": 1}], 1080, 1920)
        self.assertTrue(f.startswith("scale=w='trunc(iw*("))
        self.assertIn(":eval=frame,crop=1080:1920:", f)

    def test_bad_moves_are_refused(self):
        with self.assertRaises(ValueError):
            zoom_expr([{"type": "spin", "start": 0, "end": 1}], 100)
        with self.assertRaises(ValueError):
            zoom_expr([{"type": "punch", "start": 0, "end": 1, "zoom": 0.9}], 100)

    def test_overlapping_zooms_warn_but_a_shake_on_top_does_not(self):
        moves = [{"type": "punch", "start": 0, "end": 2}, {"type": "shake", "start": 1, "end": 1.3},
                 {"type": "push", "start": 1.5, "end": 3}]
        self.assertEqual(len(overlaps(moves)), 1)

    def test_composite_runs_moves_under_the_plates(self):
        graph, out = build_filter([{"start": 1, "end": 2}], 1920, 1080,
                                  moves=[{"type": "punch", "start": 0, "end": 1}])
        self.assertTrue(graph.startswith("[0:v]scale="))
        self.assertIn("[mv][p1]overlay", graph)
        self.assertEqual(out, "[v1]")


class TestSoundDesigner(unittest.TestCase):
    def test_each_cue_is_delayed_to_its_time(self):
        graph = sfx_filter([{"file": "a.wav", "start": 1.25, "gain_db": -6},
                            {"file": "b.wav", "start": 3.0, "duration": 0.5}], 6.0)
        self.assertIn("volume=-6dB,adelay=1250:all=1[s0]", graph)
        self.assertIn("[1:a]atrim=0:0.5,", graph)
        self.assertIn("[s0][s1]amix=inputs=2:normalize=0", graph)
        self.assertIn("atrim=0:6.000[out]", graph)

    def test_hits_too_close_together_warn(self):
        cues = [{"file": "a.wav", "start": 1.0}, {"file": "b.wav", "start": 1.05}, {"file": "c.wav", "start": 2.0}]
        self.assertEqual(len(crowding(cues)), 1)


class TestMixAndGate(unittest.TestCase):
    def test_voice_over_music_only_counts_speech(self):
        voice = [-20.0] * 50 + [-70.0] * 50
        music = [-38.0] * 50 + [-10.0] * 50   # loud bed only where nobody talks
        self.assertAlmostEqual(voice_over_music(voice, music), 18.0)
        self.assertIsNone(voice_over_music([-70.0] * 10, [-10.0] * 10))

    def test_gate_one_catches_a_cue_whose_word_was_cut(self):
        edl = Edl([Clip("a.mp4", 0, 5)])
        with tempfile.TemporaryDirectory() as tmp:
            sfx = Path(tmp) / "sfx.json"
            sfx.write_text(json.dumps({"cues": [
                {"file": "w.wav", "anchor": {"source": "a.mp4", "time": 2.0}},
                {"file": "x.wav", "anchor": {"source": "a.mp4", "time": 8.0, "word": "later"}}]}))
            problems = check_cues(edl, [str(sfx)])
        self.assertEqual(len(problems), 1)
        self.assertIn("later", problems[0])


if __name__ == "__main__":
    unittest.main()
