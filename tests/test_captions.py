import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from captions import _srt_timestamp, segments_to_srt  # noqa: E402


class TestSrtTimestamp(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(_srt_timestamp(0), "00:00:00,000")

    def test_hours_minutes_seconds_millis(self):
        self.assertEqual(_srt_timestamp(3661.234), "01:01:01,234")

    def test_rounds_to_nearest_millisecond(self):
        self.assertEqual(_srt_timestamp(1.0007), "00:00:01,001")


class TestSegmentsToSrt(unittest.TestCase):
    def test_single_segment(self):
        srt = segments_to_srt([{"start": 0.0, "end": 1.5, "text": "hello"}])
        self.assertEqual(
            srt,
            "1\n00:00:00,000 --> 00:00:01,500\nhello\n",
        )

    def test_numbers_segments_in_order(self):
        srt = segments_to_srt([
            {"start": 0.0, "end": 1.0, "text": "a"},
            {"start": 1.0, "end": 2.0, "text": "b"},
        ])
        self.assertIn("1\n00:00:00,000", srt)
        self.assertIn("2\n00:00:01,000", srt)


if __name__ == "__main__":
    unittest.main()
