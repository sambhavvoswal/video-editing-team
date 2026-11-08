import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from captions import _srt_timestamp, segment_cues, segments_to_srt, word_cues  # noqa: E402
from edl import Clip, Edl  # noqa: E402


class TestSrt(unittest.TestCase):
    def test_timestamps(self):
        self.assertEqual(_srt_timestamp(0), "00:00:00,000")
        self.assertEqual(_srt_timestamp(3661.234), "01:01:01,234")
        self.assertEqual(_srt_timestamp(1.0007), "00:00:01,001")

    def test_single_segment(self):
        self.assertEqual(
            segments_to_srt([{"start": 0.0, "end": 1.5, "text": "hello"}]),
            "1\n00:00:00,000 --> 00:00:01,500\nhello\n",
        )


class TestCuesFollowTheCut(unittest.TestCase):
    def setUp(self):
        # Keep 0-2s and 5-7s of the source; 2-5s (a retake) is cut.
        self.edl = Edl(clips=[Clip("a.mp4", 0, 2), Clip("a.mp4", 5, 7)])
        self.transcript = {"files": [{
            "source": "a.mp4",
            "segments": [{"start": 0.2, "end": 1.8, "text": "first"},
                         {"start": 2.5, "end": 4.5, "text": "retake"},
                         {"start": 5.2, "end": 6.8, "text": "second"}],
            "words": [{"start": 0.2, "end": 0.5, "word": "one"}, {"start": 0.55, "end": 0.9, "word": "two"},
                      {"start": 0.95, "end": 1.2, "word": "three"}, {"start": 1.25, "end": 1.6, "word": "four"},
                      {"start": 3.0, "end": 3.3, "word": "cut"},
                      {"start": 5.2, "end": 5.5, "word": "five"}],
        }]}

    def test_segment_cues_are_on_cut_timeline(self):
        cues = segment_cues(self.transcript, self.edl)
        self.assertEqual([c["text"] for c in cues], ["first", "second"])
        self.assertAlmostEqual(cues[1]["start"], 2.2)
        self.assertAlmostEqual(cues[1]["end"], 3.8)

    def test_word_cues_group_and_skip_cut_words(self):
        cues = word_cues(self.transcript, self.edl, max_words=3)
        self.assertEqual([c["text"] for c in cues], ["one two three", "four", "five"])
        self.assertAlmostEqual(cues[2]["start"], 2.2)

    def test_word_cues_break_at_sentence_ends_with_no_pause(self):
        edl = Edl(clips=[Clip("a.mp4", 0, 3)])
        transcript = {"files": [{"source": "a.mp4", "segments": [], "words": [
            {"start": 0.0, "end": 0.3, "word": " do"}, {"start": 0.3, "end": 0.6, "word": " things."},
            {"start": 0.6, "end": 0.9, "word": " But"}, {"start": 0.9, "end": 1.2, "word": " why?"},
            {"start": 1.2, "end": 1.5, "word": " Then"}]}]}
        cues = word_cues(transcript, edl, max_words=3)
        self.assertEqual([c["text"].split() for c in cues], [["do", "things."], ["But", "why?"], ["Then"]])


if __name__ == "__main__":
    unittest.main()
