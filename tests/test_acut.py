import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from scene_stats import find_flash_frames, shot_stats  # noqa: E402
from silence import parse_silencedetect, speech_spans  # noqa: E402
from takes import group_takes, pick_best, pieces_from_words, same_line  # noqa: E402

SILENCE_LOG = """
[silencedetect @ 0x1] silence_start: 1.02
[silencedetect @ 0x1] silence_end: 2.01 | silence_duration: 0.99
[silencedetect @ 0x1] silence_start: 3.5
[silencedetect @ 0x1] silence_end: 4.1 | silence_duration: 0.6
[silencedetect @ 0x1] silence_start: 5.8
"""


class TestSilence(unittest.TestCase):
    def test_parse_includes_trailing_silence(self):
        self.assertEqual(parse_silencedetect(SILENCE_LOG, 6.0), [(1.02, 2.01), (3.5, 4.1), (5.8, 6.0)])

    def test_speech_spans_between_silences(self):
        spans = speech_spans([(1.02, 2.01), (3.5, 4.1), (5.8, 6.0)], 6.0)
        self.assertEqual(spans, [(0.0, 1.02), (2.01, 3.5), (4.1, 5.8)])

    def test_speech_spans_drop_blips(self):
        self.assertEqual(speech_spans([(0.0, 1.0), (1.1, 2.0)], 2.0), [])


class TestTakes(unittest.TestCase):
    def test_pieces_take_words_by_midpoint(self):
        words = [{"start": 0.1, "end": 0.3, "word": "hello"}, {"start": 0.9, "end": 1.2, "word": "there"},
                 {"start": 2.1, "end": 2.4, "word": "again"}]
        pieces = pieces_from_words(words, [(0.0, 1.0), (2.0, 3.0), (4.0, 5.0)])
        self.assertEqual([p["text"] for p in pieces], ["hello", "again"])

    def test_same_line(self):
        self.assertTrue(same_line("If you're a brand", "If you're a brand doing creator marketing"))
        self.assertTrue(same_line("If you are a brand doing", "If you're a brand doing creator marketing"))
        self.assertFalse(same_line("If you're a brand", "Creator Grid started as our tool"))
        self.assertFalse(same_line("So", "So we built it"))

    def test_groups_false_starts_and_retakes(self):
        pieces = [
            {"start": 0, "end": 1, "text": "If you're a brand"},
            {"start": 2, "end": 5, "text": "If you're a brand doing creator marketing it's a nightmare"},
            {"start": 6, "end": 9, "text": "If you're a brand doing creator marketing you know it's a nightmare"},
            {"start": 10, "end": 13, "text": "Creator Grid started as our in-house tool"},
        ]
        groups = group_takes(pieces)
        self.assertEqual([len(g) for g in groups], [3, 1])

    def test_pick_latest_complete_take(self):
        group = [{"text": "If you're a brand"},
                 {"text": "If you're a brand doing creator marketing it's a nightmare"},
                 {"text": "If you're a brand doing creator marketing you know it's a nightmare"}]
        idx, reason = pick_best(group)
        self.assertEqual(idx, 2)
        self.assertIn("latest complete take", reason)

    def test_pick_skips_noticeably_quieter_take(self):
        group = [{"text": "this is the full line here", "loudness": -20.0},
                 {"text": "this is the full line here", "loudness": -27.0}]
        idx, reason = pick_best(group)
        self.assertEqual(idx, 0)
        self.assertIn("quieter", reason)


class TestSceneStats(unittest.TestCase):
    def test_shot_stats(self):
        stats = shot_stats([2.0, 4.0, 7.0], 10.0)
        self.assertEqual(stats["shots"], 4)
        self.assertEqual(stats["avg_shot_s"], 2.5)
        self.assertEqual(stats["cuts_per_min"], 18.0)

    def test_flash_frames(self):
        self.assertEqual(find_flash_frames([1.0, 1.0333, 3.0, 5.0], fps=30), [1.0])
        self.assertEqual(find_flash_frames([1.0, 1.5, 3.0], fps=30), [])


if __name__ == "__main__":
    unittest.main()
